from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_active_workspace
from app.core.sanitize import clean_text
from app.db.models import Campaign, MediaAsset, Workspace
from app.db.session import get_db
from app.schemas.insights import MediaAssetOut, MediaAssetUpdate
from app.utils.file_validation import (
    MEDIA_ALLOWED_EXTENSIONS,
    safe_resolve_stored_file,
    validate_and_save_upload,
)

router = APIRouter(prefix="/api/media", tags=["media"])


@router.get("", response_model=List[MediaAssetOut])
def list_media(
    q: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    campaign_id: Optional[str] = Query(default=None),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    query = db.query(MediaAsset).filter(MediaAsset.workspace_id == workspace.id)
    if category:
        query = query.filter(MediaAsset.category == category)
    if campaign_id:
        query = query.filter(MediaAsset.campaign_id == campaign_id)
    assets = query.order_by(MediaAsset.created_at.desc()).all()
    if q:
        needle = q.strip().lower()
        assets = [
            a
            for a in assets
            if needle in a.title.lower()
            or needle in a.description.lower()
            or needle in a.original_filename.lower()
            or any(needle in t.lower() for t in (a.tags or []))
        ]
    return assets


@router.post("/upload", response_model=MediaAssetOut, status_code=status.HTTP_201_CREATED)
async def upload_media(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    description: str = Form(default=""),
    category: str = Form(default="general"),
    tags: str = Form(default=""),
    campaign_id: str = Form(default=""),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    camp_id: Optional[str] = None
    if campaign_id.strip():
        camp = db.query(Campaign).filter(Campaign.id == campaign_id.strip(), Campaign.workspace_id == workspace.id).first()
        if not camp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked campaign not found.")
        camp_id = camp.id

    original_name, stored_name, mime_type, ext, size_bytes, _path = await validate_and_save_upload(
        file=file,
        allowed_extensions=MEDIA_ALLOWED_EXTENSIONS,
        subdir=f"media/{workspace.id}",
    )
    tag_list = [clean_text(t, 40) for t in tags.split(",") if t.strip()][:15]
    asset = MediaAsset(
        workspace_id=workspace.id,
        campaign_id=camp_id,
        title=clean_text(title, 240) or original_name,
        description=clean_text(description, 3000),
        category=clean_text(category, 80) or "general",
        tags=tag_list,
        original_filename=original_name,
        stored_filename=stored_name,
        mime_type=mime_type,
        extension=ext,
        size_bytes=size_bytes,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


@router.get("/{asset_id}/file")
def get_media_file(
    asset_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    asset = db.query(MediaAsset).filter(MediaAsset.id == asset_id, MediaAsset.workspace_id == workspace.id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found.")
    path = safe_resolve_stored_file(f"media/{workspace.id}", asset.stored_filename)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")
    return FileResponse(path=str(path), media_type=asset.mime_type, filename=asset.original_filename)


@router.put("/{asset_id}", response_model=MediaAssetOut)
def update_media(
    asset_id: str,
    payload: MediaAssetUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    asset = db.query(MediaAsset).filter(MediaAsset.id == asset_id, MediaAsset.workspace_id == workspace.id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found.")
    data = payload.model_dump(exclude_unset=True)
    if "title" in data:
        asset.title = clean_text(data["title"], 240)
    if "description" in data:
        asset.description = clean_text(data["description"], 3000)
    if "category" in data:
        asset.category = clean_text(data["category"], 80)
    if "tags" in data:
        asset.tags = [clean_text(t, 40) for t in data["tags"] if str(t).strip()][:15]
    if "campaign_id" in data:
        cid = data["campaign_id"]
        if cid:
            camp = db.query(Campaign).filter(Campaign.id == cid, Campaign.workspace_id == workspace.id).first()
            if not camp:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked campaign not found.")
        asset.campaign_id = cid or None
    db.commit()
    db.refresh(asset)
    return asset


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_media(
    asset_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    asset = db.query(MediaAsset).filter(MediaAsset.id == asset_id, MediaAsset.workspace_id == workspace.id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found.")
    path = safe_resolve_stored_file(f"media/{workspace.id}", asset.stored_filename)
    if path.exists():
        path.unlink(missing_ok=True)
    db.delete(asset)
    db.commit()
