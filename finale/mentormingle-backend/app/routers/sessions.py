from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_
from typing import List, Optional
from datetime import datetime, timedelta, timezone
import json

from ..database import get_db
from ..auth import get_current_user
from ..models import User, Session as SessionModel, SessionRequest, UserRole, SessionStatus, RequestStatus, NotificationType
from ..schemas import (
    SessionCreate, SessionUpdate, SessionResponse, 
    SessionRequestCreate, SessionRequestUpdate, SessionRequestResponse
)
from .notifications import create_notification

router = APIRouter()

def parse_availability_schedule(availability_schedule):
    """Helper function to parse availability_schedule JSON string to dict"""
    if availability_schedule and isinstance(availability_schedule, str):
        try:
            return json.loads(availability_schedule)
        except json.JSONDecodeError:
            return None
    return availability_schedule

@router.post("/", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    session_data: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new mentoring session (coaches only)
    """
    # Only coaches can create sessions
    if current_user.role != UserRole.COACH:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only coaches can create sessions"
        )
    
    # Handle datetime - check if it's already a datetime object or string
    if isinstance(session_data.session_date, str):
        try:
            session_datetime = datetime.fromisoformat(session_data.session_date.replace('Z', '+00:00'))
        except ValueError:
            session_datetime = datetime.fromisoformat(session_data.session_date)
            if session_datetime.tzinfo is None:
                session_datetime = session_datetime.replace(tzinfo=timezone.utc)
    else:
        # It's already a datetime object
        session_datetime = session_data.session_date
        if session_datetime.tzinfo is None:
            session_datetime = session_datetime.replace(tzinfo=timezone.utc)
    
    now = datetime.now(timezone.utc)
    if session_datetime <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Session date must be in the future"
        )
    
    # Create new session
    session_dict = session_data.dict()
    # Map session_date to scheduled_at
    session_dict['scheduled_at'] = session_datetime
    session_dict.pop('session_date')
    # Map topic_tags to topic
    if 'topic_tags' in session_dict:
        session_dict['topic'] = session_dict.pop('topic_tags')
    
    db_session = SessionModel(
        **session_dict,
        coach_id=current_user.id,
        status=SessionStatus.PUBLISHED  # Default to PUBLISHED
    )
    
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    
    # Auto-generate meeting link if none was provided
    if not db_session.meeting_link:
        db_session.meeting_link = f"https://meet.google.com/new?session={db_session.id}&coach={current_user.id}"
        db.commit()
        db.refresh(db_session)
    
    # Load session with coach relationship
    session_with_coach = db.query(SessionModel).options(
        joinedload(SessionModel.coach),
        joinedload(SessionModel.participants)
    ).filter(SessionModel.id == db_session.id).first()
    
    # Create manual response with field mapping
    return {
        "id": session_with_coach.id,
        "title": session_with_coach.title,
        "description": session_with_coach.description,
        "session_date": session_with_coach.scheduled_at,
        "duration_minutes": session_with_coach.duration_minutes,
        "max_participants": session_with_coach.max_participants,
        "price": str(session_with_coach.price) if session_with_coach.price else None,
        "topic_tags": session_with_coach.topic,
        "location": session_with_coach.location,
        "meeting_link": session_with_coach.meeting_link,
        "coach_id": session_with_coach.coach_id,
        "current_participants": session_with_coach.current_participants,
        "status": session_with_coach.status.value,
        "coach": {
            "id": session_with_coach.coach.id,
            "email": session_with_coach.coach.email,
            "first_name": session_with_coach.coach.first_name,
            "last_name": session_with_coach.coach.last_name,
            "role": session_with_coach.coach.role.value,
            "phone": session_with_coach.coach.phone,
            "location": session_with_coach.coach.location,
            "bio": session_with_coach.coach.bio,
            "timezone": session_with_coach.coach.timezone,
            "profile_image_url": session_with_coach.coach.profile_image_url,
            "availability_schedule": parse_availability_schedule(session_with_coach.coach.availability_schedule),
            "expertise_areas": session_with_coach.coach.expertise_areas,
            "hourly_rate": str(session_with_coach.coach.hourly_rate) if session_with_coach.coach.hourly_rate else None,
            "goals": session_with_coach.coach.goals,
            "interests": session_with_coach.coach.interests,
            "experience_level": session_with_coach.coach.experience_level,
            "is_active": session_with_coach.coach.is_active,
            "is_verified": session_with_coach.coach.is_verified,
            "created_at": session_with_coach.coach.created_at.isoformat() if session_with_coach.coach.created_at else None,
            "updated_at": session_with_coach.coach.updated_at.isoformat() if session_with_coach.coach.updated_at else None
        },
        "participants": [],  
        "created_at": session_with_coach.created_at,
        "updated_at": session_with_coach.updated_at
    }

@router.get("/")
def get_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[SessionStatus] = None,
    coach_id: Optional[int] = None,
    upcoming_only: Optional[bool] = Query(True),
    db: Session = Depends(get_db)
):
    """
    Get list of sessions with filtering options
    """
    query = db.query(SessionModel).options(
        joinedload(SessionModel.coach),
        joinedload(SessionModel.participants)
    )
    
    # Filter by status
    if status:
        query = query.filter(SessionModel.status == status)
    
    # Filter by coach
    if coach_id:
        query = query.filter(SessionModel.coach_id == coach_id)
    
    # Filter upcoming sessions only
    if upcoming_only:
        query = query.filter(SessionModel.scheduled_at > datetime.now(timezone.utc))
    
    sessions = query.offset(skip).limit(limit).all()
    
    # Format sessions for response
    formatted_sessions = []
    for session in sessions:
        formatted_sessions.append({
            "id": session.id,
            "title": session.title,
            "description": session.description,
            "session_date": session.scheduled_at,
            "duration_minutes": session.duration_minutes,
            "max_participants": session.max_participants,
            "price": str(session.price) if session.price else None,
            "topic_tags": session.topic,
            "location": session.location,
            "meeting_link": session.meeting_link,
            "coach_id": session.coach_id,
            "current_participants": session.current_participants,
            "status": session.status.value,
            "coach": {
                "id": session.coach.id,
                "email": session.coach.email,
                "first_name": session.coach.first_name,
                "last_name": session.coach.last_name,
                "role": session.coach.role.value,
                "expertise_areas": session.coach.expertise_areas,
                "hourly_rate": str(session.coach.hourly_rate) if session.coach.hourly_rate else None,
                "location": session.coach.location,
                "bio": session.coach.bio,
                "profile_image_url": session.coach.profile_image_url,
                "availability_schedule": parse_availability_schedule(session.coach.availability_schedule)
            },
            "participants": [
                {
                    "id": p.id,
                    "first_name": p.first_name,
                    "last_name": p.last_name,
                    "email": p.email
                } for p in session.participants
            ],
            "created_at": session.created_at,
            "updated_at": session.updated_at
        })
    
    return formatted_sessions

@router.get("/my-requests", response_model=List[SessionRequestResponse])
def get_my_session_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all session requests made by the current user (coachees only)
    """
    if current_user.role != UserRole.COACHEE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only coachees can view their requests"
        )
    
    requests = db.query(SessionRequest).options(
        joinedload(SessionRequest.session).joinedload(SessionModel.coach),
        joinedload(SessionRequest.requester)
    ).filter(SessionRequest.requester_id == current_user.id).all()
    
    # Create manual response for each request
    formatted_requests = []
    for request in requests:
        formatted_requests.append({
            "id": request.id,
            "session_id": request.session_id,
            "coachee_id": request.requester_id,
            "coach_id": request.session.coach_id,
            "message": request.message,
            "status": request.status.value,
            "coach_response": request.response_message,
            "requested_at": request.created_at,
            "responded_at": request.responded_at,
            "session": {
                "id": request.session.id,
                "title": request.session.title,
                "description": request.session.description,
                "session_date": request.session.scheduled_at,
                "duration_minutes": request.session.duration_minutes,
                "max_participants": request.session.max_participants,
                "price": str(request.session.price) if request.session.price else None,
                "topic_tags": request.session.topic,
                "location": request.session.location,
                "meeting_link": request.session.meeting_link,
                "coach_id": request.session.coach_id,
                "current_participants": request.session.current_participants,
                "status": request.session.status.value,
                "coach": {
                    "id": request.session.coach.id,
                    "email": request.session.coach.email,
                    "first_name": request.session.coach.first_name,
                    "last_name": request.session.coach.last_name,
                    "role": request.session.coach.role.value,
                    "phone": request.session.coach.phone,
                    "location": request.session.coach.location,
                    "bio": request.session.coach.bio,
                    "timezone": request.session.coach.timezone,
                    "profile_image_url": request.session.coach.profile_image_url,
                    "availability_schedule": parse_availability_schedule(request.session.coach.availability_schedule),
                    "expertise_areas": request.session.coach.expertise_areas,
                    "hourly_rate": str(request.session.coach.hourly_rate) if request.session.coach.hourly_rate else None,
                    "goals": request.session.coach.goals,
                    "interests": request.session.coach.interests,
                    "experience_level": request.session.coach.experience_level,
                    "is_active": request.session.coach.is_active,
                    "is_verified": request.session.coach.is_verified,
                    "last_login": request.session.coach.last_login,
                    "created_at": request.session.coach.created_at,
                    "updated_at": request.session.coach.updated_at
                },
                "participants": [],
                "created_at": request.session.created_at,
                "updated_at": request.session.updated_at
            },
            "coachee": {
                "id": request.requester.id,
                "email": request.requester.email,
                "first_name": request.requester.first_name,
                "last_name": request.requester.last_name,
                "role": request.requester.role.value,
                "phone": request.requester.phone,
                "location": request.requester.location,
                "bio": request.requester.bio,
                "timezone": request.requester.timezone,
                "profile_image_url": request.requester.profile_image_url,
                "availability_schedule": parse_availability_schedule(request.requester.availability_schedule),
                "expertise_areas": request.requester.expertise_areas,
                "hourly_rate": str(request.requester.hourly_rate) if request.requester.hourly_rate else None,
                "goals": request.requester.goals,
                "interests": request.requester.interests,
                "experience_level": request.requester.experience_level,
                "is_active": request.requester.is_active,
                "is_verified": request.requester.is_verified,
                "last_login": request.requester.last_login,
                "created_at": request.requester.created_at,
                "updated_at": request.requester.updated_at
            }
        })
    
    return formatted_requests

