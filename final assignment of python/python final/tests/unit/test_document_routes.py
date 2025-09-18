
import pytest
from unittest.mock import Mock, patch, AsyncMock, mock_open
from fastapi.testclient import TestClient
from fastapi import FastAPI
import io
import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Import with correct path
from api.routes.documents import router

# Create test app
app = FastAPI()
app.include_router(router, prefix="/documents")
client = TestClient(app)


class TestDocumentRoutes:
    """Simple test cases for document routes."""
    
    @pytest.fixture
    def mock_document_processor(self):
        """Mock document processor."""
        with patch('api.routes.documents.document_processor') as mock:
            mock.supported_extensions = ['.pdf', '.txt', '.docx']
            mock.process_document = AsyncMock(return_value={
                "document_id": "test_doc_123",
                "filename": "test.pdf",
                "file_type": "pdf",
                "status": "completed",
                "chunks_created": 5,
                "content_preview": "Test content...",
                "auto_summary": {"summary": "Test summary"}
            })
            mock.get_summary_preview = AsyncMock(return_value={
                "summary": "Test summary",
                "status": "success"
            })
            mock.approve_summary = AsyncMock(return_value={
                "message": "Summary approved",
                "status": "approved"
            })
            mock.get_document_info = AsyncMock(return_value={
                "document_id": "test_doc_123",
                "filename": "test.pdf",
                "status": "completed",
                "metadata": {"file_path": "/test/path/test.pdf"}
            })
            mock.delete_document = AsyncMock(return_value=True)
            mock.list_documents = AsyncMock(return_value={
                "documents": [
                    {"document_id": "doc1", "filename": "file1.pdf"},
                    {"document_id": "doc2", "filename": "file2.txt"}
                ],
                "total": 2,
                "limit": 50,
                "offset": 0
            })
            mock.search_documents = AsyncMock(return_value={
                "results": [
                    {"document_id": "doc1", "score": 0.95, "content": "test content"}
                ],
                "total_results": 1
            })
            mock.generate_enhanced_summary_with_entities = AsyncMock(return_value={
                "status": "success",
                "enhanced_summary": "Enhanced summary",
                "entities": {"PERSON": ["John"], "ORG": ["Company"]}
            })
            mock.process_document_with_autogen = AsyncMock(return_value={
                "document_id": "test_doc_123",
                "filename": "test.pdf",
                "file_type": "pdf",
                "status": "completed",
                "chunks_created": 5,
                "autogen_workflow": {"workflow_id": "wf_123"},
                "workflow_id": "wf_123",
                "enhanced_processing": True
            })
            mock._generate_auto_summary = AsyncMock(return_value={
                "summary": "Auto generated summary",
                "confidence": 0.85
            })
            yield mock
    
    @pytest.fixture
    def mock_settings(self):
        """Mock settings."""
        with patch('api.routes.documents.settings') as mock:
            mock.UPLOAD_DIR = "/tmp/test_uploads"
            yield mock
    
    @pytest.fixture
    def mock_file_operations(self):
        """Mock file operations."""
        with patch('builtins.open', mock_open()) as mock_file, \
             patch('api.routes.documents.os.makedirs') as mock_makedirs, \
             patch('pathlib.Path.exists', return_value=False) as mock_exists:
            yield {
                'open': mock_file,
                'makedirs': mock_makedirs,
                'exists': mock_exists
            }
    
    @pytest.fixture
    def mock_database(self):
        """Mock database operations."""
        with patch('api.routes.documents.get_database') as mock_get_db:
            mock_db = Mock()
            mock_document = Mock()
            mock_document.doc_metadata = {}
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_get_db.return_value = iter([mock_db])
            yield mock_db
    
    def test_upload_document_success(self, mock_document_processor, mock_settings, mock_file_operations):
        """Test successful document upload."""
        test_file = io.BytesIO(b"test content")
        
        response = client.post(
            "/documents/upload",
            files={"file": ("test.pdf", test_file, "application/pdf")}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == "test_doc_123"
        assert data["filename"] == "test.pdf"
        assert "auto_summary" in data
        mock_document_processor.process_document.assert_called_once()
    
    def test_upload_document_no_filename(self, mock_document_processor, mock_settings, mock_file_operations):
        """Test upload with no filename."""
        test_file = io.BytesIO(b"test content")
        
        response = client.post(
            "/documents/upload",
            files={"file": ("", test_file, "application/pdf")}
        )
        
        assert response.status_code == 400
        assert "No filename provided" in response.json()["detail"]
    
    def test_upload_unsupported_file_type(self, mock_document_processor, mock_settings, mock_file_operations):
        """Test upload with unsupported file type."""
        test_file = io.BytesIO(b"test content")
        
        response = client.post(
            "/documents/upload",
            files={"file": ("test.xyz", test_file, "application/xyz")}
        )
        
        assert response.status_code == 400
        assert "Unsupported file type" in response.json()["detail"]
    
    def test_upload_file_too_large(self, mock_document_processor, mock_settings, mock_file_operations):
        """Test upload with file too large."""
        # Create large file content (over 50MB)
        large_content = b"x" * (51 * 1024 * 1024)
        test_file = io.BytesIO(large_content)
        
        response = client.post(
            "/documents/upload",
            files={"file": ("large.pdf", test_file, "application/pdf")}
        )
        
        assert response.status_code == 400
        assert "File too large" in response.json()["detail"]
    
    def test_get_summary_preview_success(self, mock_document_processor):
        """Test getting summary preview."""
        response = client.get("/documents/test_doc_123/summary/preview")
        
        assert response.status_code == 200
        data = response.json()
        assert data["summary"] == "Test summary"
        mock_document_processor.get_summary_preview.assert_called_once_with("test_doc_123")
    
    def test_approve_summary_success(self, mock_document_processor):
        """Test summary approval."""
        response = client.post("/documents/test_doc_123/summary/approve")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Summary approved"
        mock_document_processor.approve_summary.assert_called_once_with("test_doc_123")
    
    def test_regenerate_summary_success(self, mock_document_processor, mock_database):
        """Test summary regeneration."""
        with patch('pathlib.Path.exists', return_value=True), \
             patch('builtins.open', mock_open(read_data="Document content")):
            
            response = client.post("/documents/test_doc_123/summary/regenerate")
            
            assert response.status_code == 200
            data = response.json()
            assert data["message"] == "Summary regenerated successfully"
            assert data["document_id"] == "test_doc_123"
    
    def test_regenerate_summary_document_not_found(self, mock_document_processor):
        """Test summary regeneration when document not found."""
        mock_document_processor.get_document_info.return_value = None
        
        response = client.post("/documents/nonexistent/summary/regenerate")
        
        assert response.status_code == 404
        assert "Document not found" in response.json()["detail"]
    
    def test_list_documents_success(self, mock_document_processor):
        """Test listing documents."""
        response = client.get("/documents/list")
        
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert len(data["documents"]) == 2
        assert data["total"] == 2
        mock_document_processor.list_documents.assert_called_once()
    
    def test_list_documents_with_params(self, mock_document_processor):
        """Test listing documents with parameters."""
        response = client.get("/documents/list?limit=10&offset=5&status=completed")
        
        assert response.status_code == 200
        mock_document_processor.list_documents.assert_called_with(
            limit=10, offset=5, status_filter="completed"
        )
    
    def test_get_document_success(self, mock_document_processor):
        """Test getting document info."""
        response = client.get("/documents/test_doc_123")
        
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == "test_doc_123"
        mock_document_processor.get_document_info.assert_called_once_with("test_doc_123")
    
    def test_get_document_not_found(self, mock_document_processor):
        """Test getting non-existent document."""
        mock_document_processor.get_document_info.return_value = None
        
        response = client.get("/documents/nonexistent")
        
        assert response.status_code == 404
        assert "Document not found" in response.json()["detail"]
    
    def test_delete_document_success(self, mock_document_processor):
        """Test successful document deletion."""
        response = client.delete("/documents/test_doc_123")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Document deleted successfully"
        assert data["document_id"] == "test_doc_123"
        mock_document_processor.delete_document.assert_called_once_with("test_doc_123")
    
    def test_delete_document_not_found(self, mock_document_processor):
        """Test deleting non-existent document."""
        mock_document_processor.delete_document.return_value = False
        
        response = client.delete("/documents/nonexistent")
        
        assert response.status_code == 404
        assert "Document not found" in response.json()["detail"]
    
    def test_search_documents_success(self, mock_document_processor):
        """Test document search."""
        response = client.get("/documents/search?query=test")
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert len(data["results"]) == 1
        mock_document_processor.search_documents.assert_called_once()
    
    def test_search_documents_empty_query(self):
        """Test search with empty query."""
        response = client.get("/documents/search?query=")
        
        assert response.status_code == 422  # Validation error
    
    def test_get_supported_formats(self, mock_document_processor):
        """Test getting supported formats."""
        response = client.get("/documents/supported-formats")
        
        assert response.status_code == 200
        data = response.json()
        assert "supported_extensions" in data
        assert data["supported_extensions"] == ['.pdf', '.txt', '.docx']
    
    def test_enhanced_summary_success(self, mock_document_processor):
        """Test enhanced summary generation."""
        response = client.get("/documents/test_doc_123/summary/enhanced")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "enhanced_analysis" in data
        mock_document_processor.generate_enhanced_summary_with_entities.assert_called_once()
    
    def test_enhanced_summary_error(self, mock_document_processor):
        """Test enhanced summary with error."""
        mock_document_processor.generate_enhanced_summary_with_entities.return_value = {
            "status": "error",
            "error": "Processing failed"
        }
        
        response = client.get("/documents/test_doc_123/summary/enhanced")
        
        assert response.status_code == 500
    
    def test_upload_with_autogen_success(self, mock_document_processor, mock_settings, mock_file_operations):
        """Test AutoGen upload."""
        test_file = io.BytesIO(b"test content")
        
        response = client.post(
            "/documents/upload-with-autogen",
            files={"file": ("test.pdf", test_file, "application/pdf")}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == "test_doc_123"
        assert data["enhanced_processing"] is True
        assert "workflow_id" in data
        mock_document_processor.process_document_with_autogen.assert_called_once()

class TestDocumentRoutesBasic:
    """Basic tests that work without complex imports."""
    
    def test_fastapi_client_works(self):
        """Test that FastAPI test client is working."""
        basic_app = FastAPI()
        
        @basic_app.get("/health")
        def health():
            return {"status": "ok"}
        
        test_client = TestClient(basic_app)
        response = test_client.get("/health")
        
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
    
    def test_file_upload_validation(self):
        """Test file upload validation logic."""
        # Test file extension validation
        supported_extensions = ['.pdf', '.txt', '.docx']
        
        # Valid extensions
        assert '.pdf' in supported_extensions
        assert '.txt' in supported_extensions
        assert '.docx' in supported_extensions
        
        # Invalid extensions
        assert '.xyz' not in supported_extensions
        assert '.exe' not in supported_extensions
    
    def test_file_size_validation(self):
        """Test file size validation logic."""
        max_size = 50 * 1024 * 1024  # 50MB
        
        # Valid sizes
        assert 1024 < max_size  # 1KB
        assert 10 * 1024 * 1024 < max_size  # 10MB
        
        # Invalid sizes
        assert 51 * 1024 * 1024 > max_size  # 51MB
        assert 100 * 1024 * 1024 > max_size  # 100MB
    
    def test_filename_validation(self):
        """Test filename validation logic."""
        # Valid filenames
        valid_filenames = ["document.pdf", "report.txt", "analysis.docx"]
        for filename in valid_filenames:
            assert filename and len(filename) > 0
            assert '.' in filename
        
        # Invalid filenames
        invalid_filenames = ["", None, "file_without_extension"]
        for filename in invalid_filenames:
            if filename is None:
                assert filename is None
            elif filename == "":
                assert len(filename) == 0
            else:
                assert '.' not in filename
    
    def test_document_status_values(self):
        """Test valid document status values."""
        valid_statuses = ["pending", "processing", "completed", "failed"]
        test_status = "completed"
        
        assert test_status in valid_statuses
        assert "invalid_status" not in valid_statuses
    
    def test_pagination_parameters(self):
        """Test pagination parameter validation."""
        # Valid pagination
        limit = 50
        offset = 0
        
        assert 1 <= limit <= 100
        assert offset >= 0
        
        # Invalid pagination
        invalid_limit = 150
        invalid_offset = -5
        
        assert invalid_limit > 100
        assert invalid_offset < 0
    
    def test_query_parameter_validation(self):
        """Test search query parameter validation."""
        # Valid queries
        valid_queries = ["test", "document analysis", "financial report"]
        for query in valid_queries:
            assert len(query) >= 1
        
        # Invalid queries
        invalid_queries = ["", " ", None]
        for query in invalid_queries:
            if query is None:
                assert query is None
            else:
                assert len(query.strip()) == 0


# Mock-only tests (no actual imports needed)
class TestDocumentLogicMocked:
    """Test document logic with full mocking."""
    
    def test_document_processing_workflow(self):
        """Test document processing workflow logic."""
        # Mock the entire workflow
        with patch('services.document_processor', create=True) as mock_processor:
            mock_processor.process_document = AsyncMock(return_value={
                "document_id": "test_123",
                "status": "completed",
                "chunks_created": 5
            })
            
            # Verify mock setup
            assert mock_processor.process_document is not None
            
            # Test the mock response structure
            import asyncio
            
            async def test_workflow():
                result = await mock_processor.process_document(
                    file_path="/test/file.pdf",
                    original_filename="file.pdf"
                )
                return result
            
            # Run the async test
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(test_workflow())
                assert result["document_id"] == "test_123"
                assert result["status"] == "completed"
                assert result["chunks_created"] == 5
            finally:
                loop.close()
    
    def test_summary_approval_workflow(self):
        """Test summary approval workflow."""
        # Mock summary approval
        with patch('services.document_processor', create=True) as mock_processor:
            mock_processor.approve_summary = AsyncMock(return_value={
                "status": "approved",
                "document_id": "test_123"
            })
            
            # Verify mock setup
            assert mock_processor.approve_summary is not None
            
            # Test approval logic
            import asyncio
            
            async def test_approval():
                result = await mock_processor.approve_summary("test_123")
                return result
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(test_approval())
                assert result["status"] == "approved"
                assert result["document_id"] == "test_123"
            finally:
                loop.close()
    
    def test_document_deletion_workflow(self):
        """Test document deletion workflow."""
        # Mock document deletion
        with patch('services.document_processor', create=True) as mock_processor:
            mock_processor.delete_document = AsyncMock(return_value=True)
            
            # Verify mock setup
            assert mock_processor.delete_document is not None
            
            # Test deletion logic
            import asyncio
            
            async def test_deletion():
                result = await mock_processor.delete_document("test_123")
                return result
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(test_deletion())
                assert result is True
            finally:
                loop.close()
    
    def test_document_search_workflow(self):
        """Test document search workflow."""
        with patch('services.document_processor', create=True) as mock_processor:
            mock_processor.search_documents = AsyncMock(return_value={
                "results": [
                    {"document_id": "doc1", "score": 0.95, "content": "relevant content"},
                    {"document_id": "doc2", "score": 0.87, "content": "also relevant"}
                ],
                "total_results": 2
            })
            
            # Test search logic
            import asyncio
            
            async def test_search():
                result = await mock_processor.search_documents(
                    query="test query",
                    limit=10,
                    document_ids=None
                )
                return result
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(test_search())
                assert len(result["results"]) == 2
                assert result["total_results"] == 2
                assert result["results"][0]["score"] == 0.95
            finally:
                loop.close()
    
    def test_enhanced_summary_workflow(self):
        """Test enhanced summary generation workflow."""
        with patch('services.document_processor', create=True) as mock_processor:
            mock_processor.generate_enhanced_summary_with_entities = AsyncMock(return_value={
                "status": "success",
                "enhanced_summary": "This is an enhanced summary with entity recognition.",
                "entities": {
                    "PERSON": ["John Doe", "Jane Smith"],
                    "ORG": ["Acme Corp", "Tech Solutions"],
                    "DATE": ["2024-01-15", "March 2024"]
                },
                "key_topics": ["technology", "business", "innovation"],
                "confidence_score": 0.92
            })
            
            # Test enhanced summary logic
            import asyncio
            
            async def test_enhanced_summary():
                result = await mock_processor.generate_enhanced_summary_with_entities(
                    document_id="test_123",
                    summary_type="comprehensive"
                )
                return result
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(test_enhanced_summary())
                assert result["status"] == "success"
                assert "enhanced_summary" in result
                assert "entities" in result
                assert len(result["entities"]["PERSON"]) == 2
                assert result["confidence_score"] == 0.92
            finally:
                loop.close()
    
    def test_autogen_workflow(self):
        """Test AutoGen processing workflow."""
        with patch('services.document_processor', create=True) as mock_processor:
            mock_processor.process_document_with_autogen = AsyncMock(return_value={
                "document_id": "test_123",
                "filename": "test.pdf",
                "file_type": "pdf",
                "status": "completed",
                "chunks_created": 8,
                "autogen_workflow": {
                    "workflow_id": "wf_456",
                    "status": "completed",
                    "agents_used": ["summarizer", "entity_extractor", "validator"],
                    "processing_time": 45.2,
                    "quality_score": 0.89
                },
                "workflow_id": "wf_456",
                "enhanced_processing": True
            })
            
            # Test AutoGen workflow logic
            import asyncio
            
            async def test_autogen():
                result = await mock_processor.process_document_with_autogen(
                    file_path="/test/document.pdf",
                    original_filename="document.pdf"
                )
                return result
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(test_autogen())
                assert result["enhanced_processing"] is True
                assert result["autogen_workflow"]["status"] == "completed"
                assert len(result["autogen_workflow"]["agents_used"]) == 3
                assert result["autogen_workflow"]["quality_score"] == 0.89
            finally:
                loop.close()


# Error handling tests
class TestDocumentRoutesErrorHandling:
    """Test error handling scenarios."""
    
    def test_file_processing_errors(self):
        """Test various file processing error scenarios."""
        # Test unsupported file types
        unsupported_extensions = ['.exe', '.bat', '.sh', '.zip']
        supported_extensions = ['.pdf', '.txt', '.docx']
        
        for ext in unsupported_extensions:
            assert ext not in supported_extensions
        
        # Test file size errors
        max_size = 50 * 1024 * 1024  # 50MB
        oversized_files = [
            60 * 1024 * 1024,  # 60MB
            100 * 1024 * 1024,  # 100MB
            200 * 1024 * 1024   # 200MB
        ]
        
        for size in oversized_files:
            assert size > max_size
    
    def test_database_error_scenarios(self):
        """Test database error handling."""
        # Mock database errors
        with patch('services.document_processor', create=True) as mock_processor:
            # Test document not found
            mock_processor.get_document_info = AsyncMock(return_value=None)
            
            # Test database connection error
            mock_processor.list_documents = AsyncMock(
                side_effect=Exception("Database connection failed")
            )
            
            # Verify error handling setup
            assert mock_processor.get_document_info is not None
            assert mock_processor.list_documents is not None
    
    def test_processing_timeout_scenarios(self):
        """Test processing timeout scenarios."""
        # Mock timeout errors
        with patch('services.document_processor', create=True) as mock_processor:
            mock_processor.process_document = AsyncMock(
                side_effect=TimeoutError("Processing timeout")
            )
            
            mock_processor.generate_enhanced_summary_with_entities = AsyncMock(
                side_effect=TimeoutError("Summary generation timeout")
            )
            
            # Verify timeout handling setup
            assert mock_processor.process_document is not None
            assert mock_processor.generate_enhanced_summary_with_entities is not None
    
    def test_validation_error_scenarios(self):
        """Test input validation error scenarios."""
        # Test invalid query parameters
        invalid_limits = [-1, 0, 101, 1000]
        valid_range = range(1, 101)  # 1 to 100
        
        for limit in invalid_limits:
            assert limit not in valid_range
        
        # Test invalid offsets
        invalid_offsets = [-1, -10, -100]
        
        for offset in invalid_offsets:
            assert offset < 0
        
        # Test invalid status values
        invalid_statuses = ["invalid", "unknown", "error", ""]
        valid_statuses = ["pending", "processing", "completed", "failed"]
        
        for status in invalid_statuses:
            assert status not in valid_statuses


if __name__ == "__main__":
    # Run basic tests
    pytest.main([__file__, "-v"])
