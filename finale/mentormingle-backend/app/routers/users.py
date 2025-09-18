from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import json

from ..database import get_db
from ..auth import get_current_user
from ..models import User, UserRole, Notification, SessionRequest, Session as SessionModel, SessionStatus
from ..schemas import UserUpdate
from sqlalchemy import desc, func

router = APIRouter()

@router.get("/me") 
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Get current user's profile."""
    # Parse availability_schedule if it's a JSON string
    availability_schedule = current_user.availability_schedule
    if availability_schedule and isinstance(availability_schedule, str):
        try:
            availability_schedule = json.loads(availability_schedule)
        except json.JSONDecodeError:
            availability_schedule = None
    
    return {
        "id": current_user.id,
        "email": current_user.email,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "role": current_user.role.value,
        "phone": current_user.phone,
        "location": current_user.location,
        "bio": current_user.bio,
        "timezone": current_user.timezone,
        "profile_image_url": current_user.profile_image_url,
        "availability_schedule": availability_schedule,
        "expertise_areas": current_user.expertise_areas,
        "hourly_rate": current_user.hourly_rate,
        "goals": current_user.goals,
        "interests": current_user.interests,
        "experience_level": current_user.experience_level,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "updated_at": current_user.updated_at.isoformat() if current_user.updated_at else None,
        "is_active": current_user.is_active
    }

@router.put("/me/profile")  
def update_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user profile (excluding profile image and availability - use separate endpoints for those)."""
    # Update fields
    update_data = user_update.dict(exclude_unset=True)
    
    # Exclude fields that should be updated via separate endpoints
    if "profile_image_url" in update_data:
        del update_data["profile_image_url"]
    
    # Exclude availability_schedule from profile updates to prevent overwrites
    if "availability_schedule" in update_data:
        del update_data["availability_schedule"]
    
    for field, value in update_data.items():
        setattr(current_user, field, value)
    
    db.commit()
    db.refresh(current_user)
    
    # Parse availability_schedule back to dict for response
    availability_schedule = current_user.availability_schedule
    if availability_schedule and isinstance(availability_schedule, str):
        try:
            availability_schedule = json.loads(availability_schedule)
        except json.JSONDecodeError:
            availability_schedule = None
    
    return {
        "id": current_user.id,
        "email": current_user.email,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "role": current_user.role.value,
        "phone": current_user.phone,
        "location": current_user.location,
        "bio": current_user.bio,
        "timezone": current_user.timezone,
        "profile_image_url": current_user.profile_image_url,
        "availability_schedule": availability_schedule,
        "expertise_areas": current_user.expertise_areas,
        "hourly_rate": current_user.hourly_rate,
        "goals": current_user.goals,
        "interests": current_user.interests,
        "experience_level": current_user.experience_level,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "updated_at": current_user.updated_at.isoformat() if current_user.updated_at else None,
        "is_active": current_user.is_active
    }

@router.get("/me/availability")
def get_my_availability(current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.COACH:
        raise HTTPException(status_code=403, detail="Only coaches have availability")
    
    # Parse availability_schedule if it's a JSON string
    availability_schedule = current_user.availability_schedule
    if availability_schedule and isinstance(availability_schedule, str):
        try:
            availability_schedule = json.loads(availability_schedule)
        except json.JSONDecodeError:
            availability_schedule = None
    
    return {
        "availability_schedule": availability_schedule,
        "timezone": current_user.timezone
    }

@router.put("/me/availability")
def update_availability(
    availability: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != UserRole.COACH:
        raise HTTPException(status_code=403, detail="Only coaches can update availability")
    
    current_user.availability_schedule = json.dumps(availability)
    db.commit()
    
    return {"message": "Availability updated successfully"}

@router.get("/coaches")
def get_all_coaches(db: Session = Depends(get_db)):
    """Get all coaches."""
    coaches = db.query(User).filter(User.role == UserRole.COACH).all()
    
    result = []
    for coach in coaches:
        # Parse availability_schedule if it's a JSON string
        availability_schedule = coach.availability_schedule
        if availability_schedule and isinstance(availability_schedule, str):
            try:
                availability_schedule = json.loads(availability_schedule)
            except json.JSONDecodeError:
                availability_schedule = None
        
        result.append({
            "id": coach.id,
            "email": coach.email,
            "first_name": coach.first_name,
            "last_name": coach.last_name,
            "role": coach.role.value,
            "phone": coach.phone,
            "location": coach.location,
            "bio": coach.bio,
            "timezone": coach.timezone,
            "profile_image_url": coach.profile_image_url,
            "availability_schedule": availability_schedule,
            "expertise_areas": coach.expertise_areas,
            "hourly_rate": coach.hourly_rate,
            "goals": coach.goals,
            "interests": coach.interests,
            "experience_level": coach.experience_level,
            "created_at": coach.created_at.isoformat() if coach.created_at else None,
            "updated_at": coach.updated_at.isoformat() if coach.updated_at else None,
            "is_active": coach.is_active
        })
    
    return result

# Simple Admin endpoints
def require_admin(current_user: User = Depends(get_current_user)):
    """Ensure current user is an admin"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

