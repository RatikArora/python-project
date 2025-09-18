"""
Tests for notifications functionality and admin features
"""
import pytest
from datetime import datetime, timezone
from sqlalchemy import func

from app.models import User, UserRole, Session as SessionModel, Notification, NotificationType, SessionRequest, RequestStatus, SessionStatus
from app.routers.notifications import create_notification


class TestNotificationSystem:
    """Test notification creation and management"""
    
    def test_create_notification_function(self, db, created_user):
        """Test the create_notification helper function"""
        notification = create_notification(
            db=db,
            user_id=created_user.id,
            notification_type=NotificationType.SESSION_REQUEST,
            title="Test Notification",
            message="This is a test notification",
            related_id=123
        )
        
        assert notification.id is not None
        assert notification.user_id == created_user.id
        assert notification.type == NotificationType.SESSION_REQUEST
        assert notification.title == "Test Notification"
        assert notification.message == "This is a test notification"
        assert notification.related_id == 123
        assert notification.is_read is False
    
    def test_create_notification_with_session_link(self, db, created_user):
        """Test creating notification with session link"""
        session_link = "https://zoom.us/j/123456789"
        notification = create_notification(
            db=db,
            user_id=created_user.id,
            notification_type=NotificationType.REQUEST_APPROVED,
            title="Session Approved",
            message="Your session request has been approved",
            session_link=session_link
        )
        
        assert notification.session_link == session_link
    
    def test_multiple_notifications_per_user(self, db, created_user):
        """Test creating multiple notifications for the same user"""
        notifications = []
        for i in range(3):
            notif = create_notification(
                db=db,
                user_id=created_user.id,
                notification_type=NotificationType.SESSION_REQUEST,
                title=f"Notification {i+1}",
                message=f"This is notification number {i+1}"
            )
            notifications.append(notif)
        
        # Query all notifications for user
        user_notifications = db.query(Notification).filter(
            Notification.user_id == created_user.id
        ).all()
        
        assert len(user_notifications) == 3
        assert all(n.user_id == created_user.id for n in user_notifications)
    
    def test_notification_types_coverage(self, db, created_user):
        """Test all notification types can be created"""
        notification_types = [
            NotificationType.SESSION_REQUEST,
            NotificationType.REQUEST_APPROVED,
            NotificationType.REQUEST_REJECTED,
            NotificationType.SESSION_REMINDER,
            NotificationType.SESSION_CANCELLED
        ]
        
        for notification_type in notification_types:
            create_notification(
                db=db,
                user_id=created_user.id,
                notification_type=notification_type,
                title=f"Test {notification_type.value}",
                message=f"Testing {notification_type.value} notification"
            )
        
        # Verify all types were created
        type_counts = db.query(Notification.type, func.count(Notification.id)).filter(
            Notification.user_id == created_user.id
        ).group_by(Notification.type).all()
        
        assert len(type_counts) == len(notification_types)


class TestAdminFunctionality:
    """Test admin-specific features and statistics"""
    
    def test_user_statistics_calculation(self, db):
        """Test calculating user statistics for admin dashboard"""
        # Create test users
        coach1 = User(
            email="coach1@example.com",
            hashed_password="hashed",
            first_name="Coach", 
            last_name="One",
            role=UserRole.COACH,
            is_active=True,
            is_verified=True
        )
        coach2 = User(
            email="coach2@example.com",
            hashed_password="hashed",
            first_name="Coach",
            last_name="Two", 
            role=UserRole.COACH,
            is_active=False,  # Inactive coach
            is_verified=True
        )
        coachee1 = User(
            email="coachee1@example.com",
            hashed_password="hashed",
            first_name="Coachee",
            last_name="One",
            role=UserRole.COACHEE,
            is_active=True,
            is_verified=True
        )
        coachee2 = User(
            email="coachee2@example.com",
            hashed_password="hashed",
            first_name="Coachee",
            last_name="Two",
            role=UserRole.COACHEE,
            is_active=True,
            is_verified=False  # Unverified coachee
        )
        
        db.add_all([coach1, coach2, coachee1, coachee2])
        db.commit()
        
        # Calculate statistics
        total_users = db.query(User).count()
        total_coaches = db.query(User).filter(User.role == UserRole.COACH).count()
        total_coachees = db.query(User).filter(User.role == UserRole.COACHEE).count()
        active_users = db.query(User).filter(User.is_active == True).count()
        verified_users = db.query(User).filter(User.is_verified == True).count()
        
        assert total_users == 4
        assert total_coaches == 2
        assert total_coachees == 2
        assert active_users == 3
        assert verified_users == 3
    
    def test_session_statistics_calculation(self, db, created_coach):
        """Test calculating session statistics"""
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        
        # Create sessions with different statuses
        sessions = [
            SessionModel(
                title="Published Session",
                scheduled_at=future_date,
                coach_id=created_coach.id,
                status=SessionStatus.PUBLISHED
            ),
            SessionModel(
                title="Full Session",
                scheduled_at=future_date,
                coach_id=created_coach.id,
                status=SessionStatus.FULL,
                max_participants=2,
                current_participants=2
            ),
            SessionModel(
                title="Cancelled Session",
                scheduled_at=future_date,
                coach_id=created_coach.id,
                status=SessionStatus.CANCELLED
            )
        ]
        
        db.add_all(sessions)
        db.commit()
        
        # Calculate statistics
        total_sessions = db.query(SessionModel).count()
        published_sessions = db.query(SessionModel).filter(
            SessionModel.status == SessionStatus.PUBLISHED
        ).count()
        full_sessions = db.query(SessionModel).filter(
            SessionModel.status == SessionStatus.FULL
        ).count()
        cancelled_sessions = db.query(SessionModel).filter(
            SessionModel.status == SessionStatus.CANCELLED
        ).count()
        
        assert total_sessions == 3
        assert published_sessions == 1
        assert full_sessions == 1
        assert cancelled_sessions == 1
    
    def test_session_request_statistics(self, db, created_user, created_coach):
        """Test session request statistics"""
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        
        # Create a session
        session = SessionModel(
            title="Test Session",
            scheduled_at=future_date,
            coach_id=created_coach.id
        )
        db.add(session)
        db.commit()
        
        # Create requests with different statuses
        requests = [
            SessionRequest(
                session_id=session.id,
                requester_id=created_user.id,
                message="Pending request",
                status=RequestStatus.PENDING
            ),
            SessionRequest(
                session_id=session.id,
                requester_id=created_user.id,
                message="Approved request",
                status=RequestStatus.APPROVED
            ),
            SessionRequest(
                session_id=session.id,
                requester_id=created_user.id,
                message="Rejected request", 
                status=RequestStatus.REJECTED
            )
        ]
        
        db.add_all(requests)
        db.commit()
        
        # Calculate statistics
        total_requests = db.query(SessionRequest).count()
        pending_requests = db.query(SessionRequest).filter(
            SessionRequest.status == RequestStatus.PENDING
        ).count()
        approved_requests = db.query(SessionRequest).filter(
            SessionRequest.status == RequestStatus.APPROVED
        ).count()
        rejected_requests = db.query(SessionRequest).filter(
            SessionRequest.status == RequestStatus.REJECTED
        ).count()
        
        assert total_requests == 3
        assert pending_requests == 1
        assert approved_requests == 1
        assert rejected_requests == 1


