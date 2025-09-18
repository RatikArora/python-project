"""
debug_autogen_flow.py - Debug the AutoGen workflow execution
"""

import requests
import tempfile
import os
import time
import json

def debug_autogen_flow():
    """Debug the complete AutoGen flow step by step."""
    
    print("🔍 Debugging AutoGen Flow")
    print("=" * 40)
    
    base_url = "http://localhost:8000"
    
    # Test content
    test_content = """
    # AutoGen Debug Test
    
    This is a test document for debugging the AutoGen workflow system.
    
    ## Content for Testing
    - Multi-agent processing
    - Document summarization
    - Entity extraction
    - Validation workflows
    
    ## Test Data
    Company: Deloitte
    Location: New York
    Technology: Azure OpenAI
    
    This document should trigger all AutoGen agents for comprehensive testing.
    """
    
    try:
        # Step 1: Check AutoGen orchestrator status
        print("1️⃣ Checking AutoGen Orchestrator...")
        
        health_response = requests.get(f"{base_url}/api/workflows/health")
        if health_response.status_code == 200:
            health = health_response.json()
            print(f"   ✅ Orchestrator healthy: {health.get('healthy')}")
            print(f"   ✅ Initialized: {health.get('initialized')}")
        else:
            print(f"   ❌ Health check failed: {health_response.status_code}")
            return
        
        # Step 2: Test detailed health check
        print("\n2️⃣ Testing Detailed Health Check...")
        
        detailed_health = requests.get(f"{base_url}/api/workflows/health-check")
        if detailed_health.status_code == 200:
            result = detailed_health.json()
            health_result = result.get("health_result", {})
            print(f"   ✅ Status: {health_result.get('status')}")
            print(f"   ✅ Summarization: {health_result.get('summarization_working')}")
            print(f"   ✅ Entity Extraction: {health_result.get('entity_extraction_working')}")
        
        # Step 3: Upload document and monitor
        print("\n3️⃣ Uploading Test Document...")
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(test_content)
            temp_file_path = f.name
        
        print(f"   📄 Created test file: {len(test_content)} chars")
        
        # Upload with AutoGen
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('debug_autogen_test.txt', f, 'text/plain')}
            
            print(f"   📤 Uploading to /api/documents/upload-with-autogen...")
            response = requests.post(
                f"{base_url}/api/documents/upload-with-autogen",
                files=files
            )
        
        os.unlink(temp_file_path)
        
        if response.status_code == 200:
            result = response.json()
            doc_id = result.get("document_id")
            
            print(f"   ✅ Upload successful!")
            print(f"   📄 Document ID: {doc_id}")
            print(f"   📊 Status: {result.get('status')}")
            
            # Step 4: Monitor processing
            print(f"\n4️⃣ Monitoring AutoGen Processing...")
            
            for i in range(10):  # Check for 10 seconds
                time.sleep(1)
                
                # Check document status
                doc_response = requests.get(f"{base_url}/api/documents/{doc_id}")
                if doc_response.status_code == 200:
                    doc_data = doc_response.json()
                    document = doc_data.get("document", {})
                    
                    status = document.get('processing_status')
                    print(f"   ⏳ Second {i+1}: Status = {status}")
                    
                    if status == 'completed':
                        print(f"   ✅ Processing completed!")
                        break
                else:
                    print(f"   ❌ Error checking document: {doc_response.status_code}")
            
            # Step 5: Check for AutoGen results
            print(f"\n5️⃣ Checking AutoGen Results...")
            
            doc_response = requests.get(f"{base_url}/api/documents/{doc_id}")
            if doc_response.status_code == 200:
                doc_data = doc_response.json()
                document = doc_data.get("document", {})
                
                print(f"   📊 Processing Status: {document.get('processing_status')}")
                print(f"   📦 Total Chunks: {document.get('total_chunks', 0)}")
                
                # Check metadata for AutoGen results
                metadata = document.get('doc_metadata', {})
                if isinstance(metadata, str):
                    try:
                        metadata = json.loads(metadata)
                    except:
                        metadata = {}
                
                print(f"   🔍 Metadata keys: {list(metadata.keys())}")
                
                # Look for AutoGen specific keys
                autogen_keys = [k for k in metadata.keys() if 'autogen' in k.lower() or 'workflow' in k.lower()]
                if autogen_keys:
                    print(f"   🎯 AutoGen keys found: {autogen_keys}")
                    
                    for key in autogen_keys:
                        print(f"     - {key}: {metadata[key]}")
                else:
                    print(f"   ⚠️ No AutoGen keys found in metadata")
                    
                    # Check if there's a summary (which indicates processing happened)
                    if 'summary' in metadata or 'complete_summary' in metadata:
                        print(f"   ✅ Summary found - basic processing worked")
                        
                        summary_key = 'complete_summary' if 'complete_summary' in metadata else 'summary'
                        summary_data = metadata.get(summary_key, {})
                        if isinstance(summary_data, dict):
                            print(f"     Summary length: {len(summary_data.get('content', ''))}")
                            print(f"     Generated at: {summary_data.get('generated_at', 'Unknown')}")
            
            # Step 6: Check workflow statistics
            print(f"\n6️⃣ Checking Workflow Statistics...")
            
            stats_response = requests.get(f"{base_url}/api/workflows/statistics")
            if stats_response.status_code == 200:
                stats = stats_response.json().get("statistics", {})
                print(f"   📊 Total workflows: {stats.get('total_workflows', 0)}")
                print(f"   ✅ Successful: {stats.get('successful_workflows', 0)}")
                print(f"   ❌ Failed: {stats.get('failed_workflows', 0)}")
                
                if stats.get('total_workflows', 0) > 0:
                    print(f"   🎉 Workflows are being tracked!")
                else:
                    print(f"   ⚠️ No workflows in statistics - tracking issue")
            
            return doc_id
            
        else:
            print(f"   ❌ Upload failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Debug failed: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    finally:
        print(f"\n" + "=" * 40)
        print(f"🎯 AutoGen Debug Complete!")

def test_direct_workflow():
    """Test if we can trigger AutoGen workflow directly."""
    
    print(f"\n🚀 Testing Direct Workflow Trigger...")
    print(f"-" * 30)
    
    base_url = "http://localhost:8000"
    
    try:
        # Get a recent document
        response = requests.get(f"{base_url}/api/documents/list")
        if response.status_code == 200:
            data = response.json()
            documents = data.get("documents", [])
            
            if documents:
                # Get the most recent document
                recent_doc = documents[0]
                doc_id = recent_doc.get('document_id')
                
                print(f"   📄 Using document: {recent_doc.get('original_filename')}")
                print(f"   🆔 Document ID: {doc_id}")
                
                # Try to trigger AutoGen workflow directly
                workflow_data = {
                    "document_id": doc_id,
                    "workflow_type": "full"
                }
                
                # Check if there's a direct workflow endpoint
                endpoints_to_try = [
                    "/api/workflows/execute",
                    "/api/workflows/run",
                    "/api/workflows/start",
                    "/api/autogen/execute",
                    "/api/autogen/run"
                ]
                
                for endpoint in endpoints_to_try:
                    print(f"   🔄 Trying {endpoint}...")
                    
                    try:
                        workflow_response = requests.post(
                            f"{base_url}{endpoint}",
                            json=workflow_data
                        )
                        
                        if workflow_response.status_code == 200:
                            print(f"   ✅ Workflow started via {endpoint}!")
                            result = workflow_response.json()
                            print(f"   📊 Result: {result}")
                            return True
                        elif workflow_response.status_code == 404:
                            print(f"   ⚠️ {endpoint} not found")
                        else:
                            print(f"   ❌ {endpoint} failed: {workflow_response.status_code}")
                            
                    except Exception as e:
                        print(f"   ❌ Error with {endpoint}: {e}")
                
                print(f"   ⚠️ No direct workflow endpoints found")
                return False
            
        return False
        
    except Exception as e:
        print(f"❌ Direct workflow test failed: {e}")
        return False

if __name__ == "__main__":
    # Run the debug flow
    doc_id = debug_autogen_flow()
    
    # Try direct workflow trigger
    test_direct_workflow()
    
    print(f"\n💡 Next Steps:")
    print(f"1. Check your server logs for AutoGen workflow execution")
    print(f"2. Look for workflow_* log entries")
    print(f"3. The AutoGen system may be working but not storing results properly")