@router.get("/{session_id}")
def get_session(session_id: int, db: Session = Depends(get_db)):
    """Get a specific session by ID"""
    session = db.query(Session).filter(Session.id == session_id).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Manual serialization to handle field name differences
    return {
        "id": session.id,
        "title": session.title,
        "description": session.description,
        "session_date": session.scheduled_at.isoformat() if session.scheduled_at else None,
        "duration_minutes": session.duration_minutes,
        "max_participants": session.max_participants,
        "price": str(session.price) if session.price else None,
        "topic_tags": session.topic,  # Map topic to topic_tags
        "location": session.location,
        "meeting_link": session.meeting_link,
        "coach_id": session.coach_id,
        "current_participants": session.current_participants,
        "status": session.status,
        "coach": {
            "id": session.coach.id,
            "email": session.coach.email,
            "first_name": session.coach.first_name,
            "last_name": session.coach.last_name,
            "role": session.coach.role,
            "phone": session.coach.phone,
            "location": session.coach.location,
            "bio": session.coach.bio,
            "timezone": session.coach.timezone,
            "profile_image_url": session.coach.profile_image_url,
            "is_active": session.coach.is_active,
            "is_verified": session.coach.is_verified,
            "last_login": session.coach.last_login.isoformat() if session.coach.last_login else None,
            "expertise_areas": session.coach.expertise_areas,
            "hourly_rate": str(session.coach.hourly_rate) if session.coach.hourly_rate else None,
            "experience_level": session.coach.experience_level,
            "availability_schedule": session.coach.availability_schedule,
            "goals": session.coach.goals,
            "interests": session.coach.interests,
            "created_at": session.coach.created_at.isoformat() if session.coach.created_at else None,
            "updated_at": session.coach.updated_at.isoformat() if session.coach.updated_at else None
        },
        "participants": [
            {
                "id": participant.id,
                "email": participant.email,
                "first_name": participant.first_name,
                "last_name": participant.last_name,
                "role": participant.role,
                "phone": participant.phone,
                "location": participant.location,
                "bio": participant.bio,
                "timezone": participant.timezone,
                "profile_image_url": participant.profile_image_url,
                "is_active": participant.is_active,
                "is_verified": participant.is_verified,
                "last_login": participant.last_login.isoformat() if participant.last_login else None,
                "expertise_areas": participant.expertise_areas,
                "hourly_rate": str(participant.hourly_rate) if participant.hourly_rate else None,
                "experience_level": participant.experience_level,
                "availability_schedule": participant.availability_schedule,
                "goals": participant.goals,
                "interests": participant.interests,
                "created_at": participant.created_at.isoformat() if participant.created_at else None,
                "updated_at": participant.updated_at.isoformat() if participant.updated_at else None
            }
            for participant in session.participants
        ],
        "created_at": session.created_at.isoformat() if session.created_at else None,
        "updated_at": session.updated_at.isoformat() if session.updated_at else None
    }

