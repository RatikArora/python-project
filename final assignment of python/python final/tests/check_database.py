# check_database.py
"""
Check what's in your database.
"""

from config.database import get_session
from models.document import Document

def check_database():
    """Check what's in the database."""
    try:
        db = next(get_session())
        
        # Check documents
        documents = db.query(Document).all()
        print(f"📄 Found {len(documents)} documents:")
        
        for doc in documents:
            print(f"  - {doc.original_filename} (ID: {doc.id})")
            print(f"    Status: {doc.processing_status}")
            print(f"    Content length: {len(doc.content_extracted or '') if hasattr(doc, 'content_extracted') else 'No content field'}")
            print()
        
        # Try to check for chunks table
        try:
            from database.models import DocumentChunk
            chunks = db.query(DocumentChunk).all()
            print(f"🧩 Found {len(chunks)} document chunks")
        except ImportError:
            print("❌ DocumentChunk model not found")
        except Exception as e:
            print(f"❌ Error checking chunks: {e}")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Database error: {e}")

if __name__ == "__main__":
    check_database()
