
import pytest
from unittest.mock import Mock, patch, AsyncMock, mock_open
import uuid
from pathlib import Path
from datetime import datetime
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from services.document_processor import DocumentProcessor, document_processor


class TestDocumentProcessor:
    """Test cases for DocumentProcessor."""
    
    @pytest.fixture
    def processor(self):
        """Create DocumentProcessor instance."""
        return DocumentProcessor()
    
    @pytest.fixture
    def mock_dependencies(self):
        """Mock all external dependencies."""
        with patch('services.document_processor.get_parser') as mock_get_parser, \
             patch('services.document_processor.get_supported_extensions') as mock_extensions, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('services.document_processor.autogen_orchestrator') as mock_autogen:
            
            # Setup mock returns
            mock_extensions.return_value = ['.pdf', '.txt', '.docx']
            
            # Mock parser
            mock_parser = Mock()
            mock_parser.parse.return_value = {
                'status': 'success',
                'content': 'This is test document content for processing.',
                'metadata': {'pages': 1, 'author': 'Test Author'},
                'structure': {'sections': ['Introduction', 'Content']}
            }
            mock_get_parser.return_value = mock_parser
            
            # Mock database
            mock_db = Mock()
            mock_document = Mock()
            mock_document.id = "test_doc_123"
            mock_document.doc_metadata = {}
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_get_db.return_value = iter([mock_db])
            
            # Mock vector store
            mock_vector_store.store_document_embeddings = AsyncMock(return_value=['chunk1', 'chunk2', 'chunk3'])
            mock_vector_store.get_document_chunks = AsyncMock(return_value=[
                {'chunk_id': 'chunk1', 'content': 'First chunk content'},
                {'chunk_id': 'chunk2', 'content': 'Second chunk content'}
            ])
            mock_vector_store.similarity_search = AsyncMock(return_value=[
                {
                    'document_id': 'test_doc_123',
                    'chunk_id': 'chunk1',
                    'chunk_index': 0,
                    'content': 'Relevant content',
                    'similarity_score': 0.95,
                    'filename': 'test.pdf',
                    'original_filename': 'test.pdf'
                }
            ])
            mock_vector_store.delete_document_embeddings = AsyncMock(return_value=True)
            mock_vector_store.get_vector_stats = AsyncMock(return_value={
                'total_vectors': 100,
                'total_documents': 10
            })
            
            # Mock summarizer
            mock_summarizer.generate_summary = AsyncMock(return_value={
                'summary': 'This is a comprehensive test summary.',
                'word_count': 50,
                'original_word_count': 200,
                'compression_ratio': 0.25,
                'confidence_score': 0.85
            })
            mock_summarizer.generate_key_insights = AsyncMock(return_value={
                'insights': ['Key insight 1', 'Key insight 2'],
                'themes': ['Technology', 'Business']
            })
            mock_summarizer.generate_enhanced_summary_with_entities = AsyncMock(return_value={
                'status': 'success',
                'enhanced_summary': 'Enhanced summary with entities',
                'entities': {'PERSON': ['John Doe'], 'ORG': ['Company']}
            })
            
            # Mock AutoGen
            mock_autogen.process_document_workflow = AsyncMock(return_value={
                'success': True,
                'workflow_id': 'wf_123',
                'status': 'completed',
                'results': {'validation': 'passed'},
                'summary': {'quality_score': 0.9}
            })
            
            yield {
                'parser': mock_parser,
                'db': mock_db,
                'document': mock_document,
                'vector_store': mock_vector_store,
                'summarizer': mock_summarizer,
                'autogen': mock_autogen
            }
    
    @pytest.fixture
    def mock_file_system(self):
        """Mock file system operations."""
        with patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat, \
             patch('pathlib.Path.unlink') as mock_unlink:
            
            mock_stat.return_value.st_size = 1024  # 1KB file
            yield {
                'stat': mock_stat,
                'unlink': mock_unlink
            }
    
    # Test Basic Document Processing
    @pytest.mark.asyncio
    async def test_process_document_success(self, processor, mock_dependencies, mock_file_system):
        """Test successful document processing."""
        with patch('uuid.uuid4', return_value='test_doc_123'):
            result = await processor.process_document(
                file_path="/test/document.pdf",
                original_filename="document.pdf"
            )
        
        assert result['document_id'] == 'test_doc_123'
        assert result['filename'] == 'document.pdf'
        assert result['status'] == 'completed'
        assert result['chunks_created'] == 3
        assert 'auto_summary' in result
        assert 'content_preview' in result
        assert 'full_content' in result
    
    @pytest.mark.asyncio
    async def test_process_document_file_not_found(self, processor, mock_dependencies):
        """Test processing when file doesn't exist."""
        with patch('pathlib.Path.exists', return_value=False):
            with pytest.raises(Exception) as exc_info:
                await processor.process_document("/nonexistent/file.pdf")
            
            assert "File not found" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_process_document_unsupported_format(self, processor, mock_dependencies, mock_file_system):
        """Test processing unsupported file format."""
        with pytest.raises(Exception) as exc_info:
            await processor.process_document("/test/file.xyz")
        
        assert "Unsupported file format" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_process_document_parsing_failed(self, processor, mock_dependencies, mock_file_system):
        """Test processing when parsing fails."""
        # Make parser return failure
        mock_dependencies['parser'].parse.return_value = {
            'status': 'failed',
            'error': 'Parsing error'
        }
        
        with pytest.raises(Exception) as exc_info:
            await processor.process_document("/test/document.pdf")
        
        assert "Parsing failed" in str(exc_info.value)
    
    # Test Summary Operations
    @pytest.mark.asyncio
    async def test_generate_auto_summary_success(self, processor, mock_dependencies):
        """Test successful auto summary generation."""
        result = await processor._generate_auto_summary("test_doc_123", "Test content")
        
        assert result['status'] == 'pending'
        assert 'text' in result
        assert 'insights' in result
        assert 'themes' in result
        assert result['confidence_score'] == 0.85
    
    @pytest.mark.asyncio
    async def test_approve_summary_success(self, processor, mock_dependencies):
        """Test successful summary approval."""
        # Setup document with summary
        mock_dependencies['document'].doc_metadata = {
            'summary': {
                'text': 'Test summary',
                'status': 'pending'
            }
        }
        
        result = await processor.approve_summary("test_doc_123")
        
        assert result['status'] == 'success'
        assert result['message'] == 'Summary approved'
        assert 'summary' in result
    
    @pytest.mark.asyncio
    async def test_approve_summary_no_summary(self, processor, mock_dependencies):
        """Test approving when no summary exists."""
        mock_dependencies['document'].doc_metadata = {}
        
        result = await processor.approve_summary("test_doc_123")
        
        assert result['status'] == 'error'
        assert 'No summary found' in result['message']
    
    @pytest.mark.asyncio
    async def test_get_summary_preview_success(self, processor, mock_dependencies):
        """Test getting summary preview."""
        mock_dependencies['document'].doc_metadata = {
            'summary': {
                'text': 'Complete test summary',
                'insights': ['Insight 1', 'Insight 2'],
                'themes': ['Theme 1', 'Theme 2']
            }
        }
        
        result = await processor.get_summary_preview("test_doc_123")
        
        assert result['status'] == 'success'
        assert result['document_id'] == 'test_doc_123'
        assert 'summary' in result
        assert 'full_summary_text' in result
        assert 'all_insights' in result
        assert 'all_themes' in result
    
    @pytest.mark.asyncio
    async def test_get_summary_preview_no_summary(self, processor, mock_dependencies):
        """Test getting preview when no summary exists."""
        mock_dependencies['document'].doc_metadata = {}
        
        result = await processor.get_summary_preview("test_doc_123")
        
        assert result['status'] == 'error'
        assert 'No summary available' in result['message']
    
    # Test Document Information
    @pytest.mark.asyncio
    async def test_get_document_info_success(self, processor, mock_dependencies):
        """Test getting document information."""
        mock_dependencies['document'].filename = 'test.pdf'
        mock_dependencies['document'].original_filename = 'test.pdf'
        mock_dependencies['document'].file_type = 'pdf'
        mock_dependencies['document'].file_size = 1024
        mock_dependencies['document'].upload_timestamp = datetime.now()
        mock_dependencies['document'].processing_status = 'completed'
        mock_dependencies['document'].doc_metadata = {
            'summary': {'text': 'Test summary'}
        }
        
        result = await processor.get_document_info("test_doc_123")
        
        assert result is not None
        assert result['document_id'] == 'test_doc_123'
        assert result['filename'] == 'test.pdf'
        assert result['file_type'] == 'pdf'
        assert 'complete_summary' in result
        assert 'all_chunks' in result
    
    @pytest.mark.asyncio
    async def test_get_document_info_not_found(self, processor, mock_dependencies):
        """Test getting info for non-existent document."""
        mock_dependencies['db'].query.return_value.filter.return_value.first.return_value = None
        
        result = await processor.get_document_info("nonexistent")
        
        assert result is None
    
    # Test Document Listing
    @pytest.mark.asyncio
    async def test_list_documents_success(self, processor, mock_dependencies):
        """Test listing documents."""
        # Mock multiple documents
        mock_doc1 = Mock()
        mock_doc1.id = "doc1"
        mock_doc1.filename = "file1.pdf"
        mock_doc1.original_filename = "file1.pdf"
        mock_doc1.file_type = "pdf"
        mock_doc1.file_size = 1024
        mock_doc1.upload_timestamp = datetime.now()
        mock_doc1.processing_status = "completed"
        mock_doc1.doc_metadata = {
            'chunk_count': 5,
            'summary': {'status': 'approved', 'text': 'Summary 1'}
        }
        
        mock_doc2 = Mock()
        mock_doc2.id = "doc2"
        mock_doc2.filename = "file2.txt"
        mock_doc2.original_filename = "file2.txt"
        mock_doc2.file_type = "txt"
        mock_doc2.file_size = 512
        mock_doc2.upload_timestamp = datetime.now()
        mock_doc2.processing_status = "pending"
        mock_doc2.doc_metadata = {'chunk_count': 3}
        
        mock_query = Mock()
        mock_query.count.return_value = 2
        mock_query.offset.return_value.limit.return_value.all.return_value = [mock_doc1, mock_doc2]
        mock_dependencies['db'].query.return_value = mock_query
        
        result = await processor.list_documents(limit=10, offset=0)
        
        assert len(result['documents']) == 2
        assert result['total_count'] == 2
        assert result['limit'] == 10
        assert result['offset'] == 0
        assert result['documents'][0]['summary_status'] == 'approved'
        assert result['documents'][1]['summary_status'] == 'none'
    
    @pytest.mark.asyncio
    async def test_list_documents_with_status_filter(self, processor, mock_dependencies):
        """Test listing documents with status filter."""
        mock_query = Mock()
        mock_query.filter.return_value = mock_query
        mock_query.count.return_value = 1
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        mock_dependencies['db'].query.return_value = mock_query
        
        result = await processor.list_documents(status_filter="completed")
        
        assert result['total_count'] == 1
        mock_query.filter.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_documents_success(self, processor, mock_dependencies):
        """Test successful document search."""
        # Setup mock search results
        mock_dependencies['vector_store'].similarity_search.return_value = [
            {
                'document_id': 'doc1',
                'chunk_id': 'chunk1',
                'chunk_index': 0,
                'content': 'This is relevant content about technology',
                'similarity_score': 0.95,
                'filename': 'tech_doc.pdf',
                'original_filename': 'tech_doc.pdf'
            },
            {
                'document_id': 'doc1',
                'chunk_id': 'chunk2',
                'chunk_index': 1,
                'content': 'More relevant content about innovation',
                'similarity_score': 0.87,
                'filename': 'tech_doc.pdf',
                'original_filename': 'tech_doc.pdf'
            },
            {
                'document_id': 'doc2',
                'chunk_id': 'chunk3',
                'chunk_index': 0,
                'content': 'Different document with relevant info',
                'similarity_score': 0.82,
                'filename': 'business_doc.txt',
                'original_filename': 'business_doc.txt'
            }
        ]
        
        result = await processor.search_documents("technology innovation", limit=10)
        
        assert result['query'] == "technology innovation"
        assert result['total_results'] == 3
        assert result['documents_found'] == 2  # 2 unique documents
        assert len(result['results']) == 2
        assert len(result['all_chunks']) == 3
        
        # Check document grouping
        doc1_result = next(doc for doc in result['results'] if doc['document_id'] == 'doc1')
        assert len(doc1_result['chunks']) == 2
        assert doc1_result['max_similarity'] == 0.95
        
        doc2_result = next(doc for doc in result['results'] if doc['document_id'] == 'doc2')
        assert len(doc2_result['chunks']) == 1
        assert doc2_result['max_similarity'] == 0.82
    
    @pytest.mark.asyncio
    async def test_search_documents_with_document_ids(self, processor, mock_dependencies):
        """Test search with specific document IDs."""
        result = await processor.search_documents(
            "test query", 
            limit=5, 
            document_ids=['doc1', 'doc2']
        )
        
        mock_dependencies['vector_store'].similarity_search.assert_called_once_with(
            query="test query",
            limit=5,
            document_ids=['doc1', 'doc2']
        )
        
        assert result['query'] == "test query"
    
    @pytest.mark.asyncio
    async def test_search_documents_empty_results(self, processor, mock_dependencies):
        """Test search with no results."""
        mock_dependencies['vector_store'].similarity_search.return_value = []
        
        result = await processor.search_documents("nonexistent query")
        
        assert result['total_results'] == 0
        assert result['documents_found'] == 0
        assert len(result['results']) == 0
    
    # Test Document Deletion
    @pytest.mark.asyncio
    async def test_delete_document_success(self, processor, mock_dependencies, mock_file_system):
        """Test successful document deletion."""
        mock_dependencies['document'].file_path = "/test/document.pdf"
        
        result = await processor.delete_document("test_doc_123")
        
        assert result is True
        mock_dependencies['vector_store'].delete_document_embeddings.assert_called_once_with("test_doc_123")
        mock_dependencies['db'].delete.assert_called_once()
        mock_dependencies['db'].commit.assert_called_once()
        mock_file_system['unlink'].assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_document_not_found(self, processor, mock_dependencies):
        """Test deleting non-existent document."""
        mock_dependencies['db'].query.return_value.filter.return_value.first.return_value = None
        
        result = await processor.delete_document("nonexistent")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_delete_document_file_not_found(self, processor, mock_dependencies):
        """Test deletion when physical file doesn't exist."""
        mock_dependencies['document'].file_path = "/nonexistent/file.pdf"
        
        with patch('pathlib.Path.exists', return_value=False):
            result = await processor.delete_document("test_doc_123")
        
        assert result is True  # Should still succeed even if file doesn't exist
        mock_dependencies['db'].delete.assert_called_once()
    
    # Test Document Reprocessing
    @pytest.mark.asyncio
    async def test_reprocess_document_success(self, processor, mock_dependencies, mock_file_system):
        """Test successful document reprocessing."""
        mock_dependencies['document'].file_path = "/test/document.pdf"
        mock_dependencies['document'].original_filename = "document.pdf"
        
        with patch.object(processor, 'process_document') as mock_process:
            mock_process.return_value = {
                'document_id': 'test_doc_123',
                'status': 'completed',
                'chunks_created': 5
            }
            
            result = await processor.reprocess_document("test_doc_123")
        
        assert result['reprocessed'] is True
        assert result['status'] == 'completed'
        mock_dependencies['vector_store'].delete_document_embeddings.assert_called_once_with("test_doc_123")
        mock_process.assert_called_once_with("/test/document.pdf", "document.pdf")
    
    @pytest.mark.asyncio
    async def test_reprocess_document_not_found(self, processor, mock_dependencies):
        """Test reprocessing non-existent document."""
        mock_dependencies['db'].query.return_value.filter.return_value.first.return_value = None
        
        with pytest.raises(Exception) as exc_info:
            await processor.reprocess_document("nonexistent")
        
        assert "not found" in str(exc_info.value)
    
    # Test Enhanced Summary
    @pytest.mark.asyncio
    async def test_generate_enhanced_summary_success(self, processor, mock_dependencies):
        """Test enhanced summary generation."""
        with patch.object(processor, 'get_document_content') as mock_get_content:
            mock_get_content.return_value = {
                'status': 'success',
                'complete_content': 'Full document content for analysis'
            }
            
            result = await processor.generate_enhanced_summary_with_entities("test_doc_123")
        
        assert result['status'] == 'success'
        assert 'enhanced_summary' in result
        assert 'entities' in result
        mock_dependencies['summarizer'].generate_enhanced_summary_with_entities.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_enhanced_summary_content_error(self, processor, mock_dependencies):
        """Test enhanced summary when content retrieval fails."""
        with patch.object(processor, 'get_document_content') as mock_get_content:
            mock_get_content.return_value = {
                'status': 'error',
                'message': 'Content not found'
            }
            
            result = await processor.generate_enhanced_summary_with_entities("test_doc_123")
        
        assert result['status'] == 'error'
        assert result['message'] == 'Content not found'
    
    # Test Document Content Retrieval
    @pytest.mark.asyncio
    async def test_get_document_content_success(self, processor, mock_dependencies, mock_file_system):
        """Test getting complete document content."""
        mock_dependencies['document'].file_path = "/test/document.pdf"
        mock_dependencies['document'].file_type = "pdf"
        mock_dependencies['document'].original_filename = "document.pdf"
        
        result = await processor.get_document_content("test_doc_123")
        
        assert result['status'] == 'success'
        assert result['document_id'] == 'test_doc_123'
        assert 'complete_content' in result
        assert 'word_count' in result
        assert 'character_count' in result
    
    @pytest.mark.asyncio
    async def test_get_document_content_file_not_found(self, processor, mock_dependencies):
        """Test getting content when file doesn't exist."""
        mock_dependencies['document'].file_path = "/nonexistent/file.pdf"
        
        with patch('pathlib.Path.exists', return_value=False):
            result = await processor.get_document_content("test_doc_123")
        
        assert result['status'] == 'error'
        assert 'Original file not found' in result['message']
    
    # Test Custom Summary Generation
    @pytest.mark.asyncio
    async def test_generate_custom_summary_success(self, processor, mock_dependencies):
        """Test custom summary generation."""
        with patch.object(processor, 'get_document_content') as mock_get_content:
            mock_get_content.return_value = {
                'status': 'success',
                'complete_content': 'Document content for custom summary'
            }
            
            result = await processor.generate_custom_summary(
                "test_doc_123", 
                summary_type="detailed", 
                max_length=5000
            )
        
        assert result['status'] == 'success'
        assert result['summary_type'] == 'detailed'
        assert 'complete_summary' in result
        mock_dependencies['summarizer'].generate_summary.assert_called_with(
            'Document content for custom summary',
            summary_type='detailed',
            max_length=5000
        )
    
    # Test AutoGen Processing
    @pytest.mark.asyncio
    async def test_process_document_with_autogen_success(self, processor, mock_dependencies, mock_file_system):
        """Test AutoGen document processing."""
        with patch('uuid.uuid4', return_value='test_doc_123'), \
             patch.object(processor, '_store_autogen_results') as mock_store:
            
            result = await processor.process_document_with_autogen(
                "/test/document.pdf", 
                "document.pdf"
            )
        
        assert result['document_id'] == 'test_doc_123'
        assert result['enhanced_processing'] is True
        assert result['processing_mode'] == 'autogen_only'
        assert 'autogen_workflow' in result
        assert 'workflow_id' in result
        
        mock_dependencies['autogen'].process_document_workflow.assert_called_once()
        mock_store.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_document_with_autogen_failure(self, processor, mock_dependencies, mock_file_system):
        """Test AutoGen processing failure."""
        mock_dependencies['autogen'].process_document_workflow.return_value = {
            'success': False,
            'error': 'AutoGen workflow failed'
        }
        
        with patch('uuid.uuid4', return_value='test_doc_123'):
            result = await processor.process_document_with_autogen(
                "/test/document.pdf", 
                "document.pdf"
            )
        
        assert result['document_id'] == 'test_doc_123'
        assert result['enhanced_processing'] is True
        # Should still complete even if AutoGen fails
    
    @pytest.mark.asyncio
    async def test_store_autogen_results_success(self, processor, mock_dependencies):
        """Test storing AutoGen results."""
        autogen_result = {
            'workflow_id': 'wf_123',
            'status': 'completed',
            'results': {'validation': 'passed'},
            'validation_results': {'score': 0.9},
            'summary': {'quality': 'high'}
        }
        
        await processor._store_autogen_results("test_doc_123", autogen_result)
        
        # Verify metadata was updated
        assert mock_dependencies['document'].doc_metadata is not None
        mock_dependencies['db'].commit.assert_called_once()
    
    # Test Processing Statistics
    @pytest.mark.asyncio
    async def test_get_processing_stats_success(self, processor, mock_dependencies):
        """Test getting processing statistics."""
        # Mock SQL query results
        mock_dependencies['db'].query.return_value.group_by.return_value.all.return_value = [
            ('completed', 5),
            ('processing', 2),
            ('failed', 1)
        ]
        
        # Mock scalar queries
        mock_dependencies['db'].query.return_value.scalar.return_value = 8
        
        # Mock documents with summaries
        mock_doc_with_summary = Mock()
        mock_doc_with_summary.doc_metadata = {
            'summary': {'status': 'approved'}
        }
        mock_doc_without_summary = Mock()
        mock_doc_without_summary.doc_metadata = {}
        
        mock_dependencies['db'].query.return_value.all.return_value = [
            mock_doc_with_summary, mock_doc_without_summary
        ]
        
        result = await processor.get_processing_stats()
        
        assert 'status_distribution' in result
        assert 'file_type_distribution' in result
        assert 'total_documents' in result
        assert 'summary_statistics' in result
        assert 'vector_store' in result
        assert 'supported_formats' in result
        
        # Check summary statistics
        summary_stats = result['summary_statistics']
        assert summary_stats['documents_with_summaries'] == 1
        assert summary_stats['approved_summaries'] == 1
        assert summary_stats['pending_summaries'] == 0


