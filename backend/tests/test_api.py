import io
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

# Configure isolated temporary SQLite database and storage before importing app
_TMP_DIR = tempfile.mkdtemp(prefix="brandsphere_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR) / 'test.db'}"
os.environ["STORAGE_DIR"] = str(Path(_TMP_DIR) / "storage")
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-brandsphere-unit-tests-only-123456"
os.environ["GROQ_API_KEY"] = ""
os.environ["EMBEDDING_PROVIDER"] = "local-hash"
os.environ["AUTH_RATE_LIMIT_PER_MIN"] = "200"
os.environ["AI_RATE_LIMIT_PER_MIN"] = "200"

from app.core.rate_limit import rate_limiter  # noqa: E402
from app.db.session import init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    rate_limiter.reset()
    yield


@pytest.fixture(scope="module")
def client():
    init_db()
    with TestClient(app) as c:
        yield c


def _register_user(client: TestClient, email: str, name: str, ws_name: str):
    res = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": name,
            "workspace_name": ws_name,
            "workspace_type": "startup",
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    return {
        "token": data["access_token"],
        "workspace_id": data["default_workspace_id"],
        "headers": {
            "Authorization": f"Bearer {data['access_token']}",
            "X-Workspace-Id": data["default_workspace_id"],
        },
    }


def test_health_and_non_secret_config_status(client: TestClient):
    assert client.get("/api/health").status_code == 200
    status_res = client.get("/api/config/status")
    assert status_res.status_code == 200
    body = status_res.json()
    assert body["automation_enabled"] is False
    assert body["auto_publishing_enabled"] is False
    assert "api_key" not in str(body).lower()


def test_protected_routes_require_auth(client: TestClient):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/workspaces").status_code == 401
    assert client.get("/api/campaigns").status_code == 401


def test_workspace_isolation_and_full_crud_flow(client: TestClient):
    u1 = _register_user(client, "founder1@example.com", "Alice Founder", "Acme Startup")
    u2 = _register_user(client, "founder2@example.com", "Bob Consultant", "Beta Consulting")

    # Alice cannot read Bob's workspace
    forbidden = client.get(f"/api/workspaces/{u2['workspace_id']}", headers=u1["headers"])
    assert forbidden.status_code == 403

    # Non-admin cannot access admin endpoints
    admin_check = client.get("/api/admin/users", headers=u1["headers"])
    assert admin_check.status_code == 403

    # Update business profile and verify completeness calculation
    prof_res = client.put(
        f"/api/workspaces/{u1['workspace_id']}/business-profile",
        headers=u1["headers"],
        json={
            "business_name": "Acme Analytics",
            "business_type": "startup",
            "industry": "B2B SaaS",
            "domain": "Marketing Analytics",
            "website_url": "https://example.com",
            "description": "Lightweight analytics for boutique agencies.",
            "target_audience": "Boutique marketing consultants",
            "geographic_market": "North America",
            "business_goals": "Reach 50 paying agencies",
            "usp": "Setup in under 5 minutes",
            "preferred_platforms": ["LinkedIn", "Instagram"],
            "brand_tone": "Clear, pragmatic, calm",
            "language": "English",
        },
    )
    assert prof_res.status_code == 200
    assert prof_res.json()["completeness_percent"] == 100

    # Market research note
    r_res = client.post(
        "/api/research",
        headers=u1["headers"],
        json={
            "title": "Consultant Survey Notes",
            "category": "pain_points",
            "content": "Consultants spend 4 hours weekly compiling manual decks.",
            "source_type": "verified_research",
            "source_urls": ["https://example.org/survey"],
            "retrieved_date": "2026-12-01",
            "is_hypothesis": False,
        },
    )
    assert r_res.status_code == 201

    # Competitor record
    c_res = client.post(
        "/api/competitors",
        headers=u1["headers"],
        json={
            "name": "Rival Suite",
            "positioning": "Enterprise heavy suite",
            "weaknesses": "Complex onboarding",
        },
    )
    assert c_res.status_code == 201

    # SWOT manual entry
    swot_res = client.post(
        "/api/swot",
        headers=u1["headers"],
        json={"category": "strength", "title": "Fast onboarding", "impact_level": "high"},
    )
    assert swot_res.status_code == 201

    # Campaign + Content plan (manual planning only)
    camp_res = client.post(
        "/api/campaigns",
        headers=u1["headers"],
        json={"name": "Q1 Launch", "channel": "LinkedIn", "status": "planning"},
    )
    assert camp_res.status_code == 201
    camp_id = camp_res.json()["id"]

    plan_res = client.post(
        "/api/content-plans",
        headers=u1["headers"],
        json={
            "campaign_id": camp_id,
            "title": "Launch carousel",
            "platform": "LinkedIn",
            "planned_date": "2026-12-28",
            "status": "draft",
        },
    )
    assert plan_res.status_code == 201

    # Mocked Groq content generation & review
    mock_draft = {
        "title": "Why Boutique Agencies Ditch Heavy Suites",
        "body": "Simple workflows beat bloated dashboards.",
        "hashtags": ["marketing", "consultants"],
        "cta": "Save this post for your next client review.",
        "alternatives": ["Short alternative copy."],
    }
    with patch("app.services.groq_service.GroqService.chat_json", return_value=mock_draft):
        gen_res = client.post(
            "/api/content/generate",
            headers=u1["headers"],
            json={"platform": "LinkedIn", "topic": "Lighter analytics", "campaign_id": camp_id},
        )
    assert gen_res.status_code == 201
    draft = gen_res.json()
    assert draft["source_type"] == "ai_suggestion"
    assert draft["is_draft"] is True

    # Manual performance entry & summary
    perf_res = client.post(
        "/api/performance",
        headers=u1["headers"],
        json={
            "campaign_id": camp_id,
            "title": "Launch post metrics",
            "platform": "LinkedIn",
            "recorded_date": "2026-12-29",
            "impressions": 1000,
            "reach": 820,
            "likes": 45,
            "comments": 8,
            "shares": 5,
            "clicks": 32,
            "conversions": 4,
        },
    )
    assert perf_res.status_code == 201
    summary = client.get("/api/performance/summary", headers=u1["headers"]).json()
    assert summary["totals"]["impressions"] == 1000
    assert summary["totals"]["conversions"] == 4

    # Report generation (without AI) + PDF export
    rep_res = client.post(
        "/api/reports/generate",
        headers=u1["headers"],
        json={"report_type": "market_research", "use_ai": False},
    )
    assert rep_res.status_code == 201
    rep_id = rep_res.json()["id"]
    pdf_res = client.get(f"/api/reports/{rep_id}/pdf", headers=u1["headers"])
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # Dashboard check
    dash = client.get(f"/api/workspaces/{u1['workspace_id']}/dashboard", headers=u1["headers"]).json()
    assert dash["profile_completeness"] == 100
    assert dash["counts"]["competitors"] == 1


def test_media_upload_validation_and_rag_workspace_isolation(client: TestClient):
    u1 = _register_user(client, "rag1@example.com", "Clara One", "WS One")
    u2 = _register_user(client, "rag2@example.com", "David Two", "WS Two")

    # Reject disallowed executable extension
    bad = client.post(
        "/api/media/upload",
        headers=u1["headers"],
        files={"file": ("malware.exe", b"MZfakebinary", "application/octet-stream")},
    )
    assert bad.status_code == 400

    # Reject spoofed PNG magic bytes
    spoof = client.post(
        "/api/media/upload",
        headers=u1["headers"],
        files={"file": ("fake.png", b"not really a png", "image/png")},
    )
    assert spoof.status_code == 400

    # Accept valid TXT knowledge document in WS One
    txt = b"BrandSphere pricing guide: Starter tier is $29 per month and includes manual analytics."
    doc_res = client.post(
        "/api/knowledge/documents",
        headers=u1["headers"],
        data={"title": "Pricing Guide", "doc_type": "product_catalogue"},
        files={"file": ("pricing.txt", io.BytesIO(txt), "text/plain")},
    )
    assert doc_res.status_code == 201
    doc_id = doc_res.json()["id"]

    # WS One retrieves the uploaded chunk
    hits_u1 = client.post(
        "/api/knowledge/search",
        headers=u1["headers"],
        json={"query": "starter tier pricing monthly", "top_k": 5},
    ).json()
    assert len(hits_u1) >= 1
    assert hits_u1[0]["document_id"] == doc_id

    # WS Two MUST receive zero chunks from WS One
    hits_u2 = client.post(
        "/api/knowledge/search",
        headers=u2["headers"],
        json={"query": "starter tier pricing monthly", "top_k": 5},
    ).json()
    assert hits_u2 == []

    # Delete removes document & chunks
    del_res = client.delete(f"/api/knowledge/documents/{doc_id}", headers=u1["headers"])
    assert del_res.status_code == 204
    hits_after = client.post(
        "/api/knowledge/search",
        headers=u1["headers"],
        json={"query": "starter tier pricing monthly", "top_k": 5},
    ).json()
    assert hits_after == []


def test_groq_unconfigured_returns_helpful_503(client: TestClient):
    u = _register_user(client, "nogroq@example.com", "Eve User", "No Groq WS")
    res = client.post(
        "/api/content/generate",
        headers=u["headers"],
        json={"platform": "LinkedIn", "topic": "Test topic"},
    )
    assert res.status_code == 503
    assert "GROQ_API_KEY" in res.json()["detail"]


def test_seed_examples_is_idempotent_and_workspace_scoped(client: TestClient):
    u1 = _register_user(client, "seed1@example.com", "Maya Seed", "Seed WS One")
    u2 = _register_user(client, "seed2@example.com", "Liam Seed", "Seed WS Two")

    # Cannot seed another user's workspace
    denied = client.post(f"/api/workspaces/{u2['workspace_id']}/seed-examples", headers=u1["headers"])
    assert denied.status_code == 403

    # First seed populates every module
    first = client.post(f"/api/workspaces/{u1['workspace_id']}/seed-examples", headers=u1["headers"])
    assert first.status_code == 200
    added = first.json()["added"]
    assert added["business_profile"] == 1
    assert added["competitors"] == 3
    assert added["swot_items"] == 8
    assert added["performance_records"] == 7
    assert added["knowledge_documents"] == 1

    # Second seed does not duplicate records
    second = client.post(f"/api/workspaces/{u1['workspace_id']}/seed-examples", headers=u1["headers"])
    assert second.status_code == 200
    assert second.json()["added"] == {}

    # Seeded KB document is searchable in WS One only
    hits_u1 = client.post(
        "/api/knowledge/search",
        headers=u1["headers"],
        json={"query": "Solo Advisor pricing KiteFlow", "top_k": 5},
    ).json()
    assert len(hits_u1) >= 1
    hits_u2 = client.post(
        "/api/knowledge/search",
        headers=u2["headers"],
        json={"query": "Solo Advisor pricing KiteFlow", "top_k": 5},
    ).json()
    assert hits_u2 == []
