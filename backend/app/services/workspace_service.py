from typing import Dict, List, Tuple

from sqlalchemy.orm import Session

from app.db.models import (
    BrandGuideline,
    BusinessProfile,
    Competitor,
    ResearchReport,
    SwotItem,
    Workspace,
)

PROFILE_TRACKED_FIELDS: List[Tuple[str, str]] = [
    ("business_name", "Business Name"),
    ("industry", "Industry"),
    ("domain", "Domain"),
    ("description", "Product/Service Description"),
    ("target_audience", "Target Audience"),
    ("geographic_market", "Geographic Market"),
    ("business_goals", "Business Goals"),
    ("usp", "Unique Selling Proposition"),
    ("preferred_platforms", "Preferred Social Platforms"),
    ("brand_tone", "Brand Tone"),
]


def compute_profile_completeness(profile: BusinessProfile | None) -> Tuple[int, List[str]]:
    if not profile:
        return 0, [label for _, label in PROFILE_TRACKED_FIELDS]
    filled = 0
    missing: List[str] = []
    for attr, label in PROFILE_TRACKED_FIELDS:
        val = getattr(profile, attr, None)
        if isinstance(val, list):
            if len(val) > 0:
                filled += 1
            else:
                missing.append(label)
        elif val and str(val).strip():
            filled += 1
        else:
            missing.append(label)
    percent = round((filled / len(PROFILE_TRACKED_FIELDS)) * 100)
    return percent, missing


def profile_to_dict(profile: BusinessProfile) -> Dict:
    percent, missing = compute_profile_completeness(profile)
    return {
        "id": profile.id,
        "workspace_id": profile.workspace_id,
        "business_name": profile.business_name,
        "business_type": profile.business_type,
        "industry": profile.industry,
        "domain": profile.domain,
        "website_url": profile.website_url,
        "description": profile.description,
        "target_audience": profile.target_audience,
        "geographic_market": profile.geographic_market,
        "business_goals": profile.business_goals,
        "usp": profile.usp,
        "competitors_summary": profile.competitors_summary,
        "preferred_platforms": profile.preferred_platforms or [],
        "brand_tone": profile.brand_tone,
        "language": profile.language,
        "completeness_percent": percent,
        "missing_fields": missing,
        "updated_at": profile.updated_at,
    }


def build_workspace_context(db: Session, workspace: Workspace, include_research: bool = True) -> str:
    """Assemble concise, structured workspace context for user-initiated Groq prompts."""
    parts: List[str] = [f"Workspace: {workspace.name} ({workspace.workspace_type})"]

    profile = db.query(BusinessProfile).filter(BusinessProfile.workspace_id == workspace.id).first()
    if profile:
        parts.append(
            "Business Profile:\n"
            f"- Name: {profile.business_name or 'Not set'}\n"
            f"- Industry/Domain: {profile.industry} / {profile.domain}\n"
            f"- Description: {profile.description[:800]}\n"
            f"- Target Audience: {profile.target_audience[:500]}\n"
            f"- Market: {profile.geographic_market}\n"
            f"- Goals: {profile.business_goals[:400]}\n"
            f"- USP: {profile.usp[:400]}\n"
            f"- Preferred Platforms: {', '.join(profile.preferred_platforms or [])}\n"
            f"- Tone / Language: {profile.brand_tone} / {profile.language}"
        )

    brand = db.query(BrandGuideline).filter(BrandGuideline.workspace_id == workspace.id).first()
    if brand and (brand.voice_and_tone or brand.positioning_statement or brand.tagline):
        parts.append(
            "Brand Guidelines:\n"
            f"- Tagline: {brand.tagline}\n"
            f"- Positioning: {brand.positioning_statement[:400]}\n"
            f"- Voice & Tone: {brand.voice_and_tone[:400]}\n"
            f"- Preferred Vocabulary: {', '.join((brand.preferred_vocabulary or [])[:15])}\n"
            f"- Words to Avoid: {', '.join((brand.words_to_avoid or [])[:15])}"
        )

    if include_research:
        comps = db.query(Competitor).filter(Competitor.workspace_id == workspace.id).limit(5).all()
        if comps:
            comp_lines = [f"  - {c.name}: {c.positioning[:140]}" for c in comps]
            parts.append("Tracked Competitors (user-provided):\n" + "\n".join(comp_lines))

        notes = (
            db.query(ResearchReport)
            .filter(ResearchReport.workspace_id == workspace.id)
            .order_by(ResearchReport.updated_at.desc())
            .limit(4)
            .all()
        )
        if notes:
            note_lines = [
                f"  - {n.title} [{'hypothesis' if n.is_hypothesis else n.source_type}]: {(n.ai_summary or n.content)[:200]}"
                for n in notes
            ]
            parts.append("Recent Research Notes:\n" + "\n".join(note_lines))

        swot = db.query(SwotItem).filter(SwotItem.workspace_id == workspace.id).limit(12).all()
        if swot:
            swot_lines = [f"  - [{s.category.upper()}] {s.title}" for s in swot]
            parts.append("SWOT Summary:\n" + "\n".join(swot_lines))

    return "\n\n".join(parts)
