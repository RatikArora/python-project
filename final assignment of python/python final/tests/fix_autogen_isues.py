
import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

async def fix_autogen_issues():
    """Fix common AutoGen workflow issues."""
    
    print("🔧 AutoGen Issue Fixer")
    print("=" * 40)
    
    try:
        # Import after adding to path
        from agents.autogen_orchestrator import autogen_orchestrator
        from agents.validator import validator_agent 
        from services.document_processor import document_processor
        
        print("\n1️⃣ Checking AutoGen Orchestrator...")
        
        # Fix 1: Reinitialize AutoGen Orchestrator
        try:
            if not autogen_orchestrator.initialized:
                print("   Initializing AutoGen Orchestrator...")
                success = await autogen_orchestrator.initialize()
                if success:
                    print("   ✅ AutoGen Orchestrator initialized")
                else:
                    print("   ❌ AutoGen Orchestrator initialization failed")
            else:
                print("   ✅ AutoGen Orchestrator already initialized")
        except Exception as e:
            print(f"   ❌ AutoGen Orchestrator error: {e}")
        
        print("\n2️⃣ Checking Validator Agent...")
        
        # Fix 2: Reinitialize Validator Agent
        try:
            if not validator_agent.initialized:
                print("   Initializing Validator Agent...")
                success = await validator_agent.initialize()
                if success:
                    print("   ✅ Validator Agent initialized")
                else:
                    print("   ❌ Validator Agent initialization failed")
            else:
                print("   ✅ Validator Agent already initialized")
        except Exception as e:
            print(f"   ❌ Validator Agent error: {e}")
        
        print("\n3️⃣ Testing Quick Workflow...")
        
        # Fix 3: Test a minimal workflow
        try:
            health_result = await autogen_orchestrator.health_check_workflow()
            
            if health_result.get("status") == "healthy":
                print("   ✅ Health check workflow passed")
                print(f"   Duration: {health_result.get('test_duration_seconds', 0):.2f}s")
            else:
                print("   ❌ Health check workflow failed")
                if "error" in health_result:
                    print(f"   Error: {health_result['error']}")
        except Exception as e:
            print(f"   ❌ Health check error: {e}")
        
        print("\n4️⃣ Checking Configuration...")
        
        # Fix 4: Check configuration
        try:
            from config.settings import settings
            
            required_settings = [
                "AZURE_OPENAI_ENDPOINT",
                "AZURE_OPENAI_API_KEY",
                "AZURE_OPENAI_DEPLOYMENT_NAME"
            ]
            
            missing_settings = []
            for setting in required_settings:
                if not getattr(settings, setting, None):
                    missing_settings.append(setting)
            
            if missing_settings:
                print(f"   ❌ Missing settings: {', '.join(missing_settings)}")
                print("   Please check your .env file")
            else:
                print("   ✅ All required settings present")
                
        except Exception as e:
            print(f"   ❌ Configuration check error: {e}")
        
        print("\n5️⃣ Clearing Workflow History...")
        
        # Fix 5: Clear problematic workflow history
        try:
            if hasattr(autogen_orchestrator, 'workflow_history'):
                history_count = len(autogen_orchestrator.workflow_history)
                if history_count > 10:  # Clear if too many workflows
                    autogen_orchestrator.workflow_history = {}
                    print(f"   ✅ Cleared {history_count} old workflows")
                else:
                    print(f"   ✅ Workflow history OK ({history_count} workflows)")
            else:
                print("   ✅ No workflow history to clear")
        except Exception as e:
            print(f"   ❌ History clearing error: {e}")
        
        print("\n" + "=" * 40)
        print("🎯 AutoGen Fix Complete!")
        
        # Provide recommendations
        print("\n📋 Recommendations:")
        print("1. Use Quick Mode (⚡) for faster processing")
        print("2. Check Azure OpenAI service status if issues persist")
        print("3. Restart FastAPI server if agents still don't respond")
        print("4. Monitor workflow timeouts in logs")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure you're running this from the project root directory")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

def run_fix():
    """Run the fix script."""
    asyncio.run(fix_autogen_issues())

if __name__ == "__main__":
    run_fix()
