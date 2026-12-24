# BrandSphere Architecture

## Overview

BrandSphere follows a clean, strictly manual (user-initiated) three-tier architecture:

```
USER
 |
 v
Next.js + React + TypeScript Frontend (Tailwind CSS, Recharts)
 |
 | HTTPS / REST (JWT Bearer auth)
 v
FastAPI Backend (Pydantic v2, SQLAlchemy 2.x, Rate Limiter)
 |---- PostgreSQL (+ pgvector) [SQLite + numpy cosine fallback in local dev]
 |---- Groq API (backend-only, user-initiated inference)
 |---- File Storage (local dev / S3-compatible abstraction in prod)
 '---- RAG Pipeline (extract -> chunk -> embed -> retrieve -> cite)
```

## Explicit Non-Automation Boundary
- No background workers, cron jobs, Celery, APScheduler, n8n, or autonomous agents.
- Every AI call originates directly from an authenticated user HTTP request.
- Campaign and content calendar dates are purely planning metadata.

## Workspace Isolation & Authorization
- Every domain table contains `workspace_id`.
- FastAPI dependency `require_workspace_access` validates ownership or membership in `workspace_members` before any read/write.
- RAG retrieval filters chunks strictly by `workspace_id` before scoring.
- Admin endpoints require `current_user.role == "admin"`.

## Provenance Labeling
All persisted records that can contain AI output carry provenance metadata (`source_type`: `user_provided` | `verified_research` | `ai_suggestion`, plus `is_draft`), ensuring users can always distinguish facts from suggestions.

## Storage & PDF Export
- Uploaded media & knowledge documents are validated by extension, size limit, and magic/content checks, stored under UUID filenames inside `STORAGE_DIR`.
- Reports are exported to multi-page PDF via `backend/app/utils/pdf_export.py` without requiring external native libraries.
