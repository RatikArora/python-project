"""
Script to populate the database with fake coaches, coachees, and sessions for testing
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import get_db, engine
from app.models import Base, User, Session, SessionStatus, UserRole
from app.auth import get_password_hash
from datetime import datetime, timedelta
import random

# Create tables
Base.metadata.create_all(bind=engine)

def create_fake_data():
    db = next(get_db())
    
    # Clear existing data
    db.query(Session).delete()
    db.query(User).delete()
    db.commit()
    
    # Create fake coaches
    coaches_data = [
        {
            'email': 'sarah.johnson@example.com',
            'first_name': 'Sarah',
            'last_name': 'Johnson',
            'role': UserRole.COACH,
            'bio': 'Experienced leadership coach with 15+ years helping consultants and senior leaders achieve their career goals.',
            'location': 'San Francisco, CA',
            'expertise_areas': 'Leadership, Executive Coaching, Team Building',
            'hourly_rate': 250.00,
            'is_verified': True,
            'is_active': True,
            'profile_image_url': '/assets/uploads/Billie Eilish walpaper PC HD.jpg',
            'timezone': 'America/Los_Angeles'
        },
        {
            'email': 'michael.chen@example.com',
            'first_name': 'Michael',
            'last_name': 'Chen',
            'role': UserRole.COACH,
            'bio': 'Career transition specialist helping professionals navigate career changes and achieve their dream jobs.',
            'location': 'New York, NY',
            'expertise_areas': 'Career Development, Job Search, Interview Prep',
            'hourly_rate': 180.00,
            'is_verified': True,
            'is_active': True,
            'profile_image_url': '/assets/uploads/Steve Jobs.jpg',
            'timezone': 'America/New_York'
        },
        {
            'email': 'emily.rodriguez@example.com',
            'first_name': 'Emily',
            'last_name': 'Rodriguez',
            'role': UserRole.COACH,
            'bio': 'Life coach specializing in work-life balance, productivity, and personal growth for busy professionals.',
            'location': 'Austin, TX',
            'expertise_areas': 'Life Coaching, Wellness, Work-Life Balance',
            'hourly_rate': 120.00,
            'is_verified': True,
            'is_active': True,
            'profile_image_url': '/assets/uploads/Bill Gates - CTM.jpg',
            'timezone': 'America/Chicago'
        },
        {
            'email': 'david.thompson@example.com',
            'first_name': 'David',
            'last_name': 'Thompson',
            'role': UserRole.COACH,
            'bio': 'Business coach helping entrepreneurs and small business owners scale their operations and increase profitability.',
            'location': 'Seattle, WA',
            'expertise_areas': 'Business Coaching, Entrepreneurship, Strategy',
            'hourly_rate': 300.00,
            'is_verified': True,
            'is_active': True,
            'profile_image_url': '/assets/uploads/Snoop.jpg',
            'timezone': 'America/Los_Angeles'
        },
        {
            'email': 'lisa.patel@example.com',
            'first_name': 'Lisa',
            'last_name': 'Patel',
            'role': UserRole.COACH,
            'bio': 'Communication coach specializing in public speaking, presentation skills, and interpersonal communication.',
            'location': 'Boston, MA',
            'expertise_areas': 'Communication, Public Speaking, Presentation Skills',
            'hourly_rate': 160.00,
            'is_verified': True,
            'is_active': True,
            'profile_image_url': '/assets/uploads/Bill Gates - CTM.jpg',
            'timezone': 'America/New_York'
        },
        {
            'email': 'james.wilson@example.com',
            'first_name': 'James',
            'last_name': 'Wilson',
            'role': UserRole.COACH,
            'bio': 'Performance coach working with athletes and high-performers to optimize their mental game and achieve peak performance.',
            'location': 'Chicago, IL',
            'expertise_areas': 'Performance Coaching, Mental Training, Goal Achievement',
            'hourly_rate': 200.00,
            'is_verified': True,
            'is_active': True,
            'profile_image_url': '/assets/uploads/Steve Jobs.jpg',
            'timezone': 'America/Chicago'
        }
    ]
    
    # Create fake coachees
    coachees_data = [
        {
            'email': 'john.doe@example.com',
            'first_name': 'John',
            'last_name': 'Doe',
            'role': UserRole.COACHEE,
            'bio': 'Software engineer looking to advance to a leadership role.',
            'location': 'San Francisco, CA',
            'goals': 'Transition to management, improve leadership skills',
            'interests': 'Technology, Leadership, Career Growth',
            'is_active': True,
            'timezone': 'America/Los_Angeles'
        },
        {
            'email': 'jane.smith@example.com',
            'first_name': 'Jane',
            'last_name': 'Smith',
            'role': UserRole.COACHEE,
            'bio': 'Marketing professional seeking work-life balance and career clarity.',
            'location': 'New York, NY',
            'goals': 'Better work-life balance, career pivot',
            'interests': 'Marketing, Wellness, Personal Development',
            'is_active': True,
            'timezone': 'America/New_York'
        },
        {
            'email': 'alex.kim@example.com',
            'first_name': 'Alex',
            'last_name': 'Kim',
            'role': UserRole.COACHEE,
            'bio': 'Recent graduate looking for career guidance and professional development.',
            'location': 'Los Angeles, CA',
            'goals': 'Find first job, develop professional skills',
            'interests': 'Career Development, Networking, Skill Building',
            'is_active': True,
            'timezone': 'America/Los_Angeles'
        }
    ]
    
    created_coaches = []
    created_coachees = []
    
    # Create coaches
    for coach_data in coaches_data:
        coach = User(
            **coach_data,
            hashed_password=get_password_hash('password123')  # Default password for all fake users
        )
        db.add(coach)
        db.flush()  # Get the ID
        created_coaches.append(coach)
    
    # Create coachees
    for coachee_data in coachees_data:
        coachee = User(
            **coachee_data,
            hashed_password=get_password_hash('password123')
        )
        db.add(coachee)
        db.flush()
        created_coachees.append(coachee)
    
    db.commit()
    
    # Create fake sessions
    session_templates = [
        {
            'title': 'Leadership Fundamentals Workshop',
            'description': 'Learn the core principles of effective leadership and how to apply them in your workplace.',
            'topic': 'Leadership',
            'duration_minutes': 90,
            'max_participants': 8,
            'price': 150.00,
            'location': 'Online',
            'meeting_link': 'https://zoom.us/j/123456789'
        },
        {
            'title': 'Career Transition Strategy Session',
            'description': 'One-on-one coaching to help you navigate your career change with confidence.',
            'topic': 'Career Development',
            'duration_minutes': 60,
            'max_participants': 1,
            'price': 180.00,
            'location': 'Online',
            'meeting_link': 'https://meet.google.com/abc-defg-hij'
        },
        {
            'title': 'Public Speaking Masterclass',
            'description': 'Overcome your fear of public speaking and deliver presentations with confidence.',
            'topic': 'Communication',
            'duration_minutes': 120,
            'max_participants': 12,
            'price': 200.00,
            'location': 'Boston, MA',
            'meeting_link': None
        },
        {
            'title': 'Work-Life Balance Coaching',
            'description': 'Find harmony between your professional and personal life.',
            'topic': 'Wellness',
            'duration_minutes': 60,
            'max_participants': 1,
            'price': 120.00,
            'location': 'Online',
            'meeting_link': 'https://teams.microsoft.com/l/meetup-join/19%3a...'
        },
        {
            'title': 'Business Strategy Workshop',
            'description': 'Learn how to develop and execute effective business strategies.',
            'topic': 'Business',
            'duration_minutes': 180,
            'max_participants': 15,
            'price': 300.00,
            'location': 'Seattle, WA',
            'meeting_link': None
        },
        {
            'title': 'Performance Optimization Session',
            'description': 'Unlock your peak performance potential in sports and life.',
            'topic': 'Performance',
            'duration_minutes': 75,
            'max_participants': 3,
            'price': 200.00,
            'location': 'Online',
            'meeting_link': 'https://zoom.us/j/987654321'
        }
    ]
    
    # Create sessions for each coach
    for i, coach in enumerate(created_coaches):
        # Each coach gets 2-3 sessions
        num_sessions = random.randint(2, 3)
        for j in range(num_sessions):
            template = session_templates[(i * 2 + j) % len(session_templates)]
            
            # Create sessions with different dates (some past, some future)
            days_offset = random.randint(-30, 60)  # Sessions from 30 days ago to 60 days in future
            session_date = datetime.now() + timedelta(days=days_offset)
            
            # Determine status based on date
            if session_date < datetime.now():
                status = SessionStatus.COMPLETED
                current_participants = random.randint(1, template['max_participants'])
            else:
                status = random.choice([SessionStatus.PUBLISHED, SessionStatus.FULL])
                current_participants = random.randint(0, template['max_participants'])
                if status == SessionStatus.FULL:
                    current_participants = template['max_participants']
            
            session = Session(
                **template,
                coach_id=coach.id,
                scheduled_at=session_date,
                status=status,
                current_participants=current_participants
            )
            db.add(session)
    
    db.commit()
    
    print(f"Created {len(created_coaches)} coaches")
    print(f"Created {len(created_coachees)} coachees")
    print(f"Created sessions for all coaches")
    print("Fake data population completed!")

if __name__ == "__main__":
    create_fake_data()