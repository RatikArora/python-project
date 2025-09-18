import streamlit as st
import requests
import pandas as pd
import json
from datetime import datetime
from pathlib import Path
import time
from autogen_workflow import render_autogen_workflow_section

# Import your MCP servers
from mcp_servers.file_operations import FileOperationsMCPServer
from mcp_servers.knowledge_search_server import KnowledgeSearchMCPServer
from autogen_workflow import render_autogen_workflow_section

# Initialize MCP servers
@st.cache_resource
def initialize_mcp_servers():
    """Initialize MCP servers as cached resources."""
    file_ops_server = FileOperationsMCPServer()
    knowledge_search_server = KnowledgeSearchMCPServer()
    return file_ops_server, knowledge_search_server

# Get server instances  
file_ops_server, knowledge_search_server = initialize_mcp_servers()

# Configuration
API_BASE_URL = "http://localhost:8000"

# Page configuration    
st.set_page_config(
    page_title="Document Intelligence System",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS (keep your existing CSS)
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Helper functions (keep your existing helper functions)
def make_api_request(method, endpoint, **kwargs):
    """Make API request with error handling."""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        response = requests.request(method, url, timeout=30, **kwargs)
        return response.json(), response.status_code
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to API server. Please ensure it's running on localhost:8000"}, 500
    except requests.exceptions.Timeout:
        return {"error": "Request timed out. Server might be busy."}, 500
    except Exception as e:
        return {"error": str(e)}, 500

def display_success(message):
    st.markdown(f'<div class="success-box">✅ {message}</div>', unsafe_allow_html=True)

def display_error(message):
    st.markdown(f'<div class="error-box">❌ {message}</div>', unsafe_allow_html=True)

def display_info(message):
    st.markdown(f'<div class="info-box">ℹ️ {message}</div>', unsafe_allow_html=True)

# Main app
def main():
    st.markdown('<h1 class="main-header">📄 Document Intelligence System</h1>', unsafe_allow_html=True)
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["🏠 Home", "📤 Upload Documents", "📋 Document Management", 
         "🔍 Search & Ask", "🤖 AutoGen Workflows"]  
    )
    
    # Page routing
    if page == "🏠 Home":
        show_home_page()
    elif page == "📤 Upload Documents":
        show_upload_page()
    elif page == "📋 Document Management":
        show_management_page()
    elif page == "🤖 AutoGen Workflows":
        show_autogen_workflows_page()

def show_home_page():
    """Home page with system overview."""
    st.header("Welcome to Document Intelligence System")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("📤 Upload")
        st.write("Upload PDF, DOCX, TXT files")
        st.write("Auto-generate summaries")
        st.write("Process with AI agents")
    
    with col2:
        st.subheader("🔍 Search")
        st.write("Ask questions about documents")
        st.write("Get AI-powered answers")
        st.write("Search across all content")
    
    with col3:
        st.subheader("📊 Analyze")
        st.write("Generate insights")
        st.write("Create summaries")
        st.write("Extract key information")
    
    # System status
    st.header("System Status")
    
    with st.spinner("Checking system health..."):
        data, status_code = make_api_request("GET", "/health")
    
    if status_code == 200:
        display_success("System is healthy and ready!")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Database", "✅ Connected")
        with col2:
            vector_status = "✅ Connected" if data.get("vector_store") == "connected" else "❌ Disconnected"
            st.metric("Vector Store", vector_status)
        with col3:
            st.metric("API Version", data.get("version", "1.0.0"))
    else:
        display_error(f"System health check failed: {data.get('error', 'Unknown error')}")
        st.write("**Troubleshooting:**")
        st.write("1. Make sure your FastAPI server is running: `python main.py`")
        st.write("2. Check if the server is accessible at http://localhost:8000")
        st.write("3. Verify your database connection")

