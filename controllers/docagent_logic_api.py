"""HTTP endpoint for the document question-answering pipeline."""

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from pipelines.logic_pipeline import LogicPipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["document logic"])


class LogicRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=1000)


@router.post("/logic")
async def run_document_logic(request: LogicRequest):
    """Run the Laya-routed retrieval and answer-generation pipeline."""
    try:
        return await LogicPipeline(request.query).run()
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        logger.exception("Document logic pipeline failed")
        raise HTTPException(
            status_code=500, detail="Document logic pipeline failed"
        ) from error