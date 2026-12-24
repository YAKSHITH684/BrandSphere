from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import DocumentChunk, EmbeddingRecord, KnowledgeDocument
from app.rag.embeddings import cosine_similarity, embed_texts


def retrieve_relevant_chunks(
    db: Session,
    workspace_id: str,
    query: str,
    top_k: Optional[int] = None,
    min_score: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Retrieve relevant chunks strictly scoped to a single workspace_id.

    Never returns documents belonging to any other workspace and never fabricates citations.
    """
    settings = get_settings()
    k = top_k or settings.RAG_TOP_K
    threshold = settings.RAG_MIN_SCORE if min_score is None else min_score

    query_vecs, query_provider, _ = embed_texts([query])
    if not query_vecs:
        return []
    q_vec = query_vecs[0]

    # Strict workspace isolation filter directly in SQL
    rows = (
        db.query(DocumentChunk, EmbeddingRecord, KnowledgeDocument)
        .join(EmbeddingRecord, EmbeddingRecord.chunk_id == DocumentChunk.id)
        .join(KnowledgeDocument, KnowledgeDocument.id == DocumentChunk.document_id)
        .filter(
            DocumentChunk.workspace_id == workspace_id,
            EmbeddingRecord.workspace_id == workspace_id,
            KnowledgeDocument.workspace_id == workspace_id,
        )
        .all()
    )

    scored: List[Dict[str, Any]] = []
    for chunk, emb, doc in rows:
        # Compare vectors when provider/dimension match
        if emb.dimensions != len(q_vec) or emb.provider != query_provider:
            continue
        score = cosine_similarity(q_vec, emb.vector_json)
        if score >= threshold:
            scored.append(
                {
                    "chunk_id": chunk.id,
                    "document_id": doc.id,
                    "document_title": doc.title,
                    "original_filename": doc.original_filename,
                    "chunk_index": chunk.chunk_index,
                    "score": round(score, 4),
                    "text": chunk.text,
                }
            )

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:k]
