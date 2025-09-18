from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Table, Boolean, Enum as SQLEnum, Index
from sqlalchemy.dialects.mysql import DECIMAL
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

Base = declarative_base()

# User roles enum
class UserRole(enum.Enum):
    COACH = "coach"
    COACHEE = "coachee"
    ADMIN = "admin"

# Session status enum
class SessionStatus(enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    FULL = "full"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

# Session request status enum
class RequestStatus(enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"

# Notification type enum
class NotificationType(enum.Enum):
    SESSION_REQUEST = "session_request"
    REQUEST_APPROVED = "request_approved"
    REQUEST_REJECTED = "request_rejected"
    SESSION_REMINDER = "session_reminder"
    SESSION_CANCELLED = "session_cancelled"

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

class User(Base):
    """User model for coaches and coachees"""
    __tablename__ = "users"

    # Basic user information
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    
    # Role and status
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.COACHEE)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Profile information
    bio = Column(Text, nullable=True)
    profile_image_url = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True)
    timezone = Column(String(50), default="UTC")
    
    # Coach-specific fields
    expertise_areas = Column(Text, nullable=True)  # JSON string of expertise areas
    hourly_rate = Column(DECIMAL(10, 2), nullable=True)
    availability_schedule = Column(Text, nullable=True)  # JSON string of availability
    experience_level = Column(String(100), nullable=True)
    
    # Coachee-specific fields
    goals = Column(Text, nullable=True)
    interests = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    created_sessions = relationship("Session", back_populates="coach", foreign_keys="Session.coach_id")
    session_requests = relationship("SessionRequest", back_populates="requester", foreign_keys="SessionRequest.requester_id")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    
    # Many-to-many relationship with sessions through association table
    enrolled_sessions = relationship("Session", secondary=session_participants, back_populates="participants")
    
    # Indexes for better query performance
    __table_args__ = (
        Index('idx_user_email', 'email'),
        Index('idx_user_role', 'role'),
        Index('idx_user_active', 'is_active'),
        Index('idx_user_created', 'created_at'),
    )

    def __repr__(self):
        return f"<User(id={self.id}, name='{self.first_name} {self.last_name}', role='{self.role.value}')>"

class Session(Base):
    """Session model for coaching sessions"""
    __tablename__ = "sessions"

    # Basic session information
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    topic = Column(String(100), nullable=True)
    
    # Session details
    coach_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    max_participants = Column(Integer, default=1)
    current_participants = Column(Integer, default=0)
    
    # Pricing and duration
    price = Column(DECIMAL(10, 2), nullable=True)
    duration_minutes = Column(Integer, default=60)
    
    # Location and format
    location = Column(String(255), nullable=True)
    is_online = Column(Boolean, default=True)
    meeting_link = Column(String(500), nullable=True)
    
    # Status and scheduling
    status = Column(SQLEnum(SessionStatus), default=SessionStatus.DRAFT)
    scheduled_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    coach = relationship("User", back_populates="created_sessions", foreign_keys=[coach_id])
    requests = relationship("SessionRequest", back_populates="session", cascade="all, delete-orphan")
    
    # Many-to-many relationship with users through association table
    participants = relationship("User", secondary=session_participants, back_populates="enrolled_sessions")
    
    # Indexes for better query performance
    __table_args__ = (
        Index('idx_session_coach', 'coach_id'),
        Index('idx_session_status', 'status'),
        Index('idx_session_scheduled', 'scheduled_at'),
        Index('idx_session_created', 'created_at'),
        Index('idx_session_topic', 'topic'),
    )

    def __repr__(self):
        return f"<Session(id={self.id}, title='{self.title}', status='{self.status.value}')>"

class SessionRequest(Base):
    """Session request model for joining sessions"""
    __tablename__ = "session_requests"

    # Basic request information
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    requester_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Request details
    message = Column(Text, nullable=True)
    status = Column(SQLEnum(RequestStatus), default=RequestStatus.PENDING)
    
    # Response details
    response_message = Column(Text, nullable=True)
    responded_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    session = relationship("Session", back_populates="requests")
    requester = relationship("User", back_populates="session_requests", foreign_keys=[requester_id])
    
    # Indexes for better query performance
    __table_args__ = (
        Index('idx_request_session', 'session_id'),
        Index('idx_request_requester', 'requester_id'),
        Index('idx_request_status', 'status'),
        Index('idx_request_created', 'created_at'),
    )

    def __repr__(self):
        return f"<SessionRequest(id={self.id}, session_id={self.session_id}, status='{self.status.value}')>"

class Notification(Base):
    """Notification model for user notifications"""
    __tablename__ = "notifications"

    # Basic notification information
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Notification content
    type = Column(SQLEnum(NotificationType), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    
    # Notification metadata
    is_read = Column(Boolean, default=False)
    related_id = Column(Integer, nullable=True)  # ID of related object (session, request, etc.)
    session_link = Column(String(500), nullable=True)  # Optional session/meeting link
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    read_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="notifications")
    
    # Indexes for better query performance
    __table_args__ = (
        Index('idx_notification_user', 'user_id'),
        Index('idx_notification_read', 'is_read'),
        Index('idx_notification_type', 'type'),
        Index('idx_notification_created', 'created_at'),
    )

    def __repr__(self):
        return f"<Notification(id={self.id}, type='{self.type.value}', is_read={self.is_read})>"