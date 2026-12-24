from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import enforce_ai_rate_limit, get_active_workspace
from app.core.sanitize import clean_text
from app.db.models import (
    Campaign,
    ContentCalendarItem,
    ContentDraft,
    User,
    Workspace,
)
from app.db.session import get_db
from app.rag.retriever import retrieve_relevant_chunks
from app.schemas.content import (
    CalendarItemCreate,
    CalendarItemOut,
    CalendarItemUpdate,
    CampaignCreate,
    CampaignOut,
    CampaignUpdate,
    ContentDraftCreate,
    ContentDraftOut,
    ContentDraftUpdate,
    ContentGenerateRequest,
    ContentReviewRequest,
)
from app.services.groq_service import groq_service
from app.services.prompts import content_generation_prompt, content_review_prompt
from app.services.workspace_service import build_workspace_context

router = APIRouter(prefix="/api", tags=["content"])


def _verify_campaign_optional(db: Session, workspace_id: str, campaign_id: Optional[str]) -> Optional[str]:
    if not campaign_id:
        return None
    exists = db.query(Campaign).filter(Campaign.id == campaign_id, Campaign.workspace_id == workspace_id).first()
    if not exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked campaign not found in workspace.")
    return campaign_id


# --- Campaigns ---
@router.get("/campaigns", response_model=List[CampaignOut])
def list_campaigns(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    q = db.query(Campaign).filter(Campaign.workspace_id == workspace.id)
    if status_filter:
        q = q.filter(Campaign.status == status_filter)
    return q.order_by(Campaign.updated_at.desc()).all()


@router.post("/campaigns", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
def create_campaign(
    payload: CampaignCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = Campaign(
        workspace_id=workspace.id,
        name=clean_text(payload.name, 220),
        objective=clean_text(payload.objective, 3000),
        product_service=clean_text(payload.product_service, 220),
        target_audience=clean_text(payload.target_audience, 2500),
        main_message=clean_text(payload.main_message, 3000),
        channel=clean_text(payload.channel, 120),
        planned_start_date=clean_text(payload.planned_start_date, 20) if payload.planned_start_date else None,
        planned_end_date=clean_text(payload.planned_end_date, 20) if payload.planned_end_date else None,
        budget_estimate=clean_text(payload.budget_estimate, 120),
        content_ideas=[clean_text(x, 240) for x in payload.content_ideas if x.strip()][:25],
        kpis=clean_text(payload.kpis, 2000),
        notes=clean_text(payload.notes, 4000),
        status=payload.status,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/campaigns/{campaign_id}", response_model=CampaignOut)
def update_campaign(
    campaign_id: str,
    payload: CampaignUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = db.query(Campaign).filter(Campaign.id == campaign_id, Campaign.workspace_id == workspace.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    for key, val in payload.model_dump(exclude_unset=True).items():
        if isinstance(val, list):
            val = [clean_text(x, 240) for x in val if str(x).strip()][:25]
        elif isinstance(val, str) and key != "status":
            val = clean_text(val, 4000)
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return item


@router.post("/campaigns/{campaign_id}/duplicate", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
def duplicate_campaign(
    campaign_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    orig = db.query(Campaign).filter(Campaign.id == campaign_id, Campaign.workspace_id == workspace.id).first()
    if not orig:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    clone = Campaign(
        workspace_id=workspace.id,
        name=f"{orig.name} (Copy)"[:220],
        objective=orig.objective,
        product_service=orig.product_service,
        target_audience=orig.target_audience,
        main_message=orig.main_message,
        channel=orig.channel,
        planned_start_date=orig.planned_start_date,
        planned_end_date=orig.planned_end_date,
        budget_estimate=orig.budget_estimate,
        content_ideas=list(orig.content_ideas or []),
        kpis=orig.kpis,
        notes=orig.notes,
        status="planning",
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    return clone


@router.delete("/campaigns/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_campaign(
    campaign_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = db.query(Campaign).filter(Campaign.id == campaign_id, Campaign.workspace_id == workspace.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found.")
    db.delete(item)
    db.commit()


# --- Content Planner (strictly manual planning metadata) ---
@router.get("/content-plans", response_model=List[CalendarItemOut])
def list_content_plans(
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    platform: Optional[str] = Query(default=None),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    q = db.query(ContentCalendarItem).filter(ContentCalendarItem.workspace_id == workspace.id)
    if date_from:
        q = q.filter(ContentCalendarItem.planned_date >= date_from)
    if date_to:
        q = q.filter(ContentCalendarItem.planned_date <= date_to)
    if platform:
        q = q.filter(ContentCalendarItem.platform == platform)
    return q.order_by(ContentCalendarItem.planned_date.asc(), ContentCalendarItem.planned_time.asc()).all()


@router.post("/content-plans", response_model=CalendarItemOut, status_code=status.HTTP_201_CREATED)
def create_content_plan(
    payload: CalendarItemCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    camp_id = _verify_campaign_optional(db, workspace.id, payload.campaign_id)
    item = ContentCalendarItem(
        workspace_id=workspace.id,
        campaign_id=camp_id,
        title=clean_text(payload.title, 240),
        platform=clean_text(payload.platform, 60),
        content_pillar=clean_text(payload.content_pillar, 120),
        category=clean_text(payload.category, 80),
        planned_date=clean_text(payload.planned_date, 20),
        planned_time=clean_text(payload.planned_time, 10) if payload.planned_time else None,
        status=payload.status,
        notes=clean_text(payload.notes, 3000),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/content-plans/{plan_id}", response_model=CalendarItemOut)
def update_content_plan(
    plan_id: str,
    payload: CalendarItemUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ContentCalendarItem)
        .filter(ContentCalendarItem.id == plan_id, ContentCalendarItem.workspace_id == workspace.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content plan item not found.")
    data = payload.model_dump(exclude_unset=True)
    if "campaign_id" in data:
        data["campaign_id"] = _verify_campaign_optional(db, workspace.id, data["campaign_id"])
    for key, val in data.items():
        if isinstance(val, str) and key != "status":
            val = clean_text(val, 3000)
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return item


@router.post("/content-plans/{plan_id}/duplicate", response_model=CalendarItemOut, status_code=status.HTTP_201_CREATED)
def duplicate_content_plan(
    plan_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    orig = (
        db.query(ContentCalendarItem)
        .filter(ContentCalendarItem.id == plan_id, ContentCalendarItem.workspace_id == workspace.id)
        .first()
    )
    if not orig:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content plan item not found.")
    clone = ContentCalendarItem(
        workspace_id=workspace.id,
        campaign_id=orig.campaign_id,
        title=f"{orig.title} (Copy)"[:240],
        platform=orig.platform,
        content_pillar=orig.content_pillar,
        category=orig.category,
        planned_date=orig.planned_date,
        planned_time=orig.planned_time,
        status="draft",
        notes=orig.notes,
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    return clone


@router.delete("/content-plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_content_plan(
    plan_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ContentCalendarItem)
        .filter(ContentCalendarItem.id == plan_id, ContentCalendarItem.workspace_id == workspace.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content plan item not found.")
    db.delete(item)
    db.commit()


# --- Content Studio ---
@router.get("/content", response_model=List[ContentDraftOut])
def list_content_drafts(
    platform: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    q = db.query(ContentDraft).filter(ContentDraft.workspace_id == workspace.id)
    if platform:
        q = q.filter(ContentDraft.platform == platform)
    if status_filter:
        q = q.filter(ContentDraft.status == status_filter)
    return q.order_by(ContentDraft.updated_at.desc()).all()


@router.post("/content", response_model=ContentDraftOut, status_code=status.HTTP_201_CREATED)
def create_content_draft(
    payload: ContentDraftCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    camp_id = _verify_campaign_optional(db, workspace.id, payload.campaign_id)
    draft = ContentDraft(
        workspace_id=workspace.id,
        campaign_id=camp_id,
        calendar_item_id=payload.calendar_item_id,
        title=clean_text(payload.title, 240),
        platform=clean_text(payload.platform, 60),
        content_type=clean_text(payload.content_type, 80),
        topic=clean_text(payload.topic, 240),
        objective=clean_text(payload.objective, 240),
        target_audience=clean_text(payload.target_audience, 2000),
        tone=clean_text(payload.tone, 120),
        body=clean_text(payload.body, 15000),
        hashtags=[clean_text(h, 60) for h in payload.hashtags if h.strip()][:25],
        cta=clean_text(payload.cta, 300),
        status=payload.status,
        source_type=payload.source_type,
        is_draft=payload.status in ("draft", "review"),
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


@router.get("/content/{content_id}", response_model=ContentDraftOut)
def get_content_draft(
    content_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    draft = db.query(ContentDraft).filter(ContentDraft.id == content_id, ContentDraft.workspace_id == workspace.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content draft not found.")
    return draft


@router.put("/content/{content_id}", response_model=ContentDraftOut)
def update_content_draft(
    content_id: str,
    payload: ContentDraftUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    draft = db.query(ContentDraft).filter(ContentDraft.id == content_id, ContentDraft.workspace_id == workspace.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content draft not found.")
    data = payload.model_dump(exclude_unset=True)
    if "campaign_id" in data:
        data["campaign_id"] = _verify_campaign_optional(db, workspace.id, data["campaign_id"])
    for key, val in data.items():
        if isinstance(val, list):
            val = [clean_text(h, 60) for h in val if str(h).strip()][:25]
        elif isinstance(val, str) and key != "status":
            val = clean_text(val, 15000 if key == "body" else 2000)
        setattr(draft, key, val)
    if "status" in data:
        draft.is_draft = data["status"] in ("draft", "review")
    db.commit()
    db.refresh(draft)
    return draft


@router.delete("/content/{content_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_content_draft(
    content_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    draft = db.query(ContentDraft).filter(ContentDraft.id == content_id, ContentDraft.workspace_id == workspace.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content draft not found.")
    db.delete(draft)
    db.commit()


@router.post("/content/generate", response_model=ContentDraftOut, status_code=status.HTTP_201_CREATED)
def generate_content(
    payload: ContentGenerateRequest,
    workspace: Workspace = Depends(get_active_workspace),
    _user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    camp_id = _verify_campaign_optional(db, workspace.id, payload.campaign_id)
    context = build_workspace_context(db, workspace)

    rag_text = ""
    if payload.use_knowledge_base:
        hits = retrieve_relevant_chunks(db, workspace.id, f"{payload.topic} {payload.product_details}")
        if hits:
            rag_text = "\n\n".join(
                f"[Doc: {h['document_title']}, Chunk #{h['chunk_index']}]\n{h['text']}" for h in hits
            )

    prompt = content_generation_prompt(
        context=context,
        platform=payload.platform,
        content_type=payload.content_type,
        topic=clean_text(payload.topic, 500),
        audience=clean_text(payload.target_audience, 1500),
        objective=clean_text(payload.objective, 400),
        tone=clean_text(payload.tone, 160),
        length=payload.length,
        product_details=clean_text(payload.product_details, 3000),
        reference_notes=clean_text(payload.reference_notes, 4000),
        rag_context=rag_text,
        num_alternatives=payload.num_alternatives,
    )
    data = groq_service.chat_json(prompt, temperature=0.55)

    hashtags = [
        clean_text(str(h).lstrip("#"), 60)
        for h in (data.get("hashtags") if isinstance(data.get("hashtags"), list) else [])
        if str(h).strip()
    ][:20]
    alternatives = [
        clean_text(str(a), 15000)
        for a in (data.get("alternatives") if isinstance(data.get("alternatives"), list) else [])
        if str(a).strip()
    ][:3]

    draft = ContentDraft(
        workspace_id=workspace.id,
        campaign_id=camp_id,
        calendar_item_id=payload.calendar_item_id,
        title=clean_text(str(data.get("title") or payload.topic), 240),
        platform=clean_text(payload.platform, 60),
        content_type=clean_text(payload.content_type, 80),
        topic=clean_text(payload.topic, 240),
        objective=clean_text(payload.objective, 240),
        target_audience=clean_text(payload.target_audience, 2000),
        tone=clean_text(payload.tone, 120),
        body=clean_text(str(data.get("body") or ""), 15000),
        hashtags=hashtags,
        cta=clean_text(str(data.get("cta") or ""), 300),
        alternatives=alternatives,
        status="draft",
        source_type="ai_suggestion",
        is_draft=True,
    )
    if payload.save_draft:
        db.add(draft)
        db.commit()
        db.refresh(draft)
    return draft


@router.post("/content/{content_id}/review", response_model=ContentDraftOut)
def review_content(
    content_id: str,
    payload: ContentReviewRequest,
    workspace: Workspace = Depends(get_active_workspace),
    _user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    draft = db.query(ContentDraft).filter(ContentDraft.id == content_id, ContentDraft.workspace_id == workspace.id).first()
    if not draft:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Content draft not found.")
    if not draft.body.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Draft body is empty.")

    context = build_workspace_context(db, workspace, include_research=False)
    review = groq_service.chat_json(
        content_review_prompt(context, draft.platform, draft.body, draft.cta, clean_text(payload.focus, 500)),
        temperature=0.2,
    )
    draft.quality_review = review
    db.commit()
    db.refresh(draft)
    return draft
