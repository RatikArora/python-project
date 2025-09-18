"""
Simple startup script for the Document Intelligence System.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_requirements():
    """Check if required files exist."""
    required_files = [
        ".env",
        "main.py",
        "config/settings.py",
        "config/database.py"
    ]
    
    missing_files = []
    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"   - {file}")
        return False
    
    return True

def install_dependencies():
    """Install required dependencies."""
    try:
        print("📦 Installing dependencies...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements_minimal.txt"
        ])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def run_setup():
    """Run the setup script."""
    try:
        print("⚙️ Running setup...")
        subprocess.check_call([sys.executable, "run_setup.py"])
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Setup failed: {e}")
        return False

def start_server():
    """Start the FastAPI server."""
    try:
        print("🚀 Starting server...")
        print("Server will be available at: http://localhost:8080")
        print("API documentation: http://localhost:8080/docs")
        print("Press Ctrl+C to stop the server")
        
        subprocess.check_call([
            sys.executable, "main.py"
        ])
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"❌ Server failed to start: {e}")

def main():
    """Main startup sequence."""
    print("🎯 Document Intelligence System - First Milestone")
    print("=" * 50)
    
    # Check requirements
    if not check_requirements():
        print("\n❌ Please ensure all required files are present")
        return
    
    # Check if .env has been configured
    if not os.getenv("AZURE_OPENAI_API_KEY"):
        print("\n⚠️  Please configure your .env file with Azure OpenAI credentials")
        print("   Update AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY")
        response = input("\nContinue anyway? (y/N): ")
        if response.lower() != 'y':
            return
    
    # Install dependencies
    if not install_dependencies():
        return
    
    # Run setup
    if not run_setup():
        return
    
    # Start server
    start_server()

if __name__ == "__main__":
    main()
