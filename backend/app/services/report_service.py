from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.db.models import (
    BrandGuideline,
    BusinessProfile,
    Campaign,
    Competitor,
    ContentCalendarItem,
    PerformanceRecord,
    ResearchReport,
    SwotItem,
    Workspace,
)


def compile_report_markdown(
    db: Session,
    workspace: Workspace,
    report_type: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> Tuple[str, str, List[str]]:
    """Compile structured markdown directly from saved workspace records (no fabrication)."""
    sources: List[str] = []
    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace.id).first()
    biz_name = profile.business_name if profile and profile.business_name else workspace.name

    if report_type == "market_research":
        items = db.query(ResearchReport).filter(ResearchReport.workspace_id == workspace.id).all()
        title = f"{biz_name} — Market Research Report"
        lines = [f"# {title}", "", "## Overview", f"Compiled from {len(items)} saved research note(s).", ""]
        for r in items:
            tag = "Hypothesis" if r.is_hypothesis else r.source_type.replace("_", " ").title()
            lines.append(f"## {r.title} ({tag})")
            if r.retrieved_date:
                lines.append(f"Retrieved: {r.retrieved_date}")
            if r.content:
                lines.append(r.content)
            if r.ai_summary:
                lines.append("")
                lines.append("### AI Summary (Draft)")
                lines.append(r.ai_summary)
            lines.append("")
            for u in r.source_urls or []:
                sources.append(f"{r.title}: {u}" + (f" (retrieved {r.retrieved_date})" if r.retrieved_date else ""))
        return title, "\n".join(lines), sources

    if report_type == "competitor_comparison":
        comps = db.query(Competitor).filter(Competitor.workspace_id == workspace.id).all()
        title = f"{biz_name} — Competitor Comparison Report"
        lines = [
            f"# {title}",
            "",
            "Note: Entries below reflect manually tracked/user-provided competitor records.",
            "",
        ]
        for c in comps:
            lines.append(f"## {c.name}")
            if c.website_url:
                lines.append(f"Website: {c.website_url}")
            lines.append(f"- Positioning: {c.positioning or 'Not specified'}")
            lines.append(f"- Products/Services: {c.products_services or 'Not specified'}")
            lines.append(f"- Target Audience: {c.target_audience or 'Not specified'}")
            lines.append(f"- Strengths: {c.strengths or 'Not specified'}")
            lines.append(f"- Weaknesses: {c.weaknesses or 'Not specified'}")
            lines.append(f"- Differentiation Opportunity: {c.differentiation_opportunity or 'Not specified'}")
            lines.append("")
            if c.source_url:
                sources.append(f"{c.name}: {c.source_url}" + (f" (retrieved {c.retrieved_date})" if c.retrieved_date else ""))
        return title, "\n".join(lines), sources

    if report_type == "swot":
        items = db.query(SwotItem).filter(SwotItem.workspace_id == workspace.id).all()
        title = f"{biz_name} — SWOT Analysis Report"
        lines = [f"# {title}", ""]
        for cat in ("strength", "weakness", "opportunity", "threat"):
            subset = [x for x in items if x.category == cat]
            lines.append(f"## {cat.capitalize()}s")
            if not subset:
                lines.append("- None recorded yet.")
            for item in subset:
                label = "AI Draft" if item.source_type == "ai_suggestion" else "User Entry"
                lines.append(f"- {item.title} [{item.impact_level} impact | {label}]: {item.description}")
            lines.append("")
        return title, "\n".join(lines), ["Workspace SWOT records (mix of user entries and editable AI drafts)."]

    if report_type == "brand_strategy":
        brand = db.query(BrandGuideline).filter(BrandGuideline.workspace_id == workspace.id).first()
        title = f"{biz_name} — Brand Strategy & Guidelines"
        lines = [f"# {title}", ""]
        if not brand:
            lines.append("No brand guidelines saved yet.")
        else:
            lines.extend(
                [
                    "## Positioning & Identity",
                    f"- Brand Name: {brand.brand_name or biz_name}",
                    f"- Tagline: {brand.tagline or 'Not set'}",
                    f"- Mission: {brand.mission or 'Not set'}",
                    f"- Vision: {brand.vision or 'Not set'}",
                    f"- Positioning Statement: {brand.positioning_statement or 'Not set'}",
                    f"- USP: {brand.usp or 'Not set'}",
                    "",
                    "## Voice, Tone & Vocabulary",
                    f"- Brand Personality: {brand.brand_personality or 'Not set'}",
                    f"- Voice & Tone: {brand.voice_and_tone or 'Not set'}",
                    f"- Preferred Vocabulary: {', '.join(brand.preferred_vocabulary or []) or 'None listed'}",
                    f"- Words to Avoid: {', '.join(brand.words_to_avoid or []) or 'None listed'}",
                    "",
                    "## Visual Notes",
                    f"- Color Palette: {brand.color_palette or 'Not set'}",
                    f"- Typography: {brand.typography or 'Not set'}",
                ]
            )
            if brand.guideline_document:
                lines.extend(["", "## Guideline Document", brand.guideline_document])
        return title, "\n".join(lines), ["Workspace Brand Guidelines."]

    if report_type == "campaign_plan":
        camps = db.query(Campaign).filter(Campaign.workspace_id == workspace.id).all()
        title = f"{biz_name} — Campaign Plan"
        lines = [f"# {title}", "", "Dates below are manual planning metadata only (no auto-execution).", ""]
        for c in camps:
            lines.append(f"## {c.name} ({c.status})")
            lines.append(f"- Objective: {c.objective or 'Not set'}")
            lines.append(f"- Channel: {c.channel or 'Not set'}")
            lines.append(f"- Audience: {c.target_audience or 'Not set'}")
            lines.append(f"- Planned Dates: {c.planned_start_date or '?'} to {c.planned_end_date or '?'}")
            lines.append(f"- Budget Estimate: {c.budget_estimate or 'Not set'}")
            lines.append(f"- Main Message: {c.main_message or 'Not set'}")
            lines.append(f"- KPIs: {c.kpis or 'Not set'}")
            lines.append("")
        return title, "\n".join(lines), ["Workspace Campaign records."]

    if report_type == "content_plan":
        q = db.query(ContentCalendarItem).filter(ContentCalendarItem.workspace_id == workspace.id)
        if date_from:
            q = q.filter(ContentCalendarItem.planned_date >= date_from)
        if date_to:
            q = q.filter(ContentCalendarItem.planned_date <= date_to)
        items = q.order_by(ContentCalendarItem.planned_date.asc()).all()
        title = f"{biz_name} — Manual Content Plan"
        lines = [
            f"# {title}",
            "",
            "Reminder: BrandSphere does not publish or schedule posts automatically. All items are manual plans.",
            "",
        ]
        for item in items:
            lines.append(
                f"- {item.planned_date} {item.planned_time or ''} | {item.platform} | {item.title} "
                f"[{item.status.replace('_', ' ')}] — {item.category}"
            )
        if not items:
            lines.append("- No planned items in this range.")
        return title, "\n".join(lines), ["Workspace manual content calendar."]

    # content_performance
    q = db.query(PerformanceRecord).filter(PerformanceRecord.workspace_id == workspace.id)
    if date_from:
        q = q.filter(PerformanceRecord.recorded_date >= date_from)
    if date_to:
        q = q.filter(PerformanceRecord.recorded_date <= date_to)
    records = q.order_by(PerformanceRecord.recorded_date.desc()).all()
    title = f"{biz_name} — Manual Performance Report"
    totals = {
        "impressions": sum(r.impressions for r in records),
        "reach": sum(r.reach for r in records),
        "likes": sum(r.likes for r in records),
        "comments": sum(r.comments for r in records),
        "shares": sum(r.shares for r in records),
        "clicks": sum(r.clicks for r in records),
        "link_visits": sum(r.link_visits for r in records),
        "conversions": sum(r.conversions for r in records),
    }
    lines = [
        f"# {title}",
        "",
        "All metrics below were MANUALLY ENTERED by the user (not collected via live social APIs).",
        "",
        "## Totals",
        f"- Records: {len(records)}",
        f"- Impressions: {totals['impressions']:,}",
        f"- Reach: {totals['reach']:,}",
        f"- Likes: {totals['likes']:,}",
        f"- Comments: {totals['comments']:,}",
        f"- Shares: {totals['shares']:,}",
        f"- Clicks: {totals['clicks']:,}",
        f"- Link Visits: {totals['link_visits']:,}",
        f"- Conversions / Leads: {totals['conversions']:,}",
        "",
        "## Entries",
    ]
    for r in records:
        lines.append(
            f"- {r.recorded_date} | {r.platform} | {r.title}: "
            f"{r.impressions} imp, {r.reach} reach, {r.likes} likes, {r.comments} comments, "
            f"{r.clicks} clicks, {r.conversions} conversions"
        )
    if not records:
        lines.append("- No performance records in this range.")
    return title, "\n".join(lines), ["Manually entered workspace performance records."]