@router.get("/admin/stats")
def get_admin_stats(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get basic admin statistics"""
    
    # User stats
    total_users = db.query(User).count()
    total_coaches = db.query(User).filter(User.role == UserRole.COACH).count()
    total_coachees = db.query(User).filter(User.role == UserRole.COACHEE).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    
    # Session stats
    total_sessions = db.query(SessionModel).count()
    pending_requests = db.query(SessionRequest).filter(
        SessionRequest.status == 'pending'
    ).count()
    
    return {
        "users": {
            "total": total_users,
            "coaches": total_coaches,
            "coachees": total_coachees,
            "active": active_users
        },
        "sessions": {
            "total": total_sessions,
            "pending_requests": pending_requests
        }
    }

@router.get("/admin/users")
def get_all_users_admin(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get all users for admin (simplified)"""
    
    users = db.query(User).order_by(desc(User.created_at)).limit(100).all()
    
    result = []
    for user in users:
        result.append({
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role.value,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "last_login": user.last_login.isoformat() if user.last_login else None
        })
    
    return result

@router.put("/admin/users/{user_id}/toggle")
def toggle_user_status_admin(
    user_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Toggle user active status (admin only)"""
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prevent admin from deactivating themselves
    if user.id == admin_user.id:
        raise HTTPException(status_code=400, detail="Cannot modify your own account")
    
    user.is_active = not user.is_active
    db.commit()
    
    return {
        "message": f"User {'activated' if user.is_active else 'deactivated'} successfully",
        "user_id": user_id,
        "is_active": user.is_active
    }

# Admin Session Management Endpoints
@router.get("/admin/sessions")
def get_all_sessions_admin(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get all sessions for admin management"""
    
    sessions = db.query(SessionModel).order_by(desc(SessionModel.created_at)).limit(100).all()
    
    result = []
    for session in sessions:
        result.append({
            "id": session.id,
            "title": session.title,
            "coach_name": f"{session.coach.first_name} {session.coach.last_name}",
            "status": session.status.value,
            "current_participants": session.current_participants,
            "max_participants": session.max_participants,
            "price": float(session.price) if session.price else None,
            "scheduled_at": session.scheduled_at.isoformat() if session.scheduled_at else None,
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "is_online": session.is_online,
            "location": session.location
        })
    
    return result

@router.put("/admin/sessions/{session_id}/status")
def update_session_status_admin(
    session_id: int,
    status_data: dict,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update session status (admin only)"""
    
    status = status_data.get('status')
    if not status:
        raise HTTPException(status_code=400, detail="Status is required")
    
    # Validate status
    try:
        new_status = SessionStatus(status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
    
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    old_status = session.status.value
    session.status = new_status
    db.commit()
    
    return {
        "message": f"Session status updated from {old_status} to {status}",
        "session_id": session_id,
        "status": status
    }
