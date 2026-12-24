# BrandSphere API Reference

Base URL: `http://localhost:8000` (interactive OpenAPI docs at `/docs`).

All workspace-scoped endpoints require `Authorization: Bearer <token>` and enforce workspace ownership/membership.

## System
- `GET /api/health` — Liveness probe
- `GET /api/config/status` — Non-secret status (Groq configured, database mode, embedding mode)

## Authentication
- `POST /api/auth/register` — Register account (creates default workspace)
- `POST /api/auth/login` — Login and receive JWT
- `GET /api/auth/me` — Current user profile
- `PUT /api/auth/me` — Update current user profile / password

## Admin (admin role only)
- `GET /api/admin/users` — List accounts
- `PATCH /api/admin/users/{user_id}` — Update user role or active status
- `GET /api/admin/stats` — Platform summary counts

## Workspaces & Business Profile
- `POST /api/workspaces` / `GET /api/workspaces`
- `GET /api/workspaces/{workspace_id}` / `PUT /api/workspaces/{workspace_id}` / `DELETE /api/workspaces/{workspace_id}`
- `GET /api/workspaces/{workspace_id}/dashboard` — Summary widgets & completeness
- `POST /api/workspaces/{workspace_id}/seed-examples` — Idempotently load sample workspace data
- `POST /api/workspaces/{workspace_id}/business-profile`
- `PUT /api/workspaces/{workspace_id}/business-profile`
- `GET /api/workspaces/{workspace_id}/business-profile`

## Market Research, Competitors, SWOT, Brand, Strategy
- `POST /api/research` / `GET /api/research` / `PUT /api/research/{id}` / `DELETE /api/research/{id}`
- `POST /api/research/ai-summary` — User-initiated Groq summary of provided notes
- `POST /api/competitors` / `GET /api/competitors` / `PUT /api/competitors/{id}` / `DELETE /api/competitors/{id}`
- `POST /api/competitors/compare` — Comparison matrix & optional AI differentiation suggestions
- `GET /api/swot` / `POST /api/swot` / `PUT /api/swot/{id}` / `DELETE /api/swot/{id}`
- `POST /api/swot/generate` — Groq-assisted draft SWOT items
- `GET /api/brand` / `PUT /api/brand` / `POST /api/brand/generate`
- `GET /api/strategy` / `POST /api/strategy` / `PUT /api/strategy/{id}` / `DELETE /api/strategy/{id}`
- `POST /api/strategy/generate`

## Campaigns, Content Planner, AI Content Studio
- `POST /api/campaigns` / `GET /api/campaigns` / `PUT /api/campaigns/{id}` / `POST /api/campaigns/{id}/duplicate` / `DELETE /api/campaigns/{id}`
- `POST /api/content-plans` / `GET /api/content-plans` / `PUT /api/content-plans/{id}` / `POST /api/content-plans/{id}/duplicate` / `DELETE /api/content-plans/{id}`
- `GET /api/content` / `POST /api/content` / `GET /api/content/{id}` / `PUT /api/content/{id}` / `DELETE /api/content/{id}`
- `POST /api/content/generate` — Groq draft generation
- `POST /api/content/{id}/review` — Groq quality & brand-voice evaluation

## Media Library, Performance Analytics, Reports
- `POST /api/media/upload` / `GET /api/media` / `GET /api/media/{id}/file` / `PUT /api/media/{id}` / `DELETE /api/media/{id}`
- `POST /api/performance` / `GET /api/performance` / `PUT /api/performance/{id}` / `DELETE /api/performance/{id}`
- `GET /api/performance/summary` / `POST /api/performance/analyze`
- `POST /api/reports/generate` / `GET /api/reports` / `GET /api/reports/{id}` / `PUT /api/reports/{id}` / `GET /api/reports/{id}/pdf` / `DELETE /api/reports/{id}`

## Knowledge Base (RAG) & AI Marketing Assistant
- `POST /api/knowledge/documents` / `GET /api/knowledge/documents` / `DELETE /api/knowledge/documents/{id}`
- `POST /api/knowledge/search` — Workspace-scoped chunk retrieval preview
- `GET /api/assistant/conversations` / `GET /api/assistant/conversations/{id}` / `DELETE /api/assistant/conversations/{id}`
- `POST /api/assistant/chat` — Workspace- & RAG-grounded user-initiated chat

**No automatic posting, social scheduling, webhook automation, or background agent endpoints exist.**