class TestDocumentProcessorErrorHandling:
    """Test error handling in DocumentProcessor."""
    
    @pytest.fixture
    def processor(self):
        return DocumentProcessor()
    
    @pytest.mark.asyncio
    async def test_process_document_database_error(self, processor):
        """Test processing with database error."""
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup successful parsing
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': 'test content',
                'metadata': {}
            }
            mock_stat.return_value.st_size = 1024
            
            # Setup database error
            mock_db = Mock()
            mock_db.add.side_effect = Exception("Database connection failed")
            mock_get_db.return_value = iter([mock_db])
            
            with pytest.raises(Exception) as exc_info:
                await processor.process_document("/test/file.pdf", "file.pdf")
            
            assert "Failed to create document record" in str(exc_info.value)
            mock_db.rollback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_document_vector_store_error(self, processor):
        """Test processing with vector store error."""
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup successful parsing and database
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': 'test content',
                'metadata': {}
            }
            mock_stat.return_value.st_size = 1024
            
            mock_db = Mock()
            mock_document = Mock()
            mock_document.id = "test_doc_123"
            mock_get_db.return_value = iter([mock_db])
            
            # Setup vector store error
            mock_vector_store.store_document_embeddings = AsyncMock(
                side_effect=Exception("Vector store connection failed")
            )
            
            with pytest.raises(Exception) as exc_info:
                await processor.process_document("/test/file.pdf", "file.pdf")
            
            assert "Failed to process embeddings" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_summary_generation_error(self, processor):
        """Test error in summary generation."""
        with patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('services.document_processor.get_database') as mock_get_db:
            
            # Setup summarizer error
            mock_summarizer.generate_summary = AsyncMock(
                side_effect=Exception("Summarization service unavailable")
            )
            
            mock_db = Mock()
            mock_get_db.return_value = iter([mock_db])
            
            result = await processor._generate_auto_summary("test_doc_123", "content")
            
            assert result['status'] == 'error'
            assert 'Summarization service unavailable' in result['error']
    
    @pytest.mark.asyncio
    async def test_search_documents_vector_store_error(self, processor):
        """Test search with vector store error."""
        with patch('services.document_processor.vector_store') as mock_vector_store:
            mock_vector_store.similarity_search = AsyncMock(
                side_effect=Exception("Vector search failed")
            )
            
            with pytest.raises(Exception) as exc_info:
                await processor.search_documents("test query")
            
            assert "Vector search failed" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_delete_document_database_error(self, processor):
        """Test deletion with database error."""
        with patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store:
            
            # Setup successful vector store deletion
            mock_vector_store.delete_document_embeddings = AsyncMock(return_value=True)
            
            # Setup database error
            mock_db = Mock()
            mock_document = Mock()
            mock_document.file_path = "/test/file.pdf"
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_db.delete.side_effect = Exception("Database deletion failed")
            mock_get_db.return_value = iter([mock_db])
            
            result = await processor.delete_document("test_doc_123")
            
            assert result is False
            mock_db.rollback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_autogen_processing_error(self, processor):
        """Test AutoGen processing error."""
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('services.document_processor.autogen_orchestrator') as mock_autogen, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup successful basic operations
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': 'test content',
                'metadata': {}
            }
            mock_stat.return_value.st_size = 1024
            
            mock_db = Mock()
            mock_get_db.return_value = iter([mock_db])
            mock_vector_store.store_document_embeddings = AsyncMock(return_value=['chunk1'])
            
            # Setup AutoGen error
            mock_autogen.process_document_workflow = AsyncMock(
                side_effect=Exception("AutoGen workflow failed")
            )
            
            result = await processor.process_document_with_autogen("/test/file.pdf", "file.pdf")
            
            assert result['status'] == 'failed'
            assert 'AutoGen processing failed' in result['error']
    
    @pytest.mark.asyncio
    async def test_get_processing_stats_database_error(self, processor):
        """Test statistics with database error."""
        with patch('services.document_processor.get_database') as mock_get_db:
            mock_db = Mock()
            mock_db.query.side_effect = Exception("Database query failed")
            mock_get_db.return_value = iter([mock_db])
            
            with pytest.raises(Exception) as exc_info:
                await processor.get_processing_stats()
            
            assert "Database query failed" in str(exc_info.value)


