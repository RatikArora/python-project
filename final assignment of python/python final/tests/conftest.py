"""
Global test configuration and fixtures.
"""
import pytest
import asyncio
import os
import sys
from unittest.mock import Mock, patch

# Add project root to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(autouse=True)
def mock_environment():
    """Mock environment variables for all tests."""
    with patch.dict(os.environ, {
        'DATABASE_URL': 'sqlite:///:memory:',
        'VECTOR_STORE_URL': 'mock://localhost',
        'LOG_LEVEL': 'DEBUG'
    }):
        yield

@pytest.fixture
def mock_logger():
    """Mock logger for all tests."""
    with patch('services.document_processor.get_logger') as mock_log:
        mock_log.return_value = Mock()
        yield mock_log.return_value
