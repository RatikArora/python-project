"""
Database models for document storage.
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional, Dict, Any

Base = declarative_base()

class Document(Base):
    """Document model for storing document metadata."""
    
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, index=True)
    document_id = Column(String, unique=True, index=True, nullable=False)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    file_path = Column(String, nullable=False)
    processing_status = Column(String, default="pending")
    upload_timestamp = Column(DateTime(timezone=True), server_default=func.now())
    processed_timestamp = Column(DateTime(timezone=True), nullable=True)
    
    # Content metadata
    total_pages = Column(Integer, nullable=True)
    total_chunks = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    char_count = Column(Integer, nullable=True)
    
    # Processing metadata - RENAMED from 'metadata' to 'doc_metadata'
    doc_metadata = Column(JSON, nullable=True)  # ← CHANGED
    error_message = Column(Text, nullable=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return {
            "id": self.id,
            "document_id": self.document_id,
            "filename": self.filename,
            "original_filename": self.original_filename,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "file_path": self.file_path,
            "processing_status": self.processing_status,
            "upload_timestamp": self.upload_timestamp.isoformat() if self.upload_timestamp else None,
            "processed_timestamp": self.processed_timestamp.isoformat() if self.processed_timestamp else None,
            "total_pages": self.total_pages,
            "total_chunks": self.total_chunks,
            "word_count": self.word_count,
            "char_count": self.char_count,
            "metadata": self.doc_metadata,  # ← Return as 'metadata' in dict
            "error_message": self.error_message
        }

class DocumentChunk(Base):
    """Document chunk model for storing processed text chunks."""
    
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    chunk_id = Column(String, unique=True, index=True, nullable=False)
    document_id = Column(String, index=True, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    word_count = Column(Integer, nullable=False)
    char_count = Column(Integer, nullable=False)
    
    # Chunk metadata
    start_char = Column(Integer, nullable=True)
    end_char = Column(Integer, nullable=True)
    page_number = Column(Integer, nullable=True)
    
    created_timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return {
            "id": self.id,
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "chunk_index": self.chunk_index,
            "content": self.content,
            "word_count": self.word_count,
            "char_count": self.char_count,
            "start_char": self.start_char,
            "end_char": self.end_char,
            "page_number": self.page_number,
            "created_timestamp": self.created_timestamp.isoformat() if self.created_timestamp else None
        }
