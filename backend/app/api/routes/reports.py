import re
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import enforce_ai_rate_limit, get_active_workspace
from app.core.sanitize import clean_text
from app.db.models import Report, User, Workspace
from app.db.session import get_db
from app.schemas.insights import ReportGenerateRequest, ReportOut, ReportUpdate
from app.services.groq_service import groq_service
from app.services.report_service import compile_report_markdown
from app.utils.pdf_export import build_pdf_bytes

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("", response_model=List[ReportOut])
def list_reports(workspace: Workspace = Depends(get_active_workspace), db: Session = Depends(get_db)):
    return db.query(Report).filter(Report.workspace_id == workspace.id).order_by(Report.updated_at.desc()).all()


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id, Report.workspace_id == workspace.id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    return report


@router.post("/generate", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: ReportGenerateRequest,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
    current_user: User = Depends(enforce_ai_rate_limit),
):
    default_title, base_markdown, sources = compile_report_markdown(
        db=db,
        workspace=workspace,
        report_type=payload.report_type,
        date_from=payload.date_from,
        date_to=payload.date_to,
    )
    final_markdown = base_markdown
    source_type = "user_provided"

    if payload.use_ai:
        prompt = (
            "Refine and add a concise Executive Summary and Recommended Next Steps section to the "
            "following marketing report compiled from saved workspace records.\n"
            "Do NOT invent any numbers, competitor facts, or URLs that are not already in the report.\n"
            "Clearly label AI-generated recommendations as suggestions.\n\n"
            f"COMPILED REPORT:\n{base_markdown[:9000]}"
        )
        final_markdown = groq_service.chat_text(prompt, temperature=0.25, max_tokens=2000)
        source_type = "ai_suggestion"

    title = clean_text(payload.title, 240) if payload.title else default_title
    report = Report(
        workspace_id=workspace.id,
        title=title,
        report_type=payload.report_type,
        date_from=payload.date_from,
        date_to=payload.date_to,
        content_markdown=final_markdown,
        sources=sources,
        source_type=source_type,
        is_draft=True,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.put("/{report_id}", response_model=ReportOut)
def update_report(
    report_id: str,
    payload: ReportUpdate,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id, Report.workspace_id == workspace.id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    if payload.title is not None:
        report.title = clean_text(payload.title, 240)
    if payload.content_markdown is not None:
        report.content_markdown = clean_text(payload.content_markdown, 50000)
    if payload.is_draft is not None:
        report.is_draft = payload.is_draft
    db.commit()
    db.refresh(report)
    return report


@router.get("/{report_id}/pdf")
def export_report_pdf(
    report_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id, Report.workspace_id == workspace.id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    date_range = ""
    if report.date_from or report.date_to:
        date_range = f"  |  Range: {report.date_from or 'Start'} to {report.date_to or 'Present'}"
    subtitle = (
        f"Type: {report.report_type.replace('_', ' ').title()}{date_range}  |  "
        f"Provenance: {report.source_type.replace('_', ' ').title()}"
    )
    pdf_bytes = build_pdf_bytes(
        title=report.title,
        subtitle=subtitle,
        markdown_body=report.content_markdown,
        sources=report.sources or [],
    )
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", report.title).strip("-")[:60] or "brandsphere-report"
    filename = f"{safe_slug}.pdf"
    report.pdf_filename = filename
    db.commit()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: str,
    workspace: Workspace = Depends(get_active_workspace),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id, Report.workspace_id == workspace.id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    db.delete(report)
    db.commit()
