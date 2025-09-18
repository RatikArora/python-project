"""
Tests for database models and business logic
"""
import pytest
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError

from app.models import User, UserRole, Session as SessionModel, SessionStatus, Notification, NotificationType, SessionRequest, RequestStatus
from app.auth import get_password_hash, verify_password


class TestUserModel:
    """Test User model functionality"""
    
    def test_create_user_success(self, db):
        """Test creating a user successfully"""
        user = User(
            email="test@example.com",
            hashed_password=get_password_hash("password123"),
            first_name="Test",
            last_name="User",
            role=UserRole.COACHEE,
            phone="+1234567890",
            location="Test City"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        assert user.id is not None
        assert user.email == "test@example.com"
        assert user.first_name == "Test"
        assert user.last_name == "User"
        assert user.role == UserRole.COACHEE
        assert user.is_active is True
        assert user.is_verified is False
        assert user.created_at is not None
    
    def test_create_coach_with_profile_data(self, db):
        """Test creating a coach with additional profile data"""
        coach = User(
            email="coach@example.com",
            hashed_password=get_password_hash("password123"),
            first_name="Test",
            last_name="Coach",
            role=UserRole.COACH,
            phone="+1234567891",
            location="Coach City",
            bio="Experienced coach with 10 years experience",
            expertise_areas="Leadership, Career Development, Communication",
            hourly_rate=75.50,
            experience_level="Senior",
            goals="Help professionals advance their careers",
            interests="Technology, Business Strategy"
        )
        db.add(coach)
        db.commit()
        db.refresh(coach)
        
        assert coach.role == UserRole.COACH
        assert coach.bio == "Experienced coach with 10 years experience"
        assert coach.expertise_areas == "Leadership, Career Development, Communication"
        assert float(coach.hourly_rate) == 75.50
        assert coach.experience_level == "Senior"
    
    def test_unique_email_constraint(self, db):
        """Test that email must be unique"""
        user1 = User(
            email="duplicate@example.com",
            hashed_password=get_password_hash("password123"),
            first_name="User",
            last_name="One",
            role=UserRole.COACHEE
        )
        user2 = User(
            email="duplicate@example.com",
            hashed_password=get_password_hash("password456"),
            first_name="User",
            last_name="Two",
            role=UserRole.COACH
        )
        
        db.add(user1)
        db.commit()
        
        db.add(user2)
        with pytest.raises(IntegrityError):
            db.commit()
    
    def test_password_hashing(self):
        """Test password hashing and verification"""
        password = "SecurePassword123!"
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert verify_password(password, hashed) is True
        assert verify_password("WrongPassword", hashed) is False


class TestSessionModel:
    """Test Session model functionality"""
    
    def test_create_session_success(self, db, created_coach):
        """Test creating a session successfully"""
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        
        session = SessionModel(
            title="Python Programming Basics",
            description="Learn Python fundamentals",
            topic="Programming",
            max_participants=10,
            price=50.00,
            duration_minutes=90,
            location="Online",
            meeting_link="https://zoom.us/j/123456789",
            scheduled_at=future_date,
            coach_id=created_coach.id,
            status=SessionStatus.PUBLISHED
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        assert session.id is not None
        assert session.title == "Python Programming Basics"
        assert session.coach_id == created_coach.id
        assert session.status == SessionStatus.PUBLISHED
        assert session.current_participants == 0
        assert session.created_at is not None
    
    def test_session_coach_relationship(self, db, created_coach):
        """Test session-coach relationship"""
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        
        session = SessionModel(
            title="Leadership Workshop",
            description="Develop leadership skills",
            topic="Leadership",
            max_participants=5,
            scheduled_at=future_date,
            coach_id=created_coach.id
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        # Test relationship loading
        assert session.coach is not None
        assert session.coach.id == created_coach.id
        assert session.coach.first_name == created_coach.first_name


class TestNotificationModel:
    """Test Notification model functionality"""
    
    def test_create_notification_success(self, db, created_user):
        """Test creating a notification successfully"""
        notification = Notification(
            user_id=created_user.id,
            type=NotificationType.SESSION_REQUEST,
            title="New Session Request",
            message="You have received a new session request",
            is_read=False
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        
        assert notification.id is not None
        assert notification.user_id == created_user.id
        assert notification.type == NotificationType.SESSION_REQUEST
        assert notification.title == "New Session Request"
        assert notification.is_read is False
        assert notification.created_at is not None
        assert notification.read_at is None
    
    def test_mark_notification_as_read(self, db, created_user):
        """Test marking notification as read"""
        notification = Notification(
            user_id=created_user.id,
            type=NotificationType.REQUEST_APPROVED,
            title="Request Approved",
            message="Your session request has been approved",
            is_read=False
        )
        db.add(notification)
        db.commit()
        
        # Mark as read
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)
        
        assert notification.is_read is True
        assert notification.read_at is not None


class TestSessionRequestModel:
    """Test SessionRequest model functionality"""
    
    def test_create_session_request_success(self, db, created_user, created_coach):
        """Test creating a session request successfully"""
        # First create a session
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        session = SessionModel(
            title="Test Session",
            description="Test description",
            topic="Testing",
            max_participants=5,
            scheduled_at=future_date,
            coach_id=created_coach.id
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        # Create session request
        request = SessionRequest(
            session_id=session.id,
            requester_id=created_user.id,
            message="I would like to join this session",
            status=RequestStatus.PENDING
        )
        db.add(request)
        db.commit()
        db.refresh(request)
        
        assert request.id is not None
        assert request.session_id == session.id
        assert request.requester_id == created_user.id
        assert request.status == RequestStatus.PENDING
        assert request.created_at is not None
        assert request.responded_at is None
    
    def test_approve_session_request(self, db, created_user, created_coach):
        """Test approving a session request"""
        # Create session and request
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        session = SessionModel(
            title="Test Session",
            scheduled_at=future_date,
            coach_id=created_coach.id,
            max_participants=5
        )
        db.add(session)
        db.commit()
        
        request = SessionRequest(
            session_id=session.id,
            requester_id=created_user.id,
            message="Please approve",
            status=RequestStatus.PENDING
        )
        db.add(request)
        db.commit()
        
        # Approve request
        request.status = RequestStatus.APPROVED
        request.response_message = "Welcome to the session!"
        request.responded_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(request)
        
        assert request.status == RequestStatus.APPROVED
        assert request.response_message == "Welcome to the session!"
        assert request.responded_at is not None


class TestBusinessLogic:
    """Test business logic and validations"""
    
    def test_user_can_be_coach_and_coachee(self, db):
        """Test that a user role is properly enforced"""
        coach = User(
            email="coach@example.com",
            hashed_password=get_password_hash("password123"),
            first_name="Test",
            last_name="Coach",
            role=UserRole.COACH
        )
        coachee = User(
            email="coachee@example.com",
            hashed_password=get_password_hash("password123"),
            first_name="Test",
            last_name="Coachee", 
            role=UserRole.COACHEE
        )
        admin = User(
            email="admin@example.com",
            hashed_password=get_password_hash("password123"),
            first_name="Test",
            last_name="Admin",
            role=UserRole.ADMIN
        )
        
        db.add_all([coach, coachee, admin])
        db.commit()
        
        assert coach.role == UserRole.COACH
        assert coachee.role == UserRole.COACHEE
        assert admin.role == UserRole.ADMIN
    
    def test_session_participant_tracking(self, db, created_coach):
        """Test session participant count management"""
        future_date = datetime(2025, 12, 1, 10, 0, 0, tzinfo=timezone.utc)
        
        session = SessionModel(
            title="Limited Session",
            scheduled_at=future_date,
            coach_id=created_coach.id,
            max_participants=2,
            current_participants=0
        )
        db.add(session)
        db.commit()
        
        # Simulate adding participants
        session.current_participants = 1
        db.commit()
        assert session.current_participants == 1
        
        session.current_participants = 2
        db.commit()
        assert session.current_participants == 2
        assert session.current_participants == session.max_participants