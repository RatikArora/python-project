"""
Streamlit components for AutoGen workflow management.
"""

import streamlit as st
import requests
import json
from typing import Dict, Any, Optional
from datetime import datetime

def render_autogen_workflow_section():
    """Render AutoGen workflow management section."""
    st.header("🤖 AutoGen Multi-Agent Workflows")
    
    tab1, tab2, tab3 = st.tabs(["Execute Workflow", "Workflow Status", "Statistics"])
    
    with tab1:
        render_workflow_execution()
    
    with tab2:
        render_workflow_status()
    
    with tab3:
        render_workflow_statistics()

def render_workflow_execution():
    """Render workflow execution interface."""
    st.subheader("Execute AutoGen Workflow")
    
    # Get list of documents
    try:
        response = requests.get("http://localhost:8000/api/documents/list")
        if response.status_code == 200:
            documents = response.json().get("documents", [])
            
            if documents:
                doc_options = {f"{doc['original_filename']} ({doc['id'][:8]})": doc['id'] 
                             for doc in documents if doc['processing_status'] == 'completed'}
                
                if doc_options:
                    selected_doc = st.selectbox(
                        "Select Document",
                        options=list(doc_options.keys()),
                        help="Choose a document to process with AutoGen"
                    )
                    
                    workflow_type = st.selectbox(
                        "Workflow Type",
                        options=["full", "summary_only", "entities_only"],
                        help="Choose the type of workflow to execute"
                    )
                    
                    if st.button("🚀 Execute AutoGen Workflow", type="primary"):
                        document_id = doc_options[selected_doc]
                        
                        with st.spinner("Executing AutoGen workflow..."):
                            try:
                                workflow_response = requests.post(
                                    "http://localhost:8000/api/workflows/execute",
                                    json={
                                        "document_id": document_id,
                                        "workflow_type": workflow_type
                                    }
                                )
                                
                                if workflow_response.status_code == 200:
                                    result = workflow_response.json()
                                    st.success("✅ AutoGen workflow executed successfully!")
                                    
                                    # Display workflow results
                                    workflow_result = result.get("workflow_result", {})
                                    
                                    col1, col2 = st.columns(2)
                                    
                                    with col1:
                                        st.metric("Workflow ID", workflow_result.get("workflow_id", "N/A"))
                                        st.metric("Status", workflow_result.get("status", "Unknown"))
                                        st.metric("Duration", f"{workflow_result.get('duration_seconds', 0):.2f}s")
                                    
                                    with col2:
                                        st.metric("Steps Completed", len(workflow_result.get("steps_completed", [])))
                                        st.metric("Rollback Count", workflow_result.get("rollback_count", 0))
                                        st.metric("Quality Score", f"{workflow_result.get('summary', {}).get('quality_score', 0):.2f}")
                                    
                                    # Show detailed results
                                    if st.expander("📊 Detailed Results"):
                                        st.json(workflow_result)
                                    
                                    # Store workflow ID in session state for status checking
                                    st.session_state.last_workflow_id = workflow_result.get("workflow_id")
                                    
                                else:
                                    st.error(f"❌ Workflow execution failed: {workflow_response.text}")
                                    
                            except Exception as e:
                                st.error(f"❌ Error executing workflow: {str(e)}")
                else:
                    st.warning("No completed documents available for AutoGen processing")
            else:
                st.info("No documents found. Upload some documents first.")
        else:
            st.error("Failed to fetch documents")
            
    except Exception as e:
        st.error(f"Error loading documents: {str(e)}")