# Test Edge Cases
class TestDocumentProcessorEdgeCases:
    """Test edge cases and boundary conditions."""
    
    @pytest.fixture
    def processor(self):
        return DocumentProcessor()
    
    @pytest.mark.asyncio
    async def test_process_empty_document(self, processor):
        """Test processing empty document."""
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup empty content
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': '',  # Empty content
                'metadata': {},
                'structure': {}
            }
            mock_stat.return_value.st_size = 0
            
            mock_db = Mock()
            mock_get_db.return_value = iter([mock_db])
            mock_vector_store.store_document_embeddings = AsyncMock(return_value=[])
            mock_summarizer.generate_summary = AsyncMock(return_value={
                'summary': 'No content to summarize',
                'word_count': 0,
                'original_word_count': 0,
                'compression_ratio': 0.0,
                'confidence_score': 0.0
            })
            mock_summarizer.generate_key_insights = AsyncMock(return_value={
                'insights': [],
                'themes': []
            })
            
            with patch('uuid.uuid4', return_value='empty_doc_123'):
                result = await processor.process_document("/test/empty.pdf", "empty.pdf")
            
            assert result['document_id'] == 'empty_doc_123'
            assert result['chunks_created'] == 0
            assert result['content_preview'] == ''
    
    @pytest.mark.asyncio
    async def test_process_very_large_document(self, processor):
        """Test processing very large document."""
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup large content (simulate 1MB text)
            large_content = "This is a test sentence. " * 40000  # ~1MB of text
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': large_content,
                'metadata': {'pages': 100},
                'structure': {'sections': ['Chapter ' + str(i) for i in range(1, 21)]}
            }
            mock_stat.return_value.st_size = 1024 * 1024  # 1MB
            
            mock_db = Mock()
            mock_get_db.return_value = iter([mock_db])
            mock_vector_store.store_document_embeddings = AsyncMock(
                return_value=[f'chunk_{i}' for i in range(100)]  # 100 chunks
            )
            mock_summarizer.generate_summary = AsyncMock(return_value={
                'summary': 'Summary of large document',
                'word_count': 500,
                'original_word_count': 40000,
                'compression_ratio': 0.0125,
                'confidence_score': 0.9
            })
            mock_summarizer.generate_key_insights = AsyncMock(return_value={
                'insights': ['Insight 1', 'Insight 2', 'Insight 3'],
                'themes': ['Theme 1', 'Theme 2']
            })
            
            with patch('uuid.uuid4', return_value='large_doc_123'):
                result = await processor.process_document("/test/large.pdf", "large.pdf")
            
            assert result['document_id'] == 'large_doc_123'
            assert result['chunks_created'] == 100
            assert len(result['content_preview']) > 100000  # Should contain full content
    
    @pytest.mark.asyncio
    async def test_search_with_no_results(self, processor):
        """Test search that returns no results."""
        with patch('services.document_processor.vector_store') as mock_vector_store:
            mock_vector_store.similarity_search = AsyncMock(return_value=[])
            
            result = await processor.search_documents("nonexistent query")
            
            assert result['total_results'] == 0
            assert result['documents_found'] == 0
            assert len(result['results']) == 0
            assert len(result['all_chunks']) == 0
    
    @pytest.mark.asyncio
    async def test_list_documents_empty_database(self, processor):
        """Test listing when no documents exist."""
        with patch('services.document_processor.get_database') as mock_get_db:
            mock_db = Mock()
            mock_query = Mock()
            mock_query.count.return_value = 0
            mock_query.offset.return_value.limit.return_value.all.return_value = []
            mock_db.query.return_value = mock_query
            mock_get_db.return_value = iter([mock_db])
            
            result = await processor.list_documents()
            
            assert result['total_count'] == 0
            assert len(result['documents']) == 0
            assert result['has_more'] is False
    
    @pytest.mark.asyncio
    async def test_approve_summary_document_not_found(self, processor):
        """Test approving summary for non-existent document."""
        with patch('services.document_processor.get_database') as mock_get_db:
            mock_db = Mock()
            mock_db.query.return_value.filter.return_value.first.return_value = None
            mock_get_db.return_value = iter([mock_db])
            
            result = await processor.approve_summary("nonexistent_doc")
            
            assert result['status'] == 'error'
            assert 'Document not found' in result['message']
    
    @pytest.mark.asyncio
    async def test_reprocess_document_with_missing_file(self, processor):
        """Test reprocessing when original file is missing."""
        with patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store:
            
            mock_db = Mock()
            mock_document = Mock()
            mock_document.file_path = "/nonexistent/file.pdf"
            mock_document.original_filename = "file.pdf"
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_get_db.return_value = iter([mock_db])
            
            mock_vector_store.delete_document_embeddings = AsyncMock(return_value=True)
            
            # Mock process_document to fail due to missing file
            with patch.object(processor, 'process_document') as mock_process:
                mock_process.side_effect = Exception("File not found: /nonexistent/file.pdf")
                
                with pytest.raises(Exception) as exc_info:
                    await processor.reprocess_document("test_doc_123")
                
                assert "File not found" in str(exc_info.value)
                mock_vector_store.delete_document_embeddings.assert_called_once_with("test_doc_123")
    
    @pytest.mark.asyncio
    async def test_get_document_content_parsing_error(self, processor):
        """Test getting content when parsing fails."""
        with patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.get_parser') as mock_get_parser, \
             patch('pathlib.Path.exists', return_value=True):
            
            mock_db = Mock()
            mock_document = Mock()
            mock_document.file_path = "/test/corrupt.pdf"
            mock_document.file_type = "pdf"
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_get_db.return_value = iter([mock_db])
            
            # Mock parser to return failure
            mock_parser = Mock()
            mock_parser.parse.return_value = {
                'status': 'failed',
                'error': 'Corrupted file'
            }
            mock_get_parser.return_value = mock_parser
            
            result = await processor.get_document_content("test_doc_123")
            
            assert result['status'] == 'error'
            assert 'Failed to parse document' in result['message']
    
    @pytest.mark.asyncio
    async def test_enhanced_summary_with_empty_content(self, processor):
        """Test enhanced summary generation with empty content."""
        with patch.object(processor, 'get_document_content') as mock_get_content, \
             patch('services.document_processor.document_summarizer') as mock_summarizer:
            
            mock_get_content.return_value = {
                'status': 'success',
                'complete_content': ''  # Empty content
            }
            
            mock_summarizer.generate_enhanced_summary_with_entities = AsyncMock(return_value={
                'status': 'success',
                'enhanced_summary': 'No content to analyze',
                'entities': {}
            })
            
            result = await processor.generate_enhanced_summary_with_entities("test_doc_123")
            
            assert result['status'] == 'success'
            assert 'enhanced_summary' in result
            mock_summarizer.generate_enhanced_summary_with_entities.assert_called_once_with(
                '', 'comprehensive'
            )


