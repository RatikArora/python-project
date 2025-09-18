# MentorMingle API Schemas
# This module defines Pydantic models for request/response validation
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
from enum import Enum


# Enums for schema validation
class UserRoleSchema(str, Enum):
    COACH = "coach"
    COACHEE = "coachee"


class SessionStatusSchema(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    FULL = "full"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class RequestStatusSchema(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


# Base User Schemas
class UserBase(BaseModel):
    """Base user schema with common fields"""
    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    role: UserRoleSchema
    phone: Optional[str] = Field(None, max_length=20)
    location: Optional[str] = Field(None, max_length=255)
    bio: Optional[str] = None
    timezone: str = Field(default="UTC", max_length=50)

class UserCreate(UserBase):
    """Schema for user registration"""
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    
    # Coach-specific fields
    expertise_areas: Optional[str] = None
    hourly_rate: Optional[Decimal] = Field(None, ge=0, le=9999.99)
    experience_level: Optional[str] = Field(None, max_length=100)
    availability_schedule: Optional[Dict[str, Any]] = None
    
    # Coachee-specific fields
    goals: Optional[str] = None
    interests: Optional[str] = None
    
    # Optional profile fields
    profile_image_url: Optional[str] = Field(None, max_length=500)
    
    @validator('confirm_password')
    def passwords_match(cls, v, values, **kwargs):
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v
    
    @validator('hourly_rate')
    def validate_coach_hourly_rate(cls, v, values, **kwargs):
        if values.get('role') == UserRoleSchema.COACH and v is not None and v <= 0:
            raise ValueError('Hourly rate must be positive for coaches')
        return v

class UserUpdate(BaseModel):
    """Schema for updating user profile"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    location: Optional[str] = Field(None, max_length=255)
    bio: Optional[str] = None
    timezone: Optional[str] = Field(None, max_length=50)
    
    # Coach-specific fields
    expertise_areas: Optional[str] = None
    hourly_rate: Optional[Decimal] = Field(None, ge=0, le=9999.99)
    experience_level: Optional[str] = Field(None, max_length=100)
    availability_schedule: Optional[Dict[str, Any]] = None
    
    # Coachee-specific fields
    goals: Optional[str] = None
    interests: Optional[str] = None
    
    # Profile image is handled separately via upload endpoint
    profile_image_url: Optional[str] = Field(None, max_length=500)

class UserResponse(UserBase):
    """Schema for user data in API responses"""
    id: int
    profile_image_url: Optional[str] = None
    
    # Account status
    is_active: bool = True
    is_verified: bool = False
    last_login: Optional[datetime] = None
    
    # Coach-specific fields
    expertise_areas: Optional[str] = None
    hourly_rate: Optional[Decimal] = None
    experience_level: Optional[str] = None
    availability_schedule: Optional[Dict[str, Any]] = None
    
    # Coachee-specific fields
    goals: Optional[str] = None
    interests: Optional[str] = None
    
    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Authentication Schemas
class UserLogin(BaseModel):
    """Schema for user login request"""
    email: EmailStr
    password: str = Field(..., min_length=1)


class Token(BaseModel):
    """Schema for authentication token response"""
    access_token: str
    token_type: str
    user: UserResponse

# Session Schemas
class SessionBase(BaseModel):
    """Base session schema with common fields"""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    session_date: datetime
    duration_minutes: int = Field(default=60, ge=15, le=480)  # 15 minutes to 8 hours
    max_participants: int = Field(default=1, ge=1, le=50)
    price: Optional[Decimal] = Field(None, ge=0, le=9999.99)
    topic_tags: Optional[str] = None
    location: Optional[str] = Field(None, max_length=500)
    meeting_link: Optional[str] = Field(None, max_length=500)


class SessionCreate(SessionBase):
    """Schema for creating a new session"""
    pass


class SessionUpdate(BaseModel):
    """Schema for updating an existing session"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    session_date: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=15, le=480)
    max_participants: Optional[int] = Field(None, ge=1, le=50)
    price: Optional[Decimal] = Field(None, ge=0, le=9999.99)
    topic_tags: Optional[str] = None
    location: Optional[str] = Field(None, max_length=500)
    meeting_link: Optional[str] = Field(None, max_length=500)
    status: Optional[SessionStatusSchema] = None


class SessionResponse(BaseModel):
    """Schema for session data in API responses"""
    id: int
    title: str
    description: Optional[str] = None
    session_date: datetime  # This will be mapped from scheduled_at
    duration_minutes: int = 60
    max_participants: int = 1
    price: Optional[str] = None  # Convert Decimal to string for JSON
    topic_tags: Optional[str] = None  # This will be mapped from topic
    location: Optional[str] = None
    meeting_link: Optional[str] = None
    coach_id: int
    current_participants: int = 0
    status: SessionStatusSchema
    coach: UserResponse
    participants: List[UserResponse] = []
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
    
    class Config:
        from_attributes = True


# Session Request Schemas
class SessionRequestCreate(BaseModel):
    """Schema for creating a session join request"""
    message: Optional[str] = Field(None, max_length=1000)


class SessionRequestUpdate(BaseModel):
    """Schema for updating a session request (coach response)"""
    status: RequestStatusSchema
    coach_response: Optional[str] = Field(None, max_length=1000)


class SessionRequestResponse(BaseModel):
    """Schema for session request data in API responses"""
    id: int
    session_id: int
    coachee_id: int
    coach_id: int
    message: Optional[str] = None
    status: RequestStatusSchema
    coach_response: Optional[str] = None
    requested_at: datetime
    responded_at: Optional[datetime] = None
    
    # Related objects
    session: SessionResponse
    coachee: UserResponse
    
    class Config:
        from_attributes = True


# Notification type enum
class NotificationTypeSchema(str, Enum):
    SESSION_REQUEST = "session_request"
    REQUEST_APPROVED = "request_approved"
    REQUEST_REJECTED = "request_rejected"
    SESSION_REMINDER = "session_reminder"
    SESSION_CANCELLED = "session_cancelled"


# Notification Schemas
class NotificationResponse(BaseModel):
    """Schema for notification data in API responses"""
    id: int
    type: NotificationTypeSchema
    title: str
    message: str
    is_read: bool = False
    related_id: Optional[int] = None
    session_link: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True