def render_workflow_status():
    """Render workflow status checking interface."""
    st.subheader("Workflow Status")
    
    # Input for workflow ID
    workflow_id = st.text_input(
        "Workflow ID",
        value=st.session_state.get("last_workflow_id", ""),
        help="Enter workflow ID to check status"
    )
    
    if workflow_id and st.button("🔍 Check Status"):
        try:
            response = requests.get(f"http://localhost:8000/api/workflows/status/{workflow_id}")
            
            if response.status_code == 200:
                status_data = response.json()["status"]
                
                # Display status information
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Status", status_data.get("status", "Unknown"))
                    st.metric("Document ID", status_data.get("document_id", "N/A")[:8] + "...")
                
                with col2:
                    st.metric("Steps Completed", len(status_data.get("steps_completed", [])))
                    st.metric("Rollback Count", status_data.get("rollback_count", 0))
                
                with col3:
                    duration = status_data.get("duration", 0)
                    st.metric("Duration", f"{duration:.2f}s" if duration else "N/A")
                    
                    start_time = status_data.get("start_time")
                    if start_time:
                        st.metric("Started", datetime.fromisoformat(start_time).strftime("%H:%M:%S"))
                
                # Show validation results if available
                validation_results = status_data.get("validation_results", {})
                if validation_results:
                    st.subheader("🔍 Validation Results")
                    
                    for step, validation in validation_results.items():
                        with st.expander(f"Validation: {step.title()}"):
                            if validation.get("is_valid"):
                                st.success("✅ Validation Passed")
                            else:
                                st.error("❌ Validation Failed")
                            
                            st.write("**Feedback:**", validation.get("feedback", "No feedback available"))
                
                # Show detailed workflow data
                if st.expander("📋 Full Workflow Data"):
                    st.json(status_data)
                    
            elif response.status_code == 404:
                st.warning("Workflow not found")
            else:
                st.error(f"Failed to get workflow status: {response.text}")
                
        except Exception as e:
            st.error(f"Error checking workflow status: {str(e)}")

def render_workflow_statistics():
    """Render workflow statistics."""
    st.subheader("📊 Workflow Statistics")
    
    try:
        response = requests.get("http://localhost:8000/api/workflows/statistics")
        
        if response.status_code == 200:
            stats = response.json()["statistics"]
            
            # Display key metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Workflows", stats.get("total_workflows", 0))
            
            with col2:
                st.metric("Successful", stats.get("successful_workflows", 0))
            
            with col3:
                st.metric("Failed", stats.get("failed_workflows", 0))
            
            with col4:
                st.metric("Success Rate", f"{stats.get('success_rate', 0):.1f}%")
            
            # Average duration
            avg_duration = stats.get("average_duration", 0)
            st.metric("Avg Duration", f"{avg_duration:.2f}s")
            
            # Recent workflows chart
            recent_workflows = stats.get("recent_workflows", [])
            if recent_workflows:
                st.subheader("📈 Recent Workflow Performance")
                
                # Create a simple chart of recent workflow durations
                workflow_data = []
                for workflow in recent_workflows:
                    workflow_data.append({
                        "Workflow": workflow.get("workflow_id", "Unknown")[-8:],  # Last 8 chars
                        "Duration (s)": workflow.get("duration", 0),
                        "Status": workflow.get("status", "Unknown"),
                        "Steps": len(workflow.get("steps_completed", []))
                    })
                
                if workflow_data:
                    st.dataframe(workflow_data, use_container_width=True)
            
            # Health check
            st.subheader("🏥 System Health")
            health_response = requests.get("http://localhost:8000/api/workflows/health")
            
            if health_response.status_code == 200:
                health_data = health_response.json()
                
                if health_data.get("healthy"):
                    st.success("✅ AutoGen Orchestrator is healthy")
                else:
                    st.error("❌ AutoGen Orchestrator has issues")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Initialized", "✅" if health_data.get("initialized") else "❌")
                with col2:
                    st.metric("Workflow History", health_data.get("workflow_history_count", 0))
            else:
                st.error("❌ Unable to check system health")
                
        else:
            st.error(f"Failed to get workflow statistics: {response.text}")
            
    except Exception as e:
        st.error(f"Error loading workflow statistics: {str(e)}")

