export interface User {
  id: string;
  email: string;
  full_name: string;
  role: "user" | "admin";
  is_active: boolean;
  created_at: string;
}

export interface Workspace {
  id: string;
  name: string;
  workspace_type: "startup" | "consultancy" | "small_business" | "individual_consultant";
  description: string;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

export interface BusinessProfile {
  id: string;
  workspace_id: string;
  business_name: string;
  business_type: "startup" | "consultancy" | "small_business" | "individual_consultant";
  industry: string;
  domain: string;
  website_url: string | null;
  description: string;
  target_audience: string;
  geographic_market: string;
  business_goals: string;
  usp: string;
  competitors_summary: string;
  preferred_platforms: string[];
  brand_tone: string;
  language: string;
  completeness_percent: number;
  missing_fields: string[];
  updated_at: string;
}

export type SourceType = "user_provided" | "verified_research" | "ai_suggestion";
export type ContentStatus = "draft" | "review" | "approved" | "manually_published" | "archived";

export interface ResearchItem {
  id: string;
  workspace_id: string;
  title: string;
  category: string;
  content: string;
  ai_summary: string;
  source_type: SourceType;
  source_urls: string[];
  retrieved_date: string | null;
  is_hypothesis: boolean;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface Competitor {
  id: string;
  workspace_id: string;
  name: string;
  website_url: string | null;
  description: string;
  products_services: string;
  positioning: string;
  target_audience: string;
  messaging: string;
  strengths: string;
  weaknesses: string;
  differentiation_opportunity: string;
  source_type: SourceType;
  source_url: string | null;
  retrieved_date: string | null;
}

export interface SwotItem {
  id: string;
  category: "strength" | "weakness" | "opportunity" | "threat";
  title: string;
  description: string;
  impact_level: "low" | "medium" | "high";
  source_type: SourceType;
  is_draft: boolean;
}

export interface BrandGuideline {
  id: string;
  workspace_id: string;
  brand_name: string;
  tagline: string;
  mission: string;
  vision: string;
  positioning_statement: string;
  usp: string;
  brand_personality: string;
  voice_and_tone: string;
  preferred_vocabulary: string[];
  words_to_avoid: string[];
  color_palette: string;
  typography: string;
  guideline_document: string;
  source_type: SourceType;
  is_draft: boolean;
}

export interface MarketingStrategy {
  id: string;
  title: string;
  objectives: string;
  target_audience: string;
  positioning_messages: string;
  recommended_channels: string[];
  content_pillars: string[];
  campaign_ideas: string[];
  budget_plan: string;
  kpis: string[];
  manual_timeline: string;
  source_type: SourceType;
  is_draft: boolean;
  updated_at: string;
}

export interface Campaign {
  id: string;
  name: string;
  objective: string;
  product_service: string;
  target_audience: string;
  main_message: string;
  channel: string;
  planned_start_date: string | null;
  planned_end_date: string | null;
  budget_estimate: string;
  content_ideas: string[];
  kpis: string;
  notes: string;
  status: "planning" | "active" | "completed" | "archived";
}

export interface CalendarItem {
  id: string;
  campaign_id: string | null;
  title: string;
  platform: string;
  content_pillar: string;
  category: string;
  planned_date: string;
  planned_time: string | null;
  status: ContentStatus;
  notes: string;
}

export interface ContentDraft {
  id: string;
  campaign_id: string | null;
  calendar_item_id: string | null;
  title: string;
  platform: string;
  content_type: string;
  topic: string;
  objective: string;
  target_audience: string;
  tone: string;
  body: string;
  hashtags: string[];
  cta: string;
  alternatives: string[];
  quality_review: {
    overall_assessment?: string;
    strengths?: string[];
    issues?: { area: string; finding: string; suggestion: string }[];
    brand_voice_notes?: string;
    improved_version?: string;
  } | null;
  status: ContentStatus;
  source_type: SourceType;
  is_draft: boolean;
  updated_at: string;
}

export interface MediaAsset {
  id: string;
  campaign_id: string | null;
  title: string;
  description: string;
  category: string;
  tags: string[];
  original_filename: string;
  mime_type: string;
  extension: string;
  size_bytes: number;
  created_at: string;
}

export interface PerformanceRecord {
  id: string;
  campaign_id: string | null;
  content_draft_id: string | null;
  title: string;
  platform: string;
  recorded_date: string;
  impressions: number;
  reach: number;
  likes: number;
  comments: number;
  shares: number;
  clicks: number;
  link_visits: number;
  conversions: number;
  notes: string;
  source_type: SourceType;
}

export interface PerformanceSummary {
  totals: {
    records: number;
    impressions: number;
    reach: number;
    likes: number;
    comments: number;
    shares: number;
    clicks: number;
    link_visits: number;
    conversions: number;
    engagements: number;
    engagement_rate: number;
    ctr: number;
  };
  by_platform: {
    platform: string;
    impressions: number;
    reach: number;
    engagements: number;
    clicks: number;
    conversions: number;
    count: number;
  }[];
  timeline: {
    date: string;
    impressions: number;
    engagements: number;
    clicks: number;
    conversions: number;
  }[];
  source_note: string;
}

export interface Report {
  id: string;
  title: string;
  report_type: string;
  date_from: string | null;
  date_to: string | null;
  content_markdown: string;
  sources: string[];
  source_type: SourceType;
  is_draft: boolean;
  pdf_filename: string | null;
  updated_at: string;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  doc_type: string;
  original_filename: string;
  extension: string;
  size_bytes: number;
  chunk_count: number;
  embedding_provider: string;
  created_at: string;
}

export interface RetrievedChunk {
  chunk_id: string;
  document_id: string;
  document_title: string;
  original_filename: string;
  chunk_index: number;
  score: number;
  text: string;
}

export interface ChatConversation {
  id: string;
  workspace_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  citations: {
    document_id: string;
    document_title: string;
    original_filename: string;
    chunk_index: number;
    score: number;
  }[];
  source_type: SourceType;
  created_at: string;
}

export interface DashboardSummary {
  workspace: Workspace;
  profile_completeness: number;
  counts: Record<string, number>;
  recent_drafts: { id: string; title: string; platform: string; status: string; source_type: SourceType; updated_at: string }[];
  recent_assets: { id: string; title: string; extension: string; category: string; created_at: string }[];
  upcoming_planned_content: { id: string; title: string; platform: string; planned_date: string; planned_time: string | null; status: string }[];
  performance_totals: { entries: number; impressions: number; reach: number; engagements: number; clicks: number; conversions: number };
  groq_configured: boolean;
  database_mode: string;
  embedding_provider: string;
}