# Test Performance and Concurrency
class TestDocumentProcessorPerformance:
    """Test performance-related scenarios."""
    
    @pytest.fixture
    def processor(self):
        return DocumentProcessor()
    
    @pytest.mark.asyncio
    async def test_concurrent_document_processing(self, processor):
        """Test processing multiple documents concurrently."""
        import asyncio
        
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup mocks
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': 'test content',
                'metadata': {},
                'structure': {}
            }
            mock_stat.return_value.st_size = 1024
            
            mock_db = Mock()
            mock_get_db.return_value = iter([mock_db])
            mock_vector_store.store_document_embeddings = AsyncMock(return_value=['chunk1'])
            mock_summarizer.generate_summary = AsyncMock(return_value={
                'summary': 'test summary',
                'word_count': 10,
                'original_word_count': 50,
                'compression_ratio': 0.2,
                'confidence_score': 0.8
            })
            mock_summarizer.generate_key_insights = AsyncMock(return_value={
                'insights': ['insight'],
                'themes': ['theme']
            })
            
            # Process multiple documents concurrently
            tasks = []
            for i in range(3):
                with patch('uuid.uuid4', return_value=f'doc_{i}'):
                    task = processor.process_document(f"/test/file_{i}.pdf", f"file_{i}.pdf")
                    tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # All should succeed
            assert len(results) == 3
            for i, result in enumerate(results):
                assert not isinstance(result, Exception)
                assert result['status'] == 'completed'
    
    @pytest.mark.asyncio
    async def test_search_with_large_result_set(self, processor):
        """Test search that returns many results."""
        with patch('services.document_processor.vector_store') as mock_vector_store:
            # Create 100 mock search results
            large_results = []
            for i in range(100):
                large_results.append({
                    'document_id': f'doc_{i % 10}',  # 10 unique documents
                    'chunk_id': f'chunk_{i}',
                    'chunk_index': i % 5,
                    'content': f'Content for chunk {i}',
                    'similarity_score': 0.9 - (i * 0.001),  # Decreasing scores
                    'filename': f'file_{i % 10}.pdf',
                    'original_filename': f'file_{i % 10}.pdf'
                })
            
            mock_vector_store.similarity_search = AsyncMock(return_value=large_results)
            
            result = await processor.search_documents("test query", limit=100)
            
            assert result['total_results'] == 100
            assert result['documents_found'] == 10  # 10 unique documents
            assert len(result['results']) == 10
            assert len(result['all_chunks']) == 100
            
            # Verify sorting by similarity
            similarities = [doc['max_similarity'] for doc in result['results']]
            assert similarities == sorted(similarities, reverse=True)


