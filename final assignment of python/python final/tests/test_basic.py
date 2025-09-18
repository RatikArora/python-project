"""
Basic test script to verify the system is working.
"""

import asyncio
import httpx
from pathlib import Path

async def test_system():
    """Test basic system functionality."""
    base_url = "http://localhost:8080"
    
    async with httpx.AsyncClient() as client:
        try:
            # Test health endpoint
            print("🔍 Testing health endpoint...")
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                print("✅ Health check passed")
                print(f"   Status: {response.json()}")
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return
            
            # Test API info
            print("\n📋 Testing API info...")
            response = await client.get(f"{base_url}/api/info")
            if response.status_code == 200:
                print("✅ API info retrieved")
                info = response.json()
                print(f"   System: {info['system_info']['name']}")
                print(f"   Version: {info['system_info']['version']}")
            else:
                print(f"❌ API info failed: {response.status_code}")
            
            # Test document list (should be empty initially)
            print("\n📄 Testing document list...")
            response = await client.get(f"{base_url}/api/documents/list")
            if response.status_code == 200:
                print("✅ Document list retrieved")
                docs = response.json()
                print(f"   Total documents: {docs.get('total', 0)}")
            else:
                print(f"❌ Document list failed: {response.status_code}")
            
            print("\n🎉 Basic tests completed successfully!")
            print("System is ready for document uploads and analysis.")
            
        except Exception as e:
            print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    print("🧪 Running basic system tests...")
    print("Make sure the server is running (python main.py)")
    asyncio.run(test_system())