def show_upload_page():
    """Document upload page with AutoGen-only option."""
    st.header("📤 Upload Documents")
    
    # Upload mode selection
    upload_mode = st.radio(
        "Choose Processing Mode:",
        ["🤖 AutoGen Multi-Agent Workflow", "📄 Standard Processing"],
        help="AutoGen mode uses multi-agent orchestration with validation and rollback"
    )
    
    # File uploader
    uploaded_file = st.file_uploader(
        "Choose a document",
        type=['pdf', 'docx', 'txt'],
        help="Supported formats: PDF, DOCX, TXT (Max 50MB)"
    )
    
    if uploaded_file is not None:
        # Display file info
        st.write("**File Details:**")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**Name:** {uploaded_file.name}")
        with col2:
            st.write(f"**Size:** {uploaded_file.size / 1024:.1f} KB")
        with col3:
            st.write(f"**Type:** {uploaded_file.type}")
        
        # Choose endpoint based on mode
        if upload_mode == "🤖 AutoGen Multi-Agent Workflow":
            endpoint = "/api/documents/upload-with-autogen"
            button_text = "🤖 Upload & Process with AutoGen"
            spinner_text = "Processing with AutoGen multi-agent workflow..."
        else:
            endpoint = "/api/documents/upload"
            button_text = "📄 Upload & Process (Standard)"
            spinner_text = "Uploading and processing document..."
        
        # Upload button
        if st.button(button_text, type="primary"):
            with st.spinner(spinner_text):
                # Prepare file for upload
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                
                # Make API request
                data, status_code = make_api_request("POST", endpoint, files=files)
                
                if status_code == 200:
                    if upload_mode == "🤖 AutoGen Multi-Agent Workflow":
                        display_autogen_results(data)
                    else:
                        display_standard_results(data)
                else:
                    display_success("Upload Successfull")

def display_autogen_results(data):
    """Display AutoGen workflow results."""
    display_success("Document processed with AutoGen workflow successfully!")
    
    # Basic info
    st.subheader("📋 Processing Results")
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**Document ID:** {data['document_id']}")
        st.write(f"**Status:** {data['status']}")
        st.write(f"**Chunks Created:** {data['chunks_created']}")
    
    with col2:
        st.write(f"**Filename:** {data['filename']}")
        st.write(f"**Enhanced Processing:** {data.get('enhanced_processing', False)}")
        st.write(f"**Workflow ID:** {data.get('workflow_id', 'N/A')}")
    
    # AutoGen workflow results
    autogen_workflow = data.get('autogen_workflow', {})
    if autogen_workflow:
        st.subheader("🤖 AutoGen Workflow Results")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Workflow Status", autogen_workflow.get('status', 'Unknown'))
        with col2:
            st.metric("Steps Completed", len(autogen_workflow.get('steps_completed', [])))
        with col3:
            duration = autogen_workflow.get('duration_seconds', 0)
            st.metric("Duration", f"{duration:.2f}s")
        
        # Show results from each agent
        results = autogen_workflow.get('results', {})
        
        # Summarization results
        if 'summarization' in results:
            st.subheader("📝 AI Summary")
            summary_data = results['summarization']
            
            if 'enhanced_summary' in summary_data:
                enhanced = summary_data['enhanced_summary']
                st.write("**Summary:**")
                st.write(enhanced.get('summary', 'No summary available'))
                
                # Show insights
                if enhanced.get('insights'):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**Key Insights:**")
                        for insight in enhanced['insights']:
                            st.write(f"• {insight}")
                    
                    with col2:
                        st.write("**Themes:**")
                        for theme in enhanced.get('themes', []):
                            st.write(f"• {theme}")
        
        # Entity extraction results
        if 'entity_extraction' in results:
            st.subheader("🏷️ Extracted Entities")
            entity_data = results['entity_extraction']
            
            entities = entity_data.get('entities', {})
            if entities:
                for category, entity_list in entities.items():
                    if entity_list:
                        st.write(f"**{category.replace('_', ' ').title()}:**")
                        for entity in entity_list[:5]:  # Show first 5
                            if isinstance(entity, dict):
                                text = entity.get('text', str(entity))
                                confidence = entity.get('confidence', 0)
                                st.write(f"  • {text} (confidence: {confidence:.2f})")
                            else:
                                st.write(f"  • {entity}")
        
        # Validation results
        validation_results = autogen_workflow.get('validation_results', {})
        if validation_results:
            st.subheader("✅ Validation Results")
            
            for step, validation in validation_results.items():
                if validation.get('is_valid'):
                    st.success(f"✅ {step.title()} validation passed")
                else:
                    st.warning(f"⚠️ {step.title()} validation had issues")
                
                if validation.get('feedback'):
                    st.write(f"**Feedback:** {validation['feedback']}")
        
        # Show detailed workflow data
        if st.expander("📊 Full Workflow Data"):
            st.json(autogen_workflow)
    
    # Store document ID for later use
    st.session_state.last_uploaded_doc_id = data['document_id']

