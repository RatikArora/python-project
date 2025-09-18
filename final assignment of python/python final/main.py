"""
Main FastAPI application entry point with AutoGen integration.
"""

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from sqlalchemy import text

from config.settings import settings
from config.database import init_database, get_session
from api.routes import documents, analysis, workflows
from core.logging_config import get_logger

logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager with AutoGen initialization."""
    # Startup
    logger.info("🚀 Starting Document Intelligence System with AutoGen...")
    
    try:
        # Initialize database
        await init_database()
        logger.info("✅ Database initialized successfully")
        
        # Initialize vector store
        from database.vector_store import vector_store
        await vector_store.initialize()
        logger.info("✅ Vector store initialized successfully")
        
        # Initialize AutoGen orchestrator
        try:
            from agents.autogen_orchestrator import autogen_orchestrator
            success = await autogen_orchestrator.initialize()
            if success:
                logger.info("✅ AutoGen orchestrator initialized successfully")
            else:
                logger.warning("⚠️ AutoGen orchestrator initialization failed - will retry on first use")
        except Exception as e:
            logger.warning(f"⚠️ AutoGen orchestrator initialization error: {e} - will retry on first use")
        
        # Initialize validator agent
        try:
            from agents.validator import validator_agent 
            success = await validator_agent.initialize()
            if success:
                logger.info("✅ Validator agent initialized successfully")
            else:
                logger.warning("⚠️ Validator agent initialization failed - will retry on first use")
        except Exception as e:
            logger.warning(f"⚠️ Validator agent initialization error: {e} - will retry on first use")
        
        logger.info("🎯 Application startup completed successfully")
        
    except Exception as e:
        logger.error(f"❌ Application startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🔄 Shutting down Document Intelligence System...")
    
    try:
        # Cleanup vector store
        from database.vector_store import vector_store
        await vector_store.close()
        logger.info("✅ Vector store closed successfully")
        
        logger.info("🎯 Application shutdown completed")
        
    except Exception as e:
        logger.error(f"❌ Application shutdown error: {e}")

# Create FastAPI application
app = FastAPI(
    title="Document Intelligence System with AutoGen",
    description="AI-powered document processing, analysis, and Q&A system using AutoGen multi-agent workflows",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS if hasattr(settings, 'ALLOWED_ORIGINS') else ["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Include routers
app.include_router(
    documents.router,
    prefix="/api/documents",
    tags=["Documents"]
)

app.include_router(
    analysis.router,
    prefix="/api/analysis", 
    tags=["Analysis"]
)

app.include_router(
    workflows.router,
    prefix="/api/workflows",
    tags=["AutoGen Workflows"]
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(f"❌ Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "error": str(exc),
            "type": type(exc).__name__
        }
    )

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Document Intelligence System with AutoGen",
        "version": "2.0.0",
        "description": "AI-powered document processing with multi-agent workflows",
        "features": [
            "Document Upload & Processing",
            "Multi-Agent AutoGen Workflows", 
            "Cross-Agent Validation",
            "Rollback Mechanisms",
            "Quick Mode Processing",
            "Q&A with RAG",
            "Document Analysis & Insights"
        ],
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "api_info": "/api/info",
            "documents": "/api/documents",
            "analysis": "/api/analysis",
            "workflows": "/api/workflows"
        }
    }

@app.get("/health")
async def health_check():
    """Comprehensive health check endpoint."""
    try:
        health_status = {
            "status": "healthy",
            "version": "2.0.0",
            "timestamp": None,
            "components": {}
        }
        
        # Check database connection
        try:
            db = next(get_session())
            db.execute(text("SELECT 1"))
            db.close()
            health_status["components"]["database"] = "connected"
        except Exception as e:
            health_status["components"]["database"] = f"error: {str(e)}"
            health_status["status"] = "degraded"
        
        # Check vector store
        try:
            from database.vector_store import vector_store
            vector_health = await vector_store.health_check()
            health_status["components"]["vector_store"] = "connected" if vector_health else "disconnected"
            if not vector_health:
                health_status["status"] = "degraded"
        except Exception as e:
            health_status["components"]["vector_store"] = f"error: {str(e)}"
            health_status["status"] = "degraded"
        
        # Check AutoGen orchestrator
        try:
            from agents.autogen_orchestrator import autogen_orchestrator
            health_status["components"]["autogen_orchestrator"] = "initialized" if autogen_orchestrator.initialized else "not_initialized"
            if not autogen_orchestrator.initialized:
                health_status["status"] = "degraded"
        except Exception as e:
            health_status["components"]["autogen_orchestrator"] = f"error: {str(e)}"
            health_status["status"] = "degraded"
        
        # Check validator agent
        try:
            from agents.validator import validator_agent
            health_status["components"]["validator_agent"] = "initialized" if validator_agent.initialized else "not_initialized"
        except Exception as e:
            health_status["components"]["validator_agent"] = f"error: {str(e)}"
        
        # Add timestamp
        from datetime import datetime
        health_status["timestamp"] = datetime.now().isoformat()
        
        # Return appropriate status code
        if health_status["status"] == "healthy":
            return health_status
        else:
            return JSONResponse(
                status_code=503,
                content=health_status
            )
        
    except Exception as e:
        logger.error(f"❌ Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        )

@app.get("/api/info")
async def api_info():
    """Get comprehensive API capabilities and configuration."""
    try:
        from services.document_processor import document_processor
        
        return {
            "system_info": {
                "name": "Document Intelligence System with AutoGen",
                "version": "2.0.0",
                "description": "AI-powered document processing and analysis with multi-agent workflows"
            },
            "capabilities": {
                "document_processing": {
                    "supported_formats": document_processor.supported_extensions,
                    "max_file_size": "50MB",
                    "features": [
                        "Text extraction",
                        "Structure parsing", 
                        "Vector embedding generation",
                        "Metadata extraction",
                        "AutoGen workflow processing"
                    ]
                },
                "autogen_workflows": {
                    "workflow_types": ["full", "summary_only", "entities_only"],
                    "features": [
                        "Multi-agent orchestration",
                        "Cross-agent validation",
                        "Automatic rollback",
                        "Quick mode processing",
                        "Workflow status tracking"
                    ]
                },
                "analysis": {
                    "summarization": [
                        "Brief summaries",
                        "Comprehensive summaries",
                        "Executive summaries", 
                        "Technical summaries"
                    ],
                    "qa": [
                        "Question answering with RAG",
                        "Multi-document queries",
                        "Follow-up question generation",
                        "Validated Q&A workflows"
                    ],
                    "insights": [
                        "Key insights extraction",
                        "Entity extraction with AI enhancement",
                        "Theme identification",
                        "Document comparison"
                    ]
                }
            },
            "configuration": {
                "max_upload_size": "50MB",
                "max_batch_upload": 10,
                "vector_dimensions": getattr(settings, 'EMBEDDING_DIMENSIONS', 1536),
                "chunk_size": getattr(settings, 'CHUNK_SIZE', 1000),
                "chunk_overlap": getattr(settings, 'CHUNK_OVERLAP', 200),
                "autogen_enabled": True,
                "validation_enabled": True
            },
            "endpoints": {
                "documents": {
                    "upload": "/api/documents/upload",
                    "upload_with_autogen": "/api/documents/upload-with-autogen",
                    "list": "/api/documents/list",
                    "get": "/api/documents/{document_id}",
                    "delete": "/api/documents/{document_id}"
                },
                "workflows": {
                    "execute": "/api/workflows/execute",
                    "execute_quick": "/api/workflows/execute-quick",
                    "status": "/api/workflows/status/{workflow_id}",
                    "statistics": "/api/workflows/statistics",
                    "health": "/api/workflows/health",
                    "rollback": "/api/workflows/rollback/{workflow_id}"
                },
                "analysis": {
                    "summarize": "/api/analysis/summarize",
                    "qa": "/api/analysis/qa",
                    "insights": "/api/analysis/insights"
                }
            }
        }
        
    except Exception as e:
        logger.error(f"❌ API info retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status")
async def system_status():
    """Get detailed system status including AutoGen components."""
    try:
        status = {
            "system": "Document Intelligence System with AutoGen",
            "version": "2.0.0",
            "status": "operational",
            "components": {},
            "statistics": {}
        }
        
        # Get workflow statistics
        try:
            from agents.autogen_orchestrator import autogen_orchestrator
            if hasattr(autogen_orchestrator, 'workflow_history'):
                total_workflows = len(autogen_orchestrator.workflow_history)
                successful = sum(1 for w in autogen_orchestrator.workflow_history.values() 
                               if w.get('status') == 'completed')
                
                status["statistics"]["workflows"] = {
                    "total": total_workflows,
                    "successful": successful,
                    "success_rate": (successful / total_workflows * 100) if total_workflows > 0 else 0
                }
        except Exception:
            status["statistics"]["workflows"] = {"error": "Unable to fetch workflow statistics"}
        
        # Get document statistics
        try:
            from config.database import get_session
            from database.models import Document
            
            db = next(get_session())
            total_docs = db.query(Document).count()
            completed_docs = db.query(Document).filter(Document.processing_status == 'completed').count()
            db.close()
            
            status["statistics"]["documents"] = {
                "total": total_docs,
                "completed": completed_docs,
                "completion_rate": (completed_docs / total_docs * 100) if total_docs > 0 else 0
            }
        except Exception:
            status["statistics"]["documents"] = {"error": "Unable to fetch document statistics"}
        
        return status
        
    except Exception as e:
        logger.error(f"❌ System status retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=getattr(settings, 'API_HOST', '0.0.0.0'),
        port=getattr(settings, 'API_PORT', 8000),
        reload=getattr(settings, 'DEBUG', True),
        log_level="info"
    )