# Test Integration Scenarios
class TestDocumentProcessorIntegration:
    """Test integration-like scenarios with multiple components."""
    
    @pytest.fixture
    def processor(self):
        return DocumentProcessor()
    
    @pytest.mark.asyncio
    async def test_full_document_lifecycle(self, processor):
        """Test complete document lifecycle: upload -> process -> search -> delete."""
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup all mocks
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': 'Full document content for lifecycle test',
                'metadata': {'author': 'Test Author'},
                'structure': {'sections': ['Introduction', 'Body', 'Conclusion']}
            }
            mock_stat.return_value.st_size = 2048
            
            mock_db = Mock()
            mock_document = Mock()
            mock_document.id = "lifecycle_doc_123"
            mock_document.file_path = "/test/lifecycle.pdf"
            mock_document.doc_metadata = {}
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_get_db.return_value = iter([mock_db])
            
            mock_vector_store.store_document_embeddings = AsyncMock(return_value=['chunk1', 'chunk2'])
            mock_vector_store.get_document_chunks = AsyncMock(return_value=[
                {'chunk_id': 'chunk1', 'content': 'First chunk'},
                {'chunk_id': 'chunk2', 'content': 'Second chunk'}
            ])
            mock_vector_store.similarity_search = AsyncMock(return_value=[
                {
                    'document_id': 'lifecycle_doc_123',
                    'chunk_id': 'chunk1',
                    'chunk_index': 0,
                    'content': 'First chunk',
                    'similarity_score': 0.95,
                    'filename': 'lifecycle.pdf',
                    'original_filename': 'lifecycle.pdf'
                }
            ])
            mock_vector_store.delete_document_embeddings = AsyncMock(return_value=True)
            
            mock_summarizer.generate_summary = AsyncMock(return_value={
                'summary': 'Lifecycle test summary',
                'word_count': 20,
                'original_word_count': 100,
                'compression_ratio': 0.2,
                'confidence_score': 0.9
            })
            mock_summarizer.generate_key_insights = AsyncMock(return_value={
                'insights': ['Key lifecycle insight'],
                'themes': ['Testing', 'Integration']
            })
            
            # Step 1: Process document
            with patch('uuid.uuid4', return_value='lifecycle_doc_123'):
                process_result = await processor.process_document("/test/lifecycle.pdf", "lifecycle.pdf")
            
            assert process_result['document_id'] == 'lifecycle_doc_123'
            assert process_result['status'] == 'completed'
            
            # Step 2: Get document info
            info_result = await processor.get_document_info("lifecycle_doc_123")
            assert info_result['document_id'] == 'lifecycle_doc_123'
            
            # Step 3: Search for the document
            search_result = await processor.search_documents("lifecycle test")
            assert search_result['documents_found'] >= 1
            
            # Step 4: Get summary
            summary_result = await processor.get_summary_preview("lifecycle_doc_123")
            assert summary_result['status'] == 'success'
            
            # Step 5: Approve summary
            approve_result = await processor.approve_summary("lifecycle_doc_123")
            assert approve_result['status'] == 'success'
            
            # Step 6: Delete document
            delete_result = await processor.delete_document("lifecycle_doc_123")
            assert delete_result is True
    
    @pytest.mark.asyncio
    async def test_autogen_vs_regular_processing_comparison(self, processor):
        """Test comparison between regular and AutoGen processing."""
        with patch('services.document_processor.get_parser') as mock_parser, \
             patch('services.document_processor.get_database') as mock_get_db, \
             patch('services.document_processor.vector_store') as mock_vector_store, \
             patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('services.document_processor.autogen_orchestrator') as mock_autogen, \
             patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.stat') as mock_stat:
            
            # Setup common mocks
            mock_parser.return_value.parse.return_value = {
                'status': 'success',
                'content': 'Document for comparison test',
                'metadata': {},
                'structure': {}
            }
            mock_stat.return_value.st_size = 1024
            
            mock_db = Mock()
            mock_get_db.return_value = iter([mock_db])
            mock_vector_store.store_document_embeddings = AsyncMock(return_value=['chunk1'])
            
            # Regular processing mocks
            mock_summarizer.generate_summary = AsyncMock(return_value={
                'summary': 'Regular processing summary',
                'word_count': 15,
                'original_word_count': 75,
                'compression_ratio': 0.2,
                'confidence_score': 0.8
            })
            mock_summarizer.generate_key_insights = AsyncMock(return_value={
                'insights': ['Regular insight'],
                'themes': ['Regular theme']
            })
            
            # AutoGen processing mocks
            mock_autogen.process_document_workflow = AsyncMock(return_value={
                'success': True,
                'workflow_id': 'autogen_wf_123',
                'status': 'completed',
                'results': {'enhanced_analysis': True},
                'summary': {'quality_score': 0.95}
            })
            
            # Test regular processing
            with patch('uuid.uuid4', return_value='regular_doc_123'):
                regular_result = await processor.process_document("/test/file.pdf", "file.pdf")
            
            # Test AutoGen processing
            with patch('uuid.uuid4', return_value='autogen_doc_123'), \
                 patch.object(processor, '_store_autogen_results') as mock_store:
                autogen_result = await processor.process_document_with_autogen("/test/file.pdf", "file.pdf")
            
            # Compare results
            assert regular_result['document_id'] == 'regular_doc_123'
            assert autogen_result['document_id'] == 'autogen_doc_123'
            
            # Regular processing should have auto_summary
            assert 'auto_summary' in regular_result
            assert regular_result['status'] == 'completed'
            
            # AutoGen processing should have enhanced features
            assert autogen_result['enhanced_processing'] is True
            assert autogen_result['processing_mode'] == 'autogen_only'
            assert 'autogen_workflow' in autogen_result
            assert 'workflow_id' in autogen_result
            
            # Verify AutoGen workflow was called
            mock_autogen.process_document_workflow.assert_called_once()
            mock_store.assert_called_once()