class TestDataValidation:
    """Test data validation and business rules"""
    
    def test_user_role_validation(self, db):
        """Test that user roles are properly validated"""
        valid_roles = [UserRole.COACH, UserRole.COACHEE, UserRole.ADMIN]
        
        for role in valid_roles:
            user = User(
                email=f"test_{role.value}@example.com",
                hashed_password="hashed",
                first_name="Test",
                last_name="User",
                role=role
            )
            db.add(user)
        
        db.commit()
        
        # Verify all roles were saved correctly
        for role in valid_roles:
            user = db.query(User).filter(User.role == role).first()
            assert user is not None
            assert user.role == role
    
    def test_session_status_validation(self, db, created_coach):
        """Test session status validation"""
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        valid_statuses = [
            SessionStatus.PUBLISHED,
            SessionStatus.FULL,
            SessionStatus.CANCELLED,
            SessionStatus.COMPLETED
        ]
        
        for status in valid_statuses:
            session = SessionModel(
                title=f"Session {status.value}",
                scheduled_at=future_date,
                coach_id=created_coach.id,
                status=status
            )
            db.add(session)
        
        db.commit()
        
        # Verify all statuses were saved correctly
        for status in valid_statuses:
            session = db.query(SessionModel).filter(SessionModel.status == status).first()
            assert session is not None
            assert session.status == status
    
    def test_request_status_validation(self, db, created_user, created_coach):
        """Test session request status validation"""
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        
        session = SessionModel(
            title="Test Session",
            scheduled_at=future_date,
            coach_id=created_coach.id
        )
        db.add(session)
        db.commit()
        
        valid_statuses = [RequestStatus.PENDING, RequestStatus.APPROVED, RequestStatus.REJECTED]
        
        for i, status in enumerate(valid_statuses):
            request = SessionRequest(
                session_id=session.id,
                requester_id=created_user.id,
                message=f"Request {i+1}",
                status=status
            )
            db.add(request)
        
        db.commit()
        
        # Verify all statuses were saved correctly
        for status in valid_statuses:
            request = db.query(SessionRequest).filter(SessionRequest.status == status).first()
            assert request is not None
            assert request.status == status


class TestUploadFunctionality:
    """Test file upload related functionality"""
    
    def test_profile_image_url_storage(self, db, created_user):
        """Test storing profile image URL"""
        image_url = "/uploads/profile_images/test-image.jpg"
        
        created_user.profile_image_url = image_url
        db.commit()
        db.refresh(created_user)
        
        assert created_user.profile_image_url == image_url
    
    def test_profile_image_url_update(self, db, created_user):
        """Test updating profile image URL"""
        old_url = "/uploads/profile_images/old-image.jpg"
        new_url = "/uploads/profile_images/new-image.jpg"
        
        # Set initial image
        created_user.profile_image_url = old_url
        db.commit()
        
        # Update image
        created_user.profile_image_url = new_url
        db.commit()
        db.refresh(created_user)
        
        assert created_user.profile_image_url == new_url
        assert created_user.profile_image_url != old_url
    
    def test_profile_image_url_removal(self, db, created_user):
        """Test removing profile image URL"""
        image_url = "/uploads/profile_images/test-image.jpg"
        
        # Set image
        created_user.profile_image_url = image_url
        db.commit()
        assert created_user.profile_image_url == image_url
        
        # Remove image
        created_user.profile_image_url = None
        db.commit()
        db.refresh(created_user)
        
        assert created_user.profile_image_url is None