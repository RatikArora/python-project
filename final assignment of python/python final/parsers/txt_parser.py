"""
Text file parser.
"""

from typing import Dict, Any
from .base_parser import BaseParser
from core.logging_config import get_logger

logger = get_logger(__name__)

class TXTParser(BaseParser):
    """Parser for plain text files."""
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse a text file."""
        try:
            # Get file info
            file_info = self._get_file_info(file_path)
            
            # Read text content
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                content = file.read()
            
            # Basic structure analysis
            lines = content.split('\n')
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            
            return {
                'content': content,
                'metadata': {
                    **file_info,
                    'total_lines': len(lines),
                    'total_paragraphs': len(paragraphs),
                    'word_count': len(content.split()),
                    'char_count': len(content)
                },
                'structure': {
                    'type': 'plain_text',
                    'sections': paragraphs[:5]  # First 5 paragraphs as preview
                },
                'status': 'success',
                'error': None
            }
            
        except Exception as e:
            logger.error(f"TXT parsing failed for {file_path}: {e}")
            return {
                'content': '',
                'metadata': self._get_file_info(file_path),
                'structure': {},
                'status': 'error',
                'error': str(e)
            }