def render_qa_workflow_section():
    """Render Q&A workflow section."""
    st.subheader("🤔 Q&A Workflow with Validation")
    
    # Question input
    question = st.text_area(
        "Ask a Question",
        placeholder="What is this document about?",
        help="Ask any question about your uploaded documents"
    )
    
    # Document selection (optional)
    try:
        response = requests.get("http://localhost:8000/api/documents/list")
        if response.status_code == 200:
            documents = response.json().get("documents", [])
            completed_docs = [doc for doc in documents if doc['processing_status'] == 'completed']
            
            if completed_docs:
                doc_options = {f"{doc['original_filename']} ({doc['id'][:8]})": doc['id'] 
                             for doc in completed_docs}
                
                selected_docs = st.multiselect(
                    "Select Specific Documents (optional)",
                    options=list(doc_options.keys()),
                    help="Leave empty to search all documents"
                )
                
                document_ids = [doc_options[doc] for doc in selected_docs] if selected_docs else None
                
                # Advanced options
                with st.expander("🔧 Advanced Options"):
                    max_context_chunks = st.slider(
                        "Max Context Chunks",
                        min_value=1,
                        max_value=20,
                        value=10,
                        help="Maximum number of document chunks to use for context"
                    )
                
                if question.strip() and st.button("🚀 Execute Q&A Workflow", type="primary"):
                    with st.spinner("Executing Q&A workflow with validation..."):
                        try:
                            qa_response = requests.post(
                                "http://localhost:8000/api/workflows/qa-workflow",
                                json={
                                    "question": question,
                                    "document_ids": document_ids,
                                    "max_context_chunks": max_context_chunks
                                }
                            )
                            
                            if qa_response.status_code == 200:
                                result = qa_response.json()
                                workflow_result = result.get("workflow_result", {})
                                qa_result = workflow_result.get("qa_result", {})
                                validation = workflow_result.get("validation", {})
                                
                                st.success("✅ Q&A workflow completed!")
                                
                                # Display answer
                                st.subheader("💬 Answer")
                                st.write(qa_result.get("answer", "No answer available"))
                                
                                # Display metrics
                                col1, col2, col3 = st.columns(3)
                                
                                with col1:
                                    confidence = qa_result.get("confidence_score", 0)
                                    st.metric("Confidence", f"{confidence:.2f}")
                                
                                with col2:
                                    context_chunks = len(qa_result.get("context_used", []))
                                    st.metric("Context Chunks", context_chunks)
                                
                                with col3:
                                    validation_status = "✅ Valid" if validation.get("is_valid") else "❌ Invalid"
                                    st.metric("Validation", validation_status)
                                
                                # Show validation details
                                if validation:
                                    with st.expander("🔍 Validation Details"):
                                        st.write("**Validation Result:**", validation.get("validation_result", "Unknown"))
                                        st.write("**Feedback:**", validation.get("feedback", "No feedback"))
                                        st.write("**Original Confidence:**", validation.get("original_confidence", 0))
                                
                                # Show sources
                                sources = qa_result.get("sources", [])
                                if sources:
                                    with st.expander("📚 Sources"):
                                        for i, source in enumerate(sources, 1):
                                            st.write(f"**Source {i}:** {source.get('filename', 'Unknown')}")
                                            st.write(f"Similarity: {source.get('similarity_score', 0):.3f}")
                                            st.write("---")
                                
                                # Show follow-up questions
                                follow_ups = workflow_result.get("follow_up_questions", [])
                                if follow_ups:
                                    st.subheader("🔄 Follow-up Questions")
                                    for i, follow_up in enumerate(follow_ups, 1):
                                        if st.button(f"❓ {follow_up}", key=f"followup_{i}"):
                                            st.session_state.followup_question = follow_up
                                            st.rerun()
                                
                                # Handle follow-up question selection
                                if hasattr(st.session_state, 'followup_question'):
                                    st.info(f"Selected follow-up: {st.session_state.followup_question}")
                                    if st.button("Ask Follow-up"):
                                        # Set the question and trigger rerun
                                        st.session_state.question = st.session_state.followup_question
                                        del st.session_state.followup_question
                                        st.rerun()
                                
                            else:
                                st.error(f"❌ Q&A workflow failed: {qa_response.text}")
                                
                        except Exception as e:
                            st.error(f"❌ Error executing Q&A workflow: {str(e)}")
            else:
                st.warning("No completed documents available for Q&A")
        else:
            st.error("Failed to fetch documents")
            
    except Exception as e:
        st.error(f"Error loading documents: {str(e)}")

