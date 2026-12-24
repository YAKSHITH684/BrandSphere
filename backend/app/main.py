from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import (
    assistant,
    auth,
    content,
    knowledge,
    media,
    performance,
    reports,
    strategy,
    workspaces,
)
from app.core.config import get_settings
from app.db.session import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    init_db()
    if settings.SEED_DEMO_ON_STARTUP:
        from seed_demo import main as seed_demo_accounts

        seed_demo_accounts()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        version="1.0.0",
        description=(
            "BrandSphere — AI-assisted marketing strategy and brand management platform. "
            "All AI actions are user-initiated via Groq; no automation or auto-publishing exists."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=settings.cors_origin_list != ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(workspaces.router)
    app.include_router(strategy.router)
    app.include_router(content.router)
    app.include_router(media.router)
    app.include_router(performance.router)
    app.include_router(reports.router)
    app.include_router(knowledge.router)
    app.include_router(assistant.router)

    @app.get("/api/health", tags=["system"])
    def health():
        return {"status": "ok", "app": settings.APP_NAME, "version": "1.0.0"}

    @app.get("/api/config/status", tags=["system"])
    def config_status():
        return {
            "app": settings.APP_NAME,
            "environment": settings.ENVIRONMENT,
            "groq_configured": settings.groq_configured,
            "groq_model": settings.GROQ_MODEL if settings.groq_configured else "not-configured",
            "database_mode": "postgresql+pgvector" if settings.is_postgres else "sqlite-local",
            "embedding_provider": settings.EMBEDDING_PROVIDER,
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
            "automation_enabled": False,
            "auto_publishing_enabled": False,
        }

    # Optional single-service static frontend serving (used on Render Docker deploy)
    repo_root = Path(__file__).resolve().parents[2]
    static_dir = repo_root / "frontend" / "out"
    if static_dir.is_dir():
        next_assets = static_dir / "_next"
        if next_assets.is_dir():
            app.mount("/_next", StaticFiles(directory=str(next_assets)), name="next_assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_frontend(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="API endpoint not found.")
            cleaned = full_path.strip("/")
            resolved_root = static_dir.resolve()
            candidates = (
                [static_dir / "index.html"]
                if not cleaned
                else [
                    static_dir / cleaned / "index.html",
                    static_dir / cleaned,
                    static_dir / f"{cleaned}.html",
                    static_dir / "404" / "index.html",
                    static_dir / "index.html",
                ]
            )
            for candidate in candidates:
                resolved = candidate.resolve()
                if (resolved == resolved_root or resolved_root in resolved.parents) and resolved.is_file():
                    return FileResponse(str(resolved))
            raise HTTPException(status_code=404, detail="Page not found.")

    return app


app = create_app()
