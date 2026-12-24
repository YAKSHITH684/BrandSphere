from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Campaigns ---
class CampaignCreate(BaseModel):
    name: str = Field(min_length=1, max_length=220)
    objective: str = Field(default="", max_length=3000)
    product_service: str = Field(default="", max_length=220)
    target_audience: str = Field(default="", max_length=2500)
    main_message: str = Field(default="", max_length=3000)
    channel: str = Field(default="", max_length=120)
    planned_start_date: Optional[str] = Field(default=None, max_length=20)
    planned_end_date: Optional[str] = Field(default=None, max_length=20)
    budget_estimate: str = Field(default="", max_length=120)
    content_ideas: List[str] = Field(default_factory=list)
    kpis: str = Field(default="", max_length=2000)
    notes: str = Field(default="", max_length=4000)
    status: str = Field(default="planning", pattern="^(planning|active|completed|archived)$")


class CampaignUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=220)
    objective: Optional[str] = Field(default=None, max_length=3000)
    product_service: Optional[str] = Field(default=None, max_length=220)
    target_audience: Optional[str] = Field(default=None, max_length=2500)
    main_message: Optional[str] = Field(default=None, max_length=3000)
    channel: Optional[str] = Field(default=None, max_length=120)
    planned_start_date: Optional[str] = Field(default=None, max_length=20)
    planned_end_date: Optional[str] = Field(default=None, max_length=20)
    budget_estimate: Optional[str] = Field(default=None, max_length=120)
    content_ideas: Optional[List[str]] = None
    kpis: Optional[str] = Field(default=None, max_length=2000)
    notes: Optional[str] = Field(default=None, max_length=4000)
    status: Optional[str] = Field(default=None, pattern="^(planning|active|completed|archived)$")


class CampaignOut(ORMBase):
    id: str
    workspace_id: str
    name: str
    objective: str
    product_service: str
    target_audience: str
    main_message: str
    channel: str
    planned_start_date: Optional[str]
    planned_end_date: Optional[str]
    budget_estimate: str
    content_ideas: List[str]
    kpis: str
    notes: str
    status: str
    created_at: datetime
    updated_at: datetime


# --- Content Planner (manual planning only; no scheduling/auto-publish) ---
class CalendarItemCreate(BaseModel):
    campaign_id: Optional[str] = None
    title: str = Field(min_length=1, max_length=240)
    platform: str = Field(default="LinkedIn", max_length=60)
    content_pillar: str = Field(default="", max_length=120)
    category: str = Field(default="Educational", max_length=80)
    planned_date: str = Field(min_length=8, max_length=20)
    planned_time: Optional[str] = Field(default=None, max_length=10)
    status: str = Field(default="draft", pattern="^(draft|review|approved|manually_published|archived)$")
    notes: str = Field(default="", max_length=3000)


class CalendarItemUpdate(BaseModel):
    campaign_id: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    platform: Optional[str] = Field(default=None, max_length=60)
    content_pillar: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = Field(default=None, max_length=80)
    planned_date: Optional[str] = Field(default=None, max_length=20)
    planned_time: Optional[str] = Field(default=None, max_length=10)
    status: Optional[str] = Field(default=None, pattern="^(draft|review|approved|manually_published|archived)$")
    notes: Optional[str] = Field(default=None, max_length=3000)


class CalendarItemOut(ORMBase):
    id: str
    workspace_id: str
    campaign_id: Optional[str]
    title: str
    platform: str
    content_pillar: str
    category: str
    planned_date: str
    planned_time: Optional[str]
    status: str
    notes: str
    created_at: datetime
    updated_at: datetime


# --- AI Content Studio ---
class ContentDraftCreate(BaseModel):
    campaign_id: Optional[str] = None
    calendar_item_id: Optional[str] = None
    title: str = Field(min_length=1, max_length=240)
    platform: str = Field(default="LinkedIn", max_length=60)
    content_type: str = Field(default="post", max_length=80)
    topic: str = Field(default="", max_length=240)
    objective: str = Field(default="", max_length=240)
    target_audience: str = Field(default="", max_length=2000)
    tone: str = Field(default="", max_length=120)
    body: str = Field(default="", max_length=15000)
    hashtags: List[str] = Field(default_factory=list)
    cta: str = Field(default="", max_length=300)
    status: str = Field(default="draft", pattern="^(draft|review|approved|manually_published|archived)$")
    source_type: str = Field(default="user_provided", pattern="^(user_provided|verified_research|ai_suggestion)$")


class ContentDraftUpdate(BaseModel):
    campaign_id: Optional[str] = None
    calendar_item_id: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    platform: Optional[str] = Field(default=None, max_length=60)
    content_type: Optional[str] = Field(default=None, max_length=80)
    topic: Optional[str] = Field(default=None, max_length=240)
    objective: Optional[str] = Field(default=None, max_length=240)
    target_audience: Optional[str] = Field(default=None, max_length=2000)
    tone: Optional[str] = Field(default=None, max_length=120)
    body: Optional[str] = Field(default=None, max_length=15000)
    hashtags: Optional[List[str]] = None
    cta: Optional[str] = Field(default=None, max_length=300)
    status: Optional[str] = Field(default=None, pattern="^(draft|review|approved|manually_published|archived)$")


class ContentDraftOut(ORMBase):
    id: str
    workspace_id: str
    campaign_id: Optional[str]
    calendar_item_id: Optional[str]
    title: str
    platform: str
    content_type: str
    topic: str
    objective: str
    target_audience: str
    tone: str
    body: str
    hashtags: List[str]
    cta: str
    alternatives: List[str]
    quality_review: Optional[Dict[str, Any]]
    status: str
    source_type: str
    is_draft: bool
    created_at: datetime
    updated_at: datetime


class ContentGenerateRequest(BaseModel):
    platform: str = Field(default="LinkedIn", max_length=60)
    content_type: str = Field(default="LinkedIn post", max_length=100)
    topic: str = Field(min_length=1, max_length=500)
    campaign_id: Optional[str] = None
    calendar_item_id: Optional[str] = None
    target_audience: str = Field(default="", max_length=1500)
    objective: str = Field(default="Educate and drive engagement", max_length=400)
    tone: str = Field(default="", max_length=160)
    length: str = Field(default="medium", pattern="^(short|medium|long)$")
    product_details: str = Field(default="", max_length=3000)
    reference_notes: str = Field(default="", max_length=4000)
    use_knowledge_base: bool = False
    num_alternatives: int = Field(default=1, ge=0, le=3)
    save_draft: bool = True


class ContentReviewRequest(BaseModel):
    focus: str = Field(
        default="grammar, brand voice consistency, audience relevance, clarity, CTA strength, platform fit, repetition, unsupported claims",
        max_length=500,
    )
