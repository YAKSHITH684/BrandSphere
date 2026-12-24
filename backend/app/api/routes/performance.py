from collections import defaultdict
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import enforce_ai_rate_limit, get_active_workspace
from app.core.sanitize import clean_text
from app.db.models import Campaign, ContentDraft, PerformanceRecord, User, Workspace
from app.db.session import get_db
from app.schemas.insights import (
    PerformanceAnalyzeRequest,
    PerformanceCreate,
    PerformanceOut,
    PerformanceUpdate,
)
from app.services.groq_service import groq_service
from app.services.prompts import performance_analysis_prompt
from app.services.workspace_service import build_workspace_context

router = APIRouter(prefix="/api/performance", tags=["performance"])


def _filter_records(
    db: Session,
    workspace_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    platform: Optional[str] = None,
    campaign_id: Optional[str] = None,
) -> List[PerformanceRecord]:
    q = db.query(PerformanceRecord).filter(PerformanceRecord.workspace_id == workspace_id)
    if date_from:
        q = q.filter(PerformanceRecord.recorded_date >= date_from)
    if date_to:
        q = q.filter(PerformanceRecord.recorded_date <= date_to)
    if platform:
        q = q.filter(PerformanceRecord.platform == platform)
    if campaign_id:
        q = q.filter(PerformanceRecord.campaign_id == campaign_id)
    return q.order_by(PerformanceRecord.recorded_date.desc()).all()


@router.get("", response_model=List[PerformanceOut])
def list_performance(
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    platform: Optional[str] = Query(default=None),
    campaign_id: Optional[str] = Query(default=None),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    return _filter_records(db, workspace.id, date_from, date_to, platform, campaign_id)


@router.get("/summary")
def get_performance_summary(
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    platform: Optional[str] = Query(default=None),
    campaign_id: Optional[str] = Query(default=None),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    rows = _filter_records(db, workspace.id, date_from, date_to, platform, campaign_id)
    totals = {
        "records": len(rows),
        "impressions": sum(r.impressions for r in rows),
        "reach": sum(r.reach for r in rows),
        "likes": sum(r.likes for r in rows),
        "comments": sum(r.comments for r in rows),
        "shares": sum(r.shares for r in rows),
        "clicks": sum(r.clicks for r in rows),
        "link_visits": sum(r.link_visits for r in rows),
        "conversions": sum(r.conversions for r in rows),
    }
    engagements = totals["likes"] + totals["comments"] + totals["shares"]
    totals["engagements"] = engagements
    totals["engagement_rate"] = round((engagements / totals["impressions"]) * 100, 2) if totals["impressions"] > 0 else 0.0
    totals["ctr"] = round((totals["clicks"] / totals["impressions"]) * 100, 2) if totals["impressions"] > 0 else 0.0

    by_platform_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"platform": "", "impressions": 0, "reach": 0, "engagements": 0, "clicks": 0, "conversions": 0, "count": 0}
    )
    for r in rows:
        bucket = by_platform_map[r.platform]
        bucket["platform"] = r.platform
        bucket["impressions"] += r.impressions
        bucket["reach"] += r.reach
        bucket["engagements"] += r.likes + r.comments + r.shares
        bucket["clicks"] += r.clicks
        bucket["conversions"] += r.conversions
        bucket["count"] += 1

    timeline_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"date": "", "impressions": 0, "engagements": 0, "clicks": 0, "conversions": 0}
    )
    for r in rows:
        d = timeline_map[r.recorded_date]
        d["date"] = r.recorded_date
        d["impressions"] += r.impressions
        d["engagements"] += r.likes + r.comments + r.shares
        d["clicks"] += r.clicks
        d["conversions"] += r.conversions

    return {
        "totals": totals,
        "by_platform": list(by_platform_map.values()),
        "timeline": sorted(timeline_map.values(), key=lambda x: x["date"]),
        "source_note": "All metrics are manually entered by the user (no live social API collection).",
    }


@router.post("", response_model=PerformanceOut, status_code=status.HTTP_201_CREATED)
def create_performance(
    payload: PerformanceCreate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    if payload.campaign_id:
        camp = db.query(Campaign).filter(Campaign.id == payload.campaign_id, Campaign.workspace_id == workspace.id).first()
        if not camp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked campaign not found.")
    if payload.content_draft_id:
        draft = (
            db.query(ContentDraft)
            .filter(ContentDraft.id == payload.content_draft_id, ContentDraft.workspace_id == workspace.id)
            .first()
        )
        if not draft:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked content draft not found.")

    rec = PerformanceRecord(
        workspace_id=workspace.id,
        campaign_id=payload.campaign_id,
        content_draft_id=payload.content_draft_id,
        title=clean_text(payload.title, 240),
        platform=clean_text(payload.platform, 60),
        recorded_date=clean_text(payload.recorded_date, 20),
        impressions=payload.impressions,
        reach=payload.reach,
        likes=payload.likes,
        comments=payload.comments,
        shares=payload.shares,
        clicks=payload.clicks,
        link_visits=payload.link_visits,
        conversions=payload.conversions,
        notes=clean_text(payload.notes, 3000),
        source_type="user_provided",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.put("/{record_id}", response_model=PerformanceOut)
def update_performance(
    record_id: str,
    payload: PerformanceUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(PerformanceRecord)
        .filter(PerformanceRecord.id == record_id, PerformanceRecord.workspace_id == workspace.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Performance record not found.")
    for key, val in payload.model_dump(exclude_unset=True).items():
        if key in ("title", "platform", "recorded_date", "notes") and isinstance(val, str):
            val = clean_text(val, 3000)
        setattr(rec, key, val)
    db.commit()
    db.refresh(rec)
    return rec


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_performance(
    record_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(PerformanceRecord)
        .filter(PerformanceRecord.id == record_id, PerformanceRecord.workspace_id == workspace.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Performance record not found.")
    db.delete(rec)
    db.commit()


@router.post("/analyze")
def analyze_performance(
    payload: PerformanceAnalyzeRequest,
    workspace: Workspace = Depends(get_active_workspace),
    _user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    rows = _filter_records(db, workspace.id, payload.date_from, payload.date_to, payload.platform, payload.campaign_id)
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter at least one performance record before requesting AI analysis.",
        )

    lines = [
        f"- {r.recorded_date} | {r.platform} | {r.title}: "
        f"imp={r.impressions}, reach={r.reach}, likes={r.likes}, comments={r.comments}, "
        f"shares={r.shares}, clicks={r.clicks}, visits={r.link_visits}, conversions={r.conversions}"
        for r in rows[:40]
    ]
    context = build_workspace_context(db, workspace, include_research=False)
    analysis = groq_service.chat_text(performance_analysis_prompt(context, "\n".join(lines)), temperature=0.3)
    return {
        "analysis": analysis,
        "records_analyzed": len(rows),
        "source_type": "ai_suggestion",
        "is_draft": True,
    }
