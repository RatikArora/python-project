

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

async def fix_validator():
    """Fix validator agent initialization."""
    
    print("🔧 Fixing Validator Agent")
    print("=" * 30)
    
    try:
        from agents.validator import validator_agent
        
        print("1️⃣ Checking validator status...")
        print(f"   Initialized: {validator_agent.initialized}")
        
        if not validator_agent.initialized:
            print("2️⃣ Initializing validator...")
            success = await validator_agent.initialize()
            
            if success:
                print("   ✅ Validator initialized successfully")
            else:
                print("   ❌ Validator initialization failed")
                
                # Try manual initialization
                print("3️⃣ Trying manual initialization...")
                try:
                    from config.settings import settings
                    from openai import AzureOpenAI
                    
                    # Create client manually
                    client = AzureOpenAI(
                        api_key=settings.AZURE_OPENAI_API_KEY,
                        api_version=settings.AZURE_OPENAI_API_VERSION,
                        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT
                    )
                    
                    # Test connection
                    test_response = client.chat.completions.create(
                        model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
                        messages=[{"role": "user", "content": "Test"}],
                        max_tokens=10
                    )
                    
                    print("   ✅ Azure OpenAI connection working")
                    
                    # Set validator as initialized
                    validator_agent.client = client
                    validator_agent.initialized = True
                    
                    print("   ✅ Validator manually initialized")
                    
                except Exception as e:
                    print(f"   ❌ Manual initialization failed: {e}")
        else:
            print("   ✅ Validator already initialized")
        
        # Test validator
        print("4️⃣ Testing validator...")
        try:
            test_result = await validator_agent.validate_summary(
                original_text="This is a test.",
                summary="Test summary.",
                summary_type="brief"
            )
            
            if test_result.get("is_valid"):
                print("   ✅ Validator test passed")
            else:
                print("   ⚠️ Validator test returned invalid")
                
        except Exception as e:
            print(f"   ❌ Validator test failed: {e}")
        
        print("\n" + "=" * 30)
        print("🎯 Validator Fix Complete!")
        
    except Exception as e:
        print(f"❌ Fix failed: {e}")

if __name__ == "__main__":
    asyncio.run(fix_validator())
