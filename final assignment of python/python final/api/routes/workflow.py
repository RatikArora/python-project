"""
AutoGen workflow management API routes.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from agents.autogen_orchestrator import autogen_orchestrator
from agents.validator import ValidatorAgent
from services.document_processor import document_processor
from core.logging_config import get_logger

logger = get_logger(__name__)
router = APIRouter()

class WorkflowRequest(BaseModel):
    document_id: str = Field(..., description="Document ID to process")
    workflow_type: str = Field("full", pattern="^(full|summary_only|entities_only|qa_only)$")

class QAWorkflowRequest(BaseModel):
    question: str = Field(..., min_length=5, max_length=1000)
    document_ids: Optional[List[str]] = None
    max_context_chunks: int = Field(10, ge=1, le=20)

@router.post("/execute", response_model=dict)
async def execute_autogen_workflow(request: WorkflowRequest):
    """Execute AutoGen multi-agent workflow on a document."""
    try:
        # Get document info
        doc_info = await document_processor.get_document_info(request.document_id)
        
        if not doc_info:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if doc_info["processing_status"] != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Document processing not completed. Status: {doc_info['processing_status']}"
            )
        
        # Get document content
        from database.vector_store import vector_store
        chunks = await vector_store.get_document_chunks(request.document_id)
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No content available for processing")
        
        
        content = "\n\n".join([chunk["content"] for chunk in chunks])
        
        # Execute AutoGen workflow
        result = await autogen_orchestrator.process_document_workflow(
            document_id=request.document_id,
            content=content,
            document_metadata={
                "filename": doc_info["original_filename"],
                "file_type": doc_info["file_type"],
                "content": content[:1000]  # Preview for validation
            }
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=f"Workflow execution failed: {result.get('error', 'Unknown error')}"
            )
        
        return {
            "message": "AutoGen workflow executed successfully",
            "workflow_result": result,
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AutoGen workflow execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/qa-workflow", response_model=dict)
async def execute_qa_workflow(request: QAWorkflowRequest):
    """Execute Q&A workflow with validation."""
    try:
        result = await autogen_orchestrator.execute_qa_workflow(
            question=request.question,
            document_ids=request.document_ids,
            max_context_chunks=request.max_context_chunks
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=f"Q&A workflow failed: {result.get('error', 'Unknown error')}"
            )
        
        return {
            "message": "Q&A workflow executed successfully",
            "workflow_result": result,
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Q&A workflow execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status/{workflow_id}")
async def get_workflow_status(workflow_id: str):
    """Get status of a specific workflow."""
    try:
        status = await autogen_orchestrator.get_workflow_status(workflow_id)
        
        if not status:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        return {
            "workflow_id": workflow_id,
            "status": status,
            "message": "Workflow status retrieved successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get workflow status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/statistics")
async def get_workflow_statistics():
    """Get statistics about all workflows."""
    try:
        stats = await autogen_orchestrator.get_workflow_statistics()
        
        return {
            "message": "Workflow statistics retrieved successfully",
            "statistics": stats,
            "status": "success"
        }
        
    except Exception as e:
        logger.error(f"Failed to get workflow statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def workflow_health_check():
    """Check if AutoGen orchestrator is healthy."""
    try:
        # Initialize if not already done
        if not autogen_orchestrator.initialized:
            init_success = await autogen_orchestrator.initialize()
            if not init_success:
                return {
                    "status": "error",
                    "healthy": False,
                    "message": "AutoGen orchestrator initialization failed"
                }
        
        return {
            "status": "success",
            "healthy": True,
            "initialized": autogen_orchestrator.initialized,
            "workflow_history_count": len(autogen_orchestrator.workflow_history),
            "message": "AutoGen orchestrator is healthy"
        }
        
    except Exception as e:
        logger.error(f"Workflow health check failed: {e}")
        return {
            "status": "error",
            "healthy": False,
            "error": str(e),
            "message": "AutoGen orchestrator health check failed"
        }

@router.post("/rollback/{workflow_id}")
async def rollback_workflow(workflow_id: str):
    """Manually trigger rollback for a workflow."""
    try:
        # Get workflow status
        workflow_status = await autogen_orchestrator.get_workflow_status(workflow_id)
        
        if not workflow_status:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        if workflow_status.get("status") != "completed":
            raise HTTPException(
                status_code=400,
                detail="Can only rollback completed workflows"
            )
        
        # This is a simplified rollback - in practice, you'd implement
        # more sophisticated rollback logic based on your needs
        return {
            "message": f"Rollback initiated for workflow {workflow_id}",
            "workflow_id": workflow_id,
            "status": "rollback_initiated",
            "note": "This is a manual rollback trigger - implement specific rollback logic as needed"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Workflow rollback failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/execute-quick", response_model=dict)
async def execute_quick_autogen_workflow(request: WorkflowRequest):
    """Execute quick AutoGen workflow (faster, minimal validation)."""
    try:
        # Get document info
        doc_info = await document_processor.get_document_info(request.document_id)
        
        if not doc_info:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if doc_info["processing_status"] != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Document processing not completed. Status: {doc_info['processing_status']}"
            )
        
        # Get document content
        from database.vector_store import vector_store
        chunks = await vector_store.get_document_chunks(request.document_id)
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No content available for processing")
        
        content = "\n\n".join([chunk["content"] for chunk in chunks])
        
        # Execute quick AutoGen workflow
        result = await autogen_orchestrator.process_document_workflow_quick(
            document_id=request.document_id,
            content=content,
            document_metadata={
                "filename": doc_info["original_filename"],
                "file_type": doc_info["file_type"],
                "content": content[:500]  # Smaller preview for quick mode
            }
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=f"Quick workflow execution failed: {result.get('error', 'Unknown error')}"
            )
        
        return {
            "message": "Quick AutoGen workflow executed successfully",
            "workflow_result": result,
            "quick_mode": True,
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Quick AutoGen workflow execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health-check")
async def workflow_health_check_detailed():
    """Detailed health check that tests the workflow system."""
    try:
        # Run health check workflow
        health_result = await autogen_orchestrator.health_check_workflow()
        
        return {
            "message": "Health check completed",
            "health_result": health_result,
            "status": "success"
        }
        
    except Exception as e:
        logger.error(f"Health check workflow failed: {e}")
        return {
            "message": "Health check failed",
            "error": str(e),
            "status": "error"
        }

@router.post("/test-validation")
async def test_validation_system():
    """Test the validation system independently."""
    try:
        # Initialize validator if needed
        if not ValidatorAgent.initialized:
            await ValidatorAgent.initialize()
        
        # Test summary validation
        test_summary = await ValidatorAgent.validate_summary(
            original_text="This is a test document with some content for validation testing.",
            summary="This is a test summary.",
            summary_type="brief"
        )
        
        # Test entity validation
        test_entities = [
            {"type": "test", "text": "test entity", "confidence": 0.9}
        ]
        test_entity_validation = await ValidatorAgent.validate_entities(
            text="This is test text with test entity.",
            entities=test_entities
        )
        
        return {
            "message": "Validation system test completed",
            "summary_validation": test_summary,
            "entity_validation": test_entity_validation,
            "validator_initialized": ValidatorAgent.initialized,
            "status": "success"
        }
        
    except Exception as e:
        logger.error(f"Validation system test failed: {e}")
        return {
            "message": "Validation system test failed",
            "error": str(e),
            "status": "error"
        }
@router.post("/initialize-validator")
async def initialize_validator():
    """Initialize the validator agent manually."""
    try:
        from agents.validator import validator_agent
        
        if not validator_agent.initialized:
            success = await validator_agent.initialize()
            
            if success:
                return {
                    "message": "Validator agent initialized successfully",
                    "status": "success",
                    "initialized": True
                }
            else:
                return {
                    "message": "Validator agent initialization failed",
                    "status": "error", 
                    "initialized": False
                }
        else:
            return {
                "message": "Validator agent already initialized",
                "status": "success",
                "initialized": True
            }
            
    except Exception as e:
        logger.error(f"Validator initialization error: {e}")
        return {
            "message": f"Validator initialization error: {str(e)}",
            "status": "error",
            "initialized": False
        }
