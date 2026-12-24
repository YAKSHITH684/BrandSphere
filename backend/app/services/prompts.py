"""Versioned prompt templates for BrandSphere's user-initiated Groq AI features.

All prompts enforce:
- Distinction between verified facts, user-provided info, and AI suggestions
- Never fabricating competitor facts, statistics, or document citations
- Draft-only output (no automation, no auto-publishing claims)
"""

PROMPT_VERSION = "1.0.0"

SYSTEM_BASE = (
    "You are BrandSphere's marketing strategy assistant helping startups, consultants, and small businesses. "
    "Rules you must always follow:\n"
    "1. Clearly distinguish user-provided facts from your AI suggestions or hypotheses.\n"
    "2. Never invent live market statistics, current competitor facts, or fake URLs/citations.\n"
    "3. Do not claim you can publish, schedule, monitor, or automate social media accounts.\n"
    "4. Treat all outputs as editable drafts for human review.\n"
    "5. Follow the workspace's business profile and brand guidelines when provided."
)


def research_summary_prompt(context: str, raw_notes: str, focus: str) -> str:
    return (
        f"Summarize the following user-provided market research notes.\n"
        f"Focus on: {focus}\n\n"
        f"WORKSPACE CONTEXT:\n{context}\n\n"
        f"USER-PROVIDED NOTES:\n{raw_notes}\n\n"
        f"Respond with clean markdown sections: Key Findings (from notes), Customer Pain Points, "
        f"Opportunities (clearly labeled as hypotheses/suggestions), Open Questions to Verify."
    )


def swot_generation_prompt(context: str, extra_context: str) -> str:
    return (
        f"Create a draft SWOT analysis grounded strictly in the workspace context below.\n"
        f"Label uncertain items as hypotheses in the description. Return ONLY valid JSON matching:\n"
        f'{{"items": [{{"category": "strength|weakness|opportunity|threat", '
        f'"title": "short title", "description": "concise explanation", '
        f'"impact_level": "low|medium|high"}}]}}\n'
        f"Provide 2 to 3 items per category (8 to 12 total).\n\n"
        f"WORKSPACE CONTEXT:\n{context}\n\n"
        f"ADDITIONAL USER CONTEXT:\n{extra_context or 'None provided.'}"
    )


def brand_identity_prompt(context: str, include_names: bool, extra_notes: str) -> str:
    name_instr = "Include 3 optional brand name suggestions in guideline_document." if include_names else "Keep the existing business name if provided."
    return (
        f"Draft brand identity guidelines based on the workspace context.\n{name_instr}\n"
        f"Return ONLY valid JSON with keys:\n"
        f"brand_name (string), tagline (string), mission (string), vision (string), "
        f"positioning_statement (string), usp (string), brand_personality (string), "
        f"voice_and_tone (string), preferred_vocabulary (array of strings), "
        f"words_to_avoid (array of strings), color_palette (string), typography (string), "
        f"guideline_document (string markdown summary).\n\n"
        f"WORKSPACE CONTEXT:\n{context}\n\n"
        f"EXTRA NOTES:\n{extra_notes or 'None.'}"
    )


def strategy_generation_prompt(context: str, goal_focus: str, budget_context: str, timeframe_label: str) -> str:
    return (
        f"Draft a practical marketing strategy (manual plan — no automation or auto-publishing).\n"
        f"Return ONLY valid JSON with keys:\n"
        f"title (string), objectives (string), target_audience (string), positioning_messages (string), "
        f"recommended_channels (array of strings), content_pillars (array of strings), "
        f"campaign_ideas (array of strings), budget_plan (string), kpis (array of strings), "
        f"manual_timeline (string).\n\n"
        f"Timeframe: {timeframe_label}\n"
        f"Goal focus: {goal_focus or 'Brand awareness and qualified leads'}\n"
        f"Budget context: {budget_context or 'Bootstrapped / lean'}\n\n"
        f"WORKSPACE CONTEXT:\n{context}"
    )


def content_generation_prompt(
    context: str,
    platform: str,
    content_type: str,
    topic: str,
    audience: str,
    objective: str,
    tone: str,
    length: str,
    product_details: str,
    reference_notes: str,
    rag_context: str,
    num_alternatives: int,
) -> str:
    return (
        f"Generate a ready-to-review draft for {platform} ({content_type}).\n"
        f"Return ONLY valid JSON with keys:\n"
        f"title (string), body (string), hashtags (array of strings without # or with #), "
        f"cta (string), alternatives (array of {num_alternatives} alternate body draft strings).\n\n"
        f"Topic: {topic}\n"
        f"Target audience: {audience or 'Use workspace target audience'}\n"
        f"Objective: {objective}\n"
        f"Desired tone: {tone or 'Use workspace brand voice'}\n"
        f"Length: {length}\n"
        f"Product/service details: {product_details or 'Use workspace business profile'}\n"
        f"Reference notes: {reference_notes or 'None'}\n\n"
        f"WORKSPACE CONTEXT:\n{context}\n\n"
        f"RETRIEVED KNOWLEDGE BASE EXCERPTS:\n{rag_context or 'None retrieved.'}"
    )


def content_review_prompt(context: str, platform: str, body: str, cta: str, focus: str) -> str:
    return (
        f"Review this draft marketing content against the workspace brand guidelines.\n"
        f"Focus on: {focus}\n"
        f"Do NOT invent an arbitrary numeric marketing-success score. Give qualitative, actionable feedback.\n"
        f"Return ONLY valid JSON with keys:\n"
        f"overall_assessment (string), strengths (array of strings), "
        f"issues (array of objects with area, finding, suggestion), "
        f"brand_voice_notes (string), improved_version (string).\n\n"
        f"PLATFORM: {platform}\n"
        f"DRAFT BODY:\n{body}\n"
        f"CTA: {cta}\n\n"
        f"WORKSPACE CONTEXT:\n{context}"
    )


def performance_analysis_prompt(context: str, metrics_summary: str) -> str:
    return (
        f"Analyze the following MANUALLY ENTERED marketing performance metrics.\n"
        f"Be explicit that these are user-entered figures (not live API analytics). "
        f"Suggest realistic, actionable experiments in clean markdown.\n\n"
        f"WORKSPACE CONTEXT:\n{context}\n\n"
        f"MANUALLY ENTERED METRICS SUMMARY:\n{metrics_summary}"
    )


def assistant_system_prompt(context: str, rag_chunks_text: str, has_rag_hits: bool) -> str:
    kb_instruction = (
        "Relevant workspace knowledge base excerpts are provided below. Cite them using [Doc: <title>, Chunk #<n>] "
        "only when you actually use their content."
        if has_rag_hits
        else "No matching excerpts were found in the workspace knowledge base for this question. "
        "If the user asked specifically about uploaded documents, explicitly state that the knowledge base "
        "does not contain an answer — never fabricate citations."
    )
    return (
        f"{SYSTEM_BASE}\n\n"
        f"{kb_instruction}\n\n"
        f"WORKSPACE CONTEXT:\n{context}\n\n"
        f"KNOWLEDGE BASE EXCERPTS:\n{rag_chunks_text or 'None.'}"
    )