@router.put("/{session_id}", response_model=SessionResponse)
def update_session(
    session_id: int,
    session_update: SessionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update a session (coach who created it only)
    """
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Only the coach who created the session can update it
    if session.coach_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own sessions"
        )
    
    # Update fields
    update_data = session_update.dict(exclude_unset=True)
    
    # Handle field mapping for database
    if 'session_date' in update_data:
        update_data['scheduled_at'] = update_data.pop('session_date')
    if 'topic_tags' in update_data:
        update_data['topic'] = update_data.pop('topic_tags')
    
    for field, value in update_data.items():
        setattr(session, field, value)
    
    db.commit()
    db.refresh(session)
    
    # Load session with relationships
    updated_session = db.query(SessionModel).options(
        joinedload(SessionModel.coach),
        joinedload(SessionModel.participants)
    ).filter(SessionModel.id == session_id).first()
    
    # Create manual response with proper field mapping and JSON parsing
    return {
        "id": updated_session.id,
        "title": updated_session.title,
        "description": updated_session.description,
        "session_date": updated_session.scheduled_at,  # Map back to session_date
        "duration_minutes": updated_session.duration_minutes,
        "max_participants": updated_session.max_participants,
        "price": str(updated_session.price) if updated_session.price else None,  # Convert to string
        "topic_tags": updated_session.topic,  # Map back to topic_tags
        "location": updated_session.location,
        "meeting_link": updated_session.meeting_link,
        "coach_id": updated_session.coach_id,
        "current_participants": updated_session.current_participants,
        "status": updated_session.status.value,
        "coach": {
            "id": updated_session.coach.id,
            "email": updated_session.coach.email,
            "first_name": updated_session.coach.first_name,
            "last_name": updated_session.coach.last_name,
            "role": updated_session.coach.role.value,
            "phone": updated_session.coach.phone,
            "location": updated_session.coach.location,
            "bio": updated_session.coach.bio,
            "timezone": updated_session.coach.timezone,
            "profile_image_url": updated_session.coach.profile_image_url,
            "availability_schedule": parse_availability_schedule(updated_session.coach.availability_schedule),  # Parse JSON
            "expertise_areas": updated_session.coach.expertise_areas,
            "hourly_rate": str(updated_session.coach.hourly_rate) if updated_session.coach.hourly_rate else None,
            "goals": updated_session.coach.goals,
            "interests": updated_session.coach.interests,
            "experience_level": updated_session.coach.experience_level,
            "is_active": updated_session.coach.is_active,
            "is_verified": updated_session.coach.is_verified,
            "last_login": updated_session.coach.last_login.isoformat() if updated_session.coach.last_login else None,
            "created_at": updated_session.coach.created_at.isoformat() if updated_session.coach.created_at else None,
            "updated_at": updated_session.coach.updated_at.isoformat() if updated_session.coach.updated_at else None
        },
        "participants": [
            {
                "id": p.id,
                "first_name": p.first_name,
                "last_name": p.last_name,
                "email": p.email
            } for p in updated_session.participants
        ],
        "created_at": updated_session.created_at,
        "updated_at": updated_session.updated_at
    }

@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a session (coach who created it only)
    """
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Only the coach who created the session can delete it
    if session.coach_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own sessions"
        )
    
    # Check if session has enrollments
    if session.current_participants > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete session with enrolled participants"
        )
    
    db.delete(session)
    db.commit()

