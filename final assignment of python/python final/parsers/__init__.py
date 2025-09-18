"""
Document parsers initialization.
"""

from .pdf_parser import PDFParser
from .docx_parser import DOCXParser
from .txt_parser import TXTParser
from .html_parser import HTMLParser

# Parser registry
PARSERS = {
    '.pdf': PDFParser,
    '.docx': DOCXParser,
    '.txt': TXTParser,
    '.html': HTMLParser,
    '.htm': HTMLParser
}

def get_parser(file_extension: str):
    """Get appropriate parser for file extension."""
    parser_class = PARSERS.get(file_extension.lower())
    if not parser_class:
        raise ValueError(f"No parser available for file extension: {file_extension}")
    return parser_class()

def get_supported_extensions():
    """Get list of supported file extensions."""
    return list(PARSERS.keys())