# Test Configuration and Setup
class TestDocumentProcessorConfiguration:
    """Test processor configuration and initialization."""
    
    def test_processor_initialization(self):
        """Test DocumentProcessor initialization."""
        with patch('services.document_processor.get_supported_extensions') as mock_extensions:
            mock_extensions.return_value = ['.pdf', '.txt', '.docx', '.xlsx']
            
            processor = DocumentProcessor()
            
            assert processor.supported_extensions == ['.pdf', '.txt', '.docx', '.xlsx']
            mock_extensions.assert_called_once()
    
    def test_global_processor_instance(self):
        """Test global processor instance."""
        from services.document_processor import document_processor
        
        assert document_processor is not None
        assert isinstance(document_processor, DocumentProcessor)
    
    def test_supported_extensions_validation(self):
        """Test supported extensions validation."""
        processor = DocumentProcessor()
        
        # Mock supported extensions
        processor.supported_extensions = ['.pdf', '.txt', '.docx']
        
        # Test valid extensions
        assert '.pdf' in processor.supported_extensions
        assert '.txt' in processor.supported_extensions
        assert '.docx' in processor.supported_extensions
        
        # Test invalid extensions
        assert '.xyz' not in processor.supported_extensions
        assert '.exe' not in processor.supported_extensions


# Test Utility Functions and Helpers
class TestDocumentProcessorUtilities:
    """Test utility functions and helper methods."""
    
    @pytest.fixture
    def processor(self):
        return DocumentProcessor()
    
    @pytest.mark.asyncio
    async def test_store_autogen_results_success(self, processor):
        """Test successful AutoGen results storage."""
        with patch('services.document_processor.get_session') as mock_get_session, \
             patch('services.document_processor.Document') as mock_document_class:
            
            mock_db = Mock()
            mock_document = Mock()
            mock_document.doc_metadata = {}
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_get_session.return_value = iter([mock_db])
            
            autogen_result = {
                'workflow_id': 'test_workflow_123',
                'status': 'completed',
                'results': {'analysis': 'complete'},
                'validation_results': {'score': 0.95},
                'summary': {'quality': 'high'}
            }
            
            await processor._store_autogen_results("test_doc_123", autogen_result)
            
            # Verify metadata was updated
            assert 'autogen_workflow' in mock_document.doc_metadata
            assert mock_document.doc_metadata['autogen_workflow']['workflow_id'] == 'test_workflow_123'
            mock_db.commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_store_autogen_results_document_not_found(self, processor):
        """Test AutoGen results storage when document not found."""
        with patch('services.document_processor.get_session') as mock_get_session:
            mock_db = Mock()
            mock_db.query.return_value.filter.return_value.first.return_value = None
            mock_get_session.return_value = iter([mock_db])
            
            autogen_result = {'workflow_id': 'test_workflow_123'}
            
            # Should not raise exception, just log error
            await processor._store_autogen_results("nonexistent_doc", autogen_result)
            
            # Commit should not be called
            mock_db.commit.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_generate_auto_summary_database_update_failure(self, processor):
        """Test auto summary generation with database update failure."""
        with patch('services.document_processor.document_summarizer') as mock_summarizer, \
             patch('services.document_processor.get_database') as mock_get_db:
            
            # Setup successful summarizer
            mock_summarizer.generate_summary = AsyncMock(return_value={
                'summary': 'Test summary',
                'word_count': 10,
                'original_word_count': 50,
                'compression_ratio': 0.2,
                'confidence_score': 0.8
            })
            mock_summarizer.generate_key_insights = AsyncMock(return_value={
                'insights': ['Test insight'],
                'themes': ['Test theme']
            })
            
            # Setup database failure
            mock_db = Mock()
            mock_document = Mock()
            mock_document.doc_metadata = {}
            mock_db.query.return_value.filter.return_value.first.return_value = mock_document
            mock_db.commit.side_effect = Exception("Database commit failed")
            mock_get_db.return_value = iter([mock_db])
            
            with pytest.raises(Exception) as exc_info:
                await processor._generate_auto_summary("test_doc_123", "test content")
            
            assert "Database commit failed" in str(exc_info.value)
            mock_db.rollback.assert_called_once()


# Final Test Runner
if __name__ == "__main__":
    """Run all tests."""
    pytest.main([__file__, "-v", "--tb=short"])