@router.post("/{session_id}/requests", response_model=SessionRequestResponse, status_code=status.HTTP_201_CREATED)
def request_to_join_session(
    session_id: int,
    request_data: SessionRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Request to join a session (coachees only)
    """
    # Only coachees can request to join sessions
    if current_user.role != UserRole.COACHEE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only coachees can request to join sessions"
        )
    
    # Get the session
    session = db.query(SessionModel).options(joinedload(SessionModel.coach)).filter(SessionModel.id == session_id).first()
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
    
    # Check if user already has a pending or approved request
    existing_request = db.query(SessionRequest).filter(
        and_(
            SessionRequest.session_id == session_id,
            SessionRequest.requester_id == current_user.id,  # Use requester_id instead of coachee_id
            SessionRequest.status.in_([RequestStatus.PENDING, RequestStatus.APPROVED])
        )
    ).first()
    
    if existing_request:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have a request for this session"
        )
    
    # Create session request
    session_request = SessionRequest(
        session_id=session_id,
        requester_id=current_user.id,  # Use requester_id instead of coachee_id
        message=request_data.message
    )
    
    db.add(session_request)
    db.commit()
    db.refresh(session_request)
    
    # Create notification for the coach
    create_notification(
        db=db,
        user_id=session.coach_id,
        notification_type=NotificationType.SESSION_REQUEST,
        title="New Session Request",
        message=f"{current_user.first_name} {current_user.last_name} has requested to join your session '{session.title}'",
        related_id=session_request.id
    )
    
    # Create manual response to match schema expectations
    return {
        "id": session_request.id,
        "session_id": session_request.session_id,
        "coachee_id": session_request.requester_id,  # Map requester_id to coachee_id for response
        "coach_id": session.coach_id,
        "message": session_request.message,
        "status": session_request.status.value,
        "coach_response": session_request.response_message,
        "requested_at": session_request.created_at,
        "responded_at": session_request.responded_at,
        "session": {
            "id": session.id,
            "title": session.title,
            "description": session.description,
            "session_date": session.scheduled_at,
            "duration_minutes": session.duration_minutes,
            "max_participants": session.max_participants,
            "price": str(session.price) if session.price else None,
            "topic_tags": session.topic,
            "location": session.location,
            "meeting_link": session.meeting_link,
            "coach_id": session.coach_id,
            "current_participants": session.current_participants,
            "status": session.status.value,
            "coach": {
                "id": session.coach.id,
                "email": session.coach.email,
                "first_name": session.coach.first_name,
                "last_name": session.coach.last_name,
                "role": session.coach.role.value,
                "phone": session.coach.phone,
                "location": session.coach.location,
                "bio": session.coach.bio,
                "timezone": session.coach.timezone,
                "profile_image_url": session.coach.profile_image_url,
                "availability_schedule": parse_availability_schedule(session.coach.availability_schedule),
                "expertise_areas": session.coach.expertise_areas,
                "hourly_rate": str(session.coach.hourly_rate) if session.coach.hourly_rate else None,
                "goals": session.coach.goals,
                "interests": session.coach.interests,
                "experience_level": session.coach.experience_level,
                "is_active": session.coach.is_active,
                "is_verified": session.coach.is_verified,
                "last_login": session.coach.last_login,
                "created_at": session.coach.created_at,
                "updated_at": session.coach.updated_at
            },
            "participants": [],
            "created_at": session.created_at,
            "updated_at": session.updated_at
        },
        "coachee": {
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
            "availability_schedule": parse_availability_schedule(current_user.availability_schedule),
            "expertise_areas": current_user.expertise_areas,
            "hourly_rate": str(current_user.hourly_rate) if current_user.hourly_rate else None,
            "goals": current_user.goals,
            "interests": current_user.interests,
            "experience_level": current_user.experience_level,
            "is_active": current_user.is_active,
            "is_verified": current_user.is_verified,
            "last_login": current_user.last_login,
            "created_at": current_user.created_at,
            "updated_at": current_user.updated_at
        }
    }



@router.get("/{session_id}/requests", response_model=List[SessionRequestResponse])
def get_session_requests(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all requests for a session (coach who created the session only)
    """
    # Get the session
    session = db.query(SessionModel).options(joinedload(SessionModel.coach)).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Only the coach who created the session can view requests
    if session.coach_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view requests for your own sessions"
        )
    
    # Get requests with proper relationships
    requests = db.query(SessionRequest).options(
        joinedload(SessionRequest.session).joinedload(SessionModel.coach),
        joinedload(SessionRequest.requester)  # Use 'requester' instead of 'coachee'
    ).filter(SessionRequest.session_id == session_id).all()
    
    # Create manual response to handle field mapping
    formatted_requests = []
    for request in requests:
        formatted_requests.append({
            "id": request.id,
            "session_id": request.session_id,
            "coachee_id": request.requester_id,  # Map requester_id to coachee_id
            "coach_id": session.coach_id,
            "message": request.message,
            "status": request.status.value,
            "coach_response": request.response_message,  # Map response_message to coach_response
            "requested_at": request.created_at,  # Map created_at to requested_at
            "responded_at": request.responded_at,
            "session": {
                "id": session.id,
                "title": session.title,
                "description": session.description,
                "session_date": session.scheduled_at,
                "duration_minutes": session.duration_minutes,
                "max_participants": session.max_participants,
                "price": str(session.price) if session.price else None,
                "topic_tags": session.topic,
                "location": session.location,
                "meeting_link": session.meeting_link,
                "coach_id": session.coach_id,
                "current_participants": session.current_participants,
                "status": session.status.value,
                "coach": {
                    "id": session.coach.id,
                    "email": session.coach.email,
                    "first_name": session.coach.first_name,
                    "last_name": session.coach.last_name,
                    "role": session.coach.role.value,
                    "phone": session.coach.phone,
                    "location": session.coach.location,
                    "bio": session.coach.bio,
                    "timezone": session.coach.timezone,
                    "profile_image_url": session.coach.profile_image_url,
                    "availability_schedule": parse_availability_schedule(session.coach.availability_schedule),
                    "expertise_areas": session.coach.expertise_areas,
                    "hourly_rate": str(session.coach.hourly_rate) if session.coach.hourly_rate else None,
                    "goals": session.coach.goals,
                    "interests": session.coach.interests,
                    "experience_level": session.coach.experience_level,
                    "is_active": session.coach.is_active,
                    "is_verified": session.coach.is_verified,
                    "last_login": session.coach.last_login,
                    "created_at": session.coach.created_at,
                    "updated_at": session.coach.updated_at
                },
                "participants": [],
                "created_at": session.created_at,
                "updated_at": session.updated_at
            },
            "coachee": {
                "id": request.requester.id,
                "email": request.requester.email,
                "first_name": request.requester.first_name,
                "last_name": request.requester.last_name,
                "role": request.requester.role.value,
                "phone": request.requester.phone,
                "location": request.requester.location,
                "bio": request.requester.bio,
                "timezone": request.requester.timezone,
                "profile_image_url": request.requester.profile_image_url,
                "availability_schedule": parse_availability_schedule(request.requester.availability_schedule),
                "expertise_areas": request.requester.expertise_areas,
                "hourly_rate": str(request.requester.hourly_rate) if request.requester.hourly_rate else None,
                "goals": request.requester.goals,
                "interests": request.requester.interests,
                "experience_level": request.requester.experience_level,
                "is_active": request.requester.is_active,
                "is_verified": request.requester.is_verified,
                "last_login": request.requester.last_login,
                "created_at": request.requester.created_at,
                "updated_at": request.requester.updated_at
            }
        })
    
    return formatted_requests

