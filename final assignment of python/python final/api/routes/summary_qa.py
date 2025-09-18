
"""
Summary-based Q&A API routes.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from agents.summary_qa_agent import summary_qa_agent
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

class QuestionRequest(BaseModel):
    question: str
    document_ids: Optional[List[str]] = None

@router.post("/ask")
async def ask_question_with_summaries(request: QuestionRequest):
    """Ask a question using document summaries."""
    try:
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        result = await summary_qa_agent.answer_question(
            question=request.question,
            document_ids=request.document_ids
        )
        
        return {
            "status": "success",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Question answering failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents")
async def get_available_documents():
    """Get list of documents with summaries."""
    try:
        documents = await summary_qa_agent.get_available_documents()
        
        return {
            "status": "success",
            "data": {
                "documents": documents,
                "total": len(documents),
                "with_summaries": len([d for d in documents if d.get("has_summary")])
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents/{document_id}/summary")
async def get_document_summary(document_id: str):
    """Get summary for a specific document."""
    try:
        result = await summary_qa_agent.get_document_summary(document_id)
        
        if result["status"] == "not_found":
            raise HTTPException(status_code=404, detail=result["error"])
        elif result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["error"])
        
        return {
            "status": "success",
            "data": result["summary"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def summary_qa_health():
    """Health check for summary Q&A service."""
    try:
        documents = await summary_qa_agent.get_available_documents()
        
        return {
            "status": "success",
            "data": {
                "healthy": True,
                "service": "Summary Q&A Agent",
                "documents_available": len(documents),
                "summaries_available": len([d for d in documents if d.get("has_summary")])
            }
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "error",
            "data": {
                "healthy": False,
                "error": str(e)
            }
        }
