#!/usr/bin/env python3
"""
Populate the database with fake coaches and coachees that have profile photos.
No sessions will be created - coaches can create them manually.
"""

import os
import sys
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

# Add the app directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.database import get_db
from app.models import User, UserRole
from app.auth import get_password_hash

def create_fake_users():
    """Create fake users with profile photos"""
    db = next(get_db())
    
    # Define coaches with their profile photos
    coaches_data = [
        {
            "email": "emma.wilson@mentormingle.com",
            "first_name": "Emma",
            "last_name": "Wilson",
            "phone": "+1-555-0101",
            "bio": "Leadership coach with 10+ years of experience helping executives and entrepreneurs unlock their potential. Specialized in strategic thinking, team building, and organizational transformation.",
            "location": "San Francisco, CA",
            "timezone": "America/Los_Angeles",
            "expertise_areas": "Leadership, Strategy, Team Building",
            "hourly_rate": 250.00,
            "experience_level": "Expert",
            "profile_image_url": "/uploads/profile_images/emma_wilson.jpg",
            "is_verified": True
        },
        {
            "email": "michael.chen@mentormingle.com",
            "first_name": "Michael",
            "last_name": "Chen",
            "phone": "+1-555-0102",
            "bio": "Technology entrepreneur and innovation coach. Former CTO at multiple startups, now helping tech professionals navigate their careers and build successful products.",
            "location": "Austin, TX",
            "timezone": "America/Chicago",
            "expertise_areas": "Technology, Entrepreneurship, Product Management",
            "hourly_rate": 200.00,
            "experience_level": "Senior",
            "profile_image_url": "/uploads/profile_images/michael_chen.jpg",
            "is_verified": True
        },
        {
            "email": "david.rodriguez@mentormingle.com",
            "first_name": "David",
            "last_name": "Rodriguez",
            "phone": "+1-555-0103",
            "bio": "Creative director and communication coach. Expert in public speaking, presentation skills, and personal branding. Worked with Fortune 500 companies and startups alike.",
            "location": "New York, NY",
            "timezone": "America/New_York",
            "expertise_areas": "Communication, Public Speaking, Branding",
            "hourly_rate": 180.00,
            "experience_level": "Expert",
            "profile_image_url": "/uploads/profile_images/david_rodriguez.jpg",
            "is_verified": True
        },
        {
            "email": "sarah.johnson@mentormingle.com",
            "first_name": "Sarah",
            "last_name": "Johnson",
            "phone": "+1-555-0104",
            "bio": "Career transition specialist and life coach. Helping professionals make meaningful career changes and find work-life balance. Former HR executive with deep industry insights.",
            "location": "Seattle, WA",
            "timezone": "America/Los_Angeles",
            "expertise_areas": "Career Development, Life Coaching, Work-Life Balance",
            "hourly_rate": 150.00,
            "experience_level": "Senior",
            "profile_image_url": "/uploads/profile_images/sarah_johnson.jpg",
            "is_verified": True
        },
        {
            "email": "alex.thompson@mentormingle.com",
            "first_name": "Alex",
            "last_name": "Thompson",
            "phone": "+1-555-0105",
            "bio": "Executive coach and business strategist. Specializes in helping mid-level managers transition to senior leadership roles. MBA from Wharton, 15+ years in consulting.",
            "location": "Chicago, IL",
            "timezone": "America/Chicago",
            "expertise_areas": "Executive Coaching, Business Strategy, Leadership Development",
            "hourly_rate": 220.00,
            "experience_level": "Expert",
            "profile_image_url": "/uploads/profile_images/alex_thompson.jpg",
            "is_verified": True
        },
        {
            "email": "lisa.davis@mentormingle.com",
            "first_name": "Lisa",
            "last_name": "Davis",
            "phone": "+1-555-0106",
            "bio": "Wellness and mindfulness coach. Former corporate lawyer turned wellness advocate. Helps high-achievers manage stress, build resilience, and create sustainable success.",
            "location": "Denver, CO",
            "timezone": "America/Denver",
            "expertise_areas": "Wellness, Mindfulness, Stress Management",
            "hourly_rate": 130.00,
            "experience_level": "Senior",
            "profile_image_url": "/uploads/profile_images/lisa_davis.png",
            "is_verified": True
        }
    ]
    
    # Define coachees with their profile photos
    coachees_data = [
        {
            "email": "james.moore@example.com",
            "first_name": "James",
            "last_name": "Moore",
            "phone": "+1-555-0201",
            "bio": "Mid-level marketing manager looking to transition into a senior leadership role. Passionate about digital marketing and team development.",
            "location": "Boston, MA",
            "timezone": "America/New_York",
            "goals": "Develop leadership skills, get promoted to marketing director, improve team management abilities",
            "interests": "Digital Marketing, Leadership, Personal Growth",
            "experience_level": "Intermediate",
            "profile_image_url": "/uploads/profile_images/james_moore.jpg"
        },
        {
            "email": "nina.patel@example.com",
            "first_name": "Nina",
            "last_name": "Patel",
            "phone": "+1-555-0202",
            "bio": "Software engineer with 5 years experience, looking to improve technical leadership skills and eventually move into management.",
            "location": "San Jose, CA",
            "timezone": "America/Los_Angeles",
            "goals": "Become a tech lead, improve communication skills, learn project management",
            "interests": "Technology, Innovation, Team Leadership",
            "experience_level": "Intermediate",
            "profile_image_url": "/uploads/profile_images/nina_patel.jpg"
        },
        {
            "email": "r@g.c",
            "first_name": "ratik",
            "last_name": "Arora",
            "phone": "+1-555-0203",
            "bio": "Experienced professional looking to enhance leadership and strategic thinking skills.",
            "location": "San Francisco, CA",
            "timezone": "America/Los_Angeles",
            "goals": "Develop strategic thinking, improve leadership presence, career advancement",
            "interests": "Strategy, Leadership, Innovation",
            "experience_level": "Senior",
            "profile_image_url": "/uploads/profile_images/c59e04b9-0589-4f46-a4bb-5fdc02e174c7.jpg"
        }
    ]
    
    try:
        print("🚀 Creating fake coaches...")
        # Create coaches
        for coach_data in coaches_data:
            hashed_password = get_password_hash("password123")  # Default password for all fake users
            
            coach = User(
                email=coach_data["email"],
                first_name=coach_data["first_name"],
                last_name=coach_data["last_name"],
                hashed_password=hashed_password,
                phone=coach_data["phone"],
                role=UserRole.COACH,
                is_active=True,
                is_verified=coach_data.get("is_verified", False),
                bio=coach_data["bio"],
                profile_image_url=coach_data["profile_image_url"],
                location=coach_data["location"],
                timezone=coach_data["timezone"],
                expertise_areas=coach_data["expertise_areas"],
                hourly_rate=coach_data["hourly_rate"],
                experience_level=coach_data["experience_level"],
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            db.add(coach)
            print(f"  ✅ Created coach: {coach.first_name} {coach.last_name} ({coach.email})")
        
        print("\n👥 Creating fake coachees...")
        # Create coachees
        for coachee_data in coachees_data:
            hashed_password = get_password_hash("password")  # Special case for r@g.c
            if coachee_data["email"] != "r@g.c":
                hashed_password = get_password_hash("password123")
            
            coachee = User(
                email=coachee_data["email"],
                first_name=coachee_data["first_name"],
                last_name=coachee_data["last_name"],
                hashed_password=hashed_password,
                phone=coachee_data["phone"],
                role=UserRole.COACHEE,
                is_active=True,
                is_verified=False,
                bio=coachee_data["bio"],
                profile_image_url=coachee_data["profile_image_url"],
                location=coachee_data["location"],
                timezone=coachee_data["timezone"],
                goals=coachee_data["goals"],
                interests=coachee_data["interests"],
                experience_level=coachee_data.get("experience_level", "Beginner"),
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            db.add(coachee)
            print(f"  ✅ Created coachee: {coachee.first_name} {coachee.last_name} ({coachee.email})")
        
        # Commit all changes
        db.commit()
        print(f"\n🎉 Successfully created {len(coaches_data)} coaches and {len(coachees_data)} coachees!")
        print("📸 All users have profile photos assigned!")
        print("🚫 No sessions created - coaches can create their own sessions.")
        
        # Print login instructions
        print("\n📋 Login Instructions:")
        print("=" * 50)
        print("🧑‍🏫 COACHES (all use password: 'password123'):")
        for coach in coaches_data:
            print(f"   • {coach['email']} - {coach['first_name']} {coach['last_name']}")
        
        print("\n👥 COACHEES:")
        print("   • r@g.c (password: 'password') - ratik Arora")
        for coachee in coachees_data:
            if coachee['email'] != 'r@g.c':
                print(f"   • {coachee['email']} (password: 'password123') - {coachee['first_name']} {coachee['last_name']}")
        
    except Exception as e:
        print(f"❌ Error creating fake users: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("🏗️  Populating database with fake users (with profile photos)...")
    print("=" * 60)
    create_fake_users()
    print("\n✅ Database population complete!")