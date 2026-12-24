from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_active_workspace
from app.core.config import get_settings
from app.core.sanitize import clean_text
from app.db.models import DocumentChunk, EmbeddingRecord, KnowledgeDocument, Workspace
from app.db.session import get_db
from app.rag.document_loader import extract_text_from_file
from app.rag.embeddings import embed_texts
from app.rag.retriever import retrieve_relevant_chunks
from app.rag.text_splitter import split_text_into_chunks
from app.schemas.insights import (
    KnowledgeDocumentOut,
    KnowledgeSearchRequest,
    RetrievedChunkOut,
)
from app.utils.file_validation import (
    KNOWLEDGE_ALLOWED_EXTENSIONS,
    safe_resolve_stored_file,
    validate_and_save_upload,
)

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/documents", response_model=List[KnowledgeDocumentOut])
def list_documents(workspace: Workspace = Depends(get_active_workspace), db: Session = Depends(get_db)):
    return (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.workspace_id == workspace.id)
        .order_by(KnowledgeDocument.created_at.desc())
        .all()
    )


@router.post("/documents", response_model=KnowledgeDocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    doc_type: str = Form(default="general"),
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    original_name, stored_name, _mime, ext, size_bytes, full_path = await validate_and_save_upload(
        file=file,
        allowed_extensions=KNOWLEDGE_ALLOWED_EXTENSIONS,
        subdir=f"knowledge/{workspace.id}",
    )

    try:
        extracted = extract_text_from_file(full_path, ext)
        chunks = split_text_into_chunks(
            extracted,
            chunk_size=settings.RAG_CHUNK_SIZE,
            chunk_overlap=settings.RAG_CHUNK_OVERLAP,
        )
        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No readable text was found inside this document.",
            )
    except HTTPException:
        full_path.unlink(missing_ok=True)
        raise

    vectors, provider_used, model_name = embed_texts(chunks)

    doc = KnowledgeDocument(
        workspace_id=workspace.id,
        title=clean_text(title, 240) or original_name,
        doc_type=clean_text(doc_type, 60) or "general",
        original_filename=original_name,
        stored_filename=stored_name,
        extension=ext,
        size_bytes=size_bytes,
        chunk_count=len(chunks),
        embedding_provider=provider_used,
    )
    db.add(doc)
    db.flush()

    for idx, (chunk_text, vec) in enumerate(zip(chunks, vectors)):
        chunk_row = DocumentChunk(
            workspace_id=workspace.id,
            document_id=doc.id,
            chunk_index=idx + 1,
            text=chunk_text,
            token_estimate=max(1, len(chunk_text) // 4),
            chunk_metadata={"filename": original_name, "doc_type": doc.doc_type},
        )
        db.add(chunk_row)
        db.flush()
        db.add(
            EmbeddingRecord(
                workspace_id=workspace.id,
                chunk_id=chunk_row.id,
                provider=provider_used,
                model_name=model_name,
                dimensions=len(vec),
                vector_json=vec,
            )
        )

    db.commit()
    db.refresh(doc)
    return doc


@router.post("/search", response_model=List[RetrievedChunkOut])
def search_knowledge_base(
    payload: KnowledgeSearchRequest,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    hits = retrieve_relevant_chunks(
        db=db,
        workspace_id=workspace.id,
        query=clean_text(payload.query, 1000),
        top_k=payload.top_k,
    )
    return [RetrievedChunkOut(**h) for h in hits]


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_knowledge_document(
    document_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(KnowledgeDocument)
        .filter(KnowledgeDocument.id == document_id, KnowledgeDocument.workspace_id == workspace.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge document not found.")
    path = safe_resolve_stored_file(f"knowledge/{workspace.id}", doc.stored_filename)
    if path.exists():
        path.unlink(missing_ok=True)
    db.delete(doc)  # cascades to chunks & embeddings
    db.commit()
