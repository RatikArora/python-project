"""
Database configuration and connection management.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from config.settings import settings
from models.document import Base
import asyncio
import logging

logger = logging.getLogger(__name__)

# Database URL from settings
DATABASE_URL = settings.DATABASE_URL

# Create sync engine (for initial setup)
engine = create_engine(DATABASE_URL, echo=settings.DEBUG)

# Create session makers
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


async def init_database():
    """Initialize the database and create tables."""
    try:
        # Use sync engine for table creation (more reliable)
        logger.info("Creating database tables...")
        
        # Create tables using sync engine
        Base.metadata.create_all(bind=engine)
        
        # Test the connection
        with engine.connect() as conn:
            # Enable pgvector extension if available
            try:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
                conn.commit()
                logger.info("Database initialized with pgvector extension")
                Base.metadata.create_all(bind=engine)
            except Exception as e:
                logger.warning(f"tor extension not available: {e}")
            
            # Test table creation
            result = conn.execute(text("SELECT COUNT(*) FROM documents;"))
            count = result.scalar()
            logger.info(f"Documents table accessible (current count: {count})")
            
        
        print("✅ Database tables created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        print(f"❌ Database initialization failed: {e}")
        return False


def get_session():
    """Get sync database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_database_connection():
    """Test database connection."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False


