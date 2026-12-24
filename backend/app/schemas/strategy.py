from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Market Research ---
class ResearchCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    category: str = Field(default="industry_overview", max_length=60)
    content: str = Field(default="", max_length=15000)
    source_type: str = Field(default="user_provided", pattern="^(user_provided|verified_research|ai_suggestion)$")
    source_urls: List[str] = Field(default_factory=list)
    retrieved_date: Optional[str] = Field(default=None, max_length=30)
    is_hypothesis: bool = False
    tags: List[str] = Field(default_factory=list)


class ResearchUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    category: Optional[str] = Field(default=None, max_length=60)
    content: Optional[str] = Field(default=None, max_length=15000)
    ai_summary: Optional[str] = Field(default=None, max_length=8000)
    source_type: Optional[str] = Field(default=None, pattern="^(user_provided|verified_research|ai_suggestion)$")
    source_urls: Optional[List[str]] = None
    retrieved_date: Optional[str] = Field(default=None, max_length=30)
    is_hypothesis: Optional[bool] = None
    tags: Optional[List[str]] = None


class ResearchOut(ORMBase):
    id: str
    workspace_id: str
    title: str
    category: str
    content: str
    ai_summary: str
    source_type: str
    source_urls: List[str]
    retrieved_date: Optional[str]
    is_hypothesis: bool
    tags: List[str]
    created_at: datetime
    updated_at: datetime


class ResearchAISummaryRequest(BaseModel):
    research_id: Optional[str] = None
    text: str = Field(default="", max_length=15000)
    focus: str = Field(default="key findings, customer pain points, opportunities, and hypotheses", max_length=400)


# --- Competitors ---
class CompetitorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    website_url: Optional[str] = Field(default=None, max_length=500)
    description: str = Field(default="", max_length=4000)
    products_services: str = Field(default="", max_length=3000)
    positioning: str = Field(default="", max_length=2500)
    target_audience: str = Field(default="", max_length=2500)
    messaging: str = Field(default="", max_length=2500)
    strengths: str = Field(default="", max_length=2500)
    weaknesses: str = Field(default="", max_length=2500)
    differentiation_opportunity: str = Field(default="", max_length=2500)
    source_type: str = Field(default="user_provided", pattern="^(user_provided|verified_research|ai_suggestion)$")
    source_url: Optional[str] = Field(default=None, max_length=500)
    retrieved_date: Optional[str] = Field(default=None, max_length=30)


class CompetitorUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    website_url: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = Field(default=None, max_length=4000)
    products_services: Optional[str] = Field(default=None, max_length=3000)
    positioning: Optional[str] = Field(default=None, max_length=2500)
    target_audience: Optional[str] = Field(default=None, max_length=2500)
    messaging: Optional[str] = Field(default=None, max_length=2500)
    strengths: Optional[str] = Field(default=None, max_length=2500)
    weaknesses: Optional[str] = Field(default=None, max_length=2500)
    differentiation_opportunity: Optional[str] = Field(default=None, max_length=2500)
    source_type: Optional[str] = Field(default=None, pattern="^(user_provided|verified_research|ai_suggestion)$")
    source_url: Optional[str] = Field(default=None, max_length=500)
    retrieved_date: Optional[str] = Field(default=None, max_length=30)


class CompetitorOut(ORMBase):
    id: str
    workspace_id: str
    name: str
    website_url: Optional[str]
    description: str
    products_services: str
    positioning: str
    target_audience: str
    messaging: str
    strengths: str
    weaknesses: str
    differentiation_opportunity: str
    source_type: str
    source_url: Optional[str]
    retrieved_date: Optional[str]
    created_at: datetime
    updated_at: datetime


# --- SWOT ---
class SwotCreate(BaseModel):
    category: str = Field(pattern="^(strength|weakness|opportunity|threat)$")
    title: str = Field(min_length=1, max_length=220)
    description: str = Field(default="", max_length=3000)
    impact_level: str = Field(default="medium", pattern="^(low|medium|high)$")
    source_type: str = Field(default="user_provided", pattern="^(user_provided|verified_research|ai_suggestion)$")
    is_draft: bool = False


