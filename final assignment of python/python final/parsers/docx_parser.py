"""
DOCX parser using python-docx.
"""

from typing import Dict, Any
from .base_parser import BaseParser
from core.logging_config import get_logger

logger = get_logger(__name__)

class DOCXParser(BaseParser):
    """Parser for DOCX files."""
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse a DOCX file."""
        try:
            from docx import Document
            
            # Get file info
            file_info = self._get_file_info(file_path)
            
            # Parse DOCX
            doc = Document(file_path)
            
            # Extract text content
            content = ""
            paragraphs = []
            
            for paragraph in doc.paragraphs:
                para_text = paragraph.text.strip()
                if para_text:
                    content += para_text + "\n"
                    paragraphs.append({
                        'text': para_text,
                        'style': paragraph.style.name if paragraph.style else 'Normal'
                    })
            
            # Extract tables
            tables = []
            for table in doc.tables:
                table_data = []
                for row in table.rows:
                    row_data = [cell.text.strip() for cell in row.cells]
                    table_data.append(row_data)
                tables.append(table_data)
                
                # Add table content to main content
                for row in table_data:
                    content += " | ".join(row) + "\n"
            
            return {
                'content': content.strip(),
                'metadata': {
                    **file_info,
                    'total_paragraphs': len(paragraphs),
                    'total_tables': len(tables),
                    'word_count': len(content.split()),
                    'char_count': len(content)
                },
                'structure': {
                    'type': 'docx',
                    'paragraphs': paragraphs[:5],  # First 5 paragraphs
                    'tables': tables[:2]  # First 2 tables
                },
                'status': 'success',
                'error': None
            }
            
        except ImportError:
            error_msg = "python-docx not installed. Install with: pip install python-docx"
            logger.error(error_msg)
            return {
                'content': '',
                'metadata': self._get_file_info(file_path),
                'structure': {},
                'status': 'error',
                'error': error_msg
            }
        except Exception as e:
            logger.error(f"DOCX parsing failed for {file_path}: {e}")
            return {
                'content': '',
                'metadata': self._get_file_info(file_path),
                'structure': {},
                'status': 'error',
                'error': str(e)
            }
