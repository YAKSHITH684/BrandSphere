"""Idempotent example dataset seeder for BrandSphere workspaces.

All seeded entries represent realistic sample startup/consultancy data clearly
labeled with provenance metadata (user_provided, verified_research, ai_suggestion)
so users can explore every page — charts, calendar, drafts, reports, and RAG —
immediately without needing live APIs or automation.
"""

from datetime import date, timedelta
from typing import Dict
import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import (
    BrandGuideline,
    BusinessProfile,
    Campaign,
    Competitor,
    ContentCalendarItem,
    ContentDraft,
    DocumentChunk,
    EmbeddingRecord,
    KnowledgeDocument,
    MarketingStrategy,
    PerformanceRecord,
    Report,
    ResearchReport,
    SwotItem,
    Workspace,
)
from app.rag.embeddings import embed_texts
from app.rag.text_splitter import split_text_into_chunks
from app.services.report_service import compile_report_markdown

SAMPLE_KB_TEXT = """KiteFlow Studio — Product Guide & FAQ (Sample Knowledge Base Document)

Overview:
KiteFlow Studio is a lightweight project scoping and client reporting toolkit built for boutique B2B marketing consultancies (2 to 15 people) and solo strategy advisors.

Core Offerings:
1. Sprint Scope Builder: Create fixed-fee marketing audit and launch proposals in under 15 minutes using reusable templates.
2. Client Strategy Hub: Store positioning notes, quarterly priorities, and competitor tear-downs in one organized workspace per client.
3. Manual Review Briefs: Export crisp PDF strategy summaries for executive sign-off without forcing clients into another login.

Indicative Sample Pricing (for demo purposes only):
- Solo Advisor: $29/month (up to 3 active client workspaces, PDF exports, manual analytics logs).
- Boutique Studio: $79/month (up to 15 client workspaces, shared guideline templates, priority email support).

Frequently Asked Questions:
Q: Does KiteFlow publish directly to social media?
A: No. KiteFlow is a planning and strategy workspace. All content is reviewed, approved, and published manually by your team.

Q: What makes KiteFlow different from enterprise marketing suites?
A: Fast setup (under 10 minutes), calm interface designed for strategy reviews, and transparent flat pricing without per-seat bloat.

Ideal Customer Profile:
Founders and managing partners at small strategy, brand, and B2B content consultancies serving SaaS and professional-service clients across North America and Europe.
"""


SAMPLE_CONSULTANCY_KB_TEXT = """Northstar Advisory — Service Guide & FAQ (Sample Knowledge Base Document)

Overview:
Northstar Advisory is a boutique B2B positioning and marketing strategy consultancy helping seed-to-Series-A technical founders clarify messaging before scaling acquisition.

Service Packages (Illustrative Pricing):
1. Positioning & Messaging Sprint (4 weeks) — $6,500 fixed fee. Includes 8 buyer interviews, competitor matrix, positioning statement, and homepage messaging brief.
2. Quarterly Strategy Workshop (2 half-days) — $2,800 fixed fee. Includes SWOT synthesis, 3 content pillars, manual 90-day content calendar blueprint, and KPI sheet.
3. Fractional Strategy Review — $2,200/month. Includes bi-weekly review of LinkedIn/newsletter drafts and manual monthly performance readouts.

Frequently Asked Questions:
Q: Does Northstar run paid ads or auto-publish social posts?
A: No. Northstar focuses purely on strategy, research, positioning, and draft review. Clients publish manually to protect founder voice.

Q: Who owns the research and templates?
A: Clients keep 100% ownership of all research notes, brand guidelines, and strategy PDFs.
"""


