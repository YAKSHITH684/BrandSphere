from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth & Users ---
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=160)
    workspace_name: Optional[str] = Field(default=None, max_length=180)
    workspace_type: str = Field(default="startup", pattern="^(startup|consultancy|small_business|individual_consultant)$")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(ORMBase):
    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class AdminUserPatch(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(user|admin)$")
    is_active: Optional[bool] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    default_workspace_id: Optional[str] = None


# --- Workspaces ---
class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    workspace_type: str = Field(default="startup", pattern="^(startup|consultancy|small_business|individual_consultant)$")
    description: str = Field(default="", max_length=2000)


class WorkspaceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=180)
    workspace_type: Optional[str] = Field(
        default=None, pattern="^(startup|consultancy|small_business|individual_consultant)$"
    )
    description: Optional[str] = Field(default=None, max_length=2000)


class WorkspaceOut(ORMBase):
    id: str
    name: str
    workspace_type: str
    description: str
    owner_id: str
    created_at: datetime
    updated_at: datetime


# --- Business Profile ---
class BusinessProfileIn(BaseModel):
    business_name: str = Field(default="", max_length=200)
    business_type: str = Field(default="startup", pattern="^(startup|consultancy|small_business|individual_consultant)$")
    industry: str = Field(default="", max_length=160)
    domain: str = Field(default="", max_length=160)
    website_url: Optional[str] = Field(default=None, max_length=500)
    description: str = Field(default="", max_length=4000)
    target_audience: str = Field(default="", max_length=2500)
    geographic_market: str = Field(default="", max_length=200)
    business_goals: str = Field(default="", max_length=2500)
    usp: str = Field(default="", max_length=2000)
    competitors_summary: str = Field(default="", max_length=2500)
    preferred_platforms: List[str] = Field(default_factory=list)
    brand_tone: str = Field(default="", max_length=200)
    language: str = Field(default="English", max_length=80)


class BusinessProfileOut(ORMBase):
    id: str
    workspace_id: str
    business_name: str
    business_type: str
    industry: str
    domain: str
    website_url: Optional[str]
    description: str
    target_audience: str
    geographic_market: str
    business_goals: str
    usp: str
    competitors_summary: str
    preferred_platforms: List[str]
    brand_tone: str
    language: str
    completeness_percent: int = 0
    missing_fields: List[str] = Field(default_factory=list)
    updated_at: datetime


# --- Dashboard ---
class DashboardSummary(BaseModel):
    workspace: WorkspaceOut
    profile_completeness: int
    counts: Dict[str, int]
    recent_drafts: List[Dict[str, Any]]
    recent_assets: List[Dict[str, Any]]
    upcoming_planned_content: List[Dict[str, Any]]
    performance_totals: Dict[str, int]
    groq_configured: bool
    database_mode: str
    embedding_provider: str
