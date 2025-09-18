"""
Base parser class for document parsing.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
from pathlib import Path

class BaseParser(ABC):
    """Abstract base class for document parsers."""
    
    @abstractmethod
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Parse a document and return structured data.
        
        Returns:
            Dict containing:
            - content: Extracted text content
            - metadata: Document metadata
            - structure: Document structure information
            - status: Processing status
            - error: Error message if any
        """
        pass
    
    def _get_file_info(self, file_path: str) -> Dict[str, Any]:
        """Get basic file information."""
        path = Path(file_path)
        return {
            'filename': path.name,
            'file_size': path.stat().st_size,
            'file_extension': path.suffix.lower(),
            'file_path': str(path.absolute())
        }
