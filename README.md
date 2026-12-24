# BrandSphere

AI-assisted marketing strategy and brand management platform for startups, consultants, and small businesses.

> **Core Principle:** BrandSphere is **not** an automation platform. There is no n8n, no background workflow engine, no autonomous agent execution, and no automatic or scheduled social media publishing. All AI calls are strictly user-initiated via Groq on the backend, and all content is reviewed, approved, exported, and published manually.

## Architecture
- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, Recharts
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, JWT (`PyJWT`), Argon2 password hashing
- **Database:** PostgreSQL with `pgvector` in production (Docker Compose included), with zero-setup SQLite + numpy cosine fallback for local development
- **AI Inference:** Groq API (`GROQ_API_KEY` & `GROQ_MODEL`, backend-only)
- **RAG:** Document extraction (`pdf`, `docx`, `txt`), chunking, embeddings (`sentence-transformers` or offline `local-hash`), workspace-isolated retrieval with citations
- **Reports:** Multi-page PDF export built directly in Python

## Quick Start

### 1. Optional PostgreSQL + pgvector
```bash
docker compose up -d
```

### 2. Backend (FastAPI)
```bash
cd backend
cp .env.example .env
# Add your GROQ_API_KEY and verify GROQ_MODEL in backend/.env
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

### 3. Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```
App: http://localhost:3000

(Set `NEXT_PUBLIC_API_URL=http://localhost:8000` in `frontend/.env.local` if running the API on a different host/port.)

### 4. Load Example Data (Optional)
Populate three ready-to-explore demo accounts across roles and personas:
```bash
cd backend
python seed_demo.py
```

| Persona | Email | Password | Role | Pre-populated Workspace |
|---|---|---|---|---|
| Startup Founder | `demo@brandsphere.app` | `BrandSphereDemo!23` | `user` | **KiteFlow Studio** (+ blank **Client Sandbox**) |
| Marketing Consultant | `consultant@brandsphere.app` | `ConsultantDemo!23` | `user` | **Northstar Advisory** |
| Administrator | `admin@brandsphere.app` | `AdminDemo!23` | `admin` | **BrandSphere HQ** (Admin panel in Settings) |

You can also click **Quick Demo Logins** on `/login`, click **Load sample data** from the **Dashboard** or **Settings** page in any workspace, or upload the sample documents inside `examples/`.

### 5. Run Backend Tests
```bash
cd backend
pytest -v
```

## Deploy on Render (Single Service — FastAPI + Static Next.js)
BrandSphere ships with a multi-stage [Dockerfile](Dockerfile) and [render.yaml](render.yaml) Blueprint that builds the static Next.js frontend and serves both the UI and `/api/*` from **one Render Web Service URL** (zero CORS, auto-seeds all 3 demo accounts on startup).

1. On Render, click **New → Blueprint** and select this GitHub repository.
2. Enter your `GROQ_API_KEY` (already defaulted to `GROQ_MODEL=openai/gpt-oss-120b`).
3. Click **Apply** — Render builds and launches your single live URL (e.g. `https://brandsphere.onrender.com`).

> Tip: For instant <5s loads during an interview, either use a Render Starter (always-on) instance or open the link once ~1 minute before the call so a free-tier instance wakes up.

## Pages Included
1. Dashboard
2. Business Profile
3. Market Research
4. Competitor Intelligence
5. SWOT Analysis
6. Brand Identity
7. Marketing Strategy
8. Campaign Manager
9. Content Planner (3-day, Weekly, Monthly views)
10. AI Content Studio
11. Media Library
12. Performance Analytics
13. Reports & Export (with PDF download)
14. Knowledge Base (RAG)
15. AI Marketing Assistant
16. Settings (account, workspace, backend status, admin panel for admins)

## Security & Provenance
- Passwords hashed with Argon2; JWT auth on all protected routes.
- Every resource is scoped to `workspace_id` with backend authorization checks.
- Groq API keys are never exposed to the frontend.
- AI suggestions are explicitly distinguished from user-provided facts and verified external sources.
- Rate limits apply to auth and AI endpoints.
- Uploaded files are validated by extension, size, and stored with safe UUID filenames.