def render_rollback_management():
    """Render rollback management interface."""
    st.subheader("🔄 Rollback Management")
    
    st.info("Rollback allows you to revert workflows that didn't meet quality standards.")
    
    # Get workflow statistics to show recent workflows
    try:
        response = requests.get("http://localhost:8000/api/workflows/statistics")
        
        if response.status_code == 200:
            stats = response.json()["statistics"]
            recent_workflows = stats.get("recent_workflows", [])
            
            if recent_workflows:
                # Create a table of recent workflows
                workflow_options = {}
                for workflow in recent_workflows:
                    workflow_id = workflow.get("workflow_id", "Unknown")
                    status = workflow.get("status", "Unknown")
                    doc_id = workflow.get("document_id", "Unknown")[:8]
                    
                    display_name = f"{workflow_id[-12:]} | {status} | Doc: {doc_id}"
                    workflow_options[display_name] = workflow_id
                
                selected_workflow = st.selectbox(
                    "Select Workflow to Rollback",
                    options=list(workflow_options.keys()),
                    help="Choose a completed workflow to rollback"
                )
                
                if selected_workflow:
                    workflow_id = workflow_options[selected_workflow]
                    
                    # Show workflow details
                    workflow_details = next(
                        (w for w in recent_workflows if w.get("workflow_id") == workflow_id), 
                        None
                    )
                    
                    if workflow_details:
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.metric("Status", workflow_details.get("status", "Unknown"))
                        with col2:
                            st.metric("Steps", len(workflow_details.get("steps_completed", [])))
                        with col3:
                            st.metric("Rollbacks", workflow_details.get("rollback_count", 0))
                    
                    # Rollback button
                    if st.button("🔄 Execute Rollback", type="secondary"):
                        try:
                            rollback_response = requests.post(
                                f"http://localhost:8000/api/workflows/rollback/{workflow_id}"
                            )
                            
                            if rollback_response.status_code == 200:
                                result = rollback_response.json()
                                st.success(f"✅ {result.get('message', 'Rollback initiated')}")
                                st.info(result.get('note', ''))
                            else:
                                st.error(f"❌ Rollback failed: {rollback_response.text}")
                                
                        except Exception as e:
                            st.error(f"❌ Error executing rollback: {str(e)}")
            else:
                st.info("No recent workflows available for rollback")
        else:
            st.error("Failed to get workflow data")
            
    except Exception as e:
        st.error(f"Error loading rollback data: {str(e)}")

# Add this to your render_workflow_execution function

def render_workflow_execution():
    """Render workflow execution interface with quick mode option."""
    st.subheader("Execute AutoGen Workflow")
    
    # Add mode selection
    col1, col2 = st.columns([3, 1])
    
    with col2:
        quick_mode = st.checkbox(
            "⚡ Quick Mode",
            help="Faster processing with minimal validation"
        )
    
    # Get list of documents
    try:
        response = requests.get("http://localhost:8000/api/documents/list")
        if response.status_code == 200:
            documents = response.json().get("documents", [])
            
            if documents:
                doc_options = {f"{doc['original_filename']} ({doc['id'][:8]})": doc['id'] 
                             for doc in documents if doc['processing_status'] == 'completed'}
                
                if doc_options:
                    with col1:
                        selected_doc = st.selectbox(
                            "Select Document",
                            options=list(doc_options.keys()),
                            help="Choose a document to process with AutoGen"
                        )
                    
                    workflow_type = st.selectbox(
                        "Workflow Type",
                        options=["full", "summary_only", "entities_only"],
                        help="Choose the type of workflow to execute"
                    )
                    
                    # Choose endpoint based on mode
                    endpoint = "/api/workflows/execute-quick" if quick_mode else "/api/workflows/execute"
                    button_text = "⚡ Execute Quick Workflow" if quick_mode else "🚀 Execute Full Workflow"
                    
                    if st.button(button_text, type="primary"):
                        document_id = doc_options[selected_doc]
                        
                        with st.spinner(f"Executing {'quick' if quick_mode else 'full'} AutoGen workflow..."):
                            try:
                                workflow_response = requests.post(
                                    f"http://localhost:8000{endpoint}",
                                    json={
                                        "document_id": document_id,
                                        "workflow_type": workflow_type
                                    }
                                )
                                
                                if workflow_response.status_code == 200:
                                    result = workflow_response.json()
                                    mode_text = "Quick" if quick_mode else "Full"
                                    st.success(f"✅ {mode_text} AutoGen workflow executed successfully!")
                                    
                                    # Display workflow results
                                    workflow_result = result.get("workflow_result", {})
                                    
                                    col1, col2, col3 = st.columns(3)
                                    
                                    with col1:
                                        st.metric("Workflow ID", workflow_result.get("workflow_id", "N/A")[-8:])
                                        st.metric("Mode", "⚡ Quick" if quick_mode else "🔄 Full")
                                    
                                    with col2:
                                        st.metric("Status", workflow_result.get("status", "Unknown"))
                                        st.metric("Duration", f"{workflow_result.get('duration_seconds', 0):.2f}s")
                                    
                                    with col3:
                                        st.metric("Steps", len(workflow_result.get("steps_completed", [])))
                                        quality_score = workflow_result.get("summary", {}).get("quality_score", 0)
                                        st.metric("Quality", f"{quality_score:.2f}")
                                    
                                    # Show mode-specific information
                                    if quick_mode:
                                        st.info("⚡ Quick mode: Faster processing with basic validation")
                                    else:
                                        st.info("🔄 Full mode: Complete processing with comprehensive validation")
                                    
                                    # Show detailed results
                                    if st.expander("📊 Detailed Results"):
                                        st.json(workflow_result)
                                    
                                    # Store workflow ID in session state
                                    st.session_state.last_workflow_id = workflow_result.get("workflow_id")
                                    
                                else:
                                    st.error(f"❌ Workflow execution failed: {workflow_response.text}")
                                    
                            except Exception as e:
                                st.error(f"❌ Error executing workflow: {str(e)}")
                else:
                    st.warning("No completed documents available for AutoGen processing")
            else:
                st.info("No documents found. Upload some documents first.")
        else:
            st.error("Failed to fetch documents")
            
    except Exception as e:
        st.error(f"Error loading documents: {str(e)}")

