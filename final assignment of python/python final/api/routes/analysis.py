"""
Document analysis API routes for summarization and Q&A.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
from agents.summarizer import document_summarizer
from agents.qa_agent import qa_agent
from services.document_processor import document_processor
from core.logging_config import get_logger

logger = get_logger(__name__)
router = APIRouter()

# Request/Response Models
class SummaryRequest(BaseModel):
    document_id: str = Field(..., description="Document ID to summarize")
    summary_type: str = Field("comprehensive", pattern="^(brief|comprehensive|executive|technical)$")  # ← FIXED
    max_length: int = Field(500, ge=50, le=2000)

class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=5, max_length=1000)
    document_ids: Optional[List[str]] = Field(None, description="Specific documents to search")
    max_context_chunks: int = Field(10, ge=1, le=20)

class MultipleQuestionsRequest(BaseModel):
    questions: List[str] = Field(..., min_items=1, max_items=10)
    document_ids: Optional[List[str]] = None

@router.post("/summarize", response_model=dict)
async def summarize_document(request: SummaryRequest):
    """Generate a summary for a specific document."""
    try:
        # Get document info and content
        doc_info = await document_processor.get_document_info(request.document_id)
        
        if not doc_info:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if doc_info["processing_status"] != "completed":
            raise HTTPException(
                status_code=400, 
                detail=f"Document processing not completed. Status: {doc_info['processing_status']}"
            )
        
        # Get document chunks to reconstruct content
        chunks = doc_info.get("chunks", [])
        if not chunks:
            # Get all chunks if not in preview
            from database.vector_store import vector_store
            chunks = await vector_store.get_document_chunks(request.document_id)
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No content available for summarization")
        
        # Reconstruct document content from chunks
        content = "\n\n".join([chunk["content"] for chunk in chunks])
        
        # Generate summary
        summary_result = await document_summarizer.generate_summary(
            content=content,
            summary_type=request.summary_type,
            max_length=request.max_length
        )
        
        if summary_result["status"] != "success":
            raise HTTPException(
                status_code=500, 
                detail=f"Summary generation failed: {summary_result.get('error', 'Unknown error')}"
            )
        
        return {
            "document_id": request.document_id,
            "filename": doc_info["original_filename"],
            "summary": summary_result["summary"],
            "summary_type": request.summary_type,
            "word_count": summary_result["word_count"],
            "original_word_count": summary_result["original_word_count"],
            "compression_ratio": summary_result["compression_ratio"],
            "confidence_score": summary_result["confidence_score"],
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Summarization failed for document {request.document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ask", response_model=dict)
async def ask_question(request: QuestionRequest):
    """Ask a question about documents using RAG."""
    try:
        # Validate document IDs if provided
        if request.document_ids:
            for doc_id in request.document_ids:
                doc_info = await document_processor.get_document_info(doc_id)
                if not doc_info:
                    raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
                if doc_info["processing_status"] != "completed":
                    raise HTTPException(
                        status_code=400,
                        detail=f"Document {doc_id} processing not completed"
                    )
        
        # Get answer using QA agent
        answer_result = await qa_agent.answer_question(
            question=request.question,
            document_ids=request.document_ids,
            max_context_chunks=request.max_context_chunks
        )
        
        # Generate follow-up questions if answer was successful
        follow_up_questions = []
        if answer_result["status"] == "success" and answer_result["context_used"]:
            follow_up_questions = await qa_agent.generate_follow_up_questions(
                original_question=request.question,
                answer=answer_result["answer"],
                context=answer_result["context_used"]
            )
        
        return {
            "question": request.question,
            "answer": answer_result["answer"],
            "confidence_score": answer_result["confidence_score"],
            "sources": answer_result["sources"],
            "context_chunks_used": len(answer_result.get("context_used", [])),
            "follow_up_questions": follow_up_questions,
            "status": answer_result["status"],
            "error": answer_result.get("error")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Question answering failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/insights", response_model=dict)
async def extract_insights(document_id: str = Body(..., embed=True)):
    """Extract key insights and themes from a document."""
    try:
        # Get document info
        doc_info = await document_processor.get_document_info(document_id)
        
        if not doc_info:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if doc_info["processing_status"] != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Document processing not completed. Status: {doc_info['processing_status']}"
            )
        
        # Get document content
        from database.vector_store import vector_store
        chunks = await vector_store.get_document_chunks(document_id)
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No content available for analysis")
        
        content = "\n\n".join([chunk["content"] for chunk in chunks])
        
        # Extract insights
        insights_result = await document_summarizer.generate_key_insights(content)
        
        if insights_result["status"] != "success":
            raise HTTPException(
                status_code=500,
                detail=f"Insights extraction failed: {insights_result.get('error', 'Unknown error')}"
            )
        
        return {
            "document_id": document_id,
            "filename": doc_info["original_filename"],
            "insights": insights_result["insights"],
            "themes": insights_result["themes"],
            "critical_information": insights_result["critical_information"],
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Insights extraction failed for document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