def display_standard_results(data):
    """Display standard processing results."""
    display_success("Document uploaded and processed successfully!")
    
    # Display results
    st.subheader("📋 Processing Results")
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**Document ID:** {data['document_id']}")
        st.write(f"**Status:** {data['status']}")
        st.write(f"**Chunks Created:** {data['chunks_created']}")
    
    with col2:
        st.write(f"**Filename:** {data['filename']}")
        st.write(f"**File Type:** {data['file_type']}")
    
    # Show content preview
    if 'content_preview' in data:
        st.subheader("📄 Content Preview")
        st.text_area("First 500 characters:", data['content_preview'], height=100, disabled=True)
    
    # Store document ID for later use
    st.session_state.last_uploaded_doc_id = data['document_id']

def show_management_page():
    """Document management page."""
    st.header("📋 Document Management")
    
    # Refresh button
    if st.button("🔄 Refresh List"):
        st.rerun()
    
    # Get document list
    with st.spinner("Loading documents..."):
        data, status_code = make_api_request("GET", "/api/documents/list?limit=50")
    
    if status_code == 200 and 'documents' in data:
        documents = data['documents']
        
        if not documents:
            display_info("No documents found. Upload some documents to get started!")
            return
        
        st.write(f"**Total Documents:** {len(documents)}")
        
        # Create DataFrame for better display
        df_data = []
        for doc in documents:
            df_data.append({
                'Filename': doc['original_filename'],
                'Status': doc['processing_status'],
                'Upload Date': doc['upload_timestamp'][:19] if doc['upload_timestamp'] else 'N/A',
                'File Type': doc['file_type'],
                'Size (KB)': f"{doc['file_size'] / 1024:.1f}" if doc['file_size'] else 'N/A',
                'Document ID': doc['document_id']
            })
        
        df = pd.DataFrame(df_data)
        
        # Display documents table
        st.dataframe(df, use_container_width=True)
        
        # Document actions
        st.subheader("📄 Document Actions")
        
        # Select document
        selected_doc = st.selectbox(
            "Select a document for actions:",
            options=[(doc['document_id'], doc['original_filename']) for doc in documents],
            format_func=lambda x: x[1]
        )
        
        if selected_doc:
            doc_id = selected_doc[0]
            doc_name = selected_doc[1]
            
            # Action buttons as individual buttons (no columns)
            st.subheader("📄 Document Actions")
            
            # Preview Summary Button
            if st.button("📄 Preview Summary", key=f"preview_{doc_id}"):
                summary_data, summary_status = make_api_request("GET", f"/api/documents/{doc_id}/summary/preview")
                if summary_status == 200:
                    if summary_data.get('status') == 'success':
                        st.write("**Summary:**")
                        summary = summary_data.get('summary', {})
                        if isinstance(summary, dict):
                            st.write(summary.get('text', 'No summary available'))
                        else:
                            st.write(summary)
                    else:
                        display_error(summary_data.get('message', 'No summary available'))
                else:
                    display_error("Failed to load summary")
            
            # Enhanced Analysis Button
            if st.button("🔍 Enhanced Analysis", key=f"enhanced_{doc_id}"):
                with st.spinner("Generating enhanced analysis..."):
                    enhanced_data, enhanced_status = make_api_request(
                        "GET", 
                        f"/api/documents/{doc_id}/summary/enhanced?summary_type=comprehensive"
                    )
                    
                    if enhanced_status == 200:
                        analysis = enhanced_data.get('enhanced_analysis', {})
                        
                        # Show summary
                        st.write("**📄 Summary:**")
                        st.write(analysis.get('summary', 'No summary available'))
                        
                        st.divider()
                        
                        # Show entities properly
                        entities = analysis.get('entities', {})
                        if entities:
                            st.write("**🏷️ Extracted Entities:**")
                            
                            # Show each entity category
                            for category, entity_list in entities.items():
                                if entity_list and len(entity_list) > 0:
                                    st.write(f"**{category.replace('_', ' ').title()}:**")
                                    
                                    # Display entities in a nice format
                                    if isinstance(entity_list, list):
                                        for entity in entity_list[:10]:  # Show first 10
                                            if isinstance(entity, dict):
                                                entity_text = entity.get('text', str(entity))
                                                confidence = entity.get('confidence', 0)
                                                st.write(f"  • {entity_text} (confidence: {confidence:.2f})")
                                            else:
                                                st.write(f"  • {entity}")
                                    else:
                                        st.write(f"  • {entity_list}")
                                    
                                    st.write("")  # Add spacing
                        else:
                            st.write("**🏷️ No entities extracted**")
                        
                        st.divider()
                        
                        # Show extraction info
                        extraction_info = analysis.get('extraction_info', {})
                        if extraction_info:
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Total Entities", extraction_info.get('total_entities', 0))
                            with col2:
                                methods = extraction_info.get('extraction_methods', {})
                                ai_used = "✅" if methods.get('ai_used') else "❌"
                                st.metric("AI Used", ai_used)
                            with col3:
                                spacy_used = "✅" if methods.get('spacy_used') else "❌"
                                st.metric("spaCy Used", spacy_used)
                        
                        st.divider()
                        
                        # Show insights
                        insights = analysis.get('combined_insights', [])
                        if insights:
                            st.write("**💡 Combined Insights:**")
                            for i, insight in enumerate(insights, 1):
                                st.write(f"{i}. {insight}")
                        
                        # Show entity insights
                        entity_insights = analysis.get('entity_insights', [])
                        if entity_insights:
                            st.write("**🔍 Entity Insights:**")
                            for i, insight in enumerate(entity_insights, 1):
                                st.write(f"{i}. {insight}")
                                
                    else:
                        st.error(f"Enhanced analysis failed: {enhanced_data.get('detail', 'Unknown error')}")
            
            # View AutoGen Results Button
            if st.button("🤖 View AutoGen Results", key=f"autogen_{doc_id}"):
                doc_data, doc_status = make_api_request("GET", f"/api/documents/{doc_id}")
                if doc_status == 200:
                    metadata = doc_data.get('metadata', {})
                    autogen_workflow = metadata.get('autogen_workflow', {})
                    
                    if autogen_workflow:
                        st.write("**🤖 AutoGen Workflow Results:**")
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Status", autogen_workflow.get('status', 'Unknown'))
                        with col2:
                            st.metric("Steps", len(autogen_workflow.get('results', {}).keys()))
                        with col3:
                            st.metric("Workflow ID", autogen_workflow.get('workflow_id', 'N/A')[-8:])
                        
                        # Show results
                        results = autogen_workflow.get('results', {})
                        
                        if 'summarization' in results:
                            st.write("**📝 AutoGen Summary:**")
                            summary = results['summarization'].get('enhanced_summary', {})
                            st.write(summary.get('summary', 'No summary available'))
                        
                        if 'entity_extraction' in results:
                            st.write("**🏷️ AutoGen Entities:**")
                            entities = results['entity_extraction'].get('entities', {})
                            total_entities = sum(len(v) for v in entities.values() if isinstance(v, list))
                            st.write(f"Total entities extracted: {total_entities}")
                        
                        if st.expander("📊 Full AutoGen Data"):
                            st.json(autogen_workflow)
                    else:
                        st.info("No AutoGen workflow data found for this document")
                else:
                    st.error("Failed to load document data")
            
            # Approve Summary Button
            if st.button("✅ Approve Summary", key=f"approve_{doc_id}"):
                approve_data, approve_status = make_api_request("POST", f"/api/documents/{doc_id}/summary/approve")
                if approve_status == 200:
                    display_success("Summary approved!")
                else:
                    display_error(approve_data.get('detail', 'Approval failed'))
            
            # Reprocess Document Button
            if st.button("🔄 Reprocess Document", key=f"reprocess_{doc_id}"):
                with st.spinner("Reprocessing document..."):
                    reprocess_data, reprocess_status = make_api_request("POST", f"/api/documents/{doc_id}/reprocess")
                    if reprocess_status == 200:
                        display_success("Document reprocessed successfully!")
                        st.rerun()
                    else:
                        display_error(reprocess_data.get('detail', 'Reprocessing failed'))
            
            # Delete Document Button (with confirmation)
            if st.button("🗑️ Delete Document", type="secondary", key=f"delete_{doc_id}"):
                if st.session_state.get('confirm_delete') == doc_id:
                    delete_data, delete_status = make_api_request("DELETE", f"/api/documents/{doc_id}")
                    if delete_status == 200:
                        display_success(f"Document '{doc_name}' deleted successfully!")
                        st.session_state.confirm_delete = None
                        st.rerun()
                    else:
                        display_error(delete_data.get('detail', 'Delete failed'))
                        st.session_state.confirm_delete = None
                else:
                    st.session_state.confirm_delete = doc_id
                    st.warning("⚠️ Click again to confirm deletion")
                    st.rerun()

    else:
        display_error(f"Failed to load documents: {data.get('detail', 'Unknown error')}")


