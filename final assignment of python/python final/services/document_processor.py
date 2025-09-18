"""
Document processing service that coordinates parsing and vector storage.
"""

import asyncio
from fileinput import filename
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from models.document import Document
from database.vector_store import vector_store
from parsers import get_parser, get_supported_extensions
from config.settings import settings
from core.logging_config import get_logger
from config.database import get_session as get_database
from agents.summarizer import document_summarizer
from datetime import datetime
from agents.autogen_orchestrator import autogen_orchestrator
from core.exceptions import DocumentParsingError, UnsupportedFileFormatError

logger = get_logger(__name__)

class DocumentProcessor:
    """Service for processing documents end-to-end."""
    
    def __init__(self):
        self.supported_extensions = get_supported_extensions()
    
    async def process_document(self, file_path: str, original_filename: str = None) -> Dict[str, Any]:
        document_id = str(uuid.uuid4())
        
        try:
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                raise DocumentParsingError(f"File not found: {file_path}")
            
            file_extension = file_path_obj.suffix.lower()
            if file_extension not in self.supported_extensions:
                raise UnsupportedFileFormatError(f"Unsupported file format: {file_extension}")
            
            original_filename = original_filename or file_path_obj.name
            
            # Step 1: Parse the document
            logger.info(f"Starting to process document: {original_filename}")
            parser = get_parser(file_extension)
            parsed_result = parser.parse(file_path)
            
            if parsed_result['status'] != 'success':
                raise DocumentParsingError(f"Parsing failed: {parsed_result.get('error', 'Unknown error')}")

            # Step 2: Create document record in database
            db = next(get_database())
            
            try:
                document = Document(
                    id=document_id,
                    document_id=document_id,
                    filename=file_path_obj.name,
                    original_filename=original_filename,
                    file_type=file_extension.lstrip('.'),
                    file_size=file_path_obj.stat().st_size,
                    file_path=str(file_path_obj.absolute()),
                    processing_status='processing',
                    doc_metadata=parsed_result['metadata']  
                )
                
                db.add(document)
                db.commit()
                logger.info(f"Created document record with ID: {document_id}")
                
            except Exception as e:
                db.rollback()
                raise DocumentParsingError(f"Failed to create document record: {e}")
            finally:
                db.close()
            
            # Step 3: Generate and store embeddings
            try:
                chunk_ids = await vector_store.store_document_embeddings(
                    document_id=document_id,
                    text=parsed_result['content'],
                    metadata={
                        'filename': original_filename,
                        'file_type': file_extension,
                        'document_type': 'text_document',
                        'processing_status': 'completed'
                    }
                )
                
                # Step 4: AUTO-GENERATE COMPLETE SUMMARY
                logger.info(f"Auto-generating complete summary for document: {original_filename}")
                auto_summary_data = await self._generate_auto_summary(document_id, parsed_result['content'])

                # Step 5: Update document status
                db = next(get_database())
                try:
                    document = db.query(Document).filter(Document.id == document_id).first()
                    if document:
                        document.processing_status = 'completed'
                        if document.doc_metadata is None:
                            document.doc_metadata = {}
                        
                        document.doc_metadata['chunk_count'] = len(chunk_ids)
                        document.doc_metadata['processing_completed'] = True
                        
                        db.commit()

                except Exception as e:
                    db.rollback()
                    logger.error(f"Failed to update document status: {e}")
                finally:
                    db.close()
                
                logger.info(f"Successfully processed document {original_filename} with {len(chunk_ids)} chunks")
                
                # Return COMPLETE content - NO SLICING
                return {
                    'document_id': document_id,
                    'filename': original_filename,
                    'file_type': file_extension,
                    'status': 'completed',
                    'chunks_created': len(chunk_ids),
                    'content_preview': parsed_result['content'],  # ✅ FULL CONTENT, NO SLICING
                    'full_content': parsed_result['content'],     # ✅ EXPLICIT FULL CONTENT
                    'metadata': parsed_result['metadata'],
                    'structure': parsed_result['structure'],
                    'auto_summary': auto_summary_data  # ✅ COMPLETE SUMMARY
                }
                
            except Exception as e:
                # Update document status to failed
                db = next(get_database())
                try:
                    document = db.query(Document).filter(Document.id == document_id).first()
                    if document:
                        document.processing_status = 'failed'
                        if document.doc_metadata is None:
                            document.doc_metadata = {}
                        document.doc_metadata['error'] = str(e)
                        db.commit()
                except:
                    pass
                finally:
                    db.close()
                
                raise DocumentParsingError(f"Failed to process embeddings: {e}")
                
        except Exception as e:
            logger.error(f"Document processing failed for {original_filename}: {e}")
            raise

    async def _generate_auto_summary(self, document_id: str, content: str) -> Dict[str, Any]:
        """Generate and store COMPLETE summary directly in PostgreSQL."""
        try:
            # Generate COMPREHENSIVE summary with NO length limits
            summary_result = await document_summarizer.generate_summary(
                content, 
                summary_type="comprehensive", 
                max_length=10000  # ✅ MUCH HIGHER LIMIT
            )
            insights_result = await document_summarizer.generate_key_insights(content)
            
            # Store COMPLETE summary in database
            db = next(get_database())
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if document:
                    if document.doc_metadata is None:
                        document.doc_metadata = {}
                    
                    # Create COMPLETE summary data - NO TRUNCATION
                    summary_data = {
                        "text": summary_result["summary"],  # ✅ FULL SUMMARY TEXT
                        "insights": insights_result["insights"],  # ✅ ALL INSIGHTS
                        "themes": insights_result["themes"],      # ✅ ALL THEMES
                        "status": "pending",
                        "generated_at": datetime.utcnow().isoformat(),
                        "word_count": summary_result.get("word_count", 0),
                        "original_word_count": summary_result.get("original_word_count", 0),
                        "compression_ratio": summary_result.get("compression_ratio", 0.0),
                        "confidence_score": summary_result.get("confidence_score", 0.0)
                    }
                    
                    # CRITICAL FIX: Create new dict to force SQLAlchemy to detect change
                    new_metadata = dict(document.doc_metadata)
                    new_metadata["summary"] = summary_data
                    document.doc_metadata = new_metadata
                    
                    # CRITICAL FIX: Mark the field as modified
                    from sqlalchemy.orm.attributes import flag_modified
                    flag_modified(document, 'doc_metadata')
                    
                    db.commit()
                    
                    logger.info(f"Complete summary stored for document {document_id}")
                    return summary_data
                else:
                    logger.error(f"Document {document_id} not found")
                    return {"status": "error", "error": "Document not found"}
            except Exception as e:
                db.rollback()
                logger.error(f"Database error in summary storage: {e}")
                raise e
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            return {"status": "error", "error": str(e)}

    async def approve_summary(self, document_id: str) -> Dict[str, Any]:
        """Approve summary - change status to approved."""
        try:
            db = next(get_database())
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if not document:
                    return {"status": "error", "message": "Document not found"}
                
                if not document.doc_metadata or "summary" not in document.doc_metadata:
                    return {"status": "error", "message": "No summary found"}
                
                # CRITICAL FIX: Create new dict to force SQLAlchemy to detect change
                new_metadata = dict(document.doc_metadata)
                new_metadata["summary"]["status"] = "approved"
                new_metadata["summary"]["approved_at"] = datetime.utcnow().isoformat()
                document.doc_metadata = new_metadata
                
                # CRITICAL FIX: Mark the field as modified
                from sqlalchemy.orm.attributes import flag_modified
                flag_modified(document, 'doc_metadata')
                
                db.commit()
                return {
                    "status": "success", 
                    "message": "Summary approved",
                    "summary": new_metadata["summary"]  # ✅ RETURN COMPLETE SUMMARY
                }
            finally:
                db.close()
        except Exception as e:
            return {"status": "error", "message": str(e)}

    async def get_summary_preview(self, document_id: str) -> Dict[str, Any]:
        """Get COMPLETE summary from database - NO TRUNCATION."""
        try:
            db = next(get_database())
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if not document:
                    return {"status": "error", "message": "Document not found"}
                
                if document.doc_metadata and "summary" in document.doc_metadata:
                    complete_summary = document.doc_metadata["summary"]
                    return {
                        "document_id": document_id,
                        "summary": complete_summary,  # ✅ COMPLETE SUMMARY - NO SLICING
                        "full_summary_text": complete_summary.get("text", ""),  # ✅ EXPLICIT FULL TEXT
                        "all_insights": complete_summary.get("insights", []),   # ✅ ALL INSIGHTS
                        "all_themes": complete_summary.get("themes", []),       # ✅ ALL THEMES
                        "status": "success"
                    }
                else:
                    return {"status": "error", "message": "No summary available"}
            finally:
                db.close()
        except Exception as e:
            logger.error(f"Get summary preview failed: {e}")
            return {"status": "error", "message": str(e)}

    async def get_document_info(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get COMPLETE document information - NO TRUNCATION."""
        try:
            db = next(get_database())
            
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if not document:
                    return None
                
                # Get chunk information
                chunks = await vector_store.get_document_chunks(document_id)
                
                # Get complete summary if available
                complete_summary = None
                if document.doc_metadata and "summary" in document.doc_metadata:
                    complete_summary = document.doc_metadata["summary"]
                
                return {
                    'document_id': str(document.id),
                    'filename': document.filename,
                    'original_filename': document.original_filename,
                    'file_type': document.file_type,
                    'file_size': document.file_size,
                    'upload_timestamp': document.upload_timestamp.isoformat(),
                    'processing_status': document.processing_status,
                    'metadata': document.doc_metadata,
                    'chunks_count': len(chunks),
                    'all_chunks': chunks,  # ✅ RETURN ALL CHUNKS, NOT JUST 5
                    'complete_summary': complete_summary  # ✅ COMPLETE SUMMARY
                }
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to get document info for {document_id}: {e}")
            return None

    async def list_documents(self, limit: int = 50, offset: int = 0, 
                           status_filter: str = None) -> Dict[str, Any]:
        """List documents with COMPLETE information."""
        try:
            db = next(get_database())
            
            try:
                query = db.query(Document)
                
                if status_filter:
                    query = query.filter(Document.processing_status == status_filter)
                
                total_count = query.count()
                documents = query.offset(offset).limit(limit).all()
                
                document_list = []
                for doc in documents:
                    # Include summary status if available
                    summary_status = "none"
                    summary_preview = None
                    if doc.doc_metadata and "summary" in doc.doc_metadata:
                        summary_status = doc.doc_metadata["summary"].get("status", "unknown")
                        summary_preview = doc.doc_metadata["summary"].get("text", "")  # ✅ FULL TEXT
                    
                    document_list.append({
                        'document_id': str(doc.id),
                        'filename': doc.filename,
                        'original_filename': doc.original_filename,
                        'file_type': doc.file_type,
                        'file_size': doc.file_size,
                        'upload_timestamp': doc.upload_timestamp.isoformat(),
                        'processing_status': doc.processing_status,
                        'chunk_count': doc.doc_metadata.get('chunk_count', 0) if doc.doc_metadata else 0,
                        'summary_status': summary_status,  # ✅ SUMMARY STATUS
                        'summary_preview': summary_preview  # ✅ COMPLETE SUMMARY PREVIEW
                    })
                return {
                    'documents': document_list,
                    'total_count': total_count,
                    'limit': limit,
                    'offset': offset,
                    'has_more': offset + limit < total_count
                }
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to list documents: {e}")
            raise

    async def search_documents(self, query: str, limit: int = 10, 
                             document_ids: Optional[list] = None) -> Dict[str, Any]:
        """Search documents using vector similarity - RETURN COMPLETE RESULTS."""
        try:
            results = await vector_store.similarity_search(
                query=query,
                limit=limit,
                document_ids=document_ids
            )
            
            # Group results by document with COMPLETE information
            documents = {}
            for result in results:
                doc_id = result['document_id']
                if doc_id not in documents:
                    documents[doc_id] = {
                        'document_id': doc_id,
                        'filename': result['filename'],
                        'original_filename': result['original_filename'],
                        'chunks': [],
                        'max_similarity': result['similarity_score']
                    }
                else:
                    documents[doc_id]['max_similarity'] = max(
                        documents[doc_id]['max_similarity'],
                        result['similarity_score']
                    )
                
                # ✅ INCLUDE COMPLETE CHUNK CONTENT - NO TRUNCATION
                documents[doc_id]['chunks'].append({
                    'chunk_id': result['chunk_id'],
                    'chunk_index': result['chunk_index'],
                    'content': result['content'],  # ✅ FULL CONTENT
                    'full_content': result['content'],  # ✅ EXPLICIT FULL CONTENT
                    'similarity_score': result['similarity_score']
                })
            
            # Sort documents by max similarity
            sorted_documents = sorted(
                documents.values(),
                key=lambda x: x['max_similarity'],
                reverse=True
            )
            
            return {
                'query': query,
                'total_results': len(results),
                'documents_found': len(sorted_documents),
                'results': sorted_documents,  # ✅ COMPLETE RESULTS
                'all_chunks': results  # ✅ ALL INDIVIDUAL CHUNKS TOO
            }
            
        except Exception as e:
            logger.error(f"Document search failed: {e}")
            raise

    async def reprocess_document(self, document_id: str) -> Dict[str, Any]:
        """Reprocess an existing document with COMPLETE results."""
        try:
            db = next(get_database())
            
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if not document:
                    raise DocumentParsingError(f"Document {document_id} not found")
                
                # Update status to processing
                document.processing_status = 'processing'
                db.commit()
                
                file_path = document.file_path
                original_filename = document.original_filename
                
            finally:
                db.close()
            
            # Delete existing embeddings
            await vector_store.delete_document_embeddings(document_id)
            
            # Reprocess the document with COMPLETE results
            result = await self.process_document(file_path, original_filename)
            result['reprocessed'] = True
            
            logger.info(f"Successfully reprocessed document {document_id}")
            return result  # ✅ COMPLETE REPROCESSING RESULTS
            
        except Exception as e:
            logger.error(f"Failed to reprocess document {document_id}: {e}")
            raise
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete a document and all its associated data."""
        try:
            # Delete embeddings first
            await vector_store.delete_document_embeddings(document_id)
            
            # Delete document record
            db = next(get_database())
            
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if not document:
                    logger.warning(f"Document {document_id} not found")
                    return False
                
                # Delete physical file if it exists
                file_path = Path(document.file_path)
                if file_path.exists():
                    try:
                        file_path.unlink()
                        logger.info(f"Deleted physical file: {file_path}")
                    except Exception as e:
                        logger.warning(f"Failed to delete physical file {file_path}: {e}")
                
                # Delete database record
                db.delete(document)
                db.commit()
                
                logger.info(f"Successfully deleted document {document_id}")
                return True
                
            except Exception as e:
                db.rollback()
                raise e
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to delete document {document_id}: {e}")
            return False

    async def get_processing_stats(self) -> Dict[str, Any]:
        """Get COMPLETE processing statistics."""
        try:
            db = next(get_database())
            
            try:
                from sqlalchemy import func
                
                # Get status counts
                status_counts = db.query(
                    Document.processing_status,
                    func.count(Document.id)
                ).group_by(Document.processing_status).all()
                
                # Get file type counts
                type_counts = db.query(
                    Document.file_type,
                    func.count(Document.id)
                ).group_by(Document.file_type).all()
                
                # Get total file size
                total_size = db.query(func.sum(Document.file_size)).scalar() or 0
                
                # Get summary statistics
                total_docs = db.query(func.count(Document.id)).scalar() or 0
                
                # Count documents with summaries
                docs_with_summaries = 0
                approved_summaries = 0
                pending_summaries = 0
                
                all_docs = db.query(Document).all()
                for doc in all_docs:
                    if doc.doc_metadata and "summary" in doc.doc_metadata:
                        docs_with_summaries += 1
                        summary_status = doc.doc_metadata["summary"].get("status", "unknown")
                        if summary_status == "approved":
                            approved_summaries += 1
                        elif summary_status == "pending":
                            pending_summaries += 1
                
                # Get vector store stats
                vector_stats = await vector_store.get_vector_stats()
                
                return {
                    'status_distribution': {status: count for status, count in status_counts},
                    'file_type_distribution': {file_type: count for file_type, count in type_counts},
                    'total_file_size': total_size,
                    'total_documents': total_docs,
                    'summary_statistics': {  # ✅ COMPLETE SUMMARY STATS
                        'documents_with_summaries': docs_with_summaries,
                        'approved_summaries': approved_summaries,
                        'pending_summaries': pending_summaries,
                        'summary_coverage_percentage': (docs_with_summaries / total_docs * 100) if total_docs > 0 else 0
                    },
                    'vector_store': vector_stats,
                    'supported_formats': self.supported_extensions
                }
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to get processing stats: {e}")
            raise


    async def generate_enhanced_summary_with_entities(self, document_id: str, summary_type: str = "comprehensive") -> Dict[str, Any]:
        """Generate enhanced summary with entity extraction for a document."""
        try:
            # Get complete document content
            content_result = await self.get_document_content(document_id)
            if content_result["status"] != "success":
                return content_result
            
            content = content_result["complete_content"]
            
            # Generate enhanced summary with entities using the summarizer
            result = await document_summarizer.generate_enhanced_summary_with_entities(
                content, summary_type
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Enhanced summary generation failed for {document_id}: {e}")
            return {
                "status": "error",
                "error": str(e),
                "document_id": document_id
            }


    # ✅ NEW METHOD: Get complete document content
    async def get_document_content(self, document_id: str) -> Dict[str, Any]:
        """Get the complete original content of a document."""
        try:
            db = next(get_database())
            
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if not document:
                    return {"status": "error", "message": "Document not found"}
                
                # Re-parse the document to get complete content
                if not Path(document.file_path).exists():
                    return {"status": "error", "message": "Original file not found"}
                
                parser = get_parser(f".{document.file_type}")
                parsed_result = parser.parse(document.file_path)
                
                if parsed_result['status'] != 'success':
                    return {"status": "error", "message": "Failed to parse document"}
                
                return {
                    "status": "success",
                    "document_id": document_id,
                    "filename": document.original_filename,
                    "complete_content": parsed_result['content'],  # ✅ COMPLETE CONTENT
                    "metadata": parsed_result['metadata'],
                    "structure": parsed_result['structure'],
                    "word_count": len(parsed_result['content'].split()),
                    "character_count": len(parsed_result['content'])
                }
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to get document content for {document_id}: {e}")
            return {"status": "error", "message": str(e)}

    # ✅ NEW METHOD: Generate new summary with custom parameters
    async def generate_custom_summary(self, document_id: str, summary_type: str = "comprehensive", 
                                    max_length: int = 10000) -> Dict[str, Any]:
        """Generate a new custom summary for a document."""
        try:
            # Get complete document content
            content_result = await self.get_document_content(document_id)
            if content_result["status"] != "success":
                return content_result
            
            content = content_result["complete_content"]
            
            # Generate new summary
            summary_result = await document_summarizer.generate_summary(
                content, 
                summary_type=summary_type, 
                max_length=max_length
            )
            insights_result = await document_summarizer.generate_key_insights(content)
            
            # Return complete results without storing (for preview)
            return {
                "status": "success",
                "document_id": document_id,
                "summary_type": summary_type,
                "complete_summary": {
                    "text": summary_result["summary"],  # ✅ COMPLETE SUMMARY
                    "insights": insights_result["insights"],  # ✅ ALL INSIGHTS
                    "themes": insights_result["themes"],      # ✅ ALL THEMES
                    "word_count": summary_result.get("word_count", 0),
                    "original_word_count": summary_result.get("original_word_count", 0),
                    "compression_ratio": summary_result.get("compression_ratio", 0.0),
                    "confidence_score": summary_result.get("confidence_score", 0.0),
                    "generated_at": datetime.utcnow().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Custom summary generation failed for {document_id}: {e}")
            return {"status": "error", "message": str(e)}
        

    # Add this method to your DocumentProcessor class
    async def process_document_with_autogen(self, file_path: str, original_filename: str) -> Dict[str, Any]:
        """Process document using AutoGen multi-agent workflow."""
        try:
            logger.info(f"🚀 Processing document with AutoGen: {original_filename}")
            
            # Step 1: Basic document processing (existing logic)
            basic_result = await self.process_document(file_path, original_filename)
            
            if basic_result["status"] != "completed":
                return basic_result
            
            document_id = basic_result["document_id"]
            
            # Step 2: Get document content for AutoGen processing
            doc_info = await self.get_document_info(document_id)
            chunks = await vector_store.get_document_chunks(document_id)
            content = "\n\n".join([chunk["content"] for chunk in chunks])
            
            # Step 3: Execute AutoGen workflow
            autogen_result = await autogen_orchestrator.process_document_workflow(
                document_id=document_id,
                content=content,
                document_metadata={
                    "filename": original_filename,
                    "file_path": file_path,
                    "content": content[:1000],  # First 1000 chars for validation
                    **doc_info.get("metadata", {})
                }
            )
            
            # Step 4: Store AutoGen results in database
            if autogen_result.get("success"):
                await self._store_autogen_results(document_id, autogen_result)
            
            # Step 5: Combine results
            return {
                **basic_result,
                "autogen_workflow": autogen_result,
                "enhanced_processing": True,
                "workflow_id": autogen_result.get("workflow_id"),
                "processing_summary": autogen_result.get("summary", {})
            }
            
        except Exception as e:
            logger.error(f"AutoGen document processing failed: {e}")
            return {
                "status": "failed",
                "error": f"AutoGen processing failed: {str(e)}",
                "document_id": None
            }

    async def _store_autogen_results(self, document_id: str, autogen_result: Dict[str, Any]):
        """Store AutoGen workflow results in document metadata."""
        try:
            from config.database import get_session
            from models.document import Document
            
            db = next(get_session())
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if document:
                    if document.doc_metadata is None:
                        document.doc_metadata = {}
                    
                    document.doc_metadata["autogen_workflow"] = {
                        "workflow_id": autogen_result.get("workflow_id"),
                        "status": autogen_result.get("status"),
                        "results": autogen_result.get("results", {}),
                        "validation_results": autogen_result.get("validation_results", {}),
                        "summary": autogen_result.get("summary", {}),
                        "processed_at": datetime.now().isoformat()
                    }
                    
                    db.commit()
                    logger.info(f"✅ Stored AutoGen results for document {document_id}")
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Failed to store AutoGen results: {e}")


    async def process_document_with_autogen(self, file_path: str, original_filename: str) -> Dict[str, Any]:
        """Process document using ONLY AutoGen multi-agent workflow."""
        try:
            logger.info(f"🚀 Processing document with AutoGen ONLY: {original_filename}")
            
            # Step 1: Basic file parsing and database storage (minimal processing)
            document_id = str(uuid.uuid4())
            file_path_obj = Path(file_path)
            
            # Parse document content
            parser = get_parser(file_path_obj.suffix.lower())
            parsed_result = parser.parse(file_path)
            
            if parsed_result['status'] != 'success':
                raise DocumentParsingError(f"Parsing failed: {parsed_result.get('error')}")
            
            # Create minimal database record
            db = next(get_database())
            try:
                document = Document(
                    id=document_id,
                    document_id=document_id,
                    filename=file_path_obj.name,
                    original_filename=original_filename,
                    file_type=file_path_obj.suffix.lstrip('.'),
                    file_size=file_path_obj.stat().st_size,
                    file_path=str(file_path_obj.absolute()),
                    processing_status='processing',
                    doc_metadata={'autogen_only': True}
                )
                db.add(document)
                db.commit()
            finally:
                db.close()
            
            # Step 2: Store embeddings for vector search
            chunk_ids = await vector_store.store_document_embeddings(
                document_id=document_id,
                text=parsed_result['content'],
                metadata={
                    'filename': original_filename,
                    'file_type': file_path_obj.suffix,
                    'autogen_processed': True
                }
            )
            
            # Step 3: ONLY Execute AutoGen workflow (no separate summarization)
            autogen_result = await autogen_orchestrator.process_document_workflow(
                document_id=document_id,
                content=parsed_result['content'],
                document_metadata={
                    "filename": original_filename,
                    "file_path": file_path,
                    "content": parsed_result['content'][:1000],
                    "autogen_only": True
                }
            )
            
            # Step 4: Store ONLY AutoGen results
            if autogen_result.get("success"):
                await self._store_autogen_results(document_id, autogen_result)
            
            # Step 5: Update document status
            db = next(get_database())
            try:
                document = db.query(Document).filter(Document.id == document_id).first()
                if document:
                    document.processing_status = 'completed'
                    document.doc_metadata = {
                        'autogen_only': True,
                        'chunk_count': len(chunk_ids),
                        'processing_completed': True,
                        'autogen_workflow': autogen_result
                    }
                    db.commit()
            finally:
                db.close()
            
            # Return ONLY AutoGen results (no separate summary)
            return {
                'document_id': document_id,
                'filename': original_filename,
                'file_type': file_path_obj.suffix,
                'status': 'completed',
                'chunks_created': len(chunk_ids),
                'autogen_workflow': autogen_result,
                'enhanced_processing': True,
                'workflow_id': autogen_result.get("workflow_id"),
                'processing_mode': 'autogen_only'
            }
            
        except Exception as e:
            logger.error(f"AutoGen-only document processing failed: {e}")
            return {
                "status": "failed",
                "error": f"AutoGen processing failed: {str(e)}",
                "document_id": None
            }

# Global document processor instance
document_processor = DocumentProcessor()

                