@router.put("/requests/{request_id}", response_model=SessionRequestResponse)
def respond_to_session_request(
    request_id: int,
    request_update: SessionRequestUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Respond to a session request (approve/reject) - coaches only
    """
    # Get the request with relationships
    session_request = db.query(SessionRequest).options(
        joinedload(SessionRequest.session).joinedload(SessionModel.coach),
        joinedload(SessionRequest.requester)
    ).filter(SessionRequest.id == request_id).first()
    
    if not session_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session request not found"
        )
    
    # Only the coach for this session can respond
    if session_request.session.coach_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only respond to requests for your own sessions"
        )
    
    # Check if request is still pending
    if session_request.status != RequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request has already been responded to"
        )
    
    # Update request
    session_request.status = request_update.status
    session_request.response_message = request_update.coach_response  # Map coach_response to response_message
    session_request.responded_at = datetime.now(timezone.utc)
    
    # Create notification for the requester based on status
    if request_update.status.value == "approved":  # Compare the string value
        session = session_request.session
        
        # Check if session still has space
        if session.current_participants >= session.max_participants:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session is now full"
            )
        
        # Update participant count
        session.current_participants += 1
        
        # Check if session is now full
        if session.current_participants >= session.max_participants:
            session.status = SessionStatus.FULL
        
        # Auto-generate meeting link if none exists
        if not session.meeting_link:
            session.meeting_link = f"https://meet.google.com/new?session={session.id}&coach={session.coach_id}"
        
        notification_message = f"Your request to join '{session.title}' has been approved!"
        if session.meeting_link:
            notification_message += f" Click the link in this notification to join the session."
        
        create_notification(
            db=db,
            user_id=session_request.requester_id,
            notification_type=NotificationType.REQUEST_APPROVED,
            title="Session Request Approved",
            message=notification_message,
            related_id=session_request.id,
            session_link=session.meeting_link
        )
        
    elif request_update.status.value == "rejected":  # Compare the string value
        # Create rejection notification
        create_notification(
            db=db,
            user_id=session_request.requester_id,
            notification_type=NotificationType.REQUEST_REJECTED,
            title="Session Request Rejected",
            message=f"Your request to join '{session_request.session.title}' has been rejected.",
            related_id=session_request.id
        )
    
    db.commit()
    db.refresh(session_request)
    
    # Create manual response
    return {
        "id": session_request.id,
        "session_id": session_request.session_id,
        "coachee_id": session_request.requester_id,
        "coach_id": session_request.session.coach_id,
        "message": session_request.message,
        "status": session_request.status.value,
        "coach_response": session_request.response_message,
        "requested_at": session_request.created_at,
        "responded_at": session_request.responded_at,
        "session": {
            "id": session_request.session.id,
            "title": session_request.session.title,
            "description": session_request.session.description,
            "session_date": session_request.session.scheduled_at,
            "duration_minutes": session_request.session.duration_minutes,
            "max_participants": session_request.session.max_participants,
            "price": str(session_request.session.price) if session_request.session.price else None,
            "topic_tags": session_request.session.topic,
            "location": session_request.session.location,
            "meeting_link": session_request.session.meeting_link,
            "coach_id": session_request.session.coach_id,
            "current_participants": session_request.session.current_participants,
            "status": session_request.session.status.value,
            "coach": {
                "id": session_request.session.coach.id,
                "email": session_request.session.coach.email,
                "first_name": session_request.session.coach.first_name,
                "last_name": session_request.session.coach.last_name,
                "role": session_request.session.coach.role.value,
                "phone": session_request.session.coach.phone,
                "location": session_request.session.coach.location,
                "bio": session_request.session.coach.bio,
                "timezone": session_request.session.coach.timezone,
                "profile_image_url": session_request.session.coach.profile_image_url,
                "availability_schedule": parse_availability_schedule(session_request.session.coach.availability_schedule),
                "expertise_areas": session_request.session.coach.expertise_areas,
                "hourly_rate": str(session_request.session.coach.hourly_rate) if session_request.session.coach.hourly_rate else None,
                "goals": session_request.session.coach.goals,
                "interests": session_request.session.coach.interests,
                "experience_level": session_request.session.coach.experience_level,
                "is_active": session_request.session.coach.is_active,
                "is_verified": session_request.session.coach.is_verified,
                "last_login": session_request.session.coach.last_login,
                "created_at": session_request.session.coach.created_at,
                "updated_at": session_request.session.coach.updated_at
            },
            "participants": [],
            "created_at": session_request.session.created_at,
            "updated_at": session_request.session.updated_at
        },
        "coachee": {
            "id": session_request.requester.id,
            "email": session_request.requester.email,
            "first_name": session_request.requester.first_name,
            "last_name": session_request.requester.last_name,
            "role": session_request.requester.role.value,
            "phone": session_request.requester.phone,
            "location": session_request.requester.location,
            "bio": session_request.requester.bio,
            "timezone": session_request.requester.timezone,
            "profile_image_url": session_request.requester.profile_image_url,
            "availability_schedule": parse_availability_schedule(session_request.requester.availability_schedule),
            "expertise_areas": session_request.requester.expertise_areas,
            "hourly_rate": str(session_request.requester.hourly_rate) if session_request.requester.hourly_rate else None,
            "goals": session_request.requester.goals,
            "interests": session_request.requester.interests,
            "experience_level": session_request.requester.experience_level,
            "is_active": session_request.requester.is_active,
            "is_verified": session_request.requester.is_verified,
            "last_login": session_request.requester.last_login,
            "created_at": session_request.requester.created_at,
            "updated_at": session_request.requester.updated_at
        }
    }
