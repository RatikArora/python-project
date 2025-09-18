"""
Q&A API routes for document question answering.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from agents.qa_agent import qa_agent
from core.logging_config import get_logger

logger = get_logger(__name__)
router = APIRouter()

class QuestionRequest(BaseModel):
    question: str
    document_ids: Optional[List[str]] = None
    max_context_chunks: int = 10
    similarity_threshold: float = 0.6

class MultipleQuestionsRequest(BaseModel):
    questions: List[str]
    document_ids: Optional[List[str]] = None

class FollowUpRequest(BaseModel):
    original_question: str
    answer: str
    context: List[Dict[str, Any]]


@router.post("/ask")
async def ask_question(request: QuestionRequest):
    """Ask a question using simple Q&A agent."""
    try:
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        result = await qa_agent.answer_question(
            question=request.question,
            document_ids=request.document_ids
        )
        
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result.get("error", "Unknown error"))
        
        return {
            "status": "success",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Question answering failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask-multiple")
async def ask_multiple_questions(request: MultipleQuestionsRequest):
    """Ask multiple questions about documents."""
    try:
        if not request.questions or len(request.questions) == 0:
            raise HTTPException(status_code=400, detail="At least one question is required")
        
        if len(request.questions) > 10:
            raise HTTPException(status_code=400, detail="Maximum 10 questions allowed at once")
        
        results = await qa_agent.answer_multiple_questions(
            questions=request.questions,
            document_ids=request.document_ids
        )
        
        return {
            "status": "success",
            "data": {
                "answers": results,
                "total_questions": len(request.questions),
                "successful_answers": len([r for r in results if r.get("status") == "success"])
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Multiple questions answering failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/follow-up")
async def generate_follow_up_questions(request: FollowUpRequest):
    """Generate follow-up questions based on a previous Q&A."""
    try:
        if not request.original_question.strip() or not request.answer.strip():
            raise HTTPException(status_code=400, detail="Original question and answer are required")
        
        follow_up_questions = await qa_agent.generate_follow_up_questions(
            original_question=request.original_question,
            answer=request.answer,
            context=request.context
        )
        
        return {
            "status": "success",
            "data": {
                "follow_up_questions": follow_up_questions,
                "count": len(follow_up_questions)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Follow-up generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/conversation-summary")
async def get_conversation_summary(
    qa_history: str = Query(..., description="JSON string of Q&A history")
):
    """Get a summary of the conversation history."""
    try:
        import json
        
        # Parse the Q&A history
        try:
            history = json.loads(qa_history)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON format for qa_history")
        
        if not isinstance(history, list):
            raise HTTPException(status_code=400, detail="qa_history must be a list of Q&A pairs")
        
        summary = await qa_agent.get_conversation_summary(history)
        
        return {
            "status": "success",
            "data": {
                "summary": summary,
                "conversation_length": len(history)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Conversation summary failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def qa_health_check():
    """Check if Q&A service is healthy."""
    try:
        # Test with a simple question
        test_result = await qa_agent.answer_question(
            question="What is this document about?",
            max_context_chunks=1
        )
        
        is_healthy = qa_agent.ai_enabled and test_result.get("status") != "error"
        
        return {
            "status": "success",
            "data": {
                "healthy": is_healthy,
                "ai_enabled": qa_agent.ai_enabled,
                "service": "Q&A Agent"
            }
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "error",
            "data": {
                "healthy": False,
                "ai_enabled": False,
                "error": str(e)
            }
        }