def _seed_consultancy_workspace(db: Session, workspace: Workspace, force: bool = False) -> Dict[str, int]:
    """Populate a consultancy workspace with realistic advisory demo records."""
    added: Dict[str, int] = {}
    today = date.today()
    iso = lambda offset: (today + timedelta(days=offset)).isoformat()  # noqa: E731

    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace.id).first()
    if not profile or force or not (profile.business_name and profile.industry):
        if not profile:
            profile = BusinessProfile(workspace_id=workspace.id)
            db.add(profile)
        profile.business_name = "Northstar Advisory"
        profile.business_type = "consultancy"
        profile.industry = "B2B Marketing Consulting"
        profile.domain = "Positioning & Go-To-Market Strategy"
        profile.website_url = "https://northstar.example.com"
        profile.description = (
            "Boutique B2B advisory helping seed-to-Series-A software founders turn technical features "
            "into crisp buyer-backed positioning, brand guidelines, and quarterly content plans."
        )
        profile.target_audience = "Technical SaaS founders ($1M-$6M raised) and first marketing hires."
        profile.geographic_market = "North America & UK"
        profile.business_goals = "Close 4 positioning sprints per quarter via founder essays and referrals."
        profile.usp = "Fixed-fee 4-week positioning sprint grounded in real buyer interviews."
        profile.competitors_summary = "Large full-service agencies, generalist freelance writers, DIY templates."
        profile.preferred_platforms = ["LinkedIn", "Newsletter", "X"]
        profile.brand_tone = "Analytical, direct, buyer-backed, zero fluff"
        profile.language = "English"
        added["business_profile"] = 1

    brand = db.query(BrandGuideline).filter(BrandGuideline.workspace_id == workspace.id).first()
    if not brand or force or not brand.tagline:
        if not brand:
            brand = BrandGuideline(workspace_id=workspace.id)
            db.add(brand)
        brand.brand_name = "Northstar Advisory"
        brand.tagline = "Clear positioning before more spend."
        brand.mission = "Give early-stage technical founders messaging clarity that earns buyer trust."
        brand.vision = "Replace hype-driven marketing retainers with calm, interview-backed strategy."
        brand.positioning_statement = (
            "For seed-to-Series-A B2B SaaS founders struggling with vague messaging, Northstar Advisory "
            "delivers fixed-fee 4-week positioning sprints backed by buyer interviews."
        )
        brand.usp = "Senior strategists only, fixed scope, client owns every document."
        brand.brand_personality = "Analytical, crisp, senior, calm"
        brand.voice_and_tone = "Use concrete before/after headline examples. Back claims with buyer quotes."
        brand.preferred_vocabulary = ["positioning", "buyer quote", "clarity", "sprint", "evidence"]
        brand.words_to_avoid = ["growth hack", "viral", "synergy", "autopilot", "crushing it"]
        brand.color_palette = "Deep Slate #0F172A · Indigo #4F46E5 · Cool Gray #F1F5F9"
        brand.typography = "Clean sans-serif headings with tabular numerals for metrics."
        brand.guideline_document = "## Advisory Voice\nLead with specific buyer phrasing, never generic adjectives."
        brand.source_type = "user_provided"
        brand.is_draft = False
        added["brand_guidelines"] = 1

    if force or db.query(ResearchReport).filter(ResearchReport.workspace_id == workspace.id).count() == 0:
        rows = [
            ResearchReport(
                workspace_id=workspace.id,
                title="Seed Founder Messaging Audit (8 startups)",
                category="industry_overview",
                content=(
                    "Reviewed 8 seed-stage B2B homepages:\n"
                    "- 6 used generic phrases like 'all-in-one platform for modern teams'.\n"
                    "- Only 2 named a concrete buyer pain point above the fold."
                ),
                ai_summary="Opportunity: before/after headline teardowns are an instant proof point.",
                source_type="user_provided",
                source_urls=[],
                retrieved_date=iso(-10),
                is_hypothesis=False,
                tags=["audit", "messaging", "seed-saas"],
            ),
            ResearchReport(
                workspace_id=workspace.id,
                title="Hypothesis: Fixed-Fee Sprints Shorten Sales Cycles",
                category="opportunities",
                content="Testing whether a $6,500 fixed 4-week sprint closes faster than a $5k/mo open-ended retainer.",
                ai_summary="",
                source_type="ai_suggestion",
                source_urls=[],
                retrieved_date=None,
                is_hypothesis=True,
                tags=["pricing", "hypothesis"],
            ),
        ]
        db.add_all(rows)
        added["research_notes"] = len(rows)

    if force or db.query(Competitor).filter(Competitor.workspace_id == workspace.id).count() == 0:
        comps = [
            Competitor(
                workspace_id=workspace.id,
                name="ScaleWave Agency",
                website_url="https://scalewave.example.com",
                description="Retainer-based paid ads and demand-gen agency.",
                products_services="Paid social, ad creative, monthly retainers.",
                positioning="Full-funnel growth partner.",
                target_audience="Series B+ marketing teams.",
                messaging="Scale pipeline fast with paid campaigns.",
                strengths="Strong ad execution team.",
                weaknesses="High $12k/mo minimum; skips foundational positioning.",
                differentiation_opportunity="Start with fixed-fee positioning before spending on ads.",
                source_type="user_provided",
                retrieved_date=iso(-6),
            ),
            Competitor(
                workspace_id=workspace.id,
                name="Freelance Copy Market",
                website_url="https://copymarket.example.com",
                description="Marketplace for ad-hoc freelance copywriters.",
                products_services="Landing pages, emails, blog posts.",
                positioning="On-demand copywriting at hourly rates.",
                target_audience="Small businesses needing quick copy.",
                messaging="Hire a writer in 24 hours.",
                strengths="Fast and affordable for single tasks.",
                weaknesses="Rarely conducts buyer interviews or competitor mapping.",
                differentiation_opportunity="Deliver interview-backed messaging architecture.",
                source_type="user_provided",
                retrieved_date=iso(-4),
            ),
        ]
        db.add_all(comps)
        added["competitors"] = len(comps)

    if force or db.query(SwotItem).filter(SwotItem.workspace_id == workspace.id).count() == 0:
        swot = [
            SwotItem(workspace_id=workspace.id, category="strength", title="Senior-only interview process", description="Every client works directly with experienced strategists.", impact_level="high", source_type="user_provided"),
            SwotItem(workspace_id=workspace.id, category="strength", title="Clear 4-week fixed scope", description="Removes procurement friction for founders.", impact_level="high", source_type="user_provided"),
            SwotItem(workspace_id=workspace.id, category="weakness", title="Limited delivery capacity", description="Two concurrent sprints max without expanding advisors.", impact_level="medium", source_type="user_provided"),
            SwotItem(workspace_id=workspace.id, category="opportunity", title="VC portfolio partnerships", description="Hypothesis: seed funds could refer portfolio companies post-raise.", impact_level="high", source_type="ai_suggestion", is_draft=True),
            SwotItem(workspace_id=workspace.id, category="threat", title="Longer B2B approval cycles", description="Founders may delay positioning spend during tight quarters.", impact_level="medium", source_type="user_provided"),
        ]
        db.add_all(swot)
        added["swot_items"] = len(swot)

    if force or db.query(MarketingStrategy).filter(MarketingStrategy.workspace_id == workspace.id).count() == 0:
        db.add(
            MarketingStrategy(
                workspace_id=workspace.id,
                title="Q1 Founder Authority & Referral Plan",
                objectives="Book 8 qualified discovery calls and close 3 Positioning Sprints.",
                target_audience="Seed-to-Series-A B2B SaaS founders.",
                positioning_messages="Clear positioning beats higher ad spend.",
                recommended_channels=["LinkedIn", "Newsletter", "VC Partner Referrals"],
                content_pillars=["Homepage teardowns", "Buyer interview questions", "Pricing clarity"],
                campaign_ideas=["Weekly SaaS Headline Rewrite Series", "Post-Seed Messaging Checklist"],
                budget_plan="$200/mo lean content budget.",
                kpis=["Founder DM replies", "Newsletter subscribers", "Discovery calls booked"],
                manual_timeline="Weeks 1-4: teardowns. Weeks 5-8: case notes. Weeks 9-12: partner outreach.",
                source_type="user_provided",
            )
        )
        added["strategies"] = 1

    camps = db.query(Campaign).filter(Campaign.workspace_id == workspace.id).all()
    if force or not camps:
        camp = Campaign(
            workspace_id=workspace.id,
            name="Founder Messaging Clinic (Q1)",
            objective="Generate 8 discovery calls from LinkedIn headline teardowns.",
            product_service="Positioning & Messaging Sprint",
            target_audience="Technical B2B SaaS founders",
            main_message="Fix vague headlines with real buyer quotes.",
            channel="LinkedIn",
            planned_start_date=iso(-2),
            planned_end_date=iso(28),
            budget_estimate="$200",
            content_ideas=["Why 'all-in-one platform' kills conversions", "4 buyer questions that uncover your USP"],
            kpis="8 discovery calls booked",
            notes="Manual publishing only.",
            status="active",
        )
        db.add(camp)
        db.flush()
        added["campaigns"] = 1
    else:
        camp = camps[0]

    if force or db.query(ContentCalendarItem).filter(ContentCalendarItem.workspace_id == workspace.id).count() == 0:
        db.add_all([
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp.id, title="Before/After SaaS Headline Teardown #1", platform="LinkedIn", content_pillar="Homepage teardowns", category="Educational", planned_date=iso(0), planned_time="09:00", status="approved", notes="Ready to post manually."),
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp.id, title="4 Buyer Interview Questions", platform="LinkedIn", content_pillar="Buyer interview questions", category="Educational", planned_date=iso(2), planned_time="10:30", status="review", notes="Review client anonymization."),
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp.id, title="Monthly Positioning Brief", platform="Newsletter", content_pillar="Pricing clarity", category="Thought Leadership", planned_date=iso(5), planned_time="08:00", status="draft", notes="Include PDF checklist link."),
        ])
        added["content_plans"] = 3

    if force or db.query(ContentDraft).filter(ContentDraft.workspace_id == workspace.id).count() == 0:
        db.add_all([
            ContentDraft(
                workspace_id=workspace.id,
                campaign_id=camp.id,
                title="Why 'All-In-One Platform' Loses Technical Buyers",
                platform="LinkedIn",
                content_type="Thought-leadership post",
                topic="Specific vs generic SaaS headlines",
                objective="Invite founder replies",
                target_audience="Seed SaaS founders",
                tone="Analytical and direct",
                body=(
                    "We audited 8 seed-stage B2B homepages this month.\n"
                    "Six opened with a variation of 'the all-in-one platform for modern teams.'\n\n"
                    "Technical buyers do not buy vague promises — they scan for the specific problem "
                    "you solve, who it is for, and why now."
                ),
                hashtags=["positioning", "b2bsaas", "founders"],
                cta="Paste your H1 in the comments for a calm 2-line rewrite.",
                alternatives=["Generic headlines sound safe, but they force your buyer to do the hard work of guessing what you build."],
                status="approved",
                source_type="user_provided",
                is_draft=False,
            ),
            ContentDraft(
                workspace_id=workspace.id,
                campaign_id=camp.id,
                title="4 Buyer Questions Before Writing Any Copy",
                platform="Newsletter",
                content_type="Educational content",
                topic="Interview-backed messaging",
                objective="Drive newsletter clicks",
                target_audience="First marketing hires",
                tone="Practical",
                body=(
                    "Before editing a headline, ask 5 recent buyers:\n"
                    "1. What broke that made you search?\n"
                    "2. What did you try before us?\n"
                    "3. Which sentence convinced you to book a call?\n"
                    "4. How would you explain us to a peer in one line?"
                ),
                hashtags=["customerresearch", "messaging"],
                cta="Reply with your favorite discovery question.",
                alternatives=[],
                status="draft",
                source_type="user_provided",
                is_draft=True,
            ),
        ])
        added["content_drafts"] = 2

    if force or db.query(PerformanceRecord).filter(PerformanceRecord.workspace_id == workspace.id).count() == 0:
        db.add_all([
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp.id, title="Homepage Audit Teardown #0", platform="LinkedIn", recorded_date=iso(-10), impressions=3120, reach=2410, likes=126, comments=34, shares=22, clicks=108, link_visits=94, conversions=6, notes="Manually entered; 3 founder DMs."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp.id, title="Buyer Quote Thread", platform="X", recorded_date=iso(-6), impressions=1140, reach=890, likes=44, comments=8, shares=12, clicks=31, link_visits=26, conversions=2, notes="Steady bookmark rate."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp.id, title="Issue #4: Messaging Before Ads", platform="Newsletter", recorded_date=iso(-3), impressions=580, reach=580, likes=0, comments=9, shares=5, clicks=88, link_visits=81, conversions=4, notes="High reply rate from seed founders."),
        ])
        added["performance_records"] = 3

    if force or db.query(KnowledgeDocument).filter(KnowledgeDocument.workspace_id == workspace.id).count() == 0:
        settings = get_settings()
        target_dir = (settings.storage_path / f"knowledge/{workspace.id}").resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}.txt"
        display_name = "northstar-service-guide.txt"
        (target_dir / stored_name).write_bytes(SAMPLE_CONSULTANCY_KB_TEXT.encode("utf-8"))
        chunks = split_text_into_chunks(SAMPLE_CONSULTANCY_KB_TEXT, chunk_size=settings.RAG_CHUNK_SIZE, chunk_overlap=settings.RAG_CHUNK_OVERLAP)
        vectors, provider_used, model_name = embed_texts(chunks)
        doc = KnowledgeDocument(
            workspace_id=workspace.id,
            title="Northstar Service Guide & FAQ (Sample)",
            doc_type="service_description",
            original_filename=display_name,
            stored_filename=stored_name,
            extension="txt",
            size_bytes=len(SAMPLE_CONSULTANCY_KB_TEXT.encode("utf-8")),
            chunk_count=len(chunks),
            embedding_provider=provider_used,
        )
        db.add(doc)
        db.flush()
        for idx, (chunk_text, vec) in enumerate(zip(chunks, vectors)):
            chunk_row = DocumentChunk(
                workspace_id=workspace.id,
                document_id=doc.id,
                chunk_index=idx + 1,
                text=chunk_text,
                token_estimate=max(1, len(chunk_text) // 4),
                chunk_metadata={"filename": display_name, "doc_type": "service_description"},
            )
            db.add(chunk_row)
            db.flush()
            db.add(EmbeddingRecord(workspace_id=workspace.id, chunk_id=chunk_row.id, provider=provider_used, model_name=model_name, dimensions=len(vec), vector_json=vec))
        added["knowledge_documents"] = 1

    db.flush()
    if force or db.query(Report).filter(Report.workspace_id == workspace.id).count() == 0:
        rep_title, rep_md, rep_sources = compile_report_markdown(db, workspace, "competitor_comparison")
        db.add(
            Report(
                workspace_id=workspace.id,
                title=f"{rep_title} (Sample)",
                report_type="competitor_comparison",
                content_markdown=rep_md,
                sources=rep_sources,
                source_type="user_provided",
                is_draft=True,
            )
        )
        added["reports"] = 1

    db.commit()
    return added


def seed_workspace_examples(db: Session, workspace: Workspace, force: bool = False, profile_kind: str = "startup") -> Dict[str, int]:
    """Populate a workspace with rich, realistic example data.

    By default, each section is only seeded if currently empty (idempotent),
    so calling this twice never creates duplicate clutter.
    """
    if profile_kind == "consultancy":
        return _seed_consultancy_workspace(db, workspace, force=force)
    added: Dict[str, int] = {}
    today = date.today()
    iso = lambda offset: (today + timedelta(days=offset)).isoformat()  # noqa: E731

    # 1. Business Profile
    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace.id).first()
    if not profile or force or not (profile.business_name and profile.industry):
        if not profile:
            profile = BusinessProfile(workspace_id=workspace.id)
            db.add(profile)
        profile.business_name = "KiteFlow Studio"
        profile.business_type = "startup"
        profile.industry = "B2B SaaS / Consulting Tools"
        profile.domain = "Marketing Strategy & Client Reporting"
        profile.website_url = "https://kiteflow.example.com"
        profile.description = (
            "Lightweight strategy workspace and PDF brief builder that helps boutique marketing "
            "consultancies organize research, positioning, and client reporting in one calm place."
        )
        profile.target_audience = (
            "Independent marketing consultants, fractional CMOs, and boutique B2B agency partners (2-15 staff)."
        )
        profile.geographic_market = "North America & Europe"
        profile.business_goals = (
            "Acquire 40 paying boutique studio accounts in Q1 through educational LinkedIn content, "
            "founder essays, and referral partnerships."
        )
        profile.usp = "Client-ready strategy workspaces and PDF briefs in under 10 minutes — zero bloat."
        profile.competitors_summary = "Enterprise suites (heavy setup), generic doc tools (unstructured), spreadsheets."
        profile.preferred_platforms = ["LinkedIn", "Instagram", "Newsletter", "X"]
        profile.brand_tone = "Calm, sharp, practical, zero hype"
        profile.language = "English"
        added["business_profile"] = 1

    # 2. Brand Guidelines
    brand = db.query(BrandGuideline).filter(BrandGuideline.workspace_id == workspace.id).first()
    if not brand or force or not brand.tagline:
        if not brand:
            brand = BrandGuideline(workspace_id=workspace.id)
            db.add(brand)
        brand.brand_name = "KiteFlow Studio"
        brand.tagline = "Calm marketing strategy for boutique teams."
        brand.mission = "Help independent strategists deliver sharper client work without enterprise clutter."
        brand.vision = "Make structured, human-led brand strategy effortless for every small consultancy."
        brand.positioning_statement = (
            "For boutique B2B marketing consultancies tired of scattered docs and bloated suites, "
            "KiteFlow Studio is the calm strategy workspace that turns research into client-ready briefs."
        )
        brand.usp = "Purpose-built for manual, thoughtful strategy work — setup in minutes."
        brand.brand_personality = "Thoughtful, grounded, pragmatic, crisp"
        brand.voice_and_tone = "Write in short, clear sentences. Use concrete examples over buzzwords. Avoid hype."
        brand.preferred_vocabulary = ["clarity", "brief", "positioning", "manual review", "boutique", "practical"]
        brand.words_to_avoid = ["synergy", "disrupt", "10x", "autopilot", "revolutionary", "hack"]
        brand.color_palette = "Primary Indigo #4F46E5 · Slate Ink #0F172A · Soft Canvas #F7F8FA · Emerald Accent #10B981"
        brand.typography = "Clean geometric sans-serif for headings & UI; readable monospace for metrics."
        brand.guideline_document = (
            "## Editorial Principles\n"
            "- Lead with the client problem in the first two lines.\n"
            "- Keep LinkedIn posts under 180 words unless sharing a teardown.\n"
            "- Always distinguish user-provided facts from suggestions or hypotheses."
        )
        brand.source_type = "user_provided"
        brand.is_draft = False
        added["brand_guidelines"] = 1

    # 3. Market Research Notes
    if force or db.query(ResearchReport).filter(ResearchReport.workspace_id == workspace.id).count() == 0:
        research_rows = [
            ResearchReport(
                workspace_id=workspace.id,
                title="Boutique Agency Discovery Interviews (12 calls)",
                category="pain_points",
                content=(
                    "Across 12 interviews with fractional CMOs and agency partners:\n"
                    "- 9 of 12 stitch together Google Docs, Slides, Notion, and spreadsheets for every client.\n"
                    "- Most spend 3-5 hours/week formatting strategy recaps and competitor tables.\n"
                    "- Strong skepticism toward 'auto-post' AI tools that risk off-brand client messages."
                ),
                ai_summary=(
                    "Key Finding: Formatting overhead and tool fragmentation are the top recurring pain points. "
                    "Consultants strongly prefer human-reviewed drafts over automated publishing."
                ),
                source_type="user_provided",
                source_urls=[],
                retrieved_date=iso(-14),
                is_hypothesis=False,
                tags=["interviews", "pain-points", "consultancies"],
            ),
            ResearchReport(
                workspace_id=workspace.id,
                title="Sample External Benchmark — Consultant Report Preferences",
                category="market_analysis",
                content=(
                    "Reference placeholder showing how to store external research with a source URL and "
                    "retrieval date. Replace with verified industry reports during live research."
                ),
                ai_summary="",
                source_type="verified_research",
                source_urls=["https://example.org/sample-consulting-benchmark"],
                retrieved_date=iso(-7),
                is_hypothesis=False,
                tags=["benchmark", "pdf-reports"],
            ),
            ResearchReport(
                workspace_id=workspace.id,
                title="Hypothesis: Solo Advisors Adopt Monthly Flat Pricing Faster",
                category="opportunities",
                content=(
                    "Hypothesis to test in Q1: Offering a predictable $29/mo solo tier without per-client "
                    "surcharges may convert independent consultants faster than usage-based pricing."
                ),
                ai_summary="",
                source_type="ai_suggestion",
                source_urls=[],
                retrieved_date=None,
                is_hypothesis=True,
                tags=["pricing", "hypothesis"],
            ),
        ]
        db.add_all(research_rows)
        added["research_notes"] = len(research_rows)

    # 4. Competitors
    if force or db.query(Competitor).filter(Competitor.workspace_id == workspace.id).count() == 0:
        comp_rows = [
            Competitor(
                workspace_id=workspace.id,
                name="StratOS Enterprise",
                website_url="https://stratos.example.com",
                description="Full-scale enterprise marketing suite targeting 100+ person teams.",
                products_services="Multi-touch attribution, approval chains, BI connectors.",
                positioning="Enterprise control center for global marketing orgs.",
                target_audience="VP Marketing at Series C+ and enterprise firms.",
                messaging="Unify every global marketing team on one platform.",
                strengths="Deep reporting integrations and enterprise SSO.",
                weaknesses="Weeks of onboarding, high annual contract cost, noisy UI.",
                differentiation_opportunity="Offer 10-minute setup and flat monthly pricing for small studios.",
                source_type="user_provided",
                source_url="https://stratos.example.com",
                retrieved_date=iso(-10),
            ),
            Competitor(
                workspace_id=workspace.id,
                name="DocStack Templates",
                website_url="https://docstack.example.com",
                description="Generic wiki and template marketplace.",
                products_services="Editable strategy docs and Notion-style templates.",
                positioning="Flexible workspace for every team.",
                target_audience="Freelancers, students, general startups.",
                messaging="Build your own operating system from blank pages.",
                strengths="Very flexible and inexpensive.",
                weaknesses="No structured brand guidelines, content planning, or RAG citations.",
                differentiation_opportunity="Connect profile -> SWOT -> strategy -> drafts seamlessly.",
                source_type="user_provided",
                source_url="https://docstack.example.com",
                retrieved_date=iso(-8),
            ),
            Competitor(
                workspace_id=workspace.id,
                name="AutoBuzz Social",
                website_url="https://autobuzz.example.com",
                description="Automation-first social scheduling & AI auto-posting app.",
                products_services="Bulk AI queues and automatic cross-channel publishing.",
                positioning="Put your social media on autopilot.",
                target_audience="High-volume e-commerce stores and affiliate marketers.",
                messaging="Never write a post manually again.",
                strengths="Fast bulk scheduling.",
                weaknesses="Generic copy; high risk of off-brand posts for consultants.",
                differentiation_opportunity="Champion human-reviewed, strategy-first brand voice.",
                source_type="user_provided",
                source_url="https://autobuzz.example.com",
                retrieved_date=iso(-5),
            ),
        ]
        db.add_all(comp_rows)
        added["competitors"] = len(comp_rows)

    # 5. SWOT Analysis
    if force or db.query(SwotItem).filter(SwotItem.workspace_id == workspace.id).count() == 0:
        swot_rows = [
            SwotItem(workspace_id=workspace.id, category="strength", title="Fast 10-minute onboarding", description="Small teams can structure a client workspace in one sitting.", impact_level="high", source_type="user_provided", is_draft=False),
            SwotItem(workspace_id=workspace.id, category="strength", title="Strict manual review posture", description="Builds trust with consultants who refuse risky auto-posting.", impact_level="high", source_type="user_provided", is_draft=False),
            SwotItem(workspace_id=workspace.id, category="weakness", title="Low brand awareness", description="New entrants need consistent founder-led thought leadership.", impact_level="high", source_type="user_provided", is_draft=False),
            SwotItem(workspace_id=workspace.id, category="weakness", title="Manual metric entry effort", description="Users paste social metrics manually rather than syncing APIs.", impact_level="medium", source_type="user_provided", is_draft=False),
            SwotItem(workspace_id=workspace.id, category="opportunity", title="Fractional CMO growth wave", description="Hypothesis: rising number of solo advisors need lightweight tooling.", impact_level="high", source_type="ai_suggestion", is_draft=True),
            SwotItem(workspace_id=workspace.id, category="opportunity", title="PDF brief template partnerships", description="Partner with boutique design agencies to share strategy templates.", impact_level="medium", source_type="ai_suggestion", is_draft=True),
            SwotItem(workspace_id=workspace.id, category="threat", title="Incumbents adding AI sidebars", description="Larger doc platforms may bundle basic prompt templates.", impact_level="medium", source_type="ai_suggestion", is_draft=True),
            SwotItem(workspace_id=workspace.id, category="threat", title="AI fatigue among buyers", description="Buyers may dismiss AI tools unless human quality review is clear.", impact_level="medium", source_type="user_provided", is_draft=False),
        ]
        db.add_all(swot_rows)
        added["swot_items"] = len(swot_rows)

    # 6. Marketing Strategy
    if force or db.query(MarketingStrategy).filter(MarketingStrategy.workspace_id == workspace.id).count() == 0:
        strat = MarketingStrategy(
            workspace_id=workspace.id,
            title="Q1 Calm Authority Launch Strategy",
            objectives="Build credibility among boutique B2B consultants and generate 40 qualified product trials.",
            target_audience="Fractional CMOs, boutique brand strategists, and 2-15 person B2B agencies.",
            positioning_messages="Strategy before scheduling: deliver sharper client briefs without enterprise bloat.",
            recommended_channels=["LinkedIn", "Newsletter", "Instagram Carousels", "Direct Referrals"],
            content_pillars=[
                "Consultant workflow teardowns",
                "Brand positioning frameworks",
                "Anti-hype AI quality tips",
                "Behind-the-scenes product notes",
            ],
            campaign_ideas=[
                "The 10-Minute Client Brief Challenge (LinkedIn series)",
                "Before & After Positioning Statement Tear-downs",
                "Free Brand Guideline Checklist PDF lead magnet",
            ],
            budget_plan="$400/mo lean organic budget (design templates + lightweight newsletter tooling).",
            kpis=[
                "LinkedIn post saves & meaningful comments",
                "Monthly newsletter signups",
                "Trial signups from organic posts",
                "Discovery calls booked",
            ],
            manual_timeline=(
                "Weeks 1-2: Publish positioning manifesto & collect 5 consultant stories.\n"
                "Weeks 3-6: Run 3x/week LinkedIn educational posts + weekly newsletter recap.\n"
                "Weeks 7-12: Launch referral template pack & review manually logged metrics."
            ),
            source_type="user_provided",
            is_draft=False,
        )
        db.add(strat)
        added["strategies"] = 1

    # 7. Campaigns
    existing_campaigns = db.query(Campaign).filter(Campaign.workspace_id == workspace.id).all()
    if force or not existing_campaigns:
        camp_launch = Campaign(
            workspace_id=workspace.id,
            name="Q1 Boutique Agency Launch",
            objective="Generate 25 trial signups from boutique marketing consultancies via founder posts.",
            product_service="KiteFlow Studio",
            target_audience="Boutique agency partners & fractional CMOs",
            main_message="Client-ready brand strategy briefs without enterprise clutter.",
            channel="LinkedIn",
            planned_start_date=iso(-3),
            planned_end_date=iso(27),
            budget_estimate="$250",
            content_ideas=[
                "Why boutique agencies are ditching 12-tab spreadsheets",
                "Our 5-part positioning statement template",
                "Manual review checklist before every client send",
            ],
            kpis="15+ discovery replies, 25 trial workspaces created",
            notes="All posts reviewed and published manually by the founder.",
            status="active",
        )
        camp_guide = Campaign(
            workspace_id=workspace.id,
            name="Brand Voice Checklist Series",
            objective="Grow newsletter subscribers with practical Instagram & LinkedIn carousels.",
            product_service="Free PDF Checklist",
            target_audience="Early-stage startup founders",
            main_message="A 1-page voice guide saves hours of rewriting.",
            channel="Instagram",
            planned_start_date=iso(4),
            planned_end_date=iso(34),
            budget_estimate="$150",
            content_ideas=[
                "6 words that weaken B2B headlines",
                "How to document tone in 10 minutes",
            ],
            kpis="100 checklist downloads",
            notes="Planning metadata only — zero automated scheduling.",
            status="planning",
        )
        db.add_all([camp_launch, camp_guide])
        db.flush()
        added["campaigns"] = 2
    else:
        camp_launch = existing_campaigns[0]
        camp_guide = existing_campaigns[1] if len(existing_campaigns) > 1 else existing_campaigns[0]

    # 8. Content Calendar Items (spanning 3-day & weekly views)
    if force or db.query(ContentCalendarItem).filter(ContentCalendarItem.workspace_id == workspace.id).count() == 0:
        cal_rows = [
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp_launch.id, title="Why We Refuse Auto-Posting", platform="LinkedIn", content_pillar="Anti-hype AI quality tips", category="Thought Leadership", planned_date=iso(0), planned_time="09:30", status="approved", notes="Final founder review done; ready to post manually."),
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp_guide.id, title="5-Slide Brand Voice Checklist", platform="Instagram", content_pillar="Brand positioning frameworks", category="Educational", planned_date=iso(1), planned_time="12:00", status="review", notes="Pair with Indigo carousel slides from Media Library."),
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp_launch.id, title="10-Min Strategy Brief Teardown", platform="LinkedIn", content_pillar="Consultant workflow teardowns", category="Case Study", planned_date=iso(2), planned_time="10:00", status="draft", notes="Include anonymized before/after bullet example."),
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp_launch.id, title="3 Signs Your Positioning Is Too Vague", platform="X", content_pillar="Brand positioning frameworks", category="Educational", planned_date=iso(4), planned_time="14:00", status="draft", notes="Short thread — keep punchy."),
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp_guide.id, title="Weekly Recap: Quiet Strategy Wins", platform="Newsletter", content_pillar="Behind-the-scenes product notes", category="Educational", planned_date=iso(6), planned_time="08:00", status="draft", notes="Link to updated PDF brief template."),
            ContentCalendarItem(workspace_id=workspace.id, campaign_id=camp_launch.id, title="Founder Intro: Building KiteFlow", platform="LinkedIn", content_pillar="Behind-the-scenes product notes", category="Thought Leadership", planned_date=iso(-2), planned_time="09:00", status="manually_published", notes="Published manually on LinkedIn."),
        ]
        db.add_all(cal_rows)
        added["content_plans"] = len(cal_rows)

    # 9. Content Studio Drafts
    existing_drafts = db.query(ContentDraft).filter(ContentDraft.workspace_id == workspace.id).all()
    if force or not existing_drafts:
        draft_1 = ContentDraft(
            workspace_id=workspace.id,
            campaign_id=camp_launch.id,
            title="Why Boutique Consultancies Ditch Auto-Posting",
            platform="LinkedIn",
            content_type="Thought-leadership post",
            topic="Human-led review vs automated social publishing",
            objective="Spark thoughtful comments from consultants",
            target_audience="Fractional CMOs & agency founders",
            tone="Calm, sharp, zero hype",
            body=(
                "Every client trusts you with their reputation.\n\n"
                "That is why handing your LinkedIn voice over to an automated posting queue rarely works "
                "for boutique consultancies.\n\n"
                "What actually saves time:\n"
                "1. One workspace with the client's real positioning & words to avoid.\n"
                "2. On-demand first drafts grounded in approved notes.\n"
                "3. A calm 3-minute human review before you publish manually.\n\n"
                "Speed matters. Judgment matters more."
            ),
            hashtags=["brandstrategy", "b2bmarketing", "consultants"],
            cta="How does your team handle final sign-off before publishing?",
            alternatives=[
                "Automation is great for invoices. It is risky for your client's brand voice. Draft faster with AI, then review and publish manually."
            ],
            quality_review={
                "overall_assessment": "Clear, calm, and well aligned with KiteFlow's zero-hype voice.",
                "strengths": ["Strong opening hook", "Concrete 3-step structure", "Avoids banned buzzwords"],
                "issues": [
                    {
                        "area": "CTA specificity",
                        "finding": "Question is good but could invite a quicker reply.",
                        "suggestion": "Try: 'Do you review posts in docs, Slack, or a strategy tool?'",
                    }
                ],
                "brand_voice_notes": "Follows preferred vocabulary ('positioning', 'manual review').",
            },
            status="approved",
            source_type="ai_suggestion",
            is_draft=False,
        )
        draft_2 = ContentDraft(
            workspace_id=workspace.id,
            campaign_id=camp_guide.id,
            title="5-Slide Brand Voice Checklist Carousel",
            platform="Instagram",
            content_type="Instagram carousel outline",
            topic="10-minute brand voice sheet",
            objective="Drive saves and shares",
            target_audience="Startup founders",
            tone="Helpful and concise",
            body=(
                "Slide 1: Your brand voice guide does not need 40 pages.\n"
                "Slide 2: Write 3 words that describe how you sound (e.g., calm, sharp, direct).\n"
                "Slide 3: List 5 buzzwords your team agrees to ban.\n"
                "Slide 4: Paste one real paragraph that sounds unmistakably like you.\n"
                "Slide 5: Keep this sheet open every time you edit a draft."
            ),
            hashtags=["brandvoice", "startuptips", "contentplanning"],
            cta="Save this checklist for your next messaging refresh.",
            alternatives=[],
            quality_review=None,
            status="review",
            source_type="user_provided",
            is_draft=True,
        )
        draft_3 = ContentDraft(
            workspace_id=workspace.id,
            campaign_id=camp_launch.id,
            title="Founder Intro: Why We Built KiteFlow",
            platform="LinkedIn",
            content_type="LinkedIn post",
            topic="Origin story",
            objective="Introduce KiteFlow Studio",
            target_audience="Boutique agency partners",
            tone="Direct, warm",
            body=(
                "After seeing 12 consultants juggle the same messy folder of research docs, SWOT slides, "
                "and copy drafts, we built KiteFlow Studio — one calm workspace for client strategy and "
                "PDF briefs.\n\nNo auto-posting. No noisy dashboards. Just sharper thinking."
            ),
            hashtags=["buildinpublic", "consulting"],
            cta="Reply if you want our sample strategy brief PDF.",
            alternatives=[],
            quality_review=None,
            status="manually_published",
            source_type="user_provided",
            is_draft=False,
        )
        db.add_all([draft_1, draft_2, draft_3])
        db.flush()
        added["content_drafts"] = 3
        first_draft = draft_3
    else:
        first_draft = existing_drafts[0]

    # 10. Manual Performance Records (populates Recharts graphs immediately)
    if force or db.query(PerformanceRecord).filter(PerformanceRecord.workspace_id == workspace.id).count() == 0:
        perf_rows = [
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp_launch.id, content_draft_id=first_draft.id, title="Founder Intro: Why We Built KiteFlow", platform="LinkedIn", recorded_date=iso(-12), impressions=1840, reach=1420, likes=68, comments=14, shares=9, clicks=54, link_visits=48, conversions=5, notes="Strong comments from agency partners."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp_launch.id, title="Stop Formatting Decks for 4 Hours", platform="LinkedIn", recorded_date=iso(-9), impressions=2390, reach=1890, likes=94, comments=21, shares=15, clicks=78, link_visits=69, conversions=7, notes="Relatable pain point hook outperformed general tips."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp_guide.id, title="Voice Guide in 5 Slides", platform="Instagram", recorded_date=iso(-8), impressions=1210, reach=980, likes=82, comments=9, shares=19, clicks=31, link_visits=27, conversions=2, notes="High saves on slide 3 banned-words list."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp_launch.id, title="Positioning Formula Thread", platform="X", recorded_date=iso(-6), impressions=960, reach=810, likes=37, comments=6, shares=8, clicks=22, link_visits=19, conversions=1, notes="Concise bullet format."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp_guide.id, title="Issue #1: Strategy Before Scheduling", platform="Newsletter", recorded_date=iso(-5), impressions=420, reach=420, likes=0, comments=5, shares=3, clicks=64, link_visits=61, conversions=6, notes="Manually entered from email provider dashboard."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp_launch.id, title="Before & After Positioning Example", platform="LinkedIn", recorded_date=iso(-3), impressions=2750, reach=2140, likes=112, comments=28, shares=19, clicks=92, link_visits=81, conversions=9, notes="Top converting manual entry this month."),
            PerformanceRecord(workspace_id=workspace.id, campaign_id=camp_guide.id, title="Checklist Reel Script Summary", platform="Instagram", recorded_date=iso(-1), impressions=1480, reach=1190, likes=96, comments=12, shares=14, clicks=39, link_visits=33, conversions=3, notes="Manual check 24h post-publish."),
        ]
        db.add_all(perf_rows)
        added["performance_records"] = len(perf_rows)

    # 11. Sample Knowledge Base Document (indexed & ready for RAG search & citations)
    if force or db.query(KnowledgeDocument).filter(KnowledgeDocument.workspace_id == workspace.id).count() == 0:
        settings = get_settings()
        target_dir = (settings.storage_path / f"knowledge/{workspace.id}").resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}.txt"
        display_name = "sample-kiteflow-product-guide.txt"
        sample_path = target_dir / stored_name
        raw_bytes = SAMPLE_KB_TEXT.encode("utf-8")
        sample_path.write_bytes(raw_bytes)

        chunks = split_text_into_chunks(
            SAMPLE_KB_TEXT,
            chunk_size=settings.RAG_CHUNK_SIZE,
            chunk_overlap=settings.RAG_CHUNK_OVERLAP,
        )
        vectors, provider_used, model_name = embed_texts(chunks)

        doc = KnowledgeDocument(
            workspace_id=workspace.id,
            title="KiteFlow Product Guide & FAQ (Sample)",
            doc_type="product_catalogue",
            original_filename=display_name,
            stored_filename=stored_name,
            extension="txt",
            size_bytes=len(raw_bytes),
            chunk_count=len(chunks),
            embedding_provider=provider_used,
        )
        db.add(doc)
        db.flush()

        for idx, (chunk_text, vec) in enumerate(zip(chunks, vectors)):
            chunk_row = DocumentChunk(
                workspace_id=workspace.id,
                document_id=doc.id,
                chunk_index=idx + 1,
                text=chunk_text,
                token_estimate=max(1, len(chunk_text) // 4),
                chunk_metadata={"filename": display_name, "doc_type": "product_catalogue"},
            )
            db.add(chunk_row)
            db.flush()
            db.add(
                EmbeddingRecord(
                    workspace_id=workspace.id,
                    chunk_id=chunk_row.id,
                    provider=provider_used,
                    model_name=model_name,
                    dimensions=len(vec),
                    vector_json=vec,
                )
            )
        added["knowledge_documents"] = 1

    # 12. Compiled Sample Report (ready to preview & export as PDF)
    db.flush()
    if force or db.query(Report).filter(Report.workspace_id == workspace.id).count() == 0:
        rep_title, rep_md, rep_sources = compile_report_markdown(db, workspace, "swot")
        db.add(
            Report(
                workspace_id=workspace.id,
                title=f"{rep_title} (Sample)",
                report_type="swot",
                content_markdown=rep_md,
                sources=rep_sources,
                source_type="user_provided",
                is_draft=True,
            )
        )
        added["reports"] = 1

    db.commit()
    return added
