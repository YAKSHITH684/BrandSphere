"""Seed ready-to-explore BrandSphere demo accounts across all roles and personas.

Creates/updates three demo logins:
  1. Startup Founder (user):    demo@brandsphere.app       / BrandSphereDemo!23
  2. Consultant (user):         consultant@brandsphere.app / ConsultantDemo!23
  3. Administrator (admin):     admin@brandsphere.app      / AdminDemo!23

Usage:
    cd backend
    python seed_demo.py
"""

from app.core.security import hash_password
from app.db.models import User, Workspace, WorkspaceMember
from app.db.session import SessionLocal, init_db
from app.services.seed_service import seed_workspace_examples

DEMO_ACCOUNTS = [
    {
        "email": "demo@brandsphere.app",
        "legacy_email": "demo@brandsphere.local",
        "password": "BrandSphereDemo!23",
        "full_name": "Maya Patel (Startup Demo)",
        "role": "user",
        "workspace_name": "KiteFlow Studio",
        "workspace_type": "startup",
        "workspace_desc": "Sample startup workspace pre-populated with strategy, content, metrics, and RAG docs.",
        "seed_kind": "startup",
        "extra_blank_workspace": ("Client Sandbox", "consultancy"),
    },
    {
        "email": "consultant@brandsphere.app",
        "legacy_email": None,
        "password": "ConsultantDemo!23",
        "full_name": "Liam Chen (Consultant Demo)",
        "role": "user",
        "workspace_name": "Northstar Advisory",
        "workspace_type": "consultancy",
        "workspace_desc": "Sample B2B marketing consultancy workspace with advisory briefs, competitors, and RAG FAQ.",
        "seed_kind": "consultancy",
        "extra_blank_workspace": None,
    },
    {
        "email": "admin@brandsphere.app",
        "legacy_email": None,
        "password": "AdminDemo!23",
        "full_name": "Priya Nair (Admin Demo)",
        "role": "admin",
        "workspace_name": "BrandSphere HQ",
        "workspace_type": "small_business",
        "workspace_desc": "Administrator workspace with access to platform user management in Settings.",
        "seed_kind": "startup",
        "extra_blank_workspace": None,
    },
]


def _ensure_user(db, cfg: dict) -> User:
    user = db.query(User).filter(User.email == cfg["email"]).first()
    if not user and cfg["legacy_email"]:
        legacy = db.query(User).filter(User.email == cfg["legacy_email"]).first()
        if legacy:
            legacy.email = cfg["email"]
            user = legacy
            print(f"Migrated legacy demo user -> {cfg['email']}")

    if not user:
        user = User(
            email=cfg["email"],
            full_name=cfg["full_name"],
            hashed_password=hash_password(cfg["password"]),
            role=cfg["role"],
            is_active=True,
        )
        db.add(user)
        db.flush()
        print(f"Created demo user: {cfg['email']} (role={cfg['role']})")
    else:
        user.full_name = cfg["full_name"]
        user.role = cfg["role"]
        user.is_active = True
        user.hashed_password = hash_password(cfg["password"])
        db.flush()
        print(f"Updated demo user: {cfg['email']} (role={cfg['role']})")
    return user


def _ensure_workspace(db, user: User, name: str, ws_type: str, desc: str) -> Workspace:
    ws = (
        db.query(Workspace)
        .filter(Workspace.owner_id == user.id, Workspace.name == name)
        .first()
    )
    if not ws:
        ws = Workspace(
            name=name,
            workspace_type=ws_type,
            description=desc,
            owner_id=user.id,
        )
        db.add(ws)
        db.flush()
        db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
    return ws


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        for cfg in DEMO_ACCOUNTS:
            user = _ensure_user(db, cfg)
            primary_ws = _ensure_workspace(
                db,
                user,
                cfg["workspace_name"],
                cfg["workspace_type"],
                cfg["workspace_desc"],
            )
            if cfg["extra_blank_workspace"]:
                extra_name, extra_type = cfg["extra_blank_workspace"]
                _ensure_workspace(
                    db,
                    user,
                    extra_name,
                    extra_type,
                    "Secondary blank workspace illustrating strict client/workspace isolation.",
                )
            db.commit()

            added = seed_workspace_examples(
                db, primary_ws, force=False, profile_kind=cfg["seed_kind"]
            )
            print(f"  Workspace '{primary_ws.name}': {added or 'already populated'}")

        print("\nDemo accounts ready! Sign in at http://localhost:3000/login:")
        for cfg in DEMO_ACCOUNTS:
            print(f"  [{cfg['role']:5s}] {cfg['email']:28s} / {cfg['password']}  ({cfg['workspace_name']})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
