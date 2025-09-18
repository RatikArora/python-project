"""
Setup script to initialize the Document Intelligence System.
"""

import os
import asyncio
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def setup_system():
    """Initialize the system for first run."""
    try:
        print("🚀 Setting up Document Intelligence System...")
        
        # Create required directories
        directories = ["uploads", "logs", "data", "chroma_db"]
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
            print(f"✅ Created directory: {directory}")
        
        # Test basic imports first
        print("🔍 Testing imports...")
        try:
            from config.settings import settings
            print(f"✅ Settings loaded: {settings.APP_NAME}")
        except Exception as e:
            print(f"❌ Settings import failed: {e}")
            return False
        
        # Initialize database
        print("📊 Initializing database...")
        try:
            from config.database import init_database, test_database_connection
            
            # Test connection first
            if test_database_connection():
                print("✅ Database connection successful")
            else:
                print("❌ Database connection failed")
                return False
            
            # Initialize database
            success = await init_database()
            if success:
                print("✅ Database initialized successfully")
            else:
                print("❌ Database initialization failed")
                return False
                
        except Exception as e:
            print(f"❌ Database setup failed: {e}")
            logger.exception("Database setup error:")
            return False
        
        # Initialize vector store
        print("🔍 Initializing vector store...")
        try:
            from database.vector_store import vector_store
            success = await vector_store.initialize()
            if success:
                print("✅ Vector store initialized successfully")
            else:
                print("❌ Vector store initialization failed")
                return False
        except Exception as e:
            print(f"❌ Vector store setup failed: {e}")
            logger.exception("Vector store setup error:")
            return False
        
        print("\n🎉 Setup completed successfully!")
        print("\nNext steps:")
        print("1. Run: python main.py")
        print("2. Visit: http://localhost:8080/docs for API documentation")
        
        return True
        
    except Exception as e:
        print(f"❌ Setup failed: {e}")
        logger.exception("Setup error:")
        return False

def sync_setup():
    """Synchronous setup for testing."""
    try:
        print("🚀 Running synchronous setup...")
        
        # Test database connection
        from config.database import test_database_connection
        if test_database_connection():
            print("✅ Database connection test passed")
        else:
            print("❌ Database connection test failed")
            return False
        
        # Initialize database synchronously
        from config.database import init_database
        import asyncio
        success = asyncio.run(init_database())
        
        if success:
            print("✅ Synchronous database setup completed")
            return True
        else:
            print("❌ Synchronous database setup failed")
            return False
            
    except Exception as e:
        print(f"❌ Synchronous setup failed: {e}")
        return False

if __name__ == "__main__":
    # Try async setup first
    try:
        success = asyncio.run(setup_system())
    except Exception as e:
        print(f"❌ Async setup failed: {e}")
        print("🔄 Trying synchronous setup...")
        success = sync_setup()
    
    if success:
        print("\n🎉 Setup completed!")
    else:
        print("\n❌ Setup failed!")
