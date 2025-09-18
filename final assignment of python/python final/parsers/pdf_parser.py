"""
PDF parser using PyPDF2.
"""

from typing import Dict, Any
from .base_parser import BaseParser
from core.logging_config import get_logger

logger = get_logger(__name__)

class PDFParser(BaseParser):
    """Parser for PDF files."""
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse a PDF file."""
        try:
            import PyPDF2
            
            # Get file info
            file_info = self._get_file_info(file_path)
            
            # Parse PDF
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Extract text from all pages
                content = ""
                page_contents = []
                
                for page_num, page in enumerate(pdf_reader.pages):
                    page_text = page.extract_text()
                    content += page_text + "\n"
                    page_contents.append({
                        'page_number': page_num + 1,
                        'content': page_text,
                        'word_count': len(page_text.split())
                    })
                
                # Get PDF metadata
                pdf_metadata = pdf_reader.metadata or {}
                
                return {
                    'content': content.strip(),
                    'metadata': {
                        **file_info,
                        'total_pages': len(pdf_reader.pages),
                        'word_count': len(content.split()),
                        'char_count': len(content),
                        'pdf_title': pdf_metadata.get('/Title', ''),
                        'pdf_author': pdf_metadata.get('/Author', ''),
                        'pdf_subject': pdf_metadata.get('/Subject', '')
                    },
                    'structure': {
                        'type': 'pdf',
                        'pages': page_contents[:3]  # First 3 pages as preview
                    },
                    'status': 'success',
                    'error': None
                }
                
        except ImportError:
            error_msg = "PyPDF2 not installed. Install with: pip install PyPDF2"
            logger.error(error_msg)
            return {
                'content': '',
                'metadata': self._get_file_info(file_path),
                'structure': {},
                'status': 'error',
                'error': error_msg
            }
        except Exception as e:
            logger.error(f"PDF parsing failed for {file_path}: {e}")
            return {
                'content': '',
                'metadata': self._get_file_info(file_path),
                'structure': {},
                'status': 'error',
                'error': str(e)
            }
