"""
Enhanced vector store implementation with HuggingFace embeddings.
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_huggingface import HuggingFaceEmbeddings
from config.settings import settings
from typing import List, Dict, Any, Optional
import uuid
import asyncio
from core.logging_config import get_logger

logger = get_logger(__name__)

class VectorStore:
    """Enhanced vector store using ChromaDB with HuggingFace embeddings."""
    
    def __init__(self):
        self.client = None
        self.collection = None
        self.embeddings = None
        self.initialized = False
    
    async def initialize(self):
        """Initialize the vector store with HuggingFace embeddings."""
        try:
            # Initialize HuggingFace embeddings
            logger.info("Initializing HuggingFace embeddings...")
            self.embeddings = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-mpnet-base-v2"
            )
            
            # Create ChromaDB client
            self.client = chromadb.Client(ChromaSettings(
                persist_directory="./chroma_db",
                anonymized_telemetry=False
            ))
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"description": "Document chunks for RAG"}
            )
            
            self.initialized = True
            logger.info("✅ Vector store initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Vector store initialization failed: {e}")
            return False
    
    async def store_document_embeddings(self, document_id: str, text: str, metadata: Dict) -> List[str]:
        """Store document embeddings with chunking."""
        if not self.initialized:
            await self.initialize()
        
        try:
            # Import chunking utility
            from tools.chunking import chunk_text
            
            # Chunk the text
            chunks = chunk_text(text, chunk_size=1000, overlap=200)
            
            # Generate embeddings for each chunk
            chunk_ids = []
            documents = []
            metadatas = []
            embeddings = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{document_id}_{i}"
                chunk_ids.append(chunk_id)
                documents.append(chunk)
                
                # Generate embedding
                embedding = await asyncio.to_thread(
                    self.embeddings.embed_query, chunk
                )
                embeddings.append(embedding)
                
                # Prepare metadata
                chunk_metadata = {
                    **metadata,
                    "document_id": document_id,
                    "chunk_index": i,
                    "chunk_id": chunk_id
                }
                metadatas.append(chunk_metadata)
            
            # Add to ChromaDB
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=chunk_ids,
                embeddings=embeddings
            )
            
            logger.info(f"Stored {len(chunks)} chunks for document {document_id}")
            return chunk_ids
            
        except Exception as e:
            logger.error(f"Failed to store embeddings: {e}")
            raise
    
    async def similarity_search(self, query: str, limit: int = 10, 
                              document_ids: Optional[List[str]] = None,
                              similarity_threshold: float = 0.0) -> List[Dict]:
        """Search for similar chunks."""
        if not self.initialized:
            await self.initialize()
        
        try:
            # Generate query embedding
            query_embedding = await asyncio.to_thread(
                self.embeddings.embed_query, query
            )
            
            # Prepare where clause for document filtering
            where_clause = None
            if document_ids:
                where_clause = {"document_id": {"$in": document_ids}}
            
            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_clause
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i in range(len(results['documents'][0])):
                    metadata = results['metadatas'][0][i]
                    similarity_score = 1 - results['distances'][0][i]  # Convert distance to similarity
                    
                    if similarity_score >= similarity_threshold:
                        formatted_results.append({
                            "document_id": metadata["document_id"],
                            "chunk_id": metadata["chunk_id"],
                            "chunk_index": metadata["chunk_index"],
                            "content": results['documents'][0][i],
                            "similarity_score": similarity_score,
                            "original_filename": metadata.get("filename", ""),
                            "file_type": metadata.get("file_type", "")
                        })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Similarity search failed: {e}")
            return []
    
    async def get_document_chunks(self, document_id: str) -> List[Dict]:
        """Get all chunks for a specific document."""
        if not self.initialized:
            await self.initialize()
        
        try:
            results = self.collection.get(
                where={"document_id": document_id}
            )
            
            chunks = []
            if results['documents']:
                for i in range(len(results['documents'])):
                    metadata = results['metadatas'][i]
                    chunks.append({
                        "chunk_id": metadata["chunk_id"],
                        "chunk_index": metadata["chunk_index"],
                        "content": results['documents'][i],
                        "metadata": metadata
                    })
            
            # Sort by chunk index
            chunks.sort(key=lambda x: x["chunk_index"])
            return chunks
            
        except Exception as e:
            logger.error(f"Failed to get document chunks: {e}")
            return []
    
    async def delete_document_embeddings(self, document_id: str) -> bool:
        """Delete all embeddings for a document."""
        if not self.initialized:
            await self.initialize()
        
        try:
            # Get all chunk IDs for the document
            results = self.collection.get(
                where={"document_id": document_id}
            )
            
            if results['ids']:
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} chunks for document {document_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete embeddings: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Check if vector store is healthy."""
        try:
            if not self.initialized:
                return False
            
            # Test collection access
            count = self.collection.count()
            logger.info(f"Vector store health check: {count} documents")
            return True
            
        except Exception as e:
            logger.error(f"Vector store health check failed: {e}")
            return False
    
    
    async def get_vector_stats(self) -> Dict[str, Any]:
        """Get vector store statistics."""
        try:
            if not self.initialized:
                return {"status": "not_initialized"}
            
            count = self.collection.count()
            return {
                "total_chunks": count,
                "collection_name": settings.CHROMA_COLLECTION_NAME,
                "embedding_model": "sentence-transformers/all-mpnet-base-v2",
                "status": "healthy"
            }
            
        except Exception as e:
            logger.error(f"Failed to get vector stats: {e}")
            return {"status": "error", "error": str(e)}
    
    async def close(self):
        """Close vector store connections."""
        try:
            # ChromaDB doesn't need explicit closing
            logger.info("Vector store closed")
        except Exception as e:
            logger.error(f"Error closing vector store: {e}")

# Global vector store instance
vector_store = VectorStore()
