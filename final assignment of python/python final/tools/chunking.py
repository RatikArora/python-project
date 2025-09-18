"""
Text chunking utilities.
"""

from typing import List
import re

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
    """
    Split text into overlapping chunks.
    
    Args:
        text: Input text to chunk
        chunk_size: Maximum size of each chunk in characters
        overlap: Number of characters to overlap between chunks
    
    Returns:
        List of text chunks
    """
    if not text or chunk_size <= 0:
        return []
    
    # Clean text
    text = re.sub(r'\s+', ' ', text.strip())
    
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        # Calculate end position
        end = start + chunk_size
        
        # If this is not the last chunk, try to break at sentence boundary
        if end < len(text):
            # Look for sentence endings within the last 100 characters
            search_start = max(start + chunk_size - 100, start)
            sentence_end = -1
            
            for i in range(end - 1, search_start - 1, -1):
                if text[i] in '.!?':
                    sentence_end = i + 1
                    break
            
            # If we found a sentence boundary, use it
            if sentence_end > start:
                end = sentence_end
        
        # Extract chunk
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        # Move start position (with overlap)
        start = max(start + chunk_size - overlap, end)
        
        # Prevent infinite loop
        if start >= len(text):
            break
    
    return chunks

def chunk_by_sentences(text: str, max_sentences: int = 5) -> List[str]:
    """
    Split text into chunks by sentences.
    
    Args:
        text: Input text to chunk
        max_sentences: Maximum number of sentences per chunk
    
    Returns:
        List of text chunks
    """
    # Split into sentences
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    chunks = []
    current_chunk = []
    
    for sentence in sentences:
        current_chunk.append(sentence)
        
        if len(current_chunk) >= max_sentences:
            chunks.append('. '.join(current_chunk) + '.')
            current_chunk = []
    
    # Add remaining sentences
    if current_chunk:
        chunks.append('. '.join(current_chunk) + '.')
    
    return chunks
