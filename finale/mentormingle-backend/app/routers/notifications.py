from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional
from datetime import datetime, timezone

from ..database import get_db
from ..auth import get_current_user
from ..models import User, Notification, NotificationType
from ..schemas import NotificationResponse

router = APIRouter()

@router.get("/", response_model=List[NotificationResponse])
def get_user_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all notifications for the current user - SIMPLIFIED
    """
    print(f"Getting notifications for user: {current_user.id}")
    
    notifications = db.query(Notification).filter(
        Notification.user_id == current_user.id
    ).order_by(desc(Notification.created_at)).all()
    
    print(f"Found {len(notifications)} notifications")
    return notifications



def create_notification(
    db: Session,
    user_id: int,
    notification_type: NotificationType,
    title: str,
    message: str,
    related_id: Optional[int] = None,
    session_link: Optional[str] = None
) -> Notification:
    notification = Notification(
        user_id=user_id,
        type=notification_type,
        title=title,
        message=message,
        related_id=related_id,
        session_link=session_link
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification
