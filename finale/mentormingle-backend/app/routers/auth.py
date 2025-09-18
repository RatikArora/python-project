
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import timedelta, datetime
import logging

from ..database import get_db
from ..schemas import UserCreate, UserResponse, UserLogin, Token
from ..models import User, UserRole
from ..auth import get_password_hash, authenticate_user, create_access_token
from ..config import settings

# Configure logging
logger = logging.getLogger(__name__)

router = APIRouter()
@router.post("/register", response_model=dict, status_code=status.HTTP_201_CREATED)
async def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user (coach or coachee)
    
    - **email**: Valid email address
    - **password**: Minimum 8 characters
    - **confirm_password**: Must match password
    - **role**: Either 'coach' or 'coachee'
    - **first_name, last_name**: Required personal information
    """
    try:
        logger.info(f"Registration attempt for email: {user_data.email}")
        
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Password validation is handled by Pydantic validator
        # Create new user with validated data
        user_dict = user_data.dict(exclude={'password', 'confirm_password'})
        
        # Convert string role to UserRole enum
        role_mapping = {
            'coach': UserRole.COACH,
            'coachee': UserRole.COACHEE,
            'admin': UserRole.ADMIN
        }
        user_dict['role'] = role_mapping.get(user_dict['role'], UserRole.COACHEE)
        
        db_user = User(
            **user_dict,
            hashed_password=get_password_hash(user_data.password),
            is_active=True,
            is_verified=False  # Email verification can be added later
        )
        
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        logger.info(f"User registered successfully with ID: {db_user.id}")
        
        # Return success response with user data
        return {
            "message": "User registered successfully",
            "user": {
                "id": db_user.id,
                "email": db_user.email,
                "first_name": db_user.first_name,
                "last_name": db_user.last_name,
                "role": db_user.role.value,
                "phone": db_user.phone,
                "location": db_user.location,
                "bio": db_user.bio,
                "timezone": db_user.timezone,
                "profile_image_url": db_user.profile_image_url,
                "availability_schedule": db_user.availability_schedule,
                "expertise_areas": db_user.expertise_areas,
                "hourly_rate": float(db_user.hourly_rate) if db_user.hourly_rate else None,
                "goals": db_user.goals,
                "interests": db_user.interests,
                "experience_level": db_user.experience_level,
                "is_active": db_user.is_active,
                "is_verified": db_user.is_verified,
                "created_at": db_user.created_at.isoformat() if db_user.created_at else None,
                "updated_at": db_user.updated_at.isoformat() if db_user.updated_at else None
            }
        }
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        logger.error(f"Registration error: {type(e).__name__}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed. Please try again."
        )
@router.post("/login", response_model=dict)
def login_user(user_credentials: UserLogin, db: Session = Depends(get_db)):
    """
    Authenticate user and return access token
    
    - **email**: Registered email address
    - **password**: User's password
    
    Returns access token and user information
    """
    try:
        logger.info(f"Login attempt for email: {user_credentials.email}")
        
        # Authenticate user
        user = authenticate_user(db, user_credentials.email, user_credentials.password)
        if not user:
            logger.warning(f"Failed login attempt for email: {user_credentials.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Check if user account is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is deactivated",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
        access_token = create_access_token(
            data={"sub": user.email}, expires_delta=access_token_expires
        )
        
        # Update last login timestamp
        user.last_login = datetime.now()
        db.commit()
        
        logger.info(f"Successful login for user ID: {user.id}")
        
        # Return token and user data
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role.value,
                "phone": user.phone,
                "location": user.location,
                "bio": user.bio,
                "timezone": user.timezone,
                "profile_image_url": user.profile_image_url,
                "availability_schedule": user.availability_schedule,
                "expertise_areas": user.expertise_areas,
                "hourly_rate": float(user.hourly_rate) if user.hourly_rate else None,
                "goals": user.goals,
                "interests": user.interests,
                "experience_level": user.experience_level,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "last_login": user.last_login.isoformat() if user.last_login else None,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "updated_at": user.updated_at.isoformat() if user.updated_at else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {type(e).__name__}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed. Please try again."
        )