class SwotUpdate(BaseModel):
    category: Optional[str] = Field(default=None, pattern="^(strength|weakness|opportunity|threat)$")
    title: Optional[str] = Field(default=None, min_length=1, max_length=220)
    description: Optional[str] = Field(default=None, max_length=3000)
    impact_level: Optional[str] = Field(default=None, pattern="^(low|medium|high)$")
    source_type: Optional[str] = Field(default=None, pattern="^(user_provided|verified_research|ai_suggestion)$")
    is_draft: Optional[bool] = None


class SwotOut(ORMBase):
    id: str
    workspace_id: str
    category: str
    title: str
    description: str
    impact_level: str
    source_type: str
    is_draft: bool
    created_at: datetime
    updated_at: datetime


class SwotGenerateRequest(BaseModel):
    extra_context: str = Field(default="", max_length=3000)
    save_items: bool = True


# --- Brand Identity ---
class BrandGuidelineIn(BaseModel):
    brand_name: str = Field(default="", max_length=200)
    tagline: str = Field(default="", max_length=300)
    mission: str = Field(default="", max_length=3000)
    vision: str = Field(default="", max_length=3000)
    positioning_statement: str = Field(default="", max_length=3000)
    usp: str = Field(default="", max_length=2500)
    brand_personality: str = Field(default="", max_length=2500)
    voice_and_tone: str = Field(default="", max_length=2500)
    preferred_vocabulary: List[str] = Field(default_factory=list)
    words_to_avoid: List[str] = Field(default_factory=list)
    color_palette: str = Field(default="", max_length=1500)
    typography: str = Field(default="", max_length=1500)
    guideline_document: str = Field(default="", max_length=15000)
    source_type: str = Field(default="user_provided", pattern="^(user_provided|verified_research|ai_suggestion)$")
    is_draft: bool = False


class BrandGuidelineOut(ORMBase):
    id: str
    workspace_id: str
    brand_name: str
    tagline: str
    mission: str
    vision: str
    positioning_statement: str
    usp: str
    brand_personality: str
    voice_and_tone: str
    preferred_vocabulary: List[str]
    words_to_avoid: List[str]
    color_palette: str
    typography: str
    guideline_document: str
    source_type: str
    is_draft: bool
    updated_at: datetime


class BrandGenerateRequest(BaseModel):
    include_name_suggestions: bool = False
    extra_notes: str = Field(default="", max_length=2500)


# --- Marketing Strategy ---
class StrategyCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    objectives: str = Field(default="", max_length=4000)
    target_audience: str = Field(default="", max_length=3000)
    positioning_messages: str = Field(default="", max_length=4000)
    recommended_channels: List[str] = Field(default_factory=list)
    content_pillars: List[str] = Field(default_factory=list)
    campaign_ideas: List[str] = Field(default_factory=list)
    budget_plan: str = Field(default="", max_length=2500)
    kpis: List[str] = Field(default_factory=list)
    manual_timeline: str = Field(default="", max_length=4000)
    source_type: str = Field(default="user_provided", pattern="^(user_provided|verified_research|ai_suggestion)$")
    is_draft: bool = False


class StrategyUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    objectives: Optional[str] = Field(default=None, max_length=4000)
    target_audience: Optional[str] = Field(default=None, max_length=3000)
    positioning_messages: Optional[str] = Field(default=None, max_length=4000)
    recommended_channels: Optional[List[str]] = None
    content_pillars: Optional[List[str]] = None
    campaign_ideas: Optional[List[str]] = None
    budget_plan: Optional[str] = Field(default=None, max_length=2500)
    kpis: Optional[List[str]] = None
    manual_timeline: Optional[str] = Field(default=None, max_length=4000)
    source_type: Optional[str] = Field(default=None, pattern="^(user_provided|verified_research|ai_suggestion)$")
    is_draft: Optional[bool] = None


class StrategyOut(ORMBase):
    id: str
    workspace_id: str
    title: str
    objectives: str
    target_audience: str
    positioning_messages: str
    recommended_channels: List[str]
    content_pillars: List[str]
    campaign_ideas: List[str]
    budget_plan: str
    kpis: List[str]
    manual_timeline: str
    source_type: str
    is_draft: bool
    created_at: datetime
    updated_at: datetime


class StrategyGenerateRequest(BaseModel):
    goal_focus: str = Field(default="", max_length=2500)
    budget_context: str = Field(default="", max_length=1000)
    timeframe_label: str = Field(default="Next 90 days (manual plan)", max_length=120)
