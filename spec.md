# BrandSphere — Product Specification

- **Document:** `spec.md`
- **Version:** 1.0
- **Product:** AI-assisted marketing strategy and brand management platform

## 1. Project Overview

BrandSphere is a web-based marketing strategy and brand management platform for startups, consultants, and small businesses. It provides one workspace for market research, competitor analysis, brand identity, marketing strategy, campaign planning, social media content creation, media management, and manual performance analysis.

**Primary objective:** Help consultants and startups organize and improve their marketing using a central platform with user-initiated AI assistance powered by Groq.

### Core Principles
- No automation, n8n, background workflows, or autonomous agents.
- No automatic or scheduled social media publishing.
- Users review, edit, approve, copy, export, and publish content manually.
- AI runs only when explicitly requested by the user.
- Clearly distinguish verified research, user-provided information, and AI suggestions.
- Use each workspace's business profile and brand guidelines to personalize content.

## 2. Target Users
- Startup founders and early-stage teams
- Business and management consultants
- Marketing consultants
- Small-business owners
- Entrepreneurs and independent professionals

## 3. Scope

### In Scope
1. Registration, login, and account settings
2. Business and consultant profiles
3. Market and domain research
4. Competitor intelligence
5. SWOT analysis
6. Brand identity and positioning
7. Marketing strategy and campaign planning
8. Manual content calendar (three-day, weekly, monthly views)
9. Groq-powered AI Content Studio
10. Media and document library
11. Manually entered marketing analytics
12. AI-generated reports and PDF export
13. Document knowledge base using RAG
14. AI marketing assistant
15. Content quality review

### Out of Scope
- n8n and workflow automation
- Automatic or scheduled social media publishing
- Autonomous agents taking actions
- Background content generation
- Automatic social media analytics collection
- Automatic competitor monitoring
- Automatic campaign execution
- Subscription billing in the MVP

## 4. User Roles
- **Standard user:** Manages their workspace, business profile, research, brand guidelines, campaigns, content plans, AI requests, media, manual metrics, and reports.
- **Administrator:** Manages user accounts, platform configuration, support, and moderation. Enforced in the backend.

## 5. Source-of-Truth & AI Constraints
- `GROQ_API_KEY` stays strictly on the backend; `GROQ_MODEL` is configured via environment variables.
- All AI-generated outputs are clearly labeled as drafts / AI suggestions.
- User-provided facts, external verified sources (with URL & retrieval date), and AI suggestions are stored and displayed separately.
- RAG answers cite only retrieved workspace chunks and explicitly state when the knowledge base lacks an answer.
- Content calendar dates and campaign dates are planning metadata only — they never trigger jobs or publishing.
