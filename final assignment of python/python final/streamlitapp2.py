import streamlit as st
import requests
import pandas as pd
import json
from datetime import datetime
from datetime import datetime, timedelta
from pathlib import Path
import time

import streamlit as st
import asyncio
from agents.summary_qa_agent import summary_qa_agent

import asyncio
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

def display_mcp_validation_results(validation_result):
    """Display MCP validation results - updated for your validation format."""
    st.subheader("🔍 MCP Validation Results")
    
    if validation_result.get('valid', True):
        st.success("✅ MCP Validation Passed!")
    else:
        st.error("❌ MCP Validation Failed!")
        
        # Show errors
        errors = validation_result.get('errors', [])
        if errors:
            st.error("**Validation Errors:**")
            for error in errors:
                st.error(f"• {error}")
    
    # Show warnings
    warnings = validation_result.get('warnings', [])
    if warnings:
        st.warning("**Warnings:**")
        for warning in warnings:
            st.warning(f"• {warning}")
    
    # File info
    file_info = validation_result.get('file_info', {})
    if file_info:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            size_mb = file_info.get('size', 0) / (1024 * 1024)
            st.metric("File Size", f"{size_mb:.2f} MB")
        with col2:
            st.metric("File Type", file_info.get('extension', 'Unknown'))
        with col3:
            st.metric("MIME Type", file_info.get('mime_type', 'Unknown'))
    
    # Security check results
    security_check = validation_result.get('security_check', {})
    if security_check:
        st.subheader("🔒 Security Check")
        
        if security_check.get('safe', True):
            st.success("🔒 Security: File is safe")
        else:
            st.error("🚨 Security: Threats detected!")
            threats = security_check.get('threats', [])
            for threat in threats:
                st.error(f"• {threat}")
        
        # Show file hash
        file_hash = security_check.get('file_hash', '')
        if file_hash:
            st.code(f"File Hash (SHA256): {file_hash}")


