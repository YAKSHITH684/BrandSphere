from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_workspace_access
from app.core.config import get_settings
from app.core.sanitize import clean_optional_url, clean_text
from app.db.models import (
    BusinessProfile,
    Campaign,
    Competitor,
    ContentCalendarItem,
    ContentDraft,
    KnowledgeDocument,
    MediaAsset,
    PerformanceRecord,
    Report,
    ResearchReport,
    SwotItem,
    User,
    Workspace,
    WorkspaceMember,
)
from app.db.session import get_db
from app.schemas.auth import (
    BusinessProfileIn,
    BusinessProfileOut,
    DashboardSummary,
    WorkspaceCreate,
    WorkspaceOut,
    WorkspaceUpdate,
)
from app.services.seed_service import seed_workspace_examples
from app.services.workspace_service import compute_profile_completeness, profile_to_dict

router = APIRouter(prefix="/api/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws = Workspace(
        name=clean_text(payload.name, 180),
        workspace_type=payload.workspace_type,
        description=clean_text(payload.description, 2000),
        owner_id=current_user.id,
    )
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=current_user.id, role="owner"))
    db.commit()
    db.refresh(ws)
    return ws


@router.get("", response_model=List[WorkspaceOut])
def list_workspaces(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member_ids = [
        m.workspace_id
        for m in db.query(WorkspaceMember).filter(WorkspaceMember.user_id == current_user.id).all()
    ]
    return (
        db.query(Workspace)
        .filter((Workspace.owner_id == current_user.id) | (Workspace.id.in_(member_ids)))
        .order_by(Workspace.created_at.asc())
        .all()
    )


@router.get("/{workspace_id}", response_model=WorkspaceOut)
def get_workspace(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return verify_workspace_access(db, workspace_id, current_user)


@router.put("/{workspace_id}", response_model=WorkspaceOut)
def update_workspace(
    workspace_id: str,
    payload: WorkspaceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws = verify_workspace_access(db, workspace_id, current_user)
    if payload.name is not None:
        ws.name = clean_text(payload.name, 180)
    if payload.workspace_type is not None:
        ws.workspace_type = payload.workspace_type
    if payload.description is not None:
        ws.description = clean_text(payload.description, 2000)
    db.commit()
    db.refresh(ws)
    return ws


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws = verify_workspace_access(db, workspace_id, current_user)
    if ws.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the workspace owner can delete it.")
    db.delete(ws)
    db.commit()


@router.get("/{workspace_id}/business-profile", response_model=BusinessProfileOut)
def get_business_profile(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_workspace_access(db, workspace_id, current_user)
    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace_id).first()
    if not profile:
        profile = BusinessProfile(workspace_id=workspace_id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return BusinessProfileOut(**profile_to_dict(profile))


def _apply_profile_fields(profile: BusinessProfile, payload: BusinessProfileIn) -> None:
    try:
        website = clean_optional_url(payload.website_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    profile.business_name = clean_text(payload.business_name, 200)
    profile.business_type = payload.business_type
    profile.industry = clean_text(payload.industry, 160)
    profile.domain = clean_text(payload.domain, 160)
    profile.website_url = website
    profile.description = clean_text(payload.description, 4000)
    profile.target_audience = clean_text(payload.target_audience, 2500)
    profile.geographic_market = clean_text(payload.geographic_market, 200)
    profile.business_goals = clean_text(payload.business_goals, 2500)
    profile.usp = clean_text(payload.usp, 2000)
    profile.competitors_summary = clean_text(payload.competitors_summary, 2500)
    profile.preferred_platforms = [clean_text(p, 50) for p in payload.preferred_platforms if p.strip()][:12]
    profile.brand_tone = clean_text(payload.brand_tone, 200)
    profile.language = clean_text(payload.language, 80) or "English"


@router.post("/{workspace_id}/business-profile", response_model=BusinessProfileOut, status_code=status.HTTP_201_CREATED)
def upsert_business_profile_post(
    workspace_id: str,
    payload: BusinessProfileIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_workspace_access(db, workspace_id, current_user)
    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace_id).first()
    if not profile:
        profile = BusinessProfile(workspace_id=workspace_id)
        db.add(profile)
    _apply_profile_fields(profile, payload)
    db.commit()
    db.refresh(profile)
    return BusinessProfileOut(**profile_to_dict(profile))


@router.put("/{workspace_id}/business-profile", response_model=BusinessProfileOut)
def update_business_profile(
    workspace_id: str,
    payload: BusinessProfileIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_workspace_access(db, workspace_id, current_user)
    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace_id).first()
    if not profile:
        profile = BusinessProfile(workspace_id=workspace_id)
        db.add(profile)
    _apply_profile_fields(profile, payload)
    db.commit()
    db.refresh(profile)
    return BusinessProfileOut(**profile_to_dict(profile))


@router.get("/{workspace_id}/dashboard", response_model=DashboardSummary)
def get_dashboard(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    ws = verify_workspace_access(db, workspace_id, current_user)
    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace_id).first()
    completeness, _ = compute_profile_completeness(profile)

    counts = {
        "research_notes": db.query(ResearchReport).filter(ResearchReport.workspace_id == workspace_id).count(),
        "competitors": db.query(Competitor).filter(Competitor.workspace_id == workspace_id).count(),
        "swot_items": db.query(SwotItem).filter(SwotItem.workspace_id == workspace_id).count(),
        "active_campaigns": db.query(Campaign)
        .filter(Campaign.workspace_id == workspace_id, Campaign.status.in_(["planning", "active"]))
        .count(),
        "planned_content": db.query(ContentCalendarItem)
        .filter(ContentCalendarItem.workspace_id == workspace_id, ContentCalendarItem.status != "archived")
        .count(),
        "drafts_awaiting_review": db.query(ContentDraft)
        .filter(ContentDraft.workspace_id == workspace_id, ContentDraft.status.in_(["draft", "review"]))
        .count(),
        "media_assets": db.query(MediaAsset).filter(MediaAsset.workspace_id == workspace_id).count(),
        "knowledge_documents": db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.workspace_id == workspace_id)
        .count(),
        "reports": db.query(Report).filter(Report.workspace_id == workspace_id).count(),
    }

    recent_drafts = [
        {
            "id": d.id,
            "title": d.title,
            "platform": d.platform,
            "status": d.status,
            "source_type": d.source_type,
            "updated_at": d.updated_at.isoformat(),
        }
        for d in db.query(ContentDraft)
        .filter(ContentDraft.workspace_id == workspace_id)
        .order_by(ContentDraft.updated_at.desc())
        .limit(5)
        .all()
    ]

    recent_assets = [
        {
            "id": a.id,
            "title": a.title,
            "extension": a.extension,
            "category": a.category,
            "created_at": a.created_at.isoformat(),
        }
        for a in db.query(MediaAsset)
        .filter(MediaAsset.workspace_id == workspace_id)
        .order_by(MediaAsset.created_at.desc())
        .limit(5)
        .all()
    ]

    upcoming = [
        {
            "id": item.id,
            "title": item.title,
            "platform": item.platform,
            "planned_date": item.planned_date,
            "planned_time": item.planned_time,
            "status": item.status,
        }
        for item in db.query(ContentCalendarItem)
        .filter(ContentCalendarItem.workspace_id == workspace_id, ContentCalendarItem.status != "archived")
        .order_by(ContentCalendarItem.planned_date.asc())
        .limit(6)
        .all()
    ]

    perf_rows = db.query(PerformanceRecord).filter(PerformanceRecord.workspace_id == workspace_id).all()
    performance_totals = {
        "entries": len(perf_rows),
        "impressions": sum(r.impressions for r in perf_rows),
        "reach": sum(r.reach for r in perf_rows),
        "engagements": sum(r.likes + r.comments + r.shares for r in perf_rows),
        "clicks": sum(r.clicks for r in perf_rows),
        "conversions": sum(r.conversions for r in perf_rows),
    }

    return DashboardSummary(
        workspace=WorkspaceOut.model_validate(ws),
        profile_completeness=completeness,
        counts=counts,
        recent_drafts=recent_drafts,
        recent_assets=recent_assets,
        upcoming_planned_content=upcoming,
        performance_totals=performance_totals,
        groq_configured=settings.groq_configured,
        database_mode="postgresql+pgvector" if settings.is_postgres else "sqlite-local",
        embedding_provider=settings.EMBEDDING_PROVIDER,
    )


@router.post("/{workspace_id}/seed-examples")
def seed_examples_endpoint(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Idempotently populate a workspace with realistic example records for exploration."""
    ws = verify_workspace_access(db, workspace_id, current_user)
    added = seed_workspace_examples(db, ws, force=False)
    return {
        "workspace_id": ws.id,
        "added": added,
        "message": (
            "Example data loaded for empty sections."
            if added
            else "This workspace already contains data; no duplicates were added."
        ),
    }
