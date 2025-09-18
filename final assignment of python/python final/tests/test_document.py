

import requests
import tempfile
import os

def create_test_document():
    """Create and upload a test document with content."""
    
    print("📄 Creating Test Document")
    print("=" * 30)
    
    # Create test content
    test_content = """
    # AutoGen Workflow Test Document
    
    This is a comprehensive test document for the AutoGen workflow system.
    
    ## Introduction
    This document contains various types of content to test the multi-agent processing capabilities.
    
    ## Key Information
    - **System**: Document Intelligence with AutoGen
    - **Purpose**: Testing workflow processing
    - **Agents**: Summarizer, Entity Extractor, Validator
    - **Features**: Cross-agent validation, rollback mechanisms
    
    ## Technical Details
    The AutoGen system uses multiple specialized agents:
    
    1. **Summarizer Agent**: Creates summaries of different types
    2. **Entity Extraction Agent**: Identifies and extracts entities
    3. **Validator Agent**: Validates outputs from other agents
    4. **Orchestrator**: Coordinates the workflow between agents
    
    ## Sample Data
    - Company: Deloitte
    - Location: New York, NY
    - Date: 2024
    - Technology: Azure OpenAI, FastAPI, Streamlit
    
    ## Conclusion
    This document provides sufficient content for testing all AutoGen workflow capabilities
    including summarization, entity extraction, and validation processes.
    """
    
    base_url = "http://localhost:8000"
    
    try:
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(test_content)
            temp_file_path = f.name
        
        print(f"✅ Created test file: {temp_file_path}")
        print(f"   Content length: {len(test_content)} characters")
        
        # Upload the document
        print(f"\n📤 Uploading test document...")
        
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('autogen_test_document.txt', f, 'text/plain')}
            
            response = requests.post(
                f"{base_url}/api/documents/upload",
                files=files
            )
        
        # Clean up temp file
        os.unlink(temp_file_path)
        
        if response.status_code == 200:
            result = response.json()
            doc_id = result.get("document_id")
            
            print(f"✅ Document uploaded successfully")
            print(f"   Document ID: {doc_id}")
            print(f"   Status: {result.get('status')}")
            
            # Wait a moment for processing
            print(f"\n⏳ Waiting for processing to complete...")
            import time
            time.sleep(3)
            
            # Check document status
            doc_response = requests.get(f"{base_url}/api/documents/{doc_id}")
            if doc_response.status_code == 200:
                doc_data = doc_response.json()
                document = doc_data.get("document", {})
                
                print(f"✅ Document processed")
                print(f"   Status: {document.get('processing_status')}")
                print(f"   Chunks: {document.get('chunk_count', 0)}")
                
                # Test workflow with this document
                print(f"\n🚀 Testing AutoGen workflow...")
                
                workflow_response = requests.post(
                    f"{base_url}/api/workflows/execute-quick",
                    json={
                        "document_id": doc_id,
                        "workflow_type": "full"
                    }
                )
                
                if workflow_response.status_code == 200:
                    workflow_result = workflow_response.json()
                    result = workflow_result.get("workflow_result", {})
                    
                    print(f"✅ Workflow completed successfully!")
                    print(f"   Status: {result.get('status')}")
                    print(f"   Duration: {result.get('duration_seconds', 0):.2f}s")
                    print(f"   Steps: {len(result.get('steps_completed', []))}")
                    print(f"   Workflow ID: {result.get('workflow_id')}")
                    
                    return doc_id, result.get('workflow_id')
                    
                else:
                    print(f"❌ Workflow failed: {workflow_response.status_code}")
                    print(f"   Response: {workflow_response.text}")
                    return doc_id, None
            
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return None, None
            
    except Exception as e:
        print(f"❌ Test document creation failed: {e}")
        return None, None
    
    print("\n" + "=" * 30)
    print("🎯 Test Document Creation Complete!")

if __name__ == "__main__":
    create_test_document()