# Add health check section
def render_system_health():
    """Render system health check section."""
    st.subheader("🏥 System Health")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔍 Quick Health Check"):
            with st.spinner("Running health check..."):
                try:
                    response = requests.get("http://localhost:8000/api/workflows/health")
                    
                    if response.status_code == 200:
                        health_data = response.json()
                        
                        if health_data.get("healthy"):
                            st.success("✅ System is healthy")
                        else:
                            st.warning("⚠️ System has issues")
                        # Display health metrics
                        col_a, col_b = st.columns(2)
                        
                        with col_a:
                            st.metric("Status", "✅ Healthy" if health_data.get("healthy") else "❌ Unhealthy")
                            st.metric("Initialized", "✅" if health_data.get("initialized") else "❌")
                        
                        with col_b:
                            st.metric("Workflow History", health_data.get("workflow_history_count", 0))
                            st.metric("Message", health_data.get("message", "Unknown"))
                    
                    else:
                        st.error(f"❌ Health check failed: {response.text}")
                        
                except Exception as e:
                    st.error(f"❌ Health check error: {str(e)}")
    
    with col2:
        if st.button("🧪 Detailed Health Check"):
            with st.spinner("Running detailed health check..."):
                try:
                    response = requests.get("http://localhost:8000/api/workflows/health-check")
                    
                    if response.status_code == 200:
                        detailed_health = response.json()
                        health_result = detailed_health.get("health_result", {})
                        
                        if health_result.get("status") == "healthy":
                            st.success("✅ Detailed health check passed")
                        else:
                            st.error("❌ Detailed health check failed")
                        
                        # Show detailed metrics
                        col_a, col_b = st.columns(2)
                        
                        with col_a:
                            st.metric("Test Duration", f"{health_result.get('test_duration_seconds', 0):.2f}s")
                            st.metric("Summarization", "✅" if health_result.get("summarization_working") else "❌")
                        
                        with col_b:
                            st.metric("Entity Extraction", "✅" if health_result.get("entity_extraction_working") else "❌")
                            st.metric("Coordinator", "✅" if health_result.get("coordinator_initialized") else "❌")
                        
                        # Show error if any
                        if "error" in health_result:
                            st.error(f"Error: {health_result['error']}")
                    
                    else:
                        st.error(f"❌ Detailed health check failed: {response.text}")
                        
                except Exception as e:
                    st.error(f"❌ Detailed health check error: {str(e)}")
    
    # Test validation system
    st.subheader("🔍 Test Validation System")
    
    if st.button("🧪 Test Validation"):
        with st.spinner("Testing validation system..."):
            try:
                response = requests.post("http://localhost:8000/api/workflows/test-validation")
                
                if response.status_code == 200:
                    test_result = response.json()
                    
                    st.success("✅ Validation system test completed")
                    
                    # Show validation test results
                    summary_validation = test_result.get("summary_validation", {})
                    entity_validation = test_result.get("entity_validation", {})
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Summary Validation Test:**")
                        if summary_validation.get("is_valid"):
                            st.success("✅ Summary validation working")
                        else:
                            st.error("❌ Summary validation failed")
                        st.write(f"Status: {summary_validation.get('status', 'Unknown')}")
                    
                    with col2:
                        st.write("**Entity Validation Test:**")
                        if entity_validation.get("is_valid"):
                            st.success("✅ Entity validation working")
                        else:
                            st.error("❌ Entity validation failed")
                        st.write(f"Status: {entity_validation.get('status', 'Unknown')}")
                    
                    # Show validator initialization status
                    validator_init = test_result.get("validator_initialized", False)
                    st.metric("Validator Initialized", "✅" if validator_init else "❌")
                
                else:
                    st.error(f"❌ Validation test failed: {response.text}")
                    
            except Exception as e:
                st.error(f"❌ Validation test error: {str(e)}")

