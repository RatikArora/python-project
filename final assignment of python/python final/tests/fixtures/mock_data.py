
"""
Mock data for testing.
"""
from datetime import datetime
import uuid

class MockDocumentData:
    """Mock document data for tests."""
    
    @staticmethod
    def sample_document():
        return {
            'id': str(uuid.uuid4()),
            'filename': 'test_document.pdf',
            'original_filename': 'test_document.pdf',
            'file_type': 'pdf',
            'file_size': 1024,
            'upload_timestamp': datetime.now(),
            'processing_status': 'completed',
            'doc_metadata': {
                'pages': 5,
                'author': 'Test Author',
                'summary': {
                    'text': 'This is a test summary',
                    'status': 'approved',
                    'insights': ['Key insight 1', 'Key insight 2'],
                    'themes': ['Technology', 'Business']
                }
            }
        }
    
    @staticmethod
    def sample_parsed_content():
        return {
            'status': 'success',
            'content': 'This is sample document content for testing purposes.',
            'metadata': {'pages': 1, 'author': 'Test'},
            'structure': {'sections': ['Introduction', 'Content']}
        }
    
    @staticmethod
    def sample_search_results():
        return [
            {
                'document_id': 'doc_1',
                'chunk_id': 'chunk_1',
                'chunk_index': 0,
                'content': 'Relevant search content',
                'similarity_score': 0.95,
                'filename': 'document1.pdf',
                'original_filename': 'document1.pdf'
            }
        ]
