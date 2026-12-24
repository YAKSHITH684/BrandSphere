from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import enforce_ai_rate_limit, get_active_workspace
from app.core.sanitize import clean_optional_url, clean_text
from app.db.models import (
    BrandGuideline,
    Competitor,
    MarketingStrategy,
    ResearchReport,
    SwotItem,
    User,
    Workspace,
)
from app.db.session import get_db
from app.schemas.strategy import (
    BrandGenerateRequest,
    BrandGuidelineIn,
    BrandGuidelineOut,
    CompetitorCreate,
    CompetitorOut,
    CompetitorUpdate,
    ResearchAISummaryRequest,
    ResearchCreate,
    ResearchOut,
    ResearchUpdate,
    StrategyCreate,
    StrategyGenerateRequest,
    StrategyOut,
    StrategyUpdate,
    SwotCreate,
    SwotGenerateRequest,
    SwotOut,
    SwotUpdate,
)
from app.services.groq_service import groq_service
from app.services.prompts import (
    brand_identity_prompt,
    research_summary_prompt,
    strategy_generation_prompt,
    swot_generation_prompt,
)
from app.services.workspace_service import build_workspace_context

router = APIRouter(prefix="/api", tags=["strategy"])


# --- Market Research ---
@router.get("/research", response_model=List[ResearchOut])
def list_research(
    category: Optional[str] = Query(default=None),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    q = db.query(ResearchReport).filter(ResearchReport.workspace_id == workspace.id)
    if category:
        q = q.filter(ResearchReport.category == category)
    return q.order_by(ResearchReport.updated_at.desc()).all()


@router.post("/research", response_model=ResearchOut, status_code=status.HTTP_201_CREATED)
def create_research(
    payload: ResearchCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    urls: List[str] = []
    for raw_url in payload.source_urls[:20]:
        if raw_url.strip():
            try:
                u = clean_optional_url(raw_url)
                if u:
                    urls.append(u)
            except ValueError as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    item = ResearchReport(
        workspace_id=workspace.id,
        title=clean_text(payload.title, 240),
        category=clean_text(payload.category, 60),
        content=clean_text(payload.content, 15000),
        source_type=payload.source_type,
        source_urls=urls,
        retrieved_date=clean_text(payload.retrieved_date, 30) if payload.retrieved_date else None,
        is_hypothesis=payload.is_hypothesis,
        tags=[clean_text(t, 40) for t in payload.tags if t.strip()][:12],
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/research/{research_id}", response_model=ResearchOut)
def update_research(
    research_id: str,
    payload: ResearchUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ResearchReport)
        .filter(ResearchReport.id == research_id, ResearchReport.workspace_id == workspace.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research note not found.")

    if payload.title is not None:
        item.title = clean_text(payload.title, 240)
    if payload.category is not None:
        item.category = clean_text(payload.category, 60)
    if payload.content is not None:
        item.content = clean_text(payload.content, 15000)
    if payload.ai_summary is not None:
        item.ai_summary = clean_text(payload.ai_summary, 8000)
    if payload.source_type is not None:
        item.source_type = payload.source_type
    if payload.source_urls is not None:
        urls = []
        for raw_url in payload.source_urls[:20]:
            if raw_url.strip():
                try:
                    u = clean_optional_url(raw_url)
                    if u:
                        urls.append(u)
                except ValueError as exc:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
        item.source_urls = urls
    if payload.retrieved_date is not None:
        item.retrieved_date = clean_text(payload.retrieved_date, 30) or None
    if payload.is_hypothesis is not None:
        item.is_hypothesis = payload.is_hypothesis
    if payload.tags is not None:
        item.tags = [clean_text(t, 40) for t in payload.tags if t.strip()][:12]
    db.commit()
    db.refresh(item)
    return item


@router.delete("/research/{research_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_research(
    research_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = (
        db.query(ResearchReport)
        .filter(ResearchReport.id == research_id, ResearchReport.workspace_id == workspace.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research note not found.")
    db.delete(item)
    db.commit()


@router.post("/research/ai-summary")
def research_ai_summary(
    payload: ResearchAISummaryRequest,
    workspace: Workspace = Depends(get_active_workspace),
    _user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    source_text = clean_text(payload.text, 15000)
    target_item = None
    if payload.research_id:
        target_item = (
            db.query(ResearchReport)
            .filter(ResearchReport.id == payload.research_id, ResearchReport.workspace_id == workspace.id)
            .first()
        )
        if not target_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research note not found.")
        if not source_text:
            source_text = target_item.content

    if not source_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide research notes text to summarize.",
        )

    context = build_workspace_context(db, workspace, include_research=False)
    prompt = research_summary_prompt(context, source_text, clean_text(payload.focus, 400))
    summary = groq_service.chat_text(prompt, temperature=0.3)

    if target_item:
        target_item.ai_summary = summary
        db.commit()
        db.refresh(target_item)

    return {"summary": summary, "source_type": "ai_suggestion", "is_draft": True, "research_id": payload.research_id}


# --- Competitors ---
@router.get("/competitors", response_model=List[CompetitorOut])
def list_competitors(workspace: Workspace = Depends(get_active_workspace), db: Session = Depends(get_db)):
    return (
        db.query(Competitor)
        .filter(Competitor.workspace_id == workspace.id)
        .order_by(Competitor.created_at.desc())
        .all()
    )


@router.post("/competitors", response_model=CompetitorOut, status_code=status.HTTP_201_CREATED)
def create_competitor(
    payload: CompetitorCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    try:
        website = clean_optional_url(payload.website_url)
        source_url = clean_optional_url(payload.source_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    comp = Competitor(
        workspace_id=workspace.id,
        name=clean_text(payload.name, 200),
        website_url=website,
        description=clean_text(payload.description, 4000),
        products_services=clean_text(payload.products_services, 3000),
        positioning=clean_text(payload.positioning, 2500),
        target_audience=clean_text(payload.target_audience, 2500),
        messaging=clean_text(payload.messaging, 2500),
        strengths=clean_text(payload.strengths, 2500),
        weaknesses=clean_text(payload.weaknesses, 2500),
        differentiation_opportunity=clean_text(payload.differentiation_opportunity, 2500),
        source_type=payload.source_type,
        source_url=source_url,
        retrieved_date=clean_text(payload.retrieved_date, 30) if payload.retrieved_date else None,
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return comp


@router.put("/competitors/{competitor_id}", response_model=CompetitorOut)
def update_competitor(
    competitor_id: str,
    payload: CompetitorUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    comp = (
        db.query(Competitor)
        .filter(Competitor.id == competitor_id, Competitor.workspace_id == workspace.id)
        .first()
    )
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competitor not found.")

    data = payload.model_dump(exclude_unset=True)
    for url_field in ("website_url", "source_url"):
        if url_field in data:
            try:
                data[url_field] = clean_optional_url(data[url_field])
            except ValueError as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    for key, val in data.items():
        if isinstance(val, str) and key != "source_type" and not key.endswith("_url"):
            val = clean_text(val, 4000)
        setattr(comp, key, val)
    db.commit()
    db.refresh(comp)
    return comp


@router.delete("/competitors/{competitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_competitor(
    competitor_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    comp = (
        db.query(Competitor)
        .filter(Competitor.id == competitor_id, Competitor.workspace_id == workspace.id)
        .first()
    )
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competitor not found.")
    db.delete(comp)
    db.commit()


# --- SWOT ---
@router.get("/swot", response_model=List[SwotOut])
def list_swot(workspace: Workspace = Depends(get_active_workspace), db: Session = Depends(get_db)):
    return (
        db.query(SwotItem)
        .filter(SwotItem.workspace_id == workspace.id)
        .order_by(SwotItem.created_at.asc())
        .all()
    )


@router.post("/swot", response_model=SwotOut, status_code=status.HTTP_201_CREATED)
def create_swot(
    payload: SwotCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = SwotItem(
        workspace_id=workspace.id,
        category=payload.category,
        title=clean_text(payload.title, 220),
        description=clean_text(payload.description, 3000),
        impact_level=payload.impact_level,
        source_type=payload.source_type,
        is_draft=payload.is_draft,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/swot/{item_id}", response_model=SwotOut)
def update_swot(
    item_id: str,
    payload: SwotUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = db.query(SwotItem).filter(SwotItem.id == item_id, SwotItem.workspace_id == workspace.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SWOT item not found.")
    for key, val in payload.model_dump(exclude_unset=True).items():
        if key in ("title", "description") and isinstance(val, str):
            val = clean_text(val, 3000)
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/swot/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_swot(
    item_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = db.query(SwotItem).filter(SwotItem.id == item_id, SwotItem.workspace_id == workspace.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SWOT item not found.")
    db.delete(item)
    db.commit()


@router.post("/swot/generate")
def generate_swot(
    payload: SwotGenerateRequest,
    workspace: Workspace = Depends(get_active_workspace),
    _user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    context = build_workspace_context(db, workspace)
    result = groq_service.chat_json(swot_generation_prompt(context, clean_text(payload.extra_context, 3000)))
    raw_items = result.get("items") if isinstance(result.get("items"), list) else []

    valid_cats = {"strength", "weakness", "opportunity", "threat"}
    valid_impacts = {"low", "medium", "high"}
    saved: List[SwotOut] = []

    for entry in raw_items[:16]:
        if not isinstance(entry, dict):
            continue
        cat = str(entry.get("category", "")).lower().strip()
        if cat not in valid_cats:
            continue
        impact = str(entry.get("impact_level", "medium")).lower().strip()
        if impact not in valid_impacts:
            impact = "medium"
        title = clean_text(entry.get("title"), 220)
        if not title:
            continue
        desc = clean_text(entry.get("description"), 3000)
        if payload.save_items:
            row = SwotItem(
                workspace_id=workspace.id,
                category=cat,
                title=title,
                description=desc,
                impact_level=impact,
                source_type="ai_suggestion",
                is_draft=True,
            )
            db.add(row)
            db.flush()
            saved.append(SwotOut.model_validate(row))
    if payload.save_items:
        db.commit()
    return {"items": saved if payload.save_items else raw_items, "source_type": "ai_suggestion", "is_draft": True}


# --- Brand Identity ---
@router.get("/brand", response_model=BrandGuidelineOut)
def get_brand(workspace: Workspace = Depends(get_active_workspace), db: Session = Depends(get_db)):
    brand = db.query(BrandGuideline).filter(BrandGuideline.workspace_id == workspace.id).first()
    if not brand:
        brand = BrandGuideline(workspace_id=workspace.id)
        db.add(brand)
        db.commit()
        db.refresh(brand)
    return brand


@router.put("/brand", response_model=BrandGuidelineOut)
def update_brand(
    payload: BrandGuidelineIn,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    brand = db.query(BrandGuideline).filter(BrandGuideline.workspace_id == workspace.id).first()
    if not brand:
        brand = BrandGuideline(workspace_id=workspace.id)
        db.add(brand)
    for key, val in payload.model_dump().items():
        if isinstance(val, list):
            val = [clean_text(x, 80) for x in val if str(x).strip()][:50]
        elif isinstance(val, str) and key != "source_type":
            val = clean_text(val, 15000 if key == "guideline_document" else 3000)
        setattr(brand, key, val)
    db.commit()
    db.refresh(brand)
    return brand


@router.post("/brand/generate")
def generate_brand(
    payload: BrandGenerateRequest,
    workspace: Workspace = Depends(get_active_workspace),
    _user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    context = build_workspace_context(db, workspace)
    data = groq_service.chat_json(
        brand_identity_prompt(context, payload.include_name_suggestions, clean_text(payload.extra_notes, 2500))
    )
    return {"draft": data, "source_type": "ai_suggestion", "is_draft": True}


# --- Marketing Strategy ---
@router.get("/strategy", response_model=List[StrategyOut])
def list_strategies(workspace: Workspace = Depends(get_active_workspace), db: Session = Depends(get_db)):
    return (
        db.query(MarketingStrategy)
        .filter(MarketingStrategy.workspace_id == workspace.id)
        .order_by(MarketingStrategy.updated_at.desc())
        .all()
    )


@router.post("/strategy", response_model=StrategyOut, status_code=status.HTTP_201_CREATED)
def create_strategy(
    payload: StrategyCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = MarketingStrategy(
        workspace_id=workspace.id,
        title=clean_text(payload.title, 240),
        objectives=clean_text(payload.objectives, 4000),
        target_audience=clean_text(payload.target_audience, 3000),
        positioning_messages=clean_text(payload.positioning_messages, 4000),
        recommended_channels=[clean_text(x, 80) for x in payload.recommended_channels if x.strip()][:20],
        content_pillars=[clean_text(x, 120) for x in payload.content_pillars if x.strip()][:20],
        campaign_ideas=[clean_text(x, 250) for x in payload.campaign_ideas if x.strip()][:25],
        budget_plan=clean_text(payload.budget_plan, 2500),
        kpis=[clean_text(x, 160) for x in payload.kpis if x.strip()][:20],
        manual_timeline=clean_text(payload.manual_timeline, 4000),
        source_type=payload.source_type,
        is_draft=payload.is_draft,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/strategy/{strategy_id}", response_model=StrategyOut)
def update_strategy(
    strategy_id: str,
    payload: StrategyUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = (
        db.query(MarketingStrategy)
        .filter(MarketingStrategy.id == strategy_id, MarketingStrategy.workspace_id == workspace.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found.")
    for key, val in payload.model_dump(exclude_unset=True).items():
        if isinstance(val, list):
            val = [clean_text(x, 250) for x in val if str(x).strip()][:25]
        elif isinstance(val, str) and key != "source_type":
            val = clean_text(val, 4000)
        setattr(item, key, val)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/strategy/{strategy_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_strategy(
    strategy_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    item = (
        db.query(MarketingStrategy)
        .filter(MarketingStrategy.id == strategy_id, MarketingStrategy.workspace_id == workspace.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found.")
    db.delete(item)
    db.commit()


@router.post("/strategy/generate", response_model=StrategyOut, status_code=status.HTTP_201_CREATED)
def generate_strategy(
    payload: StrategyGenerateRequest,
    workspace: Workspace = Depends(get_active_workspace),
    _user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    context = build_workspace_context(db, workspace)
    data = groq_service.chat_json(
        strategy_generation_prompt(
            context,
            clean_text(payload.goal_focus, 2500),
            clean_text(payload.budget_context, 1000),
            clean_text(payload.timeframe_label, 120),
        )
    )

    def _str_list(key: str) -> List[str]:
        val = data.get(key)
        return [clean_text(str(x), 250) for x in val if str(x).strip()][:20] if isinstance(val, list) else []

    item = MarketingStrategy(
        workspace_id=workspace.id,
        title=clean_text(str(data.get("title") or "AI-Drafted Marketing Strategy"), 240),
        objectives=clean_text(str(data.get("objectives") or ""), 4000),
        target_audience=clean_text(str(data.get("target_audience") or ""), 3000),
        positioning_messages=clean_text(str(data.get("positioning_messages") or ""), 4000),
        recommended_channels=_str_list("recommended_channels"),
        content_pillars=_str_list("content_pillars"),
        campaign_ideas=_str_list("campaign_ideas"),
        budget_plan=clean_text(str(data.get("budget_plan") or ""), 2500),
        kpis=_str_list("kpis"),
        manual_timeline=clean_text(str(data.get("manual_timeline") or ""), 4000),
        source_type="ai_suggestion",
        is_draft=True,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item
