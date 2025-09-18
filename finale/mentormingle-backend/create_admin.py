#!/usr/bin/env python3
"""
Simple script to create an admin user for testing
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import get_db
from app.models import User, UserRole
from app.auth import get_password_hash
from sqlalchemy.orm import Session

def create_admin_user():
    db = next(get_db())
    
    # Check if admin user already exists
    existing_admin = db.query(User).filter(User.email == "admin@mentormingle.com").first()
    if existing_admin:
        print("Admin user already exists!")
        print(f"Email: {existing_admin.email}")
        print(f"Role: {existing_admin.role.value}")
        return
    
    # Create admin user
    admin_user = User(
        email="admin@mentormingle.com",
        first_name="Admin",
        last_name="User",
        hashed_password=get_password_hash("admin123"),
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True,
        bio="System Administrator",
        timezone="UTC"
    )
    
    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)
    
    print("✅ Admin user created successfully!")
    print(f"Email: admin@mentormingle.com")
    print(f"Password: admin123")
    print(f"Role: {admin_user.role.value}")
    print(f"ID: {admin_user.id}")

if __name__ == "__main__":
    create_admin_user()