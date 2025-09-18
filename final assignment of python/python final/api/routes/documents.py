"""
Document management API routes.
"""

import os
from pydantic import BaseModel
from typing import Optional
import shutil
from datetime import datetime

from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Depends
from fastapi.responses import JSONResponse
from services.document_processor import document_processor
from config.settings import settings
from core.logging_config import get_logger

logger = get_logger(__name__)
router = APIRouter()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)





class SummaryApprovalRequest(BaseModel):
    approve: bool
    feedback: Optional[str] = None
    requested_changes: Optional[str] = None

@router.post("/upload", response_model=dict)
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a document with auto-generated summary."""
    try:
        # Validate file type
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in document_processor.supported_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_extension}. Supported types: {document_processor.supported_extensions}"
            )
        
        # Check file size
        content = await file.read()
        file_size = len(content)
        
        max_size = 50 * 1024 * 1024  # 50MB
        if file_size > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {max_size / (1024*1024):.1f}MB"
            )
        
        # Save file
        file_path = Path(settings.UPLOAD_DIR) / file.filename
        counter = 1
        original_path = file_path
        
        # Handle duplicate filenames
        while file_path.exists():
            stem = original_path.stem
            suffix = original_path.suffix
            file_path = original_path.parent / f"{stem}_{counter}{suffix}"
            counter += 1
        
        with open(file_path, "wb") as buffer:
            buffer.write(content)
        
        logger.info(f"Saved uploaded file: {file_path}")
        
        # Process the document (includes auto-summary generation)
        result = await document_processor.process_document(
            file_path=str(file_path),
            original_filename=file.filename
        )
        
        return {
            "message": "Document uploaded and processed successfully",
            "document_id": result["document_id"],
            "filename": result["filename"],
            "file_type": result["file_type"],
            "status": result["status"],
            "chunks_created": result["chunks_created"],
            "content_preview": result["content_preview"],
            "auto_summary": result.get("auto_summary"),  # 🆕 Include auto-summary
            "next_step": "Please review the auto-generated summary and approve or request changes"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    
@router.get("/{document_id}/summary/preview")
async def get_summary_preview(document_id: str):
    """Get auto-generated summary for user review."""
    try:
        result = await document_processor.get_summary_preview(document_id)
        return result
        
    except Exception as e:
        logger.error(f"Failed to get summary preview for {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}/debug")
async def debug_document(document_id: str):
    """Debug - see what's actually stored."""
    try:
        from config.database import get_session as get_database
        from models.document import Document
        
        db = next(get_database())
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if not document:
                return {"error": "Document not found"}
            
            return {
                "document_id": document_id,
                "doc_metadata": document.doc_metadata,
                "metadata_keys": list(document.doc_metadata.keys()) if document.doc_metadata else []
            }
        finally:
            db.close()
    except Exception as e:
        return {"error": str(e)}


