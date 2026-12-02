"""HTTP endpoint for uploading PDF and Excel documents."""

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from sqlmodel import Session

from db.session import get_session
from pipelines.upload_pipeline import upload_documents

router = APIRouter(prefix="/api/documents", tags=["document upload"])


@router.post("/upload")
async def upload_document_files(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    session: Session = Depends(get_session),
):
    """Dispatch uploaded PDFs and Excel workbooks to their existing pipelines."""
    return await upload_documents(background_tasks, files, session)