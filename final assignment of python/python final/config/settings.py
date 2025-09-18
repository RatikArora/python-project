"""
Configuration management for the Intelligent Document QA Platform.
"""

import os
from typing import Optional, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Settings:
    """Application settings and configuration."""


    
    def __init__(self):
        """Initialize settings from environment variables."""
        # =============================================================================
        # AZURE OPENAI CONFIGURATION
        # =============================================================================
        self.AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
        self.AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
        self.AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview")
        self.AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4.1")
        
        # =============================================================================
        # DATABASE CONFIGURATION
        # =============================================================================
        self.DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:admin@localhost:5432/db_final")
        self.DATABASE_NAME = os.getenv("DATABASE_NAME", "db_final")
        self.DATABASE_USER = os.getenv("DATABASE_USER", "postgres")
        self.DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD", "admin")
        self.DATABASE_HOST = os.getenv("DATABASE_HOST", "localhost")
        self.DATABASE_PORT = int(os.getenv("DATABASE_PORT", "5432"))
        
        # =============================================================================
        # VECTOR DATABASE CONFIGURATION (ChromaDB)
        # =============================================================================
        self.CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
        self.CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
        self.CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "documents")
        
        # =============================================================================
        # EMBEDDING AND PROCESSING CONFIGURATION
        # =============================================================================
        self.VECTOR_DIMENSION = int(os.getenv("VECTOR_DIMENSION", "384"))
        self.EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        self.EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "1536"))
        self.CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
        self.CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
        
        # =============================================================================
        # APPLICATION CONFIGURATION
        # =============================================================================
        self.APP_NAME = os.getenv("APP_NAME", "Intelligent Document QA Platform")
        self.APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
        self.HOST = os.getenv("HOST", "0.0.0.0")
        self.PORT = int(os.getenv("PORT", "8080"))
        self.API_HOST = os.getenv("API_HOST", "0.0.0.0")
        self.API_PORT = int(os.getenv("API_PORT", "8000"))
        self.DEBUG = os.getenv("DEBUG", "true").lower() == "true"
        
        # =============================================================================
        # FILE STORAGE CONFIGURATION
        # =============================================================================
        self.UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
        self.TEMP_DIR = os.getenv("TEMP_DIR", "./temp")
        self.MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "52428800"))
        
        # =============================================================================
        # SECURITY CONFIGURATION
        # =============================================================================
        self.SECRET_KEY = os.getenv("SECRET_KEY", "doc-intelligence-secret-key")
        self.ALLOWED_ORIGINS = [
            "http://localhost:3000",
            "http://localhost:8080", 
            "http://localhost:8501"
        ]
        
        # =============================================================================
        # LOGGING CONFIGURATION
        # =============================================================================
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
        self.LOG_FILE = os.getenv("LOG_FILE", "logs/app.log")
        
        # Create directories
        self._create_directories()
    
    def _create_directories(self):
        """Create necessary directories."""
        os.makedirs(self.UPLOAD_DIR, exist_ok=True)
        os.makedirs(self.TEMP_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(self.LOG_FILE), exist_ok=True)

# Create global settings instance
settings = Settings()


from autogen_ext.models.openai import AzureOpenAIChatCompletionClient

def get_azure_openai_client():
    """Get Azure OpenAI client for agents."""
    try:
        return AzureOpenAIChatCompletionClient(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
            azure_ad_token_provider=None
        )
    except Exception as e:
        print(f"Failed to create Azure OpenAI client: {e}")
        return None
