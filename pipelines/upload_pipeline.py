"""Dispatch mixed PDF and Excel uploads to their existing controllers."""

import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlmodel import Session

from controllers.split_embed_api import ingest_document
from controllers.upload_controller import upload_excels
from db.models import Document
from db.session import get_session

logger = logging.getLogger(__name__)
router = APIRouter(tags=["uploads"])


@router.post("/api/upload")
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    session: Session = Depends(get_session),
):
    """Upload any number of PDFs and Excel workbooks in one request."""
    uploaded, failed = [], []

    for file in files:
        filename = file.filename or ""
        extension = Path(filename).suffix.lower()

        if extension == ".pdf":
            try:
                result = await ingest_document(background_tasks, file, session)
                uploaded.append(result)
            except HTTPException as error:
                failed.append({"file": filename, "error": error.detail})
            continue

        if extension in {".xlsx", ".xlsm"}:
            document = Document(filename=filename, status="processing")
            session.add(document)
            session.commit()
            session.refresh(document)
            try:
                result = await upload_excels(files=[file])
                document.status = "success"
                session.add(document)
                session.commit()
                uploaded.append({
                    "success": True,
                    "status": "success",
                    "document_id": document.id,
                    "filename": filename,
                    **result,
                })
            except HTTPException as error:
                document.status = "failed"
                document.error_message = str(error.detail)[:500]
                session.add(document)
                session.commit()
                failed.append({"file": filename, "error": error.detail})
            except Exception as error:
                logger.exception("Excel upload failed for %s", filename)
                document.status = "failed"
                document.error_message = str(error)[:500]
                session.add(document)
                session.commit()
                failed.append({"file": filename, "error": str(error)})
            continue

        failed.append({
            "file": filename,
            "error": "Supported formats are PDF, XLSX, and XLSM",
        })

    if not uploaded and failed:
        raise HTTPException(status_code=400, detail=failed)
    return {"uploaded": uploaded, "failed": failed}
