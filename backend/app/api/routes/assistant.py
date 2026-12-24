from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import enforce_ai_rate_limit, get_active_workspace, get_current_user
from app.core.sanitize import clean_text
from app.db.models import ChatConversation, ChatMessage, User, Workspace
from app.db.session import get_db
from app.rag.retriever import retrieve_relevant_chunks
from app.schemas.insights import (
    AssistantChatRequest,
    ChatConversationOut,
    ChatMessageOut,
)
from app.services.groq_service import groq_service
from app.services.prompts import assistant_system_prompt
from app.services.workspace_service import build_workspace_context

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.get("/conversations", response_model=List[ChatConversationOut])
def list_conversations(
    workspace: Workspace = Depends(get_active_workspace),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ChatConversation)
        .filter(ChatConversation.workspace_id == workspace.id, ChatConversation.user_id == current_user.id)
        .order_by(ChatConversation.updated_at.desc())
        .all()
    )


@router.get("/conversations/{conversation_id}/messages", response_model=List[ChatMessageOut])
def get_conversation_messages(
    conversation_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .filter(
            ChatConversation.id == conversation_id,
            ChatConversation.workspace_id == workspace.id,
            ChatConversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return conv.messages


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .filter(
            ChatConversation.id == conversation_id,
            ChatConversation.workspace_id == workspace.id,
            ChatConversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    db.delete(conv)
    db.commit()


@router.post("/chat")
def assistant_chat(
    payload: AssistantChatRequest,
    workspace: Workspace = Depends(get_active_workspace),
    current_user: User = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
):
    user_text = clean_text(payload.message, 6000)
    if not user_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty.")

    if payload.conversation_id:
        conv = (
            db.query(ChatConversation)
            .filter(
                ChatConversation.id == payload.conversation_id,
                ChatConversation.workspace_id == workspace.id,
                ChatConversation.user_id == current_user.id,
            )
            .first()
        )
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    else:
        conv = ChatConversation(
            workspace_id=workspace.id,
            user_id=current_user.id,
            title=user_text[:72],
        )
        db.add(conv)
        db.flush()

    history = [{"role": m.role, "content": m.content} for m in conv.messages[-10:]]

    citations = []
    rag_context = ""
    if payload.use_knowledge_base:
        hits = retrieve_relevant_chunks(db=db, workspace_id=workspace.id, query=user_text)
        if hits:
            citations = [
                {
                    "document_id": h["document_id"],
                    "document_title": h["document_title"],
                    "original_filename": h["original_filename"],
                    "chunk_index": h["chunk_index"],
                    "score": h["score"],
                }
                for h in hits
            ]
            rag_context = "\n\n".join(
                f"[Doc: {h['document_title']}, Chunk #{h['chunk_index']}]\n{h['text']}" for h in hits
            )

    ws_context = build_workspace_context(db, workspace)
    system_prompt = assistant_system_prompt(ws_context, rag_context, has_rag_hits=bool(citations))

    # Persist user message before calling Groq so the user never loses input on failure
    user_msg = ChatMessage(
        workspace_id=workspace.id,
        conversation_id=conv.id,
        role="user",
        content=user_text,
        citations=[],
        source_type="user_provided",
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    reply_text = groq_service.chat_text(
        user_prompt=user_text,
        system_prompt=system_prompt,
        history=history,
        temperature=0.45,
        max_tokens=1600,
    )

    assistant_msg = ChatMessage(
        workspace_id=workspace.id,
        conversation_id=conv.id,
        role="assistant",
        content=reply_text,
        citations=citations,
        source_type="ai_suggestion",
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "conversation_id": conv.id,
        "user_message": ChatMessageOut.model_validate(user_msg),
        "assistant_message": ChatMessageOut.model_validate(assistant_msg),
        "rag_hits_count": len(citations),
    }