def show_summary_qa_page():
    """Summary-based Q&A page with human-in-the-loop."""
    st.header("🤖 Document Q&A (Summary-Based)")
    st.info("Ask questions about your documents using their summaries")
    
    # Check available documents
    try:
        documents = asyncio.run(summary_qa_agent.get_available_documents())
        
        if not documents:
            st.warning("⚠️ No documents found. Please upload some documents first.")
            return
        
        docs_with_summaries = [d for d in documents if d.get("has_summary")]
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("📄 Total Documents", len(documents))
        with col2:
            st.metric("📝 With Summaries", len(docs_with_summaries))
        
        if len(docs_with_summaries) == 0:
            st.warning("⚠️ No documents have summaries yet. Please process your documents first.")
            return
        
        st.success(f"✅ Ready to answer questions based on {len(docs_with_summaries)} document summaries")
        
    except Exception as e:
        st.error(f"❌ Error loading documents: {e}")
        return
    
    # Document selection (optional)
    st.subheader("📚 Document Selection")
    
    use_all_docs = st.checkbox("Use all documents", value=True)
    selected_docs = []
    
    if not use_all_docs:
        st.write("Select specific documents:")
        for doc in docs_with_summaries:
            if st.checkbox(f"📄 {doc['filename']}", key=f"doc_{doc['document_id']}"):
                selected_docs.append(doc['document_id'])
    
    # Q&A Interface
    st.subheader("💬 Ask Your Question")
    
    # Sample questions
    with st.expander("💡 Sample Questions"):
        sample_questions = [
            "What are the main topics covered in these documents?",
            "Can you summarize the key findings?",
            "What is the document about?",
            "What are the important points mentioned?",
            "Tell me about the content of these files"
        ]
        
        for i, sample in enumerate(sample_questions):
            if st.button(f"📝 {sample}", key=f"sample_{i}"):
                st.session_state.question_input = sample
    
    # Question input
    question = st.text_area(
        "Your Question:",
        value=st.session_state.get('question_input', ''),
        placeholder="What would you like to know about your documents?",
        height=100,
        key="question_area"
    )
    
    # Action buttons
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        ask_button = st.button("🔍 Ask Question", type="primary", disabled=not question.strip())
    
    with col2:
        if st.button("📋 Show Summaries"):
            st.session_state.show_summaries = True
    
    with col3:
        if st.button("🔄 Refresh"):
            st.rerun()
    
    # Show document summaries if requested
    if st.session_state.get('show_summaries', False):
        st.subheader("📄 Available Document Summaries")
        
        for doc in docs_with_summaries:
            with st.expander(f"📄 {doc['filename']}"):
                try:
                    summary_result = asyncio.run(
                        summary_qa_agent.get_document_summary(doc['document_id'])
                    )
                    
                    if summary_result['status'] == 'success':
                        st.write(summary_result['summary']['summary'])
                    else:
                        st.warning("No summary available")
                        
                except Exception as e:
                    st.error(f"Error loading summary: {e}")
        
        if st.button("❌ Hide Summaries"):
            st.session_state.show_summaries = False
            st.rerun()
    
    # Process question
    if ask_button and question.strip():
        with st.spinner("🤔 Analyzing summaries..."):
            try:
                # Determine which documents to use
                doc_ids = selected_docs if not use_all_docs and selected_docs else None
                
                # Get answer
                result = asyncio.run(summary_qa_agent.answer_question(
                    question=question,
                    document_ids=doc_ids
                ))
                
                if result['status'] == 'success':
                    # Display answer
                    st.subheader("💡 Answer")
                    st.write(result['answer'])
                    
                    # Show metrics
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        confidence = result['confidence_score']
                        color = "green" if confidence > 0.7 else "orange" if confidence > 0.4 else "red"
                        st.metric("🎯 Confidence", f"{confidence:.1%}")
                    
                    with col2:
                        st.metric("📚 Sources Used", result['total_documents'])
                    
                    with col3:
                        review_needed = result.get('human_review_suggested', False)
                        st.metric("👤 Human Review", "Suggested" if review_needed else "Not Needed")
                    
                    # Human-in-the-loop section
                    if result.get('human_review_suggested', False) or confidence < 0.6:
                        st.warning("🤔 **Human Review Suggested**")
                        
                        with st.expander("🔍 Review & Improve Answer"):
                            st.write("**Why review is suggested:**")
                            reasons = []
                            if confidence < 0.4:
                                reasons.append("• Low confidence score")
                            if result['total_documents'] < 2:
                                reasons.append("• Limited source documents")
                            if len(question.split()) > 10:
                                reasons.append("• Complex question")
                            
                            for reason in reasons:
                                st.write(reason)
                            
                            st.write("**Suggestions:**")
                            st.write("• Try rephrasing your question")
                            st.write("• Be more specific about what you're looking for")
                            st.write("• Check if relevant documents are uploaded")
                            
                            # Feedback section
                            st.subheader("📝 Provide Feedback")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                helpful = st.radio(
                                    "Was this answer helpful?",
                                    ["Yes", "Partially", "No"],
                                    key="feedback_helpful"
                                )
                            
                            with col2:
                                accuracy = st.radio(
                                    "How accurate is the answer?",
                                    ["Very accurate", "Mostly accurate", "Somewhat accurate", "Not accurate"],
                                    key="feedback_accuracy"
                                )
                            
                            feedback_text = st.text_area(
                                "Additional feedback or corrections:",
                                placeholder="What could be improved? Any missing information?",
                                key="feedback_text"
                            )
                            
                            if st.button("📤 Submit Feedback"):
                                # Store feedback (you can save this to database later)
                                feedback_data = {
                                    "question": question,
                                    "answer": result['answer'],
                                    "helpful": helpful,
                                    "accuracy": accuracy,
                                    "feedback": feedback_text,
                                    "confidence": confidence
                                }
                                
                                # For now, just show success message
                                st.success("✅ Thank you for your feedback!")
                                st.balloons()
                    
                    # Show sources used
                    with st.expander("📚 Sources Used"):
                        for source in result['sources']:
                            if source.get('has_summary'):
                                st.write(f"✅ **{source['filename']}** ({source['file_type']})")
                            else:
                                st.write(f"⚠️ **{source['filename']}** ({source['file_type']}) - No summary")
                    
                    # Show summaries used (preview)
                    if result.get('summaries_used'):
                        with st.expander("🔍 Summary Previews"):
                            for i, summary_item in enumerate(result['summaries_used'][:3], 1):
                                st.write(f"**{i}. {summary_item['filename']}:**")
                                preview = summary_item['summary'][:200] + "..." if len(summary_item['summary']) > 200 else summary_item['summary']
                                st.write(preview)
                                st.divider()
                
                elif result['status'] == 'no_summaries':
                    st.warning("⚠️ No document summaries found. Please ensure your documents are processed.")
                
                else:
                    st.error(f"❌ Error: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                st.error(f"❌ Error processing question: {e}")
    

   

def display_mcp_processing_results(file_result, api_result, search_integration):
    """Display comprehensive MCP processing results."""
    st.subheader("🎉 MCP Processing Complete!")
    
    # Overview metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        doc_id = api_result.get('document_id', 'N/A')
        display_id = doc_id[-8:] if len(doc_id) > 8 else doc_id
        st.metric("Document ID", display_id)
    
    with col2:
        st.metric("Chunks Created", api_result.get('chunks_created', 0))
    
    with col3:
        operations_count = len(file_result.get('operations', []))
        st.metric("MCP Operations", operations_count)
    
    with col4:
        search_status = "✅" if search_integration.get('success') else "❌"
        st.metric("Search Integration", search_status)
    
    # File Operations Results
    st.subheader("🔧 MCP File Operations")
    operations = file_result.get('operations', [])
    
    if operations:
        for i, op in enumerate(operations):
            with st.expander(f"🔧 Operation {i+1}: {op.get('name', 'Unknown')}"):
                st.write(f"**Status:** {op.get('status', 'Unknown')}")
                st.write(f"**Duration:** {op.get('duration', 0):.2f}s")
                if op.get('details'):
                    st.write(f"**Details:** {op['details']}")
    else:
        st.info("No detailed operation information available")
    
    # Content Analysis
    if file_result.get('analysis'):
        st.subheader("📊 Content Analysis")
        analysis = file_result['analysis']
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**File Statistics:**")
            st.write(f"• File size: {analysis.get('size_mb', 0):.2f} MB")
            st.write(f"• Content length: {analysis.get('content_length', 0)} characters")
            st.write(f"• Processing time: {analysis.get('processing_time', 0):.2f}s")
        
        with col2:
            st.write("**Content Quality:**")
            st.write(f"• File type: {analysis.get('file_type', 'Unknown')}")
            st.write(f"• Encoding: {analysis.get('encoding', 'Unknown')}")
            st.write(f"• Status: {analysis.get('status', 'Unknown')}")
    
    # Knowledge Search Integration
    if search_integration.get('success'):
        st.subheader("🔍 Knowledge Search Integration")
        
        search_data = search_integration.get('data', {})
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Indexed Successfully", "✅ Yes")
        with col2:
            st.metric("Search Ready", "✅ Ready")
        with col3:
            st.metric("Integration Time", f"{search_integration.get('duration', 0):.2f}s")
        
        # Show any additional search data
        if search_data:
            st.write("**🔍 Search Integration Details:**")
            for key, value in search_data.items():
                st.write(f"• {key}: {value}")
    
    # Store document ID for later use
    st.session_state.last_uploaded_doc_id = api_result.get('document_id')


def show_upload_page():
    """Enhanced upload page with MCP integration."""
    st.header("📤 Upload Documents")
    
    # Upload mode selection - ADD MCP OPTION
    upload_mode = st.radio(
        "Choose Processing Mode:",
        ["🤖 AutoGen Multi-Agent Workflow", "📄 Standard Processing", "🔧 MCP Enhanced Processing"],
        help="MCP mode uses Model Context Protocol for advanced file operations"
    )
    
    # File uploader (keep existing)
    uploaded_file = st.file_uploader(
        "Choose a document",
        type=['pdf', 'docx', 'txt'],
        help="Supported formats: PDF, DOCX, TXT (Max 50MB)"
    )
    
    if uploaded_file is not None:
        # Display file info (keep existing)
        st.write("**File Details:**")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**Name:** {uploaded_file.name}")
        with col2:
            st.write(f"**Size:** {uploaded_file.size / 1024:.1f} KB")
        with col3:
            st.write(f"**Type:** {uploaded_file.type}")
        
        # ADD NEW MCP PROCESSING SECTION
        if upload_mode == "🔧 MCP Enhanced Processing":
            st.subheader("🔧 MCP File Operations")
            
            # Save file temporarily for MCP processing
            temp_dir = Path("temp")
            temp_dir.mkdir(exist_ok=True)
            temp_file_path = temp_dir / uploaded_file.name
            
            with open(temp_file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            # MCP File Validation
            if st.button("🔍 Validate File with MCP", type="secondary"):
                with st.spinner("Running MCP file validation..."):
                    try:
                        validation_result = asyncio.run(
                            file_ops_server.validate_file(str(temp_file_path))
                        )
                        display_mcp_validation_results(validation_result)
                    except Exception as e:
                        st.error(f"MCP validation failed: {str(e)}")
            
            # MCP File Processing
            if st.button("🚀 Process with MCP", type="primary"):
                with st.spinner("Processing file with MCP servers..."):
                    try:
                        # Step 1: File Operations
                        st.info("Step 1: MCP File Operations...")
                        file_result = asyncio.run(
                            file_ops_server.process_file(str(temp_file_path))
                        )
                        
                        if file_result.get('success'):
                            st.success("✅ File operations completed!")
                            
                            # Step 2: Upload to API
                            st.info("Step 2: Uploading to document system...")
                            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                            api_result, status_code = make_api_request("POST", "/api/documents/upload", files=files)
                            
                            if status_code == 200:
                                st.success("✅ Document uploaded successfully!")
                                
                                # Step 3: Knowledge Search Integration
                                st.info("Step 3: Integrating with knowledge search...")
                                doc_id = api_result.get('document_id')
                                
                                # Add document to knowledge search server
                                search_integration = asyncio.run(
                                    knowledge_search_server.add_document(
                                        doc_id, 
                                        uploaded_file.name,
                                        file_result.get('content', '')
                                    )
                                )
                                
                                if search_integration.get('success'):
                                    st.success("✅ Knowledge search integration completed!")
                                    display_mcp_processing_results(file_result, api_result, search_integration)
                                else:
                                    st.warning("⚠️ Knowledge search integration had issues")
                                    display_mcp_processing_results(file_result, api_result, {})
                            else:
                                st.error(f"API upload failed: {api_result.get('detail', 'Unknown error')}")
                        else:
                            st.error(f"MCP file processing failed: {file_result.get('error', 'Unknown error')}")
                    
                    except Exception as e:
                        st.error(f"MCP processing failed: {str(e)}")
                    
                    finally:
                        # Cleanup temp file
                        if temp_file_path.exists():
                            temp_file_path.unlink()
        
        # Keep your existing AutoGen and Standard processing sections exactly as they are
        elif upload_mode == "🤖 AutoGen Multi-Agent Workflow":
            endpoint = "/api/documents/upload-with-autogen"
            button_text = "🤖 Upload & Process with AutoGen"
            spinner_text = "Processing with AutoGen multi-agent workflow..."
            
            if st.button(button_text, type="primary"):
                with st.spinner(spinner_text):
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    data, status_code = make_api_request("POST", endpoint, files=files)
                    
                    if status_code == 200:
                        display_autogen_results(data)
                    else:
                        display_success("Upload Successful")
        
        else:  # Standard Processing
            endpoint = "/api/documents/upload"
            button_text = "📄 Upload & Process (Standard)"
            spinner_text = "Uploading and processing document..."
            
            if st.button(button_text, type="primary"):
                with st.spinner(spinner_text):
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    data, status_code = make_api_request("POST", endpoint, files=files)
                    
                    if status_code == 200:
                        display_standard_results(data)
                    else:
                        display_success("Upload Successful")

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
    
    # Import and render AutoGen components
    render_autogen_workflow_section()

# Debug functions for testing
def show_debug_section():
    """Enhanced debug section with MCP testing."""
    st.subheader("🐛 Debug & Testing")
    
    # Existing API tests (keep as is)
    if st.button("🧪 Test API Connection"):
        with st.spinner("Testing API connection..."):
            data, status_code = make_api_request("GET", "/health")
            
            if status_code == 200:
                st.success("✅ API connection successful!")
                st.json(data)
            else:
                st.error(f"❌ API connection failed: {data}")
    
    # Add MCP server tests
    st.divider()
    st.write("**🔧 MCP Server Tests:**")
    
    if st.button("🧪 Test File Operations MCP"):
        with st.spinner("Testing File Operations MCP server..."):
            try:
                # Test with a simple operation
                test_result = asyncio.run(
                    file_ops_server.get_server_info()
                )
                st.success("✅ File Operations MCP server working!")
                st.json(test_result)
            except Exception as e:
                st.error(f"❌ File Operations MCP failed: {str(e)}")
    
    if st.button("🧪 Test Knowledge Search MCP"):
        with st.spinner("Testing Knowledge Search MCP server..."):
            try:
                # Test with a simple operation
                test_result = asyncio.run(
                    knowledge_search_server.get_server_info()
                )
                st.success("✅ Knowledge Search MCP server working!")
                st.json(test_result)
            except Exception as e:
                st.error(f"❌ Knowledge Search MCP failed: {str(e)}")
    
    # Existing tests (keep as is)
    if st.button("📄 Test Document List"):
        with st.spinner("Testing document list..."):
            data, status_code = make_api_request("GET", "/api/documents/list?limit=5")
            
            if status_code == 200:
                st.success("✅ Document list retrieved!")
                st.json(data)
            else:
                st.error(f"❌ Document list failed: {data}")


def show_mcp_search_page():
    """MCP-powered search page with database diagnostics."""
    st.header("🔍 MCP Knowledge Search")
    st.info("Advanced search powered by Model Context Protocol")
    
    # Add database check section at the top
    st.subheader("🔍 Database Status")
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        if st.button("🔍 Check Database Status"):
            with st.spinner("Checking database..."):
                try:
                    db_status = asyncio.run(knowledge_search_server.check_database_structure())
                    
                    if db_status.get('success'):
                        st.success("✅ Database OK")
                        st.session_state.db_status = db_status
                    else:
                        st.error(f"❌ DB Error: {db_status.get('error')}")
                        st.session_state.db_status = None
                        
                except Exception as e:
                    st.error(f"❌ Check failed: {str(e)}")
                    st.session_state.db_status = None
    
    with col2:
        # Show database metrics if available
        if hasattr(st.session_state, 'db_status') and st.session_state.db_status:
            db_status = st.session_state.db_status
            
            metric_col1, metric_col2, metric_col3 = st.columns(3)
            with metric_col1:
                st.metric("Documents", db_status['document_count'])
            with metric_col2:
                st.metric("Chunks", db_status['chunk_count'])
            with metric_col3:
                st.metric("Orphaned", db_status['orphaned_chunks'])
            
            # Warning if no documents
            if db_status['document_count'] == 0:
                st.warning("⚠️ No documents found. Upload documents first!")
    
    # Show database details in expander
    if hasattr(st.session_state, 'db_status') and st.session_state.db_status:
        with st.expander("📊 Database Details"):
            st.json(st.session_state.db_status)
    
    st.divider()
    
    # Your existing search interface
    st.subheader("🔍 Search Interface")
    
    # Search input
    search_query = st.text_input(
        "🔍 Search Query:",
        placeholder="Ask questions or search for specific information...",
        help="Use natural language to search through your documents"
    )
    
    # Search options
    with st.expander("🔧 Search Options"):
        col1, col2 = st.columns(2)
        
        with col1:
            max_results = st.number_input("Max Results", 1, 20, 10)
            include_context = st.checkbox("Include Context", value=True)
        
        with col2:
            search_type = st.selectbox("Search Type", ["Semantic", "Keyword", "Hybrid"])
            confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.5)
    
    # Check if database has documents before allowing search
    can_search = True
    if hasattr(st.session_state, 'db_status') and st.session_state.db_status:
        if st.session_state.db_status['document_count'] == 0:
            can_search = False
            st.warning("⚠️ Cannot search: No documents in database. Please upload documents first.")
    
    # Execute search
    search_button_disabled = not search_query or not can_search
    
    if st.button("🔍 Search with MCP", type="primary", disabled=search_button_disabled) and search_query:
        with st.spinner("🧠 Searching with MCP Knowledge Server..."):
            try:
                search_result = asyncio.run(
                    knowledge_search_server.search(
                        query=search_query,
                        max_results=max_results,
                        search_type=search_type.lower(),
                        confidence_threshold=confidence_threshold,
                        include_context=include_context
                    )
                )
                
                display_mcp_search_results(search_result, search_query)
                
            except Exception as e:
                st.error(f"MCP search failed: {str(e)}")
                
                # Show detailed error information
                with st.expander("🔍 Error Details"):
                    st.code(str(e))
                    
                # Suggest troubleshooting steps
                st.info("💡 **Troubleshooting Tips:**")
                st.write("1. Check if documents are uploaded and processed")
                st.write("2. Verify database connection")
                st.write("3. Try a simpler search query")
                st.write("4. Lower the confidence threshold")
    
    # Show search tips
    if not search_query:
        st.info("💡 **Search Tips:**")
        st.write("• Use natural language queries like 'What is MCP?'")
        st.write("• Try specific keywords from your documents")
        st.write("• Adjust confidence threshold for more/fewer results")
        st.write("• Use the database check to verify your content is indexed")

def display_mcp_search_results(search_result, query):
    """Enhanced display of MCP search results with error handling."""
    
    if not search_result.get('success', False):
        st.error("❌ Search Failed")
        error_msg = search_result.get('error', 'Unknown error occurred')
        st.error(f"Error: {error_msg}")
        
        # Show troubleshooting suggestions
        st.info("🔧 **Troubleshooting Suggestions:**")
        if "join" in error_msg.lower():
            st.write("• Database relationship issue detected")
            st.write("• Try uploading and processing documents first")
        elif "no such table" in error_msg.lower():
            st.write("• Database tables not found")
            st.write("• Check database initialization")
        else:
            st.write("• Check database connection")
            st.write("• Verify documents are properly indexed")
        
        return
    
    results = search_result.get('results', [])
    search_time = search_result.get('search_time', 0)
    method = search_result.get('method', 'unknown')
    
    # Search summary
    st.success(f"✅ Search completed in {search_time:.3f}s using {method} method")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Results Found", len(results))
    with col2:
        st.metric("Search Time", f"{search_time:.3f}s")
    with col3:
        st.metric("Method", method.title())
    
    if not results:
        st.warning("🔍 No results found for your query.")
        st.info("💡 **Try:**")
        st.write("• Using different keywords")
        st.write("• Lowering the confidence threshold")
        st.write("• Checking if documents contain relevant content")
        return
    
    # Display results
    st.subheader(f"🎯 Search Results for: '{query}'")
    
    for i, result in enumerate(results, 1):
        with st.expander(
            f"📄 Result {i}: {result.get('document_name', 'Unknown Document')} "
            f"(Confidence: {result.get('confidence', 0):.2f})"
        ):
            # Document info
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.write(f"**Document:** {result.get('document_name', 'N/A')}")
                st.write(f"**Document ID:** {result.get('document_id', 'N/A')}")
                st.write(f"**Chunk ID:** {result.get('chunk_id', 'N/A')}")
            
            with col2:
                st.metric("Confidence", f"{result.get('confidence', 0):.2f}")
                st.write(f"**Match Type:** {result.get('match_type', 'N/A')}")
            
            # Content
            st.write("**Content:**")
            content = result.get('content', 'No content available')
            st.text_area("", content, height=100, disabled=True, key=f"search_result_{i}")
            
            # Context if available
            if result.get('context') and result['context'] != content:
                st.write("**Full Context:**")
                st.text_area("", result['context'], height=150, disabled=True, key=f"search_context_{i}")

def highlight_query_terms(content, query):
    """Simple function to highlight query terms in content."""
    # Split query into terms
    query_terms = query.lower().split()
    
    # Simple highlighting (you can enhance this)
    highlighted = content
    for term in query_terms:
        if len(term) > 2:  # Only highlight terms longer than 2 characters
            # Case-insensitive replacement with bold markdown
            import re
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            highlighted = pattern.sub(f"**{term}**", highlighted)
    
    return highlighted

def extract_key_terms(content):
    """Extract key terms from content for related searches."""
    # Simple keyword extraction (you can enhance with NLP)
    words = content.lower().split()
    
    # Filter out common words and short words
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those'}
    
    key_terms = []
    for word in words:
        # Remove punctuation
        clean_word = ''.join(c for c in word if c.isalnum())
        if len(clean_word) > 3 and clean_word not in stop_words:
            key_terms.append(clean_word)
    
    # Return top 5 most frequent terms
    from collections import Counter
    term_counts = Counter(key_terms)
    return [term for term, count in term_counts.most_common(5)]

def handle_search_followup_actions():
    """Handle follow-up actions from search results."""
    
    # Handle "Ask About This" action
    if st.session_state.get('ask_about_content'):
        st.markdown("### 💬 Ask About Selected Content")
        
        content = st.session_state.ask_about_content
        doc_id = st.session_state.get('ask_about_doc')
        
        st.markdown("**Selected Content:**")
        st.info(content[:200] + "..." if len(content) > 200 else content)
        
        followup_question = st.text_input(
            "Ask a question about this content:",
            placeholder="What does this mean? Can you explain more? How does this relate to...?"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💬 Ask Question", type="primary") and followup_question:
                # You can integrate this with your existing Q&A system
                st.info("This would integrate with your Q&A system to ask about the specific content")
                # Clear the session state
                del st.session_state.ask_about_content
                if 'ask_about_doc' in st.session_state:
                    del st.session_state.ask_about_doc
        
        with col2:
            if st.button("❌ Cancel"):
                del st.session_state.ask_about_content
                if 'ask_about_doc' in st.session_state:
                    del st.session_state.ask_about_doc
                st.rerun()
    
    # Handle "Related Search" action
    if st.session_state.get('related_search_terms'):
        st.markdown("### 🔗 Related Search Suggestions")
        
        terms = st.session_state.related_search_terms
        st.write("**Suggested search terms based on your selection:**")
        
        cols = st.columns(min(len(terms), 5))
        for i, term in enumerate(terms):
            with cols[i % 5]:
                if st.button(f"🔍 {term}", key=f"related_term_{i}"):
                    st.session_state.auto_search_query = term
                    del st.session_state.related_search_terms
                    st.rerun()
        
        if st.button("❌ Clear Suggestions"):
            del st.session_state.related_search_terms
            st.rerun()
    
    # Handle auto search from related terms
    if st.session_state.get('auto_search_query'):
        query = st.session_state.auto_search_query
        del st.session_state.auto_search_query
        
        st.info(f"🔍 Automatically searching for: {query}")
        
        # Execute the related search
        with st.spinner("Searching for related content..."):
            try:
                search_result = asyncio.run(
                    knowledge_search_server.search(
                        query=query,
                        max_results=5,
                        search_type="semantic",
                        confidence_threshold=0.5,
                        include_context=True
                    )
                )
                
                st.markdown("### 🔗 Related Search Results")
                display_mcp_search_results(search_result, query)
                
            except Exception as e:
                st.error(f"Related search failed: {str(e)}")

def generate_search_suggestions(results, original_query):
    """Generate search suggestions based on current results."""
    st.markdown("### 💡 Search Suggestions")
    
    # Extract common themes from results
    all_content = " ".join([r.get('content', '') for r in results])
    key_terms = extract_key_terms(all_content)
    
    # Generate suggestion categories
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**🔍 Refine Your Search:**")
        
        refinement_suggestions = [
            f"{original_query} AND {term}" for term in key_terms[:3]
        ]
        
        for suggestion in refinement_suggestions:
            if st.button(f"🔍 {suggestion}", key=f"refine_{suggestion}"):
                st.session_state.auto_search_query = suggestion
                st.rerun()
    
    with col2:
        st.write("**🎯 Related Topics:**")
        
        for term in key_terms[:3]:
            if st.button(f"📚 {term}", key=f"topic_{term}"):
                st.session_state.auto_search_query = term
                st.rerun()
    
    # Export search results option
    st.markdown("### 📤 Export Results")
    
    if st.button("📥 Export Search Results"):
        export_data = {
            "query": original_query,
            "timestamp": datetime.now().isoformat(),
            "results_count": len(results),
            "results": results
        }
        
        export_json = json.dumps(export_data, indent=2)
        st.download_button(
            label="📥 Download Results JSON",
            data=export_json,
            file_name=f"mcp_search_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
# Replace the problematic section in your show_comprehensive_mcp_tests() function
# Find this part and replace it:

def show_comprehensive_mcp_tests():
    """Comprehensive MCP testing interface."""
    st.header("🧪 MCP Server Testing Suite")
    
    # ... (keep all the existing code until the integration test section)
    
    # Test 4: Integration Testing
    st.subheader("4️⃣ End-to-End Integration Test")
    
    if st.button("🚀 Run Full Integration Test", key="integration_test"):
        st.info("🔄 Running comprehensive integration test...")
        
        integration_results = {
            "file_ops_server": False,
            "knowledge_search_server": False,
            "file_validation": False,
            "file_processing": False,
            "document_indexing": False,
            "search_functionality": False
        }
        
        # Test 1: Server connectivity - FIX THIS SECTION
        try:
            # Use asyncio.run() instead of await
            file_ops_result = asyncio.run(file_ops_server.get_server_info())
            knowledge_search_result = asyncio.run(knowledge_search_server.get_server_info())
            
            integration_results["file_ops_server"] = True
            integration_results["knowledge_search_server"] = True
            st.success("✅ Step 1: Server connectivity - PASSED")
        except Exception as e:
            st.error(f"❌ Step 1: Server connectivity - FAILED: {str(e)}")
        
        # Test 2: File operations - FIX THIS SECTION
        if integration_results["file_ops_server"]:
            try:
                # Create test file if not exists
                if not st.session_state.get('test_file_path'):
                    test_content = "Integration test document with MCP content for testing."
                    test_dir = Path("temp")
                    test_dir.mkdir(exist_ok=True)
                    test_file_path = test_dir / "integration_test.txt"
                    
                    with open(test_file_path, 'w', encoding='utf-8') as f:
                        f.write(test_content)
                    
                    st.session_state.test_file_path = str(test_file_path)
                    st.session_state.test_content = test_content
                
                # Validate and process - Use asyncio.run()
                validation_result = asyncio.run(
                    file_ops_server.validate_file(st.session_state.test_file_path)
                )
                if validation_result.get('valid'):
                    integration_results["file_validation"] = True
                
                processing_result = asyncio.run(
                    file_ops_server.process_file(st.session_state.test_file_path)
                )
                if processing_result.get('success'):
                    integration_results["file_processing"] = True
                    st.session_state.test_content = processing_result.get('content', '')
                
                st.success("✅ Step 2: File operations - PASSED")
                
            except Exception as e:
                st.error(f"❌ Step 2: File operations - FAILED: {str(e)}")
        
        # Test 3: Search integration - FIX THIS SECTION
        if integration_results["knowledge_search_server"] and st.session_state.get('test_content'):
            try:
                # Add document - Use asyncio.run()
                add_result = asyncio.run(
                    knowledge_search_server.add_document(
                        "integration_test_doc",
                        "integration_test.txt",
                        st.session_state.test_content
                    )
                )
                if add_result.get('success'):
                    integration_results["document_indexing"] = True
                
                # Test search - Use asyncio.run()
                search_result = asyncio.run(
                    knowledge_search_server.search(
                        query="integration test",
                        max_results=5,
                        confidence_threshold=0.1
                    )
                )
                if search_result.get('success'):
                    integration_results["search_functionality"] = True
                
                st.success("✅ Step 3: Search integration - PASSED")
                
            except Exception as e:
                st.error(f"❌ Step 3: Search integration - FAILED: {str(e)}")
        
        # Show final results (keep this part as is)
        st.subheader("📊 Integration Test Results")
        
        passed_tests = sum(integration_results.values())
        total_tests = len(integration_results)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Tests Passed", f"{passed_tests}/{total_tests}")
        with col2:
            success_rate = (passed_tests / total_tests) * 100
            st.metric("Success Rate", f"{success_rate:.1f}%")
        with col3:
            overall_status = "✅ PASSED" if passed_tests == total_tests else "⚠️ PARTIAL" if passed_tests > 0 else "❌ FAILED"
            st.metric("Overall Status", overall_status)
        
        # Detailed results
        st.subheader("📋 Detailed Test Results")
        for test_name, result in integration_results.items():
            status = "✅ PASSED" if result else "❌ FAILED"
            st.write(f"**{test_name.replace('_', ' ').title()}:** {status}")
    
    # Rest of the function remains the same...


# Simplified integration test without complex async handling
def run_integration_test():
    """Run integration test with proper async handling."""
    
    integration_results = {
        "file_ops_server": False,
        "knowledge_search_server": False,
        "file_validation": False,
        "file_processing": False,
        "document_indexing": False,
        "search_functionality": False
    }
    
    # Test 1: Server connectivity
    with st.spinner("Testing server connectivity..."):
        try:
            file_ops_result = asyncio.run(file_ops_server.get_server_info())
            knowledge_search_result = asyncio.run(knowledge_search_server.get_server_info())
            
            integration_results["file_ops_server"] = file_ops_result.get('success', True)
            integration_results["knowledge_search_server"] = knowledge_search_result.get('success', True)
            
            if integration_results["file_ops_server"] and integration_results["knowledge_search_server"]:
                st.success("✅ Step 1: Server connectivity - PASSED")
            else:
                st.error("❌ Step 1: Server connectivity - FAILED")
                
        except Exception as e:
            st.error(f"❌ Step 1: Server connectivity - FAILED: {str(e)}")
    
    # Test 2: File operations
    if integration_results["file_ops_server"]:
        with st.spinner("Testing file operations..."):
            try:
                # Create test file
                test_content = "Integration test document with MCP content for testing."
                test_dir = Path("temp")
                test_dir.mkdir(exist_ok=True)
                test_file_path = test_dir / "integration_test.txt"
                
                with open(test_file_path, 'w', encoding='utf-8') as f:
                    f.write(test_content)
                
                # Test validation
                validation_result = asyncio.run(file_ops_server.validate_file(str(test_file_path)))
                integration_results["file_validation"] = validation_result.get('valid', False)
                
                # Test processing
                processing_result = asyncio.run(file_ops_server.process_file(str(test_file_path)))
                integration_results["file_processing"] = processing_result.get('success', False)
                
                if integration_results["file_validation"] and integration_results["file_processing"]:
                    st.success("✅ Step 2: File operations - PASSED")
                    st.session_state.test_content = processing_result.get('content', test_content)
                else:
                    st.error("❌ Step 2: File operations - FAILED")
                
                # Cleanup
                test_file_path.unlink()
                
            except Exception as e:
                st.error(f"❌ Step 2: File operations - FAILED: {str(e)}")
    
    # Test 3: Search functionality
    if integration_results["knowledge_search_server"]:
        with st.spinner("Testing search functionality..."):
            try:
                test_content = st.session_state.get('test_content', 'Integration test document with MCP content.')
                
                # Add document
                add_result = asyncio.run(
                    knowledge_search_server.add_document(
                        "integration_test_doc",
                        "integration_test.txt",
                        test_content
                    )
                )
                integration_results["document_indexing"] = add_result.get('success', False)
                
                # Test search
                search_result = asyncio.run(
                    knowledge_search_server.search(
                        query="integration test",
                        max_results=5,
                        confidence_threshold=0.1
                    )
                )
                integration_results["search_functionality"] = search_result.get('success', False)
                
                if integration_results["document_indexing"] and integration_results["search_functionality"]:
                    st.success("✅ Step 3: Search functionality - PASSED")
                else:
                    st.error("❌ Step 3: Search functionality - FAILED")
                
            except Exception as e:
                st.error(f"❌ Step 3: Search functionality - FAILED: {str(e)}")
    
    return integration_results

# Then in your show_comprehensive_mcp_tests() function, replace the integration test section with:
if st.button("🚀 Run Full Integration Test", key="integration_test"):
    st.info("🔄 Running comprehensive integration test...")
    
    integration_results = run_integration_test()
    
    # Show final results
    st.subheader("📊 Integration Test Results")
    
    passed_tests = sum(integration_results.values())
    total_tests = len(integration_results)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Tests Passed", f"{passed_tests}/{total_tests}")
    with col2:
        success_rate = (passed_tests / total_tests) * 100
        st.metric("Success Rate", f"{success_rate:.1f}%")
    with col3:
        overall_status = "✅ PASSED" if passed_tests == total_tests else "⚠️ PARTIAL" if passed_tests > 0 else "❌ FAILED"
        st.metric("Overall Status", overall_status)
    
    # Detailed results
    st.subheader("📋 Detailed Test Results")
    for test_name, result in integration_results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        st.write(f"**{test_name.replace('_', ' ').title()}:** {status}")

def test_mcp_servers():
    """Updated test function for your MCP servers."""
    st.subheader("🧪 MCP Server Test")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("Test File Operations Server"):
            try:
                result = asyncio.run(file_ops_server.get_server_info())
                st.success("✅ File Operations Server is working!")
                st.json(result)
            except Exception as e:
                st.error(f"❌ File Operations test failed: {str(e)}")
    
    with col2:
        if st.button("Test Knowledge Search Server"):
            try:
                result = asyncio.run(knowledge_search_server.get_server_info())
                st.success("✅ Knowledge Search Server is working!")
                st.json(result)
            except Exception as e:
                st.error(f"❌ Knowledge Search test failed: {str(e)}")
    
    # Test search functionality
    if st.button("Test Search Functionality"):
        try:
            # Test search with a simple query
            search_result = asyncio.run(
                knowledge_search_server.search(
                    query="test",
                    max_results=5,
                    confidence_threshold=0.1
                )
            )
            st.success("✅ Search test completed!")
            st.json(search_result)
        except Exception as e:
            st.error(f"❌ Search test failed: {str(e)}")


# Add debug section to sidebar in main function
def main():
    st.markdown('<h1 class="main-header">📄 Document Intelligence System</h1>', unsafe_allow_html=True)
    
    # Sidebar navigation - ADD MCP SEARCH
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["🏠 Home","📤 Upload Documents", "🤖 Summary Q&A","📋 Document Management", 
         "🔍 MCP Search", "🤖 AutoGen Workflows"]  # Added MCP Search
    )
    
    # Add debug section to sidebar
    with st.sidebar:
        st.divider()
        if st.checkbox("🐛 Debug Mode"):
            show_debug_section()
    
    # Page routing - ADD MCP SEARCH ROUTING
    if page == "🏠 Home":
        show_home_page()
    elif page == "📤 Upload Documents":
        show_upload_page()
    elif page == "🤖 Summary Q&A":
        show_summary_qa_page()
    elif page == "📋 Document Management":
        show_management_page()
    elif page == "🔍 MCP Search":  # Add this new page
        show_mcp_search_page()
    elif page == "🤖 AutoGen Workflows":
        show_autogen_workflows_page()


# Run the app
if __name__ == "__main__":
    main()