def render_troubleshooting_section():
    """Render troubleshooting and debugging section."""
    st.subheader("🔧 Troubleshooting")
    
    # Common issues and solutions
    with st.expander("🚨 Common Issues & Solutions"):
        st.markdown("""
        **Issue: Workflow gets stuck during validation**
        - Solution: Use Quick Mode (⚡) for faster processing
        - Check system health before running workflows
        - Ensure Azure OpenAI credentials are correct
        
        **Issue: Validation timeouts**
        - Solution: The system now has automatic fallback validation
        - Workflows will continue even if validation times out
        - Check network connectivity to Azure OpenAI
        
        **Issue: AutoGen agents not responding**
        - Solution: Restart the FastAPI server
        - Check Azure OpenAI service status
        - Verify API keys and endpoints in settings
        
        **Issue: Memory or performance issues**
        - Solution: Use Quick Mode for large documents
        - Process smaller document chunks
        - Clear workflow history periodically
        """)
    
    # Debug information
    with st.expander("🐛 Debug Information"):
        if st.button("📊 Get Debug Info"):
            try:
                # Get system statistics
                stats_response = requests.get("http://localhost:8000/api/workflows/statistics")
                health_response = requests.get("http://localhost:8000/api/workflows/health")
                
                debug_info = {
                    "timestamp": datetime.now().isoformat(),
                    "statistics": stats_response.json() if stats_response.status_code == 200 else "Failed to fetch",
                    "health": health_response.json() if health_response.status_code == 200 else "Failed to fetch"
                }
                
                st.json(debug_info)
                
            except Exception as e:
                st.error(f"Failed to get debug info: {str(e)}")
    
    # Clear workflow history
    st.subheader("🧹 Maintenance")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🗑️ Clear Workflow History", type="secondary"):
            st.warning("This would clear workflow history (not implemented in demo)")
            st.info("In production, this would call an API to clear old workflow data")
    
    with col2:
        if st.button("🔄 Restart AutoGen System", type="secondary"):
            st.warning("This would restart the AutoGen system (not implemented in demo)")
            st.info("In production, this would reinitialize all AutoGen agents")

# Update the main workflow section to include health and troubleshooting
def render_autogen_workflow_section():
    """Render AutoGen workflow management section with enhanced features."""
    st.header("🤖 AutoGen Multi-Agent Workflows")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Execute Workflow", 
        "Workflow Status", 
        "Statistics", 
        "System Health",
        "Troubleshooting"
    ])
    
    with tab1:
        render_workflow_execution()
    
    with tab2:
        render_workflow_status()
    
    with tab3:
        render_workflow_statistics()
    
    with tab4:
        render_system_health()
    
    with tab5:
        render_troubleshooting_section()

                        
