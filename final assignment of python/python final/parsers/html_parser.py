"""
HTML parser using BeautifulSoup.
"""

from typing import Dict, Any
from .base_parser import BaseParser
from core.logging_config import get_logger

logger = get_logger(__name__)

class HTMLParser(BaseParser):
    """Parser for HTML files."""
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse an HTML file."""
        try:
            from bs4 import BeautifulSoup
            
            # Get file info
            file_info = self._get_file_info(file_path)
            
            # Read and parse HTML
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                html_content = file.read()
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extract text content
            content = soup.get_text(separator='\n', strip=True)
            
            # Extract structure
            title = soup.find('title')
            title_text = title.get_text().strip() if title else ''
            
            headings = []
            for tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                for heading in soup.find_all(tag):
                    headings.append({
                        'level': tag,
                        'text': heading.get_text().strip()
                    })
            
            # Extract links
            links = []
            for link in soup.find_all('a', href=True):
                links.append({
                    'text': link.get_text().strip(),
                    'href': link['href']
                })
            
            return {
                'content': content,
                'metadata': {
                    **file_info,
                    'title': title_text,
                    'total_headings': len(headings),
                    'total_links': len(links),
                    'word_count': len(content.split()),
                    'char_count': len(content)
                },
                'structure': {
                    'type': 'html',
                    'title': title_text,
                    'headings': headings[:10],  # First 10 headings
                    'links': links[:10]  # First 10 links
                },
                'status': 'success',
                'error': None
            }
            
        except ImportError:
            error_msg = "BeautifulSoup not installed. Install with: pip install beautifulsoup4"
            logger.error(error_msg)
            return {
                'content': '',
                'metadata': self._get_file_info(file_path),
                'structure': {},
                'status': 'error',
                'error': error_msg
            }
        except Exception as e:
            logger.error(f"HTML parsing failed for {file_path}: {e}")
            return {
                'content': '',
                'metadata': self._get_file_info(file_path),
                'structure': {},
                'status': 'error',
                'error': str(e)
            }
