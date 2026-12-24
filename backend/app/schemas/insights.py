from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Media Library ---
class MediaAssetUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    description: Optional[str] = Field(default=None, max_length=3000)
    category: Optional[str] = Field(default=None, max_length=80)
    tags: Optional[List[str]] = None
    campaign_id: Optional[str] = None


class MediaAssetOut(ORMBase):
    id: str
    workspace_id: str
    campaign_id: Optional[str]
    title: str
    description: str
    category: str
    tags: List[str]
    original_filename: str
    mime_type: str
    extension: str
    size_bytes: int
    created_at: datetime


# --- Performance Analytics (manual entries only) ---
class PerformanceCreate(BaseModel):
    campaign_id: Optional[str] = None
    content_draft_id: Optional[str] = None
    title: str = Field(min_length=1, max_length=240)
    platform: str = Field(default="LinkedIn", max_length=60)
    recorded_date: str = Field(min_length=8, max_length=20)
    impressions: int = Field(default=0, ge=0)
    reach: int = Field(default=0, ge=0)
    likes: int = Field(default=0, ge=0)
    comments: int = Field(default=0, ge=0)
    shares: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    link_visits: int = Field(default=0, ge=0)
    conversions: int = Field(default=0, ge=0)
    notes: str = Field(default="", max_length=3000)


class PerformanceUpdate(BaseModel):
    campaign_id: Optional[str] = None
    content_draft_id: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    platform: Optional[str] = Field(default=None, max_length=60)
    recorded_date: Optional[str] = Field(default=None, max_length=20)
    impressions: Optional[int] = Field(default=None, ge=0)
    reach: Optional[int] = Field(default=None, ge=0)
    likes: Optional[int] = Field(default=None, ge=0)
    comments: Optional[int] = Field(default=None, ge=0)
    shares: Optional[int] = Field(default=None, ge=0)
    clicks: Optional[int] = Field(default=None, ge=0)
    link_visits: Optional[int] = Field(default=None, ge=0)
    conversions: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default=None, max_length=3000)


class PerformanceOut(ORMBase):
    id: str
    workspace_id: str
    campaign_id: Optional[str]
    content_draft_id: Optional[str]
    title: str
    platform: str
    recorded_date: str
    impressions: int
    reach: int
    likes: int
    comments: int
    shares: int
    clicks: int
    link_visits: int
    conversions: int
    notes: str
    source_type: str
    created_at: datetime


class PerformanceAnalyzeRequest(BaseModel):
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    platform: Optional[str] = None
    campaign_id: Optional[str] = None


# --- Reports ---
class ReportGenerateRequest(BaseModel):
    report_type: str = Field(
        pattern="^(market_research|competitor_comparison|swot|brand_strategy|campaign_plan|content_plan|content_performance)$"
    )
    title: Optional[str] = Field(default=None, max_length=240)
    date_from: Optional[str] = Field(default=None, max_length=20)
    date_to: Optional[str] = Field(default=None, max_length=20)
    use_ai: bool = True


class ReportUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    content_markdown: Optional[str] = Field(default=None, max_length=50000)
    is_draft: Optional[bool] = None


class ReportOut(ORMBase):
    id: str
    workspace_id: str
    title: str
    report_type: str
    date_from: Optional[str]
    date_to: Optional[str]
    content_markdown: str
    sources: List[str]
    source_type: str
    is_draft: bool
    pdf_filename: Optional[str]
    created_at: datetime
    updated_at: datetime


# --- Knowledge Base (RAG) ---
class KnowledgeDocumentOut(ORMBase):
    id: str
    workspace_id: str
    title: str
    doc_type: str
    original_filename: str
    extension: str
    size_bytes: int
    chunk_count: int
    embedding_provider: str
    created_at: datetime


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=15)


class RetrievedChunkOut(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    original_filename: str
    chunk_index: int
    score: float
    text: str


# --- AI Marketing Assistant ---
class AssistantChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(min_length=1, max_length=6000)
    use_knowledge_base: bool = True


class ChatMessageOut(ORMBase):
    id: str
    conversation_id: str
    role: str
    content: str
    citations: List[Dict[str, Any]]
    source_type: str
    created_at: datetime


class ChatConversationOut(ORMBase):
    id: str
    workspace_id: str
    title: str
    created_at: datetime
    updated_at: datetime