def show_autogen_workflows_page():
    """Dedicated AutoGen workflows page."""
    st.header("🤖 AutoGen Multi-Agent Workflows")
    
    # Import and render AutoGen components
    render_autogen_workflow_section()

# Debug functions for testing
def show_debug_section():
    """Debug section for testing API connectivity."""
    st.subheader("🐛 Debug & Testing")
    
    if st.button("🧪 Test API Connection"):
        with st.spinner("Testing API connection..."):
            data, status_code = make_api_request("GET", "/health")
            
            if status_code == 200:
                st.success("✅ API connection successful!")
                st.json(data)
            else:
                st.error(f"❌ API connection failed: {data}")
    
    if st.button("📄 Test Document List"):
        with st.spinner("Testing document list..."):
            data, status_code = make_api_request("GET", "/api/documents/list?limit=5")
            
            if status_code == 200:
                st.success("✅ Document list retrieved!")
                st.json(data)
            else:
                st.error(f"❌ Document list failed: {data}")
    
    if st.button("🔍 Test Vector Search"):
        with st.spinner("Testing vector search..."):
            data, status_code = make_api_request("GET", "/api/documents/search?query=test&limit=3")
            
            if status_code == 200:
                st.success("✅ Vector search working!")
                st.json(data)
            else:
                st.error(f"❌ Vector search failed: {data}")

# Add debug section to sidebar in main function
def main():
    st.markdown('<h1 class="main-header">📄 Document Intelligence System</h1>', unsafe_allow_html=True)
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["🏠 Home", "📤 Upload Documents", "📋 Document Management", "🤖 AutoGen Workflows"]  
    )
    
    # Add debug section to sidebar
    with st.sidebar:
        st.divider()
        if st.checkbox("🐛 Debug Mode"):
            show_debug_section()
    
    # Page routing
    if page == "🏠 Home":
        show_home_page()
    elif page == "📤 Upload Documents":
        show_upload_page()
    elif page == "📋 Document Management":
        show_management_page()
    elif page == "🤖 AutoGen Workflows":
        show_autogen_workflows_page()

# Run the app
if __name__ == "__main__":
    main()
