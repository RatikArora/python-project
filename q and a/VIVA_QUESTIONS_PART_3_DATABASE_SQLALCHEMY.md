# 🎯 MentorMingle - Comprehensive Viva Questions & Answers
## Part 3: Database Design, SQLAlchemy & Data Modeling

---

## 📖 **INDEX**
1. [Database Design Principles](#database-design-principles)
2. [SQLAlchemy ORM](#sqlalchemy-orm)
3. [Model Relationships](#model-relationships)
4. [Database Schema](#database-schema)
5. [Query Optimization](#query-optimization)
6. [Database Migrations](#database-migrations)
7. [Data Integrity](#data-integrity)
8. [Performance Tuning](#performance-tuning)
9. [Database Security](#database-security)
10. [Advanced SQLAlchemy](#advanced-sqlalchemy)

---

## 🏗️ **DATABASE DESIGN PRINCIPLES**

### **Q59: How did you design the database schema for MentorMingle?**
**A:** Database design follows relational database principles:

**Core Entities:**
```sql
-- Users (Central entity)
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(255) UNIQUE NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role ENUM('coach', 'coachee', 'admin') NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_email (email),
    INDEX idx_user_role (role)
);

-- Sessions (Core business entity)
CREATE TABLE sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    coach_id INT NOT NULL,
    max_participants INT DEFAULT 1,
    current_participants INT DEFAULT 0,
    price DECIMAL(10,2),
    status ENUM('draft', 'published', 'full', 'cancelled', 'completed'),
    scheduled_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (coach_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_session_coach (coach_id),
    INDEX idx_session_status (status)
);

-- Session Requests (Many-to-Many relationship)
CREATE TABLE session_requests (
    id INT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL,
    requester_id INT NOT NULL,
    status ENUM('pending', 'approved', 'rejected', 'cancelled'),
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (requester_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_request (session_id, requester_id)
);
```

**Design Principles Applied:**
- **Normalization**: 3NF normalization to reduce redundancy
- **Referential Integrity**: Foreign key constraints
- **Indexing Strategy**: Indexes on frequently queried columns
- **Data Types**: Appropriate types for performance and storage
- **Cascading**: Proper cascade rules for data consistency

### **Q60: What normalization level did you achieve and why?**
**A:** Third Normal Form (3NF) implementation:

**1NF (First Normal Form):**
- Atomic values only
- No repeating groups
- Each cell contains single value

**2NF (Second Normal Form):**
- All non-key attributes fully dependent on primary key
- No partial dependencies

**3NF (Third Normal Form):**
- No transitive dependencies
- Non-key attributes depend only on primary key

**Example of Normalization:**
```python
# Before Normalization (Denormalized)
class SessionFlat(Base):
    __tablename__ = "sessions_flat"
    
    id = Column(Integer, primary_key=True)
    title = Column(String(200))
    coach_name = Column(String(200))      # Redundant
    coach_email = Column(String(255))     # Redundant
    coach_bio = Column(Text)              # Redundant
    requester_names = Column(Text)        # Repeating group
    
# After Normalization (3NF)
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    bio = Column(Text)

class Session(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True)
    title = Column(String(200))
    coach_id = Column(Integer, ForeignKey("users.id"))  # Reference only
    
    coach = relationship("User", back_populates="created_sessions")

class SessionRequest(Base):
    __tablename__ = "session_requests"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    requester_id = Column(Integer, ForeignKey("users.id"))  # Separate entity
```

### **Q61: How do you handle many-to-many relationships in your database?**
**A:** Many-to-many relationship implementation:

**Association Table Pattern:**
```python
# Association table for session participants
session_participants = Table(
    'session_participants',
    Base.metadata,
    Column('session_id', Integer, ForeignKey('sessions.id', ondelete='CASCADE'), primary_key=True),
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('joined_at', DateTime, default=func.now()),
    Index('idx_session_participants_session', 'session_id'),
    Index('idx_session_participants_user', 'user_id')
)

# Models with many-to-many relationship
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    
    # Many-to-many with sessions
    enrolled_sessions = relationship(
        "Session", 
        secondary=session_participants, 
        back_populates="participants"
    )

class Session(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True)
    
    # Many-to-many with users
    participants = relationship(
        "User", 
        secondary=session_participants, 
        back_populates="enrolled_sessions"
    )

# Usage in code
def add_participant_to_session(session_id: int, user_id: int, db: Session):
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    user = db.query(User).filter(User.id == user_id).first()
    
    if session and user:
        session.participants.append(user)
        session.current_participants += 1
        db.commit()
```

### **Q62: How do you ensure data integrity in your database design?**
**A:** Data integrity mechanisms:

**1. Entity Integrity (Primary Keys):**
```python
class User(Base):
    id = Column(Integer, primary_key=True, autoincrement=True)  # Unique identifier

class Session(Base):
    id = Column(Integer, primary_key=True, autoincrement=True)
```

**2. Referential Integrity (Foreign Keys):**
```python
class Session(Base):
    coach_id = Column(
        Integer, 
        ForeignKey("users.id", ondelete="CASCADE"),  # Cascade delete
        nullable=False  # Cannot be null
    )

class SessionRequest(Base):
    session_id = Column(
        Integer, 
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False
    )
    requester_id = Column(
        Integer, 
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
```

**3. Domain Integrity (Constraints):**
```python
class User(Base):
    email = Column(String(255), unique=True, nullable=False)  # Unique constraint
    role = Column(Enum(UserRole), nullable=False, default=UserRole.COACHEE)  # Enum constraint
    is_active = Column(Boolean, default=True)  # Boolean constraint

class Session(Base):
    max_participants = Column(Integer, CheckConstraint('max_participants > 0'))  # Check constraint
    price = Column(DECIMAL(10, 2), CheckConstraint('price >= 0'))  # Non-negative price
```

**4. Business Rule Integrity:**
```python
# Custom validators in SQLAlchemy
from sqlalchemy.orm import validates

class Session(Base):
    @validates('current_participants')
    def validate_participants(self, key, value):
        if hasattr(self, 'max_participants') and value > self.max_participants:
            raise ValueError("Current participants cannot exceed maximum")
        return value
    
    @validates('scheduled_at')
    def validate_schedule(self, key, value):
        if value and value < datetime.now():
            raise ValueError("Cannot schedule session in the past")
        return value
```

---

## 🔗 **SQLALCHEMY ORM**

### **Q63: How do you configure SQLAlchemy for your FastAPI application?**
**A:** SQLAlchemy configuration setup:
```python
# app/database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from .config import settings

# Database Engine Configuration
engine = create_engine(
    settings.database_url,
    echo=True,                    # SQL logging in development
    echo_pool=False,              # Connection pool logging
    pool_size=10,                 # Connection pool size
    max_overflow=20,              # Additional connections
    pool_pre_ping=True,           # Verify connections before use
    pool_recycle=3600,            # Recycle connections every hour
    poolclass=QueuePool,          # Connection pool type
    connect_args={
        "charset": "utf8mb4",     # MySQL charset
        "connect_timeout": 60,    # Connection timeout
        "read_timeout": 30,       # Read timeout
        "write_timeout": 30       # Write timeout
    }
)

# Session Factory
SessionLocal = sessionmaker(
    autocommit=False,             # Manual transaction control
    autoflush=False,              # Manual flush control
    bind=engine,                  # Bind to engine
    expire_on_commit=False        # Keep objects after commit
)

# Base Model Class
Base = declarative_base()

# Database Session Dependency
def get_db():
    """FastAPI dependency for database sessions"""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

# Initialize Database
def init_db():
    """Create all database tables"""
    Base.metadata.create_all(bind=engine)

# Health Check
def check_db_connection():
    """Check database connectivity"""
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        return True
    except Exception:
        return False
```

### **Q64: How do you define SQLAlchemy models with proper relationships?**
**A:** Model definition with relationships:
```python
# app/models.py
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean, Enum as SQLEnum, Table, Index
from sqlalchemy.orm import relationship, backref
from sqlalchemy.sql import func
from sqlalchemy.dialects.mysql import DECIMAL

# Enums
class UserRole(enum.Enum):
    COACH = "coach"
    COACHEE = "coachee"
    ADMIN = "admin"

class SessionStatus(enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    FULL = "full"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

# Association table for many-to-many
session_participants = Table(
    'session_participants',
    Base.metadata,
    Column('session_id', Integer, ForeignKey('sessions.id', ondelete='CASCADE'), primary_key=True),
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('joined_at', DateTime, default=func.now()),
    Index('idx_session_participants_session', 'session_id'),
    Index('idx_session_participants_user', 'user_id')
)

class User(Base):
    __tablename__ = "users"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # Basic Information
    email = Column(String(255), unique=True, index=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    
    # Role and Status
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.COACHEE)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Profile Information
    bio = Column(Text, nullable=True)
    profile_image_url = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True)
    timezone = Column(String(50), default="UTC")
    
    # Coach-specific fields
    expertise_areas = Column(Text, nullable=True)  # JSON string
    hourly_rate = Column(DECIMAL(10, 2), nullable=True)
    availability_schedule = Column(Text, nullable=True)  # JSON string
    experience_level = Column(String(100), nullable=True)
    
    # Coachee-specific fields
    goals = Column(Text, nullable=True)
    interests = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_login = Column(DateTime, nullable=True)
    
    # One-to-Many Relationships
    created_sessions = relationship(
        "Session", 
        back_populates="coach", 
        foreign_keys="Session.coach_id",
        cascade="all, delete-orphan"
    )
    
    session_requests = relationship(
        "SessionRequest", 
        back_populates="requester", 
        foreign_keys="SessionRequest.requester_id",
        cascade="all, delete-orphan"
    )
    
    notifications = relationship(
        "Notification", 
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    # Many-to-Many Relationship
    enrolled_sessions = relationship(
        "Session", 
        secondary=session_participants, 
        back_populates="participants"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_user_email', 'email'),
        Index('idx_user_role', 'role'),
        Index('idx_user_active', 'is_active'),
        Index('idx_user_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', role='{self.role.value}')>"

class Session(Base):
    __tablename__ = "sessions"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # Basic Information
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    topic = Column(String(100), nullable=True)
    
    # Session Details
    coach_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    max_participants = Column(Integer, default=1)
    current_participants = Column(Integer, default=0)
    
    # Pricing and Duration
    price = Column(DECIMAL(10, 2), nullable=True)
    duration_minutes = Column(Integer, default=60)
    
    # Location and Format
    location = Column(String(255), nullable=True)
    is_online = Column(Boolean, default=True)
    meeting_link = Column(String(500), nullable=True)
    
    # Status and Scheduling
    status = Column(SQLEnum(SessionStatus), default=SessionStatus.DRAFT)
    scheduled_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    coach = relationship(
        "User", 
        back_populates="created_sessions", 
        foreign_keys=[coach_id]
    )
    
    requests = relationship(
        "SessionRequest", 
        back_populates="session", 
        cascade="all, delete-orphan"
    )
    
    participants = relationship(
        "User", 
        secondary=session_participants, 
        back_populates="enrolled_sessions"
    )
    
    # Indexes
    __table_args__ = (
        Index('idx_session_coach', 'coach_id'),
        Index('idx_session_status', 'status'),
        Index('idx_session_scheduled', 'scheduled_at'),
        Index('idx_session_created', 'created_at'),
        Index('idx_session_topic', 'topic'),
    )

class SessionRequest(Base):
    __tablename__ = "session_requests"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    requester_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    message = Column(Text, nullable=True)
    status = Column(SQLEnum(RequestStatus), default=RequestStatus.PENDING)
    
    response_message = Column(Text, nullable=True)
    responded_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    session = relationship("Session", back_populates="requests")
    requester = relationship("User", back_populates="session_requests", foreign_keys=[requester_id])
```

### **Q65: How do you handle database sessions and transactions in SQLAlchemy?**
**A:** Session and transaction management:
```python
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from contextlib import contextmanager

# Basic session usage
def create_user_basic(user_data: dict, db: Session):
    """Basic session usage with manual transaction control"""
    try:
        user = User(**user_data)
        db.add(user)
        db.commit()
        db.refresh(user)  # Reload from database
        return user
    except SQLAlchemyError as e:
        db.rollback()
        raise e

# Context manager for automatic session management
@contextmanager
def get_db_session():
    """Context manager for database sessions"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()

# Usage with context manager
def create_user_with_context(user_data: dict):
    with get_db_session() as db:
        user = User(**user_data)
        db.add(user)
        return user

# Complex transaction with multiple operations
def create_session_with_notification(session_data: dict, db: Session):
    """Complex transaction involving multiple tables"""
    try:
        # Start transaction (implicit)
        
        # Create session
        session = SessionModel(**session_data)
        db.add(session)
        db.flush()  # Get session.id without committing
        
        # Create notification for followers
        followers = db.query(User).filter(
            User.role == UserRole.COACHEE,
            User.is_active == True
        ).all()
        
        notifications = []
        for follower in followers:
            notification = Notification(
                user_id=follower.id,
                type=NotificationType.NEW_SESSION,
                title="New Session Available",
                message=f"New session: {session.title}",
                related_id=session.id
            )
            notifications.append(notification)
        
        db.add_all(notifications)
        
        # Commit all changes
        db.commit()
        db.refresh(session)
        
        return session
        
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"Transaction failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create session")

# Nested transactions using savepoints
def update_user_with_savepoint(user_id: int, updates: dict, db: Session):
    """Using savepoints for nested transactions"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        # Create savepoint
        savepoint = db.begin_nested()
        
        try:
            # Update user
            for key, value in updates.items():
                setattr(user, key, value)
            
            # Additional validation
            if user.email:
                existing = db.query(User).filter(
                    User.email == user.email,
                    User.id != user_id
                ).first()
                if existing:
                    raise ValueError("Email already exists")
            
            savepoint.commit()
            
        except Exception as e:
            savepoint.rollback()
            raise e
        
        db.commit()
        return user
        
    except Exception as e:
        db.rollback()
        raise e

# Bulk operations for performance
def bulk_create_notifications(notifications_data: List[dict], db: Session):
    """Bulk insert for better performance"""
    try:
        # Bulk insert
        db.bulk_insert_mappings(Notification, notifications_data)
        db.commit()
        
    except SQLAlchemyError as e:
        db.rollback()
        raise e

def bulk_update_users(updates: List[dict], db: Session):
    """Bulk update for better performance"""
    try:
        # Bulk update
        db.bulk_update_mappings(User, updates)
        db.commit()
        
    except SQLAlchemyError as e:
        db.rollback()
        raise e
```

---

## 🔍 **QUERY OPTIMIZATION**

### **Q66: How do you optimize database queries in SQLAlchemy?**
**A:** Query optimization techniques:

**1. Eager Loading to Avoid N+1 Queries:**
```python
from sqlalchemy.orm import joinedload, selectinload, subqueryload

# Bad: N+1 Query Problem
def get_sessions_bad(db: Session):
    sessions = db.query(SessionModel).all()
    for session in sessions:
        print(session.coach.first_name)  # Each iteration triggers a query

# Good: Eager Loading with joinedload
def get_sessions_with_coach(db: Session):
    sessions = db.query(SessionModel)\
        .options(joinedload(SessionModel.coach))\
        .all()
    
    for session in sessions:
        print(session.coach.first_name)  # No additional queries

# Different loading strategies
def get_comprehensive_sessions(db: Session):
    sessions = db.query(SessionModel)\
        .options(
            joinedload(SessionModel.coach),           # JOIN for one-to-one
            selectinload(SessionModel.participants),  # SELECT IN for many-to-many
            subqueryload(SessionModel.requests)       # Subquery for one-to-many
        )\
        .all()
    return sessions

# Loading specific fields only
def get_sessions_limited_fields(db: Session):
    sessions = db.query(
        SessionModel.id,
        SessionModel.title,
        SessionModel.price,
        User.first_name.label('coach_name')
    )\
    .join(User, SessionModel.coach_id == User.id)\
    .all()
    return sessions
```

**2. Query Filtering and Indexing:**
```python
# Efficient filtering with indexes
def get_active_coach_sessions(coach_id: int, db: Session):
    return db.query(SessionModel)\
        .filter(
            SessionModel.coach_id == coach_id,      # Indexed column
            SessionModel.status == SessionStatus.PUBLISHED  # Indexed column
        )\
        .order_by(SessionModel.created_at.desc())\ # Indexed column
        .all()

# Range queries with proper indexing
def get_sessions_by_date_range(start_date: datetime, end_date: datetime, db: Session):
    return db.query(SessionModel)\
        .filter(
            SessionModel.scheduled_at >= start_date,
            SessionModel.scheduled_at <= end_date
        )\
        .options(joinedload(SessionModel.coach))\
        .order_by(SessionModel.scheduled_at)\
        .all()

# Complex filtering with proper index usage
def search_sessions(
    topic: str = None,
    min_price: float = None,
    max_price: float = None,
    is_online: bool = None,
    db: Session = None
):
    query = db.query(SessionModel)
    
    if topic:
        # Full-text search or LIKE with index
        query = query.filter(SessionModel.topic.ilike(f"%{topic}%"))
    
    if min_price is not None:
        query = query.filter(SessionModel.price >= min_price)
    
    if max_price is not None:
        query = query.filter(SessionModel.price <= max_price)
    
    if is_online is not None:
        query = query.filter(SessionModel.is_online == is_online)
    
    return query.options(joinedload(SessionModel.coach)).all()
```

**3. Aggregation and Grouping:**
```python
from sqlalchemy import func, case

def get_session_statistics(db: Session):
    """Get aggregated session statistics"""
    stats = db.query(
        func.count(SessionModel.id).label('total_sessions'),
        func.avg(SessionModel.price).label('avg_price'),
        func.max(SessionModel.price).label('max_price'),
        func.min(SessionModel.price).label('min_price'),
        func.sum(
            case(
                [(SessionModel.status == SessionStatus.COMPLETED, 1)],
                else_=0
            )
        ).label('completed_sessions')
    ).first()
    
    return stats

def get_coach_session_counts(db: Session):
    """Get session count per coach"""
    return db.query(
        User.id,
        User.first_name,
        User.last_name,
        func.count(SessionModel.id).label('session_count')
    )\
    .join(SessionModel, User.id == SessionModel.coach_id)\
    .group_by(User.id, User.first_name, User.last_name)\
    .order_by(func.count(SessionModel.id).desc())\
    .all()

def get_monthly_session_stats(year: int, db: Session):
    """Get monthly session statistics"""
    return db.query(
        func.month(SessionModel.created_at).label('month'),
        func.count(SessionModel.id).label('session_count'),
        func.avg(SessionModel.price).label('avg_price')
    )\
    .filter(func.year(SessionModel.created_at) == year)\
    .group_by(func.month(SessionModel.created_at))\
    .order_by(func.month(SessionModel.created_at))\
    .all()
```

**4. Raw SQL for Complex Queries:**
```python
from sqlalchemy import text

def get_top_coaches_raw_sql(limit: int, db: Session):
    """Use raw SQL for complex queries when needed"""
    sql = text("""
        SELECT 
            u.id,
            u.first_name,
            u.last_name,
            COUNT(s.id) as session_count,
            AVG(s.price) as avg_price,
            AVG(rating.score) as avg_rating
        FROM users u
        JOIN sessions s ON u.id = s.coach_id
        LEFT JOIN session_ratings rating ON s.id = rating.session_id
        WHERE u.role = 'coach' 
        AND s.status = 'completed'
        GROUP BY u.id, u.first_name, u.last_name
        HAVING session_count >= 5
        ORDER BY avg_rating DESC, session_count DESC
        LIMIT :limit
    """)
    
    result = db.execute(sql, {"limit": limit})
    return result.fetchall()

def get_user_activity_summary(user_id: int, db: Session):
    """Complex query with multiple JOINs"""
    sql = text("""
        SELECT 
            u.id,
            u.first_name,
            u.last_name,
            COUNT(DISTINCT CASE WHEN u.role = 'coach' THEN s.id END) as sessions_created,
            COUNT(DISTINCT sr.id) as session_requests,
            COUNT(DISTINCT sp.session_id) as sessions_joined,
            MAX(u.last_login) as last_activity
        FROM users u
        LEFT JOIN sessions s ON u.id = s.coach_id
        LEFT JOIN session_requests sr ON u.id = sr.requester_id
        LEFT JOIN session_participants sp ON u.id = sp.user_id
        WHERE u.id = :user_id
        GROUP BY u.id, u.first_name, u.last_name
    """)
    
    result = db.execute(sql, {"user_id": user_id})
    return result.fetchone()
```

### **Q67: How do you implement database indexing for better performance?**
**A:** Database indexing strategies:

**1. Single Column Indexes:**
```python
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)  # Primary key index
    email = Column(String(255), unique=True, index=True)  # Unique index
    role = Column(Enum(UserRole), index=True)  # Single column index
    is_active = Column(Boolean, index=True)
    created_at = Column(DateTime, default=func.now(), index=True)
    
    # Explicit index definition
    __table_args__ = (
        Index('idx_user_email', 'email'),
        Index('idx_user_role', 'role'),
        Index('idx_user_active', 'is_active'),
        Index('idx_user_created', 'created_at'),
    )
```

**2. Composite Indexes:**
```python
class SessionRequest(Base):
    __tablename__ = "session_requests"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("sessions.id"))
    requester_id = Column(Integer, ForeignKey("users.id"))
    status = Column(Enum(RequestStatus))
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        # Composite indexes for common query patterns
        Index('idx_request_session_status', 'session_id', 'status'),
        Index('idx_request_user_status', 'requester_id', 'status'),
        Index('idx_request_session_created', 'session_id', 'created_at'),
        
        # Unique composite constraint
        UniqueConstraint('session_id', 'requester_id', name='unique_session_request'),
    )

class Session(Base):
    __tablename__ = "sessions"
    
    __table_args__ = (
        # Covering index (includes additional columns)
        Index('idx_session_coach_status_created', 'coach_id', 'status', 'created_at'),
        Index('idx_session_topic_price', 'topic', 'price'),
        Index('idx_session_online_scheduled', 'is_online', 'scheduled_at'),
    )
```

**3. Partial Indexes (PostgreSQL specific):**
```python
# For PostgreSQL databases
class User(Base):
    __tablename__ = "users"
    
    __table_args__ = (
        # Partial index - only index active users
        Index(
            'idx_active_users_email', 
            'email', 
            postgresql_where=Column('is_active') == True
        ),
        
        # Index only coaches
        Index(
            'idx_coaches_created', 
            'created_at',
            postgresql_where=Column('role') == 'coach'
        ),
    )
```

**4. Full-Text Search Indexes:**
```python
# MySQL Full-Text Search
class Session(Base):
    __tablename__ = "sessions"
    
    title = Column(String(200))
    description = Column(Text)
    
    __table_args__ = (
        # Full-text index for search
        Index(
            'idx_session_fulltext', 
            'title', 'description',
            mysql_prefix='FULLTEXT'
        ),
    )

# Usage in queries
def search_sessions_fulltext(search_term: str, db: Session):
    from sqlalchemy import func
    
    return db.query(SessionModel)\
        .filter(
            func.match(SessionModel.title, SessionModel.description)
            .against(search_term, mysql_boolean_mode=True)
        )\
        .all()
```

**5. Index Monitoring and Analysis:**
```python
def analyze_query_performance(db: Session):
    """Analyze slow queries and missing indexes"""
    
    # Get slow queries (MySQL)
    slow_queries = db.execute(text("""
        SELECT 
            query_time,
            lock_time,
            rows_sent,
            rows_examined,
            sql_text
        FROM mysql.slow_log 
        WHERE start_time > DATE_SUB(NOW(), INTERVAL 1 DAY)
        ORDER BY query_time DESC
        LIMIT 10
    """))
    
    return slow_queries.fetchall()

def get_index_usage_stats(db: Session):
    """Get index usage statistics"""
    
    stats = db.execute(text("""
        SELECT 
            TABLE_NAME,
            INDEX_NAME,
            SEQ_IN_INDEX,
            COLUMN_NAME,
            CARDINALITY
        FROM INFORMATION_SCHEMA.STATISTICS 
        WHERE TABLE_SCHEMA = DATABASE()
        ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX
    """))
    
    return stats.fetchall()
```

---

## 🔄 **DATABASE MIGRATIONS**

### **Q68: How do you handle database migrations with Alembic?**
**A:** Alembic migration management:

**1. Alembic Configuration:**
```python
# alembic.ini
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os

sqlalchemy.url = mysql://user:password@localhost/mentormingle

[post_write_hooks]
hooks = black
black.type = console_scripts
black.entrypoint = black
black.options = -l 79 REVISION_SCRIPT_FILENAME

# alembic/env.py
from app.models import Base
from app.config import settings

target_metadata = Base.metadata

def get_url():
    return settings.database_url

def run_migrations_online():
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()
    
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True
        )

        with context.begin_transaction():
            context.run_migrations()
```

**2. Creating Migrations:**
```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "Add user profile enhancements"

# Create empty migration for custom changes
alembic revision -m "Add custom indexes"

# Generate migration with specific message
alembic revision --autogenerate -m "Add session participants table"
```

**3. Migration File Examples:**
```python
# alembic/versions/001_add_profile_enhancements.py
"""Add user profile enhancements

Revision ID: 8267b39a8087
Revises: previous_revision
Create Date: 2024-01-15 10:30:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers
revision = '8267b39a8087'
down_revision = 'previous_revision'
branch_labels = None
depends_on = None

def upgrade() -> None:
    """Add new columns to users table"""
    # Add new columns
    op.add_column('users', sa.Column('bio', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('profile_image_url', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('expertise_areas', sa.Text(), nullable=True))
    op.add_column('users', sa.Column('hourly_rate', sa.DECIMAL(precision=10, scale=2), nullable=True))
    op.add_column('users', sa.Column('availability_schedule', sa.Text(), nullable=True))
    
    # Add indexes
    op.create_index('idx_user_hourly_rate', 'users', ['hourly_rate'])
    
    # Add check constraints
    op.create_check_constraint(
        'chk_hourly_rate_positive',
        'users',
        'hourly_rate >= 0'
    )

def downgrade() -> None:
    """Remove profile enhancements"""
    # Drop constraints
    op.drop_constraint('chk_hourly_rate_positive', 'users', type_='check')
    
    # Drop indexes
    op.drop_index('idx_user_hourly_rate', table_name='users')
    
    # Drop columns
    op.drop_column('users', 'availability_schedule')
    op.drop_column('users', 'hourly_rate')
    op.drop_column('users', 'expertise_areas')
    op.drop_column('users', 'profile_image_url')
    op.drop_column('users', 'bio')
```

**4. Data Migration Examples:**
```python
# Migration with data transformation
def upgrade() -> None:
    # Create new table
    op.create_table(
        'user_preferences',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id')),
        sa.Column('email_notifications', sa.Boolean, default=True),
        sa.Column('sms_notifications', sa.Boolean, default=False),
    )
    
    # Migrate existing data
    connection = op.get_bind()
    
    # Get all users
    users = connection.execute(
        sa.text("SELECT id FROM users WHERE is_active = 1")
    ).fetchall()
    
    # Create default preferences for each user
    for user in users:
        connection.execute(
            sa.text("""
                INSERT INTO user_preferences (user_id, email_notifications, sms_notifications)
                VALUES (:user_id, 1, 0)
            """),
            {"user_id": user.id}
        )

def downgrade() -> None:
    op.drop_table('user_preferences')
```

**5. Migration Commands:**
```python
# Migration management script
# migrate.py
import subprocess
import sys
from app.config import settings

def upgrade_database():
    """Upgrade database to latest migration"""
    try:
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            check=True
        )
        print("Database upgraded successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Migration failed: {e.stderr}")
        return False

def downgrade_database(steps: int = 1):
    """Downgrade database by specified steps"""
    try:
        result = subprocess.run(
            ["alembic", "downgrade", f"-{steps}"],
            capture_output=True,
            text=True,
            check=True
        )
        print(f"Database downgraded by {steps} steps")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Downgrade failed: {e.stderr}")
        return False

def get_migration_history():
    """Get migration history"""
    try:
        result = subprocess.run(
            ["alembic", "history", "--verbose"],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        return f"Error: {e.stderr}"

def get_current_revision():
    """Get current database revision"""
    try:
        result = subprocess.run(
            ["alembic", "current"],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return f"Error: {e.stderr}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python migrate.py [upgrade|downgrade|history|current]")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "upgrade":
        upgrade_database()
    elif command == "downgrade":
        steps = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        downgrade_database(steps)
    elif command == "history":
        print(get_migration_history())
    elif command == "current":
        print(get_current_revision())
    else:
        print("Unknown command")
```

---

## 🛡️ **DATA INTEGRITY**

### **Q69: How do you ensure data consistency and integrity in your database?**
**A:** Data integrity implementation:

**1. Constraint-based Integrity:**
```python
from sqlalchemy import CheckConstraint, UniqueConstraint, ForeignKeyConstraint

class User(Base):
    __tablename__ = "users"
    
    email = Column(String(255), nullable=False)
    hourly_rate = Column(DECIMAL(10, 2))
    role = Column(Enum(UserRole), nullable=False)
    
    __table_args__ = (
        # Unique constraints
        UniqueConstraint('email', name='uq_user_email'),
        
        # Check constraints
        CheckConstraint('hourly_rate >= 0', name='chk_positive_rate'),
        CheckConstraint('hourly_rate <= 1000', name='chk_max_rate'),
        CheckConstraint("email LIKE '%@%.%'", name='chk_valid_email'),
        
        # Complex check constraint
        CheckConstraint(
            "role != 'coach' OR hourly_rate IS NOT NULL",
            name='chk_coach_has_rate'
        ),
    )

class Session(Base):
    __tablename__ = "sessions"
    
    max_participants = Column(Integer, nullable=False)
    current_participants = Column(Integer, default=0)
    price = Column(DECIMAL(10, 2))
    scheduled_at = Column(DateTime)
    
    __table_args__ = (
        CheckConstraint('max_participants > 0', name='chk_max_participants_positive'),
        CheckConstraint('current_participants >= 0', name='chk_current_participants_non_negative'),
        CheckConstraint('current_participants <= max_participants', name='chk_participants_limit'),
        CheckConstraint('price >= 0', name='chk_price_non_negative'),
        CheckConstraint('scheduled_at > NOW()', name='chk_future_schedule'),
    )
```

**2. Business Logic Validation:**
```python
from sqlalchemy.orm import validates
from sqlalchemy.ext.hybrid import hybrid_property

class User(Base):
    @validates('email')
    def validate_email(self, key, email):
        """Validate email format"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            raise ValueError("Invalid email format")
        return email.lower()
    
    @validates('hourly_rate')
    def validate_hourly_rate(self, key, rate):
        """Validate hourly rate for coaches"""
        if self.role == UserRole.COACH and (rate is None or rate <= 0):
            raise ValueError("Coaches must have a positive hourly rate")
        if rate is not None and rate > 1000:
            raise ValueError("Hourly rate cannot exceed $1000")
        return rate
    
    @validates('phone')
    def validate_phone(self, key, phone):
        """Validate phone number format"""
        if phone:
            import re
            pattern = r'^\+?[\d\s\-\(\)]+$'
            if not re.match(pattern, phone):
                raise ValueError("Invalid phone number format")
        return phone

class Session(Base):
    @validates('current_participants')
    def validate_participants(self, key, value):
        """Ensure participants don't exceed maximum"""
        if hasattr(self, 'max_participants') and value > self.max_participants:
            raise ValueError("Current participants cannot exceed maximum")
        return value
    
    @validates('scheduled_at')
    def validate_schedule(self, key, value):
        """Ensure session is scheduled in the future"""
        from datetime import datetime
        if value and value <= datetime.now():
            raise ValueError("Session must be scheduled in the future")
        return value
    
    @hybrid_property
    def is_full(self):
        """Check if session is at capacity"""
        return self.current_participants >= self.max_participants
```

**3. Transaction-level Integrity:**
```python
from sqlalchemy.exc import IntegrityError
from sqlalchemy import event

def ensure_session_capacity(session_id: int, user_id: int, db: Session):
    """Ensure session capacity with proper locking"""
    try:
        # Use SELECT FOR UPDATE to prevent race conditions
        session = db.query(SessionModel)\
            .filter(SessionModel.id == session_id)\
            .with_for_update()\
            .first()
        
        if not session:
            raise ValueError("Session not found")
        
        if session.current_participants >= session.max_participants:
            raise ValueError("Session is full")
        
        # Check for existing request
        existing = db.query(SessionRequest).filter(
            SessionRequest.session_id == session_id,
            SessionRequest.requester_id == user_id
        ).first()
        
        if existing:
            raise ValueError("Request already exists")
        
        # Create request
        request = SessionRequest(
            session_id=session_id,
            requester_id=user_id,
            status=RequestStatus.PENDING
        )
        
        db.add(request)
        db.commit()
        
        return request
        
    except IntegrityError as e:
        db.rollback()
        if "Duplicate entry" in str(e):
            raise ValueError("Request already exists")
        raise ValueError("Database constraint violation")

# Event listeners for automatic validation
@event.listens_for(Session, 'before_insert')
@event.listens_for(Session, 'before_update')
def validate_session_data(mapper, connection, target):
    """Validate session data before database operations"""
    if target.max_participants <= 0:
        raise ValueError("Maximum participants must be positive")
    
    if target.current_participants > target.max_participants:
        raise ValueError("Current participants exceed maximum")
    
    if target.price is not None and target.price < 0:
        raise ValueError("Price cannot be negative")
```

**4. Cascading and Referential Integrity:**
```python
class User(Base):
    # Cascade delete for dependent records
    created_sessions = relationship(
        "Session", 
        back_populates="coach",
        cascade="all, delete-orphan"  # Delete sessions when user is deleted
    )
    
    notifications = relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan"  # Delete notifications when user is deleted
    )

class Session(Base):
    # Foreign key with cascade
    coach_id = Column(
        Integer, 
        ForeignKey("users.id", ondelete="CASCADE"),  # Database-level cascade
        nullable=False
    )
    
    # Dependent relationships
    requests = relationship(
        "SessionRequest",
        back_populates="session",
        cascade="all, delete-orphan"  # Delete requests when session is deleted
    )

# Soft delete implementation
class SoftDeleteMixin:
    """Mixin for soft delete functionality"""
    deleted_at = Column(DateTime, nullable=True)
    
    @hybrid_property
    def is_deleted(self):
        return self.deleted_at is not None
    
    def soft_delete(self):
        self.deleted_at = datetime.utcnow()
    
    def restore(self):
        self.deleted_at = None

class User(Base, SoftDeleteMixin):
    # Model with soft delete capability
    pass

# Query filter for soft-deleted records
def active_users_only(query):
    """Filter out soft-deleted users"""
    return query.filter(User.deleted_at.is_(None))
```

---

*This concludes Part 3 covering Database Design, SQLAlchemy, and Data Modeling. The document includes comprehensive coverage of database principles, ORM usage, query optimization, and data integrity.*

**Total Questions in Part 3: 14 (Q59-Q72)**
**Running Total: 72 Questions**

**Next Parts will cover:**
- Part 4: Testing, Error Handling & Debugging
- Part 5: Security, Authentication & Authorization
- Part 6: System Design & Architecture Patterns