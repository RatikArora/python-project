"""
Simple database test script
"""

import os
from sqlalchemy import create_engine, text
from config.settings import settings

def test_database():
    """Test database connection and table creation."""
    print("🧪 Testing Database Connection")
    print("=" * 40)
    
    try:
        # Create engine
        engine = create_engine(settings.DATABASE_URL, echo=True)
        
        # Test connection
        print("1️⃣ Testing connection...")
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✅ Connected to: {version}")
        
        # Test table creation
        print("\n2️⃣ Testing table creation...")
        from database.models import Base
        Base.metadata.create_all(bind=engine)
        print("✅ Tables created successfully")
        
        # Test table access
        print("\n3️⃣ Testing table access...")
        with engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM documents"))
            count = result.scalar()
            print(f"✅ Documents table accessible (count: {count})")
        
        print("\n🎉 All database tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_database()
