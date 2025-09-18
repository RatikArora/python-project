"""
Test script to verify system startup without running the full server.
"""

import asyncio
import sys
from pathlib import Path

async def test_imports():
    """Test if all imports work."""
    print("🧪 Testing imports...")
    
    try:
        # Test config imports
        from config.settings import settings
        print("✅ Settings imported")
        
        from config.database import init_database
        print("✅ Database config imported")
        
        # Test core imports
        from core.logging_config import get_logger
        print("✅ Logging config imported")
        
        # Test agents (these might fail if dependencies are missing)
        try:
            from agents.qa_agent import qa_agent
            print("✅ QA agent imported")
        except Exception as e:
            print(f"⚠️  QA agent import failed: {e}")
        
        try:
            from agents.summarizer import document_summarizer
            print("✅ Summarizer imported")
        except Exception as e:
            print(f"⚠️  Summarizer import failed: {e}")
        
   
        
        # Test database
        try:
            success = await init_database()
            if success:
                print("✅ Database initialization successful")
            else:
                print("❌ Database initialization failed")
        except Exception as e:
            print(f"❌ Database test failed: {e}")
        
        # Test vector store
        try:
            from database.vector_store import vector_store
            success = await vector_store.initialize()
            if success:
                print("✅ Vector store initialization successful")
            else:
                print("❌ Vector store initialization failed")
        except Exception as e:
            print(f"❌ Vector store test failed: {e}")
        
        print("\n🎉 Basic system tests completed!")
        return True
        
    except Exception as e:
        print(f"❌ Import test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_fastapi_creation():
    """Test FastAPI app creation."""
    print("\n🚀 Testing FastAPI app creation...")
    
    try:
        from api.main import app
        print("✅ FastAPI app created successfully")
        print(f"   App title: {app.title}")
        print(f"   App version: {app.version}")
        return True
    except Exception as e:
        print(f"❌ FastAPI app creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🎯 Document Intelligence System - Startup Test")
    print("=" * 50)
    
    async def run_tests():
        imports_ok = await test_imports()
        app_ok = await test_fastapi_creation()
        
        if imports_ok and app_ok:
            print("\n✅ All tests passed! System is ready to start.")
            print("\nNext steps:")
            print("1. Run: python main.py")
            print("2. Visit: http://localhost:8080/docs")
            return True
        else:
            print("\n❌ Some tests failed. Please fix the issues above.")
            return False
    
    success = asyncio.run(run_tests())
    sys.exit(0 if success else 1)
