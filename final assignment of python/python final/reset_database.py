"""
Reset database tables to match the new schema.
"""

import asyncio
from config.database import engine
from models.document import Base
from core.logging_config import get_logger

logger = get_logger(__name__)

async def reset_database():
    """Drop all tables and recreate them."""
    try:
        logger.info("Dropping all existing tables...")
        
        # Drop all tables
        Base.metadata.drop_all(bind=engine)
        logger.info("✅ All tables dropped")
        
        # Recreate all tables
        logger.info("Creating tables with new schema...")
        Base.metadata.create_all(bind=engine)
        logger.info("✅ All tables created with new schema")
        
        print("🎉 Database reset completed successfully!")
        
    except Exception as e:
        logger.error(f"Database reset failed: {e}")
        print(f"❌ Database reset failed: {e}")

if __name__ == "__main__":
    asyncio.run(reset_database())
