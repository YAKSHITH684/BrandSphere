from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.core.sanitize import clean_text
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import (
    Campaign,
    ContentDraft,
    KnowledgeDocument,
    User,
    Workspace,
    WorkspaceMember,
)
from app.db.session import get_db
from app.schemas.auth import (
    AdminUserPatch,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserUpdateRequest,
)

router = APIRouter(prefix="/api", tags=["auth"])


def _client_key(request: Request, suffix: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"auth:{suffix}:{host}"


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    rate_limiter.check(_client_key(request, "register"), settings.AUTH_RATE_LIMIT_PER_MIN, 60)

    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=email,
        full_name=clean_text(payload.full_name, 160),
        hashed_password=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    db.flush()

    ws_name = clean_text(payload.workspace_name, 180) if payload.workspace_name else f"{user.full_name}'s Workspace"
    workspace = Workspace(
        name=ws_name,
        workspace_type=payload.workspace_type,
        description="Primary marketing strategy and brand workspace.",
        owner_id=user.id,
    )
    db.add(workspace)
    db.flush()

    db.add(WorkspaceMember(workspace_id=workspace.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user), default_workspace_id=workspace.id)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    rate_limiter.check(_client_key(request, "login"), settings.AUTH_RATE_LIMIT_PER_MIN, 60)

    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact an administrator.",
        )

    default_ws = (
        db.query(Workspace)
        .filter(Workspace.owner_id == user.id)
        .order_by(Workspace.created_at.asc())
        .first()
    )
    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user),
        default_workspace_id=default_ws.id if default_ws else None,
    )


@router.get("/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/auth/me", response_model=UserOut)
def update_me(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = clean_text(payload.full_name, 160)
    if payload.new_password:
        if not payload.current_password or not verify_password(payload.current_password, current_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is required and must match.",
            )
        current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    db.refresh(current_user)
    return current_user


# --- Admin-only endpoints ---
@router.get("/admin/users", response_model=list[UserOut])
def admin_list_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.patch("/admin/users/{user_id}", response_model=UserOut)
def admin_patch_user(
    user_id: str,
    payload: AdminUserPatch,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if payload.role is not None:
        target.role = payload.role
    if payload.is_active is not None:
        if target.id == admin.id and not payload.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account.")
        target.is_active = payload.is_active
    db.commit()
    db.refresh(target)
    return target


@router.get("/admin/stats")
def admin_stats(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {
        "users": db.query(User).count(),
        "workspaces": db.query(Workspace).count(),
        "campaigns": db.query(Campaign).count(),
        "content_drafts": db.query(ContentDraft).count(),
        "knowledge_documents": db.query(KnowledgeDocument).count(),
    }