@router.post("/{document_id}/summary/approve")
async def approve_summary(document_id: str):
    """Simple approval - no request body needed."""
    try:
        result = await document_processor.approve_summary(document_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{document_id}/summary/regenerate")
async def regenerate_summary(document_id: str):
    """Regenerate summary based on user feedback."""
    try:
        # Get document info
        doc_info = await document_processor.get_document_info(document_id)
        if not doc_info:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Read document content
        file_path = Path(doc_info['metadata'].get('file_path', ''))
        if not file_path.exists():
            raise HTTPException(status_code=400, detail="Original document file not found")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Generate new summary
        auto_summary_data = await document_processor._generate_auto_summary(content, document_id)
        
        # Update document with new summary
        from config.database import get_session as get_database
        from models.document import Document
        
        db = next(get_database())
        try:
            document = db.query(Document).filter(Document.id == document_id).first()
            if document:
                if document.doc_metadata is None:
                    document.doc_metadata = {}
                document.doc_metadata['auto_generated_summary'] = auto_summary_data
                db.commit()
        finally:
            db.close()
        
        return {
            "message": "Summary regenerated successfully",
            "document_id": document_id,
            "auto_summary": auto_summary_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to regenerate summary for {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/list")
async def list_documents(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None, regex="^(pending|processing|completed|failed)$")
):
    """List documents with pagination and filtering."""
    try:
        result = await document_processor.list_documents(
            limit=limit,
            offset=offset,
            status_filter=status
        )
        return result
        
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{document_id}")
async def get_document(document_id: str):
    """Get detailed information about a specific document."""
    try:
        result = await document_processor.get_document_info(document_id)
        
        if not result:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and all its associated data."""
    try:
        success = await document_processor.delete_document(document_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return {"message": "Document deleted successfully", "document_id": document_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{document_id}/reprocess")
async def reprocess_document(document_id: str):
    """Reprocess an existing document."""
    try:
        result = await document_processor.reprocess_document(document_id)
        
        return {
            "message": "Document reprocessed successfully",
            "document_id": result["document_id"],
            "filename": result["filename"],
            "status": result["status"],
            "chunks_created": result["chunks_created"]
        }
        
    except Exception as e:
        logger.error(f"Failed to reprocess document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search")
async def search_documents(
    query: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
    document_ids: Optional[List[str]] = Query(None)
):
    """Search documents using vector similarity."""
    try:
        result = await document_processor.search_documents(
            query=query,
            limit=limit,
            document_ids=document_ids
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/supported-formats")
async def get_supported_formats():
    """Get list of supported file formats."""
    return {
        "supported_extensions": document_processor.supported_extensions,
        "max_file_size": "50MB",
        "description": "Supported document formats for upload and processing"
    }

@router.get("/{document_id}/summary/enhanced")
async def get_enhanced_document_summary(
    document_id: str,
    summary_type: str = "comprehensive"
):
    """Get enhanced document summary with entity extraction."""
    try:
        # Use the processor method
        result = await document_processor.generate_enhanced_summary_with_entities(
            document_id, summary_type
        )
        
        if result.get("status") == "error":
            raise HTTPException(status_code=500, detail=result.get("error", "Unknown error"))
        
        return {
            "document_id": document_id,
            "enhanced_analysis": result,
            "generated_at": datetime.utcnow().isoformat(),
            "status": "success"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Enhanced summary generation failed: {e}")
        raise HTTPException(status_code=500, detail="Enhanced summary generation failed")


@router.post("/upload-with-autogen", response_model=dict)
async def upload_document_with_autogen(file: UploadFile = File(...)):
    """Upload and process a document using AutoGen multi-agent workflow."""
    try:
        # Validate file type
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in document_processor.supported_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_extension}. Supported types: {document_processor.supported_extensions}"
            )
        
        # Check file size
        content = await file.read()
        file_size = len(content)
        
        max_size = 50 * 1024 * 1024  # 50MB
        if file_size > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {max_size / (1024*1024):.1f}MB"
            )
        
        # Save file
        file_path = Path(settings.UPLOAD_DIR) / file.filename
        counter = 1
        original_path = file_path
        
        # Handle duplicate filenames
        while file_path.exists():
            stem = original_path.stem
            suffix = original_path.suffix
            file_path = original_path.parent / f"{stem}_{counter}{suffix}"
            counter += 1
        
        with open(file_path, "wb") as buffer:
            buffer.write(content)
        
        logger.info(f"Saved uploaded file: {file_path}")
        
        # Process the document with AutoGen
        result = await document_processor.process_document_with_autogen(
            file_path=str(file_path),
            original_filename=file.filename
        )
        
        return {
            "message": "Document uploaded and processed with AutoGen successfully",
            "document_id": result["document_id"],
            "filename": result["filename"],
            "file_type": result["file_type"],
            "status": result["status"],
            "chunks_created": result["chunks_created"],
            "autogen_workflow": result.get("autogen_workflow", {}),
            "workflow_id": result.get("workflow_id"),
            "enhanced_processing": result.get("enhanced_processing", False),
            "next_step": "Document processed with multi-agent validation. Check workflow results for detailed analysis."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AutoGen upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"AutoGen upload failed: {str(e)}")
