"""
Main FastAPI application entry point.
"""

import uvicorn
from fastapi import FastAPI, HTTPException
from api.routes import workflow
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager


from config.settings import settings
from config.database import init_database
from api.routes import qa
from api.routes import documents, analysis
from core.logging_config import get_logger

logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Document Intelligence System...")
    
    try:
        # Initialize database
        await init_database()
        logger.info("Database initialized successfully")
        
        # Initialize vector store
        from database.vector_store import vector_store
        await vector_store.initialize()
        logger.info("Vector store initialized successfully")
        
        logger.info("Application startup completed")
        
    except Exception as e:
        logger.error(f"Application startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Document Intelligence System...")
    
    try:
        # Cleanup vector store
        from database.vector_store import vector_store
        await vector_store.close()
        logger.info("Vector store closed successfully")
        
        logger.info("Application shutdown completed")
        
    except Exception as e:
        logger.error(f"Application shutdown error: {e}")

# Create FastAPI application
app = FastAPI(
    title="Document Intelligence System",
    description="AI-powered document processing, analysis, and Q&A system using AutoGen agents",
    version="1.0.0",
    lifespan=lifespan
)



# Add this line with your other router includes
app.include_router(qa.router, prefix="/api/qa", tags=["Q&A"])

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.include_router(
    documents.router,
    prefix="/api/documents",
    tags=["Documents"]
)

# Add this line with your other router includes
app.include_router(workflow.router, prefix="/api/workflows", tags=["AutoGen Workflows"])

app.include_router(
    analysis.router,
    prefix="/api/analysis",
    tags=["Analysis"]
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )



from sqlalchemy import text

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check database connection
        from config.database import get_session
        
        db = next(get_session())
        db.execute(text("SELECT 1"))  # ✅ Fixed: wrapped in text()
        db.close()
        
        # Check vector store
        from database.vector_store import vector_store
        vector_health = await vector_store.health_check()
        
        return {
            "status": "healthy",
            "database": "connected",
            "vector_store": "connected" if vector_health else "disconnected",
            "version": "1.0.0"
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Document Intelligence System API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "documents": "/api/documents",
            "analysis": "/api/analysis",
            "entities": "/api/entities",
            "embeddings": "/api/embeddings"
        }
    }

# API information endpoint
@app.get("/api/info")
async def api_info():
    """Get API capabilities and configuration."""
    try:
        from services.document_processor import document_processor
        
        return {
            "system_info": {
                "name": "Document Intelligence System",
                "version": "1.0.0",
                "description": "AI-powered document processing and analysis"
            },
            "capabilities": {
                "document_processing": {
                    "supported_formats": document_processor.supported_extensions,
                    "max_file_size": "50MB",
                    "features": [
                        "Text extraction",
                        "Structure parsing",
                        "Vector embedding generation",
                        "Metadata extraction"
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
                        "Fact checking"
                    ],
                    "insights": [
                        "Key insights extraction",
                        "Theme identification",
                        "Document comparison",
                        "Similar document finding"
                    ]
                }
            },
            "configuration": {
                "max_upload_size": "50MB",
                "max_batch_upload": 10,
                "vector_dimensions": settings.EMBEDDING_DIMENSIONS,
                "chunk_size": settings.CHUNK_SIZE,
                "chunk_overlap": settings.CHUNK_OVERLAP
            }
        }
        
    except Exception as e:
        logger.error(f"API info retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
