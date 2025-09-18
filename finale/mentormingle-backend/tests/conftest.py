import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base
from app.models import User, UserRole
from app.auth import get_password_hash

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db():
    """Create a fresh database for each test"""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture
def created_user(db):
    """Create a test user in the database"""
    user = User(
        email="test@example.com",
        hashed_password=get_password_hash("TestPass123!"),
        first_name="Test",
        last_name="User",
        role=UserRole.COACHEE,
        phone="+1234567890",
        location="Test City",
        is_active=True,
        is_verified=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def created_coach(db):
    """Create a test coach in the database"""
    coach = User(
        email="coach@example.com",
        hashed_password=get_password_hash("CoachPass123!"),
        first_name="Test",
        last_name="Coach",
        role=UserRole.COACH,
        phone="+1234567891",
        location="Coach City",
        bio="Experienced coach",
        expertise_areas="Leadership, Career Development",
        hourly_rate=50.0,
        is_active=True,
        is_verified=True
    )
    db.add(coach)
    db.commit()
    db.refresh(coach)
    return coach
