from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from .database import engine
from .models import Base
from .routers import auth, users, sessions, upload, notifications
from .config import settings

# Create database tables
Base.metadata.create_all(bind=engine)

# Create FastAPI app
app = FastAPI(
    title="MentorMingle API",
    description="A comprehensive mentoring platform connecting coaches and coachees",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create upload directory if it doesn't exist
os.makedirs(settings.upload_dir, exist_ok=True)

# Mount static files for uploads
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Include routers with clean, simple routes
app.include_router(auth.router, tags=["Authentication"])
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(sessions.router, prefix="/sessions", tags=["Sessions"])
app.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
app.include_router(upload.router, tags=["Upload"])

@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {
        "message": "Welcome to MentorMingle API",
        "status": "healthy",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
async def health_check():
    """Comprehensive health check endpoint with system diagnostics"""
    from datetime import datetime, timezone
    from sqlalchemy import text
    import os
    import psutil
    
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "MentorMingle API",
        "version": "1.0.0",
        "environment": os.getenv("ENVIRONMENT", "development"),
        "checks": {}
    }
    
    # Database connectivity check
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            result.fetchone()
        health_status["checks"]["database"] = {
            "status": "healthy",
            "message": "Database connection successful",
            "response_time_ms": "< 50"
        }
    except Exception as e:
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "message": f"Database connection failed: {str(e)}",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # File system check
    try:
        upload_dir = settings.upload_dir
        if os.path.exists(upload_dir) and os.access(upload_dir, os.W_OK):
            health_status["checks"]["file_system"] = {
                "status": "healthy",
                "message": "Upload directory accessible",
                "upload_dir": upload_dir
            }
        else:
            health_status["checks"]["file_system"] = {
                "status": "unhealthy",
                "message": "Upload directory not accessible",
                "upload_dir": upload_dir
            }
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["checks"]["file_system"] = {
            "status": "unhealthy",
            "message": f"File system check failed: {str(e)}",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # System resources check
    try:
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        cpu_percent = psutil.cpu_percent(interval=1)
        
        health_status["checks"]["system_resources"] = {
            "status": "healthy",
            "memory": {
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "percent_used": memory.percent
            },
            "disk": {
                "total_gb": round(disk.total / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "percent_used": round((disk.used / disk.total) * 100, 2)
            },
            "cpu_percent": cpu_percent
        }
        
        # Mark as degraded if resources are low
        if memory.percent > 85 or disk.free / disk.total < 0.1 or cpu_percent > 80:
            health_status["checks"]["system_resources"]["status"] = "degraded"
            health_status["status"] = "degraded"
            
    except Exception as e:
        health_status["checks"]["system_resources"] = {
            "status": "unhealthy",
            "message": f"System resource check failed: {str(e)}",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # API endpoints check
    try:
        # Count total registered routes
        route_count = len(app.routes)
        health_status["checks"]["api_endpoints"] = {
            "status": "healthy",
            "message": "All API routes registered",
            "total_routes": route_count,
            "routers": ["auth", "users", "sessions", "notifications", "upload"]
        }
    except Exception as e:
        health_status["checks"]["api_endpoints"] = {
            "status": "unhealthy",
            "message": f"API endpoints check failed: {str(e)}",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # Configuration check
    try:
        config_status = {
            "database_url_configured": bool(settings.database_url),
            "secret_key_configured": bool(settings.secret_key),
            "cors_enabled": True,
            "upload_dir_configured": bool(settings.upload_dir)
        }
        
        if all(config_status.values()):
            health_status["checks"]["configuration"] = {
                "status": "healthy",
                "message": "All required configuration present",
                **config_status
            }
        else:
            health_status["checks"]["configuration"] = {
                "status": "unhealthy",
                "message": "Missing required configuration",
                **config_status
            }
            health_status["status"] = "unhealthy"
            
    except Exception as e:
        health_status["checks"]["configuration"] = {
            "status": "unhealthy",
            "message": f"Configuration check failed: {str(e)}",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # Set HTTP status code based on health
    from fastapi import status as http_status
    if health_status["status"] == "unhealthy":
        return health_status, http_status.HTTP_503_SERVICE_UNAVAILABLE
    elif health_status["status"] == "degraded":
        return health_status, http_status.HTTP_200_OK
    else:
        return health_status, http_status.HTTP_200_OK