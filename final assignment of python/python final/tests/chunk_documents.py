"""
Simple document chunker.
"""

from config.database import get_session
from database.models import Document
from database.models import DocumentChunk
import re

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 100) -> list:
    """Split text into chunks."""
    if not text:
        return []
    
    # Simple sentence-based chunking
    sentences = re.split(r'[.!?]+', text)
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        # If adding this sentence would exceed chunk size
        if len(current_chunk) + len(sentence) > chunk_size and current_chunk:
            chunks.append(current_chunk.strip())
            # Start new chunk with overlap
            current_chunk = sentence
        else:
            current_chunk += " " + sentence if current_chunk else sentence
    
    # Add the last chunk
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    return chunks

def chunk_all_documents():
    """Chunk all documents that don't have chunks yet."""
    try:
        db = next(get_session())
        
        # Get documents without chunks
        documents = db.query(Document).all()
        
        for doc in documents:
            print(f"📄 Processing: {doc.original_filename}")
            
            # Check if already has chunks
            existing_chunks = db.query(DocumentChunk).filter(
                DocumentChunk.document_id == doc.id
            ).count()
            
            if existing_chunks > 0:
                print(f"  ⏭️  Already has {existing_chunks} chunks, skipping")
                continue
            
            # Get document content
            content = ""
            if hasattr(doc, 'content_extracted') and doc.content_extracted:
                content = doc.content_extracted
            elif hasattr(doc, 'content') and doc.content:
                content = doc.content
            else:
                print(f"  ❌ No content found")
                continue
            
            # Create chunks
            text_chunks = chunk_text(content)
            
            if not text_chunks:
                print(f"  ❌ No chunks created")
                continue
            
            # Save chunks to database
            for i, chunk_text in enumerate(text_chunks):
                chunk = DocumentChunk(
                    document_id=doc.id,
                    content=chunk_text,
                    chunk_index=i,
                    word_count=len(chunk_text.split())
                )
                db.add(chunk)
            
            print(f"  ✅ Created {len(text_chunks)} chunks")
        
        db.commit()
        print("🎉 All documents chunked successfully!")
        
    except Exception as e:
        print(f"❌ Error chunking documents: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    chunk_all_documents()
