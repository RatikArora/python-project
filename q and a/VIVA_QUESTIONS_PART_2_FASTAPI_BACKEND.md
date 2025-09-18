# 🎯 MentorMingle - Comprehensive Viva Questions & Answers
## Part 2: Python FastAPI Backend, Architecture & Implementation

---

## 📖 **INDEX**
1. [FastAPI Core Concepts](#fastapi-core-concepts)
2. [Python Backend Architecture](#python-backend-architecture)
3. [API Design & REST Principles](#api-design--rest-principles)
4. [Database Integration](#database-integration)
5. [Authentication & Security](#authentication--security)
6. [Request/Response Handling](#requestresponse-handling)
7. [Middleware & CORS](#middleware--cors)
8. [Error Handling](#error-handling)
9. [File Upload & Storage](#file-upload--storage)
10. [Background Tasks & Async](#background-tasks--async)

---

## 🚀 **FASTAPI CORE CONCEPTS**

### **Q36: What is FastAPI and why did you choose it for your backend?**
**A:** FastAPI is a modern, high-performance Python web framework:

**Key Features:**
- **High Performance**: Comparable to NodeJS and Go
- **Type Hints**: Python 3.6+ type hints for validation
- **Automatic Documentation**: OpenAPI/Swagger generation
- **Async Support**: Native async/await support
- **Data Validation**: Pydantic for request/response validation
- **Standards-based**: OpenAPI, JSON Schema standards

**Why FastAPI for MentorMingle:**
```python
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="MentorMingle API",
    description="A comprehensive mentoring platform",
    version="1.0.0",
)

# Automatic API documentation at /docs
# High performance for real-time features
# Type safety for reliable code
# Easy integration with frontend
```

### **Q37: How does FastAPI handle automatic API documentation?**
**A:** FastAPI generates interactive API documentation automatically:

**Configuration:**
```python
app = FastAPI(
    title="MentorMingle API",
    description="A comprehensive mentoring platform connecting coaches and coachees",
    version="1.0.0",
    docs_url="/docs",        # Swagger UI
    redoc_url="/redoc",      # ReDoc UI
    openapi_url="/openapi.json"
)

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API health check"""
    return {
        "message": "MentorMingle API is running!",
        "version": "1.0.0",
        "status": "healthy"
    }
```

**Features:**
- **Interactive Testing**: Try endpoints directly in browser
- **Schema Validation**: Request/response models displayed
- **Authentication**: JWT token integration in UI
- **Export Options**: OpenAPI JSON/YAML export

### **Q38: What is the difference between FastAPI and other Python frameworks?**
**A:** Comparison with other frameworks:

| **Feature** | **FastAPI** | **Flask** | **Django** | **Bottle** |
|-------------|-------------|-----------|------------|------------|
| Performance | Very High | Medium | Medium | High |
| Type Hints | Native | Manual | Manual | Manual |
| Async Support | Native | Extension | Native (3.1+) | Extension |
| Auto Documentation | Yes | No | No | No |
| Validation | Pydantic | Manual | Forms/Serializers | Manual |
| Learning Curve | Medium | Easy | Hard | Easy |
| Use Case | APIs, Microservices | General Web | Full Stack | Simple APIs |

### **Q39: How does FastAPI handle dependency injection?**
**A:** Dependency injection system:
```python
from fastapi import Depends
from sqlalchemy.orm import Session

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Authentication dependency
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    token = credentials.credentials
    email = verify_token(token)
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

# Using dependencies in endpoints
@app.get("/users/me")
def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user
```

### **Q40: How do you handle async operations in FastAPI?**
**A:** Async programming patterns:
```python
import asyncio
from fastapi import FastAPI
from typing import List

app = FastAPI()

# Async endpoint
@app.get("/async-endpoint")
async def async_endpoint():
    # Non-blocking I/O operation
    await asyncio.sleep(1)
    return {"message": "Async operation completed"}

# Async with database
@app.get("/users", response_model=List[UserResponse])
async def get_users_async(db: Session = Depends(get_db)):
    # If using async database driver
    users = await db.execute(select(User))
    return users.scalars().all()

# Async background tasks
from fastapi import BackgroundTasks

@app.post("/send-notification")
async def send_notification(
    background_tasks: BackgroundTasks,
    user_id: int
):
    background_tasks.add_task(send_email_notification, user_id)
    return {"message": "Notification scheduled"}

async def send_email_notification(user_id: int):
    # Async email sending
    await email_service.send_async(user_id)
```

---

## 🏗️ **PYTHON BACKEND ARCHITECTURE**

### **Q41: Describe the overall architecture of your FastAPI backend.**
**A:** MentorMingle backend architecture:

```
mentormingle-backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app initialization
│   ├── config.py            # Configuration management
│   ├── database.py          # Database connection
│   ├── models.py            # SQLAlchemy models
│   ├── schemas.py           # Pydantic schemas
│   ├── auth.py              # Authentication logic
│   └── routers/             # API route modules
│       ├── __init__.py
│       ├── auth.py          # Authentication routes
│       ├── users.py         # User management
│       ├── sessions.py      # Session management
│       ├── notifications.py # Notification system
│       └── upload.py        # File upload handling
├── tests/                   # Comprehensive test suite
├── alembic/                 # Database migrations
├── uploads/                 # File storage
└── requirements.txt         # Dependencies
```

**Layered Architecture:**
1. **Presentation Layer**: FastAPI routers and endpoints
2. **Business Logic Layer**: Service functions and validation
3. **Data Access Layer**: SQLAlchemy models and database operations
4. **Infrastructure Layer**: Authentication, file storage, external services

### **Q42: How do you organize your code structure and follow separation of concerns?**
**A:** Code organization principles:

**1. Router-based Modularization:**
```python
# app/main.py - Central app configuration
from .routers import auth, users, sessions, notifications, upload

app.include_router(auth.router, tags=["Authentication"])
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(sessions.router, prefix="/sessions", tags=["Sessions"])
app.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
app.include_router(upload.router, tags=["Upload"])
```

**2. Schema Separation:**
```python
# app/schemas.py - Pydantic models for validation
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    confirm_password: str
    first_name: str
    last_name: str
    role: str

class UserResponse(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    role: str
    
    class Config:
        from_attributes = True
```

**3. Business Logic Separation:**
```python
# app/routers/users.py
@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Business logic separated in auth.py dependency"""
    return current_user

@router.put("/me/profile")
def update_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Data validation via Pydantic, DB operations via SQLAlchemy"""
    for field, value in user_update.dict(exclude_unset=True).items():
        setattr(current_user, field, value)
    
    db.commit()
    db.refresh(current_user)
    return current_user
```

### **Q43: How do you handle configuration management in your FastAPI application?**
**A:** Configuration management using Pydantic Settings:
```python
# app/config.py
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Database
    database_url: str = "mysql://user:password@localhost/mentormingle"
    
    # Security
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # CORS
    allowed_origins: List[str] = ["http://localhost:4200"]
    
    # File Upload
    upload_dir: str = "uploads"
    max_file_size: int = 5 * 1024 * 1024  # 5MB
    
    # Email (optional)
    smtp_server: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    
    class Config:
        env_file = ".env"  # Load from .env file
        case_sensitive = False

# Singleton instance
settings = Settings()

# Usage in other modules
from app.config import settings

engine = create_engine(
    settings.database_url,
    echo=True,
    pool_pre_ping=True
)
```

### **Q44: How do you implement logging in your FastAPI application?**
**A:** Logging configuration:
```python
# app/main.py
import logging
from fastapi import FastAPI

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("app.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    logger.info("MentorMingle API starting up...")

# Usage in routers
# app/routers/auth.py
import logging

logger = logging.getLogger(__name__)

@router.post("/register")
async def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    try:
        logger.info(f"Registration attempt for email: {user_data.email}")
        # Registration logic
        logger.info(f"User registered successfully with ID: {db_user.id}")
        return response
    except Exception as e:
        logger.error(f"Registration error: {type(e).__name__}: {str(e)}")
        raise HTTPException(status_code=500, detail="Registration failed")
```

---

## 🔌 **API DESIGN & REST PRINCIPLES**

### **Q45: How do you follow REST principles in your API design?**
**A:** RESTful API design principles:

**1. Resource-based URLs:**
```python
# Good - Resource-based
GET    /users              # Get all users
GET    /users/123          # Get specific user
POST   /users              # Create new user
PUT    /users/123          # Update user
DELETE /users/123          # Delete user

GET    /sessions           # Get all sessions
POST   /sessions           # Create session
GET    /sessions/456       # Get specific session
PUT    /sessions/456       # Update session

# Nested resources
GET    /users/123/sessions      # Get user's sessions
POST   /sessions/456/requests   # Create session request
```

**2. HTTP Methods and Status Codes:**
```python
@router.post("/", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(session_data: SessionCreate, db: Session = Depends(get_db)):
    """Create new session - Returns 201 Created"""
    pass

@router.get("/", response_model=List[SessionResponse])
def get_sessions(db: Session = Depends(get_db)):
    """Get sessions - Returns 200 OK"""
    pass

@router.put("/{session_id}", response_model=SessionResponse)
def update_session(session_id: int, updates: SessionUpdate):
    """Update session - Returns 200 OK"""
    pass

@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int):
    """Delete session - Returns 204 No Content"""
    pass
```

**3. Consistent Response Format:**
```python
# Success responses
{
    "id": 123,
    "title": "Python Basics",
    "description": "Learn Python fundamentals",
    "created_at": "2024-01-15T10:30:00Z"
}

# Error responses
{
    "detail": "Session not found",
    "error_code": "SESSION_NOT_FOUND",
    "timestamp": "2024-01-15T10:30:00Z"
}

# List responses with metadata
{
    "items": [...],
    "total": 50,
    "page": 1,
    "page_size": 10
}
```

### **Q46: How do you handle API versioning?**
**A:** API versioning strategies:
```python
# 1. URL Path Versioning
app.include_router(auth.router, prefix="/v1", tags=["Authentication"])
app.include_router(users.router, prefix="/v1/users", tags=["Users"])

# 2. Header Versioning
from fastapi import Header

@app.get("/users")
def get_users(api_version: str = Header(default="v1")):
    if api_version == "v1":
        return get_users_v1()
    elif api_version == "v2":
        return get_users_v2()

# 3. Query Parameter Versioning
@app.get("/users")
def get_users(version: str = Query(default="v1")):
    if version == "v1":
        return UserResponseV1(...)
    return UserResponseV2(...)
```

### **Q47: How do you implement pagination in your API?**
**A:** Pagination implementation:
```python
from fastapi import Query
from typing import Optional, List

# Pagination parameters
@router.get("/", response_model=List[SessionResponse])
def get_sessions(
    skip: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Number of items per page"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Get total count
    total = db.query(Session).count()
    
    # Get paginated results
    sessions = db.query(Session)\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    # Return with metadata
    return {
        "items": sessions,
        "total": total,
        "page": (skip // limit) + 1,
        "page_size": limit,
        "has_next": (skip + limit) < total,
        "has_prev": skip > 0
    }

# Alternative: Cursor-based pagination for large datasets
@router.get("/sessions")
def get_sessions_cursor(
    cursor: Optional[int] = Query(None, description="Cursor for pagination"),
    limit: int = Query(default=20, ge=1, le=100)
):
    query = db.query(Session)
    
    if cursor:
        query = query.filter(Session.id > cursor)
    
    sessions = query.order_by(Session.id).limit(limit + 1).all()
    
    has_next = len(sessions) > limit
    if has_next:
        sessions = sessions[:-1]
    
    next_cursor = sessions[-1].id if sessions and has_next else None
    
    return {
        "items": sessions,
        "next_cursor": next_cursor,
        "has_next": has_next
    }
```

### **Q48: How do you implement filtering and sorting in your API?**
**A:** Advanced querying features:
```python
from fastapi import Query
from typing import Optional, List
from enum import Enum

class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"

class SessionSortBy(str, Enum):
    CREATED_AT = "created_at"
    TITLE = "title"
    PRICE = "price"
    SCHEDULED_AT = "scheduled_at"

@router.get("/")
def get_sessions(
    # Filtering
    topic: Optional[str] = Query(None, description="Filter by topic"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price"),
    is_online: Optional[bool] = Query(None, description="Online sessions only"),
    status: Optional[SessionStatus] = Query(None, description="Session status"),
    coach_id: Optional[int] = Query(None, description="Filter by coach"),
    
    # Sorting
    sort_by: SessionSortBy = Query(SessionSortBy.CREATED_AT, description="Sort field"),
    sort_order: SortOrder = Query(SortOrder.DESC, description="Sort order"),
    
    # Pagination
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    
    db: Session = Depends(get_db)
):
    # Build query with filters
    query = db.query(SessionModel)
    
    if topic:
        query = query.filter(SessionModel.topic.ilike(f"%{topic}%"))
    
    if min_price is not None:
        query = query.filter(SessionModel.price >= min_price)
    
    if max_price is not None:
        query = query.filter(SessionModel.price <= max_price)
    
    if is_online is not None:
        query = query.filter(SessionModel.is_online == is_online)
    
    if status:
        query = query.filter(SessionModel.status == status)
    
    if coach_id:
        query = query.filter(SessionModel.coach_id == coach_id)
    
    # Apply sorting
    sort_column = getattr(SessionModel, sort_by.value)
    if sort_order == SortOrder.DESC:
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())
    
    # Get total count before pagination
    total = query.count()
    
    # Apply pagination
    sessions = query.offset(skip).limit(limit).all()
    
    return {
        "items": sessions,
        "total": total,
        "filters_applied": {
            "topic": topic,
            "min_price": min_price,
            "max_price": max_price,
            "is_online": is_online,
            "status": status,
            "coach_id": coach_id
        },
        "sort": {
            "by": sort_by,
            "order": sort_order
        }
    }
```

---

## 🗄️ **DATABASE INTEGRATION**

### **Q49: How do you integrate SQLAlchemy with FastAPI?**
**A:** SQLAlchemy integration:
```python
# app/database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import settings

# Database engine
engine = create_engine(
    settings.database_url,
    echo=True,  # SQL logging in development
    pool_pre_ping=True,    # Verify connections
    pool_recycle=300       # Recycle connections every 5 minutes
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# Dependency for database sessions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### **Q50: How do you define database models using SQLAlchemy?**
**A:** Model definition with relationships:
```python
# app/models.py
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

class User(Base):
    __tablename__ = "users"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # User data
    email = Column(String(255), unique=True, index=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    
    # Role and status
    role = Column(Enum(UserRole), nullable=False, default=UserRole.COACHEE)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    created_sessions = relationship("Session", back_populates="coach")
    session_requests = relationship("SessionRequest", back_populates="requester")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")

class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    coach_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Relationships
    coach = relationship("User", back_populates="created_sessions")
    requests = relationship("SessionRequest", back_populates="session", cascade="all, delete-orphan")
```

### **Q51: How do you handle database migrations with Alembic?**
**A:** Alembic migration management:
```python
# alembic/env.py
from app.models import Base
target_metadata = Base.metadata

# Generate migration
# alembic revision --autogenerate -m "Add user profile enhancements"

# Example migration file
"""Add profile enhancements

Revision ID: 8267b39a8087
Revises: previous_revision
Create Date: 2024-01-15 10:30:00.000000
"""

def upgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.add_column('users', sa.Column('bio', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('profile_image_url', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('expertise_areas', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('hourly_rate', sa.DECIMAL(precision=10, scale=2), nullable=True))
    # ### end Alembic commands ###

def downgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_column('users', 'hourly_rate')
    op.drop_column('users', 'expertise_areas')
    op.drop_column('users', 'profile_image_url')
    op.drop_column('users', 'bio')
    # ### end Alembic commands ###

# Commands:
# alembic upgrade head      # Apply all migrations
# alembic downgrade -1      # Rollback one migration
# alembic history           # View migration history
# alembic current           # Current revision
```

### **Q52: How do you handle database transactions and error handling?**
**A:** Transaction management:
```python
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from fastapi import HTTPException

@router.post("/sessions/", response_model=SessionResponse)
def create_session(
    session_data: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        # Start transaction (implicit with session)
        db_session = SessionModel(
            title=session_data.title,
            description=session_data.description,
            coach_id=current_user.id,
            **session_data.dict(exclude={'title', 'description'})
        )
        
        db.add(db_session)
        db.commit()  # Commit transaction
        db.refresh(db_session)  # Refresh to get generated fields
        
        return db_session
        
    except IntegrityError as e:
        # Rollback on constraint violation
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Session creation failed: Constraint violation"
        )
    
    except SQLAlchemyError as e:
        # Rollback on any database error
        db.rollback()
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )
    
    except Exception as e:
        # Rollback on unexpected error
        db.rollback()
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )

# Manual transaction control
@router.post("/complex-operation")
def complex_operation(db: Session = Depends(get_db)):
    try:
        # Multiple related operations
        user = User(...)
        db.add(user)
        db.flush()  # Get user.id without committing
        
        session = SessionModel(coach_id=user.id, ...)
        db.add(session)
        
        notification = Notification(user_id=user.id, ...)
        db.add(notification)
        
        db.commit()  # Commit all or nothing
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Operation failed")
```

---

## 🔐 **AUTHENTICATION & SECURITY**

### **Q53: How do you implement JWT authentication in FastAPI?**
**A:** JWT authentication system:
```python
# app/auth.py
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt

def verify_token(token: str) -> Optional[str]:
    """Verify JWT token and return email"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            return None
        return email
    except JWTError:
        return None

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    token = credentials.credentials
    email = verify_token(token)
    
    if not email:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user
```

### **Q54: How do you implement role-based access control?**
**A:** RBAC implementation:
```python
# Role-based dependencies
def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require admin role"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    return current_user

def require_coach(current_user: User = Depends(get_current_user)) -> User:
    """Require coach role"""
    if current_user.role not in [UserRole.COACH, UserRole.ADMIN]:
        raise HTTPException(
            status_code=403,
            detail="Coach access required"
        )
    return current_user

# Usage in endpoints
@router.get("/admin/users")
def get_all_users_admin(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Admin-only endpoint"""
    users = db.query(User).all()
    return users

@router.post("/sessions")
def create_session(
    session_data: SessionCreate,
    coach: User = Depends(require_coach),
    db: Session = Depends(get_db)
):
    """Coach-only endpoint"""
    session = SessionModel(**session_data.dict(), coach_id=coach.id)
    db.add(session)
    db.commit()
    return session

# Resource-based access control
def require_session_owner(session_id: int, current_user: User, db: Session):
    """Check if user owns the session"""
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.coach_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return session
```

### **Q55: How do you handle password security and validation?**
**A:** Password security implementation:
```python
# Password hashing and verification
from passlib.context import CryptContext
import re

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    """Hash password using bcrypt"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)

# Password validation schema
from pydantic import BaseModel, validator

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    confirm_password: str
    first_name: str
    last_name: str
    role: str
    
    @validator('password')
    def validate_password(cls, v):
        """Password strength validation"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        if not re.search(r"[A-Z]", v):
            raise ValueError('Password must contain at least one uppercase letter')
        
        if not re.search(r"[a-z]", v):
            raise ValueError('Password must contain at least one lowercase letter')
        
        if not re.search(r"\d", v):
            raise ValueError('Password must contain at least one digit')
        
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError('Password must contain at least one special character')
        
        return v
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        """Confirm password matches"""
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v

# Rate limiting for authentication
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/login")
@limiter.limit("5/minute")  # 5 attempts per minute
def login_user(
    request: Request,
    user_credentials: UserLogin,
    db: Session = Depends(get_db)
):
    """Login with rate limiting"""
    user = authenticate_user(db, user_credentials.email, user_credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create access token
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}
```

---

## 📝 **REQUEST/RESPONSE HANDLING**

### **Q56: How do you use Pydantic for request/response validation?**
**A:** Pydantic schema definitions:
```python
# app/schemas.py
from pydantic import BaseModel, EmailStr, validator, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

# Request schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    confirm_password: str
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    role: str = Field(..., regex="^(coach|coachee)$")
    phone: Optional[str] = Field(None, regex=r"^\+?[\d\s\-\(\)]+$")
    location: Optional[str] = Field(None, max_length=255)
    bio: Optional[str] = Field(None, max_length=1000)

class SessionCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    topic: Optional[str] = Field(None, max_length=100)
    max_participants: int = Field(default=1, ge=1, le=50)
    price: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    duration_minutes: int = Field(default=60, ge=15, le=480)
    is_online: bool = Field(default=True)
    location: Optional[str] = Field(None, max_length=255)
    meeting_link: Optional[str] = Field(None, max_length=500)
    scheduled_at: Optional[datetime] = None

# Response schemas
class UserResponse(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    role: str
    phone: Optional[str]
    location: Optional[str]
    bio: Optional[str]
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True  # Allow SQLAlchemy models

class SessionResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    topic: Optional[str]
    coach_id: int
    max_participants: int
    current_participants: int
    price: Optional[Decimal]
    duration_minutes: int
    location: Optional[str]
    is_online: bool
    status: str
    created_at: datetime
    
    # Nested relationship
    coach: UserResponse
    
    class Config:
        from_attributes = True

# Usage in endpoints
@router.post("/", response_model=SessionResponse, status_code=201)
def create_session(
    session_data: SessionCreate,  # Automatic validation
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Pydantic automatically validates request data
    db_session = SessionModel(**session_data.dict(), coach_id=current_user.id)
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    
    # Pydantic automatically serializes response
    return db_session
```

### **Q57: How do you handle file uploads in FastAPI?**
**A:** File upload implementation:
```python
# app/routers/upload.py
from fastapi import APIRouter, File, UploadFile, HTTPException, Depends
from PIL import Image
import os
import uuid
from typing import List

router = APIRouter(prefix="/upload", tags=["upload"])

UPLOAD_DIR = "uploads/profile_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Allowed file types
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

@router.post("/profile-image")
async def upload_profile_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Validate file type
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed types: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    
    # Read file content
    content = await file.read()
    
    # Validate file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    try:
        # Validate image and resize
        image = Image.open(io.BytesIO(content))
        
        # Resize image if too large
        if image.width > 800 or image.height > 800:
            image.thumbnail((800, 800), Image.Resampling.LANCZOS)
        
        # Generate unique filename
        file_extension = file.filename.split('.')[-1].lower()
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Save resized image
        image.save(file_path, quality=85, optimize=True)
        
        # Update user profile
        old_image = current_user.profile_image_url
        current_user.profile_image_url = f"/uploads/profile_images/{unique_filename}"
        db.commit()
        
        # Delete old image file
        if old_image and old_image.startswith("/uploads/"):
            old_file_path = f".{old_image}"
            if os.path.exists(old_file_path):
                os.remove(old_file_path)
        
        return {
            "message": "Profile image uploaded successfully",
            "image_url": current_user.profile_image_url
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image processing failed: {str(e)}")

# Multiple file upload
@router.post("/multiple-files")
async def upload_multiple_files(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user)
):
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Too many files. Maximum: 10")
    
    uploaded_files = []
    
    for file in files:
        # Validate each file
        if file.content_type not in ALLOWED_IMAGE_TYPES:
            continue
        
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            continue
        
        # Process and save file
        unique_filename = f"{uuid.uuid4()}.{file.filename.split('.')[-1]}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        uploaded_files.append({
            "filename": file.filename,
            "url": f"/uploads/profile_images/{unique_filename}"
        })
    
    return {"uploaded_files": uploaded_files}
```

### **Q58: How do you implement proper error handling and status codes?**
**A:** Error handling patterns:
```python
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging

logger = logging.getLogger(__name__)

# Custom exception classes
class UserNotFoundError(Exception):
    def __init__(self, user_id: int):
        self.user_id = user_id
        super().__init__(f"User {user_id} not found")

class SessionFullError(Exception):
    def __init__(self, session_id: int):
        self.session_id = session_id
        super().__init__(f"Session {session_id} is full")

# Exception handlers
@app.exception_handler(UserNotFoundError)
async def user_not_found_handler(request: Request, exc: UserNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc), "error_code": "USER_NOT_FOUND"}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "error_code": "VALIDATION_ERROR"}
    )

# Endpoint with comprehensive error handling
@router.post("/sessions/{session_id}/join")
def join_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        # Get session
        session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        # Check if session is full
        if session.current_participants >= session.max_participants:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session is full"
            )
        
        # Check if user already joined
        existing_request = db.query(SessionRequest).filter(
            SessionRequest.session_id == session_id,
            SessionRequest.requester_id == current_user.id
        ).first()
        
        if existing_request:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Already requested to join this session"
            )
        
        # Create session request
        session_request = SessionRequest(
            session_id=session_id,
            requester_id=current_user.id,
            message="Request to join session"
        )
        
        db.add(session_request)
        db.commit()
        
        logger.info(f"User {current_user.id} requested to join session {session_id}")
        
        return {
            "message": "Session join request created successfully",
            "request_id": session_request.id
        }
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    
    except Exception as e:
        logger.error(f"Unexpected error in join_session: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

# Global error handler
@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        logger.error(f"Unhandled exception: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "error_code": "INTERNAL_ERROR"}
        )
```

---

*This concludes Part 2 covering FastAPI, Python Backend, and API Architecture. The document includes detailed explanations of FastAPI core concepts, database integration, authentication, security, and request/response handling.*

**Total Questions in Part 2: 23 (Q36-Q58)**
**Running Total: 58 Questions**

**Next Parts will cover:**
- Part 3: Database Design, SQLAlchemy & Data Modeling
- Part 4: Testing, Deployment & DevOps
- Part 5: System Architecture & Best Practices