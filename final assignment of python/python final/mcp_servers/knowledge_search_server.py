# mcp_servers/knowledge_search_server.py
"""
MCP Server for Knowledge Search and Observability
Integrates with your existing vector store and database
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import json
from pathlib import Path
import uuid
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from sympy import im

from config.settings import settings
from config.database import get_session
from models.document import Document, DocumentChunk
from core.logging_config import get_logger

logger = get_logger(__name__)

class KnowledgeSearchMCPServer:
    """MCP Server for document search and system observability."""
    
    def __init__(self):
        self.search_history = []
        self.performance_metrics = {
            'total_searches': 0,
            'avg_search_time': 0.0,
            'search_times': [],
            'popular_queries': {},
            'error_count': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
    
    # Update your search_documents method in knowledge_search_server.py

    async def search_documents(
        self, 
        query: str, 
        limit: int = 10,
        document_ids: Optional[List[str]] = None,
        date_range: Optional[Tuple[datetime, datetime]] = None,
        file_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Enhanced document search with filtering and analytics."""
        search_start = datetime.now()
        search_id = str(uuid.uuid4())
        
        try:
            # Log search attempt
            logger.info(f"Search initiated: {search_id} - Query: '{query[:100]}...'")
            
            # Get database session
            db = next(get_session())
            
            # Build base query with explicit join condition
            base_query = db.query(DocumentChunk).join(
                Document, 
                DocumentChunk.document_id == Document.id  # Explicit join condition
            )
            
            # Apply filters
            if document_ids:
                base_query = base_query.filter(DocumentChunk.document_id.in_(document_ids))
            
            if date_range:
                start_date, end_date = date_range
                base_query = base_query.filter(
                    and_(
                        Document.upload_timestamp >= start_date,
                        Document.upload_timestamp <= end_date
                    )
                )
            
            if file_types:
                base_query = base_query.filter(Document.file_type.in_(file_types))
            
            # Perform text search (basic implementation - you can enhance with vector search)
            search_results = base_query.filter(
                DocumentChunk.content.ilike(f'%{query}%')
            ).limit(limit).all()
            
            # Calculate search time
            search_time = (datetime.now() - search_start).total_seconds()
            
            # Format results
            formatted_results = []
            for chunk in search_results:
                result = {
                    'chunk_id': str(chunk.id),
                    'document_id': str(chunk.document_id),
                    'content': chunk.content,
                    'chunk_index': chunk.chunk_index,
                    'word_count': chunk.word_count,
                    'document_info': {
                        'filename': chunk.document.original_filename,
                        'file_type': chunk.document.file_type,
                        'upload_date': chunk.document.upload_timestamp.isoformat()
                    },
                    'relevance_score': self._calculate_relevance(query, chunk.content)
                }
                formatted_results.append(result)
            
            # Sort by relevance
            formatted_results.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            # Update metrics
            self._update_search_metrics(query, search_time, len(formatted_results))
            
            # Store search history
            search_record = {
                'search_id': search_id,
                'query': query,
                'timestamp': search_start.isoformat(),
                'results_count': len(formatted_results),
                'search_time': search_time,
                'filters_applied': {
                    'document_ids': document_ids,
                    'date_range': [d.isoformat() if d else None for d in (date_range or [None, None])],
                    'file_types': file_types
                }
            }
            self.search_history.append(search_record)
            
            # Keep only last 1000 searches
            if len(self.search_history) > 1000:
                self.search_history = self.search_history[-1000:]
            
            response = {
                'search_id': search_id,
                'query': query,
                'total_results': len(formatted_results),
                'search_time': search_time,
                'results': formatted_results,
                'filters_applied': search_record['filters_applied'],
                'timestamp': search_start.isoformat()
            }
            
            logger.info(f"Search completed: {search_id} - Found {len(formatted_results)} results in {search_time:.3f}s")
            return response
            
        except Exception as e:
            self.performance_metrics['error_count'] += 1
            logger.error(f"Search error: {search_id} - {str(e)}")
            raise
        finally:
            db.close()

    
    def _calculate_relevance(self, query: str, content: str) -> float:
        """Simple relevance scoring (can be enhanced with TF-IDF or embeddings)."""
        query_terms = query.lower().split()
        content_lower = content.lower()
        
        score = 0.0
        for term in query_terms:
            # Exact matches get higher score
            exact_matches = content_lower.count(term)
            score += exact_matches * 2
            
            # Partial matches get lower score
            if term in content_lower:
                score += 1
        
        # Normalize by content length
        return score / max(len(content.split()), 1)
    
    def _update_search_metrics(self, query: str, search_time: float, results_count: int):
        """Update search performance metrics."""
        self.performance_metrics['total_searches'] += 1
        self.performance_metrics['search_times'].append(search_time)
        
        # Keep only last 1000 search times for average calculation
        if len(self.performance_metrics['search_times']) > 1000:
            self.performance_metrics['search_times'] = self.performance_metrics['search_times'][-1000:]
        
        # Update average search time
        self.performance_metrics['avg_search_time'] = sum(self.performance_metrics['search_times']) / len(self.performance_metrics['search_times'])
        
        # Track popular queries
        query_key = query.lower().strip()
        self.performance_metrics['popular_queries'][query_key] = self.performance_metrics['popular_queries'].get(query_key, 0) + 1
    
    async def get_search_analytics(self, days: int = 7) -> Dict[str, Any]:
        """Get search analytics for the specified period."""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Filter recent searches
        recent_searches = [
            search for search in self.search_history
            if datetime.fromisoformat(search['timestamp']) >= cutoff_date
        ]
        
        if not recent_searches:
            return {
                'period_days': days,
                'total_searches': 0,
                'message': 'No searches found in the specified period'
            }
        
        # Calculate analytics
        search_times = [s['search_time'] for s in recent_searches]
        results_counts = [s['results_count'] for s in recent_searches]
        
        # Query analysis
        queries = [s['query'].lower().strip() for s in recent_searches]
        query_frequency = {}
        for query in queries:
            query_frequency[query] = query_frequency.get(query, 0) + 1
        
        # Top queries
        top_queries = sorted(query_frequency.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Search patterns by hour
        hourly_patterns = {}
        for search in recent_searches:
            hour = datetime.fromisoformat(search['timestamp']).hour
            hourly_patterns[hour] = hourly_patterns.get(hour, 0) + 1
        
        analytics = {
            'period_days': days,
            'total_searches': len(recent_searches),
            'avg_search_time': sum(search_times) / len(search_times),
            'min_search_time': min(search_times),
            'max_search_time': max(search_times),
            'avg_results_per_search': sum(results_counts) / len(results_counts),
            'top_queries': top_queries,
            'search_patterns': {
                'hourly_distribution': hourly_patterns,
                'peak_hour': max(hourly_patterns.items(), key=lambda x: x[1])[0] if hourly_patterns else None
            },
            'performance_trends': {
                'recent_avg_time': sum(search_times[-100:]) / len(search_times[-100:]) if len(search_times) >= 100 else None,
                'searches_with_no_results': len([s for s in recent_searches if s['results_count'] == 0])
            }
        }
        
        return analytics
        

    # Add this fallback method to your KnowledgeSearchMCPServer class

    async def search_fallback(self, query: str, max_results: int = 10, 
                            confidence_threshold: float = 0.5) -> Dict[str, Any]:
        """Fallback search method that doesn't rely on complex joins."""
        search_start = datetime.now()
        search_id = str(uuid.uuid4())
        
        try:
            logger.info(f"Fallback search initiated: {search_id} - Query: '{query}'")
            
            # Get database session
            db = next(get_session())
            
            # Simple approach: get all chunks that match the query
            chunks = db.query(DocumentChunk).filter(
                DocumentChunk.content.ilike(f'%{query}%')
            ).limit(max_results * 2).all()  # Get more to filter later
            
            # Get document info separately
            document_ids = [chunk.document_id for chunk in chunks]
            documents = db.query(Document).filter(Document.id.in_(document_ids)).all()
            
            # Create document lookup
            doc_lookup = {doc.id: doc for doc in documents}
            
            # Format results
            formatted_results = []
            for chunk in chunks:
                document = doc_lookup.get(chunk.document_id)
                if not document:
                    continue
                    
                relevance_score = self._calculate_relevance(query, chunk.content)
                
                # Apply confidence threshold
                if relevance_score >= confidence_threshold:
                    result = {
                        'chunk_id': str(chunk.id),
                        'document_id': str(chunk.document_id),
                        'content': chunk.content[:300],  # Limit content length
                        'chunk_index': chunk.chunk_index,
                        'word_count': chunk.word_count,
                        'document_info': {
                            'filename': document.original_filename,
                            'file_type': document.file_type,
                            'upload_date': document.upload_timestamp.isoformat()
                        },
                        'relevance_score': relevance_score
                    }
                    formatted_results.append(result)
            
            # Sort by relevance and limit results
            formatted_results.sort(key=lambda x: x['relevance_score'], reverse=True)
            formatted_results = formatted_results[:max_results]
            
            search_time = (datetime.now() - search_start).total_seconds()
            
            # Update metrics
            self._update_search_metrics(query, search_time, len(formatted_results))
            
            response = {
                'search_id': search_id,
                'query': query,
                'total_results': len(formatted_results),
                'search_time': search_time,
                'results': formatted_results,
                'timestamp': search_start.isoformat(),
                'method': 'fallback'
            }
            
            logger.info(f"Fallback search completed: {search_id} - Found {len(formatted_results)} results")
            return response
            
        except Exception as e:
            self.performance_metrics['error_count'] += 1
            logger.error(f"Fallback search error: {search_id} - {str(e)}")
            raise
        finally:
            db.close()

    # Update the search method to use fallback if main search fails
    async def search(self, query: str, max_results: int = 10, search_type: str = "semantic", 
                    confidence_threshold: float = 0.5, include_context: bool = True) -> Dict[str, Any]:
        """Search wrapper that tries main search first, then fallback."""
        try:
            # Try the main search method first
            search_result = await self.search_documents(
                query=query,
                limit=max_results
            )
            
            # Transform the results to match the expected format
            transformed_results = []
            for result in search_result.get('results', []):
                transformed_result = {
                    "document_id": result['document_id'],
                    "document_name": result['document_info']['filename'],
                    "content": result['content'][:300],  # Limit content length
                    "confidence": result['relevance_score'],
                    "match_type": search_type,
                    "chunk_id": result['chunk_id']
                }
                
                if include_context:
                    transformed_result["context"] = result['content']
                
                # Only include results above confidence threshold
                if result['relevance_score'] >= confidence_threshold:
                    transformed_results.append(transformed_result)
            
            return {
                "success": True,
                "results": transformed_results[:max_results],
                "search_time": search_result.get('search_time', 0),
                "search_type": search_type,
                "query": query,
                "total_found": len(transformed_results),
                "method": "main"
            }
            
        except Exception as main_error:
            logger.warning(f"Main search failed, trying fallback: {str(main_error)}")
            
            try:
                # Try fallback search
                fallback_result = await self.search_fallback(
                    query=query,
                    max_results=max_results,
                    confidence_threshold=confidence_threshold
                )
                
                # Transform fallback results
                transformed_results = []
                for result in fallback_result.get('results', []):
                    transformed_result = {
                        "document_id": result['document_id'],
                        "document_name": result['document_info']['filename'],
                        "content": result['content'],
                        "confidence": result['relevance_score'],
                        "match_type": search_type,
                        "chunk_id": result['chunk_id']
                    }
                    
                    if include_context:
                        transformed_result["context"] = result['content']
                    
                    transformed_results.append(transformed_result)
                
                return {
                    "success": True,
                    "results": transformed_results,
                    "search_time": fallback_result.get('search_time', 0),
                    "search_type": search_type,
                    "query": query,
                    "total_found": len(transformed_results),
                    "method": "fallback"
                }
                
            except Exception as fallback_error:
                logger.error(f"Both main and fallback search failed: {str(fallback_error)}")
                return {
                    "success": False,
                    "error": f"Search failed: {str(fallback_error)}",
                    "results": [],
                    "method": "failed"
                }

    async def get_server_info(self) -> Dict[str, Any]:
        """Get server information for debugging."""
        return {
            "success": True,
            "server_info": {
                "name": "Knowledge Search MCP Server",
                "version": "1.0.0",
                "status": "active",
                "total_searches": self.performance_metrics['total_searches'],
                "avg_search_time": self.performance_metrics['avg_search_time']
            },
            "timestamp": datetime.now().isoformat()
        }

    async def add_document(self, doc_id: str, filename: str, content: str) -> Dict[str, Any]:
        """Add a document to the search index (mock implementation)."""
        try:
            # This is a mock implementation since your real search uses the database
            # In a real implementation, you might add to a separate search index
            
            return {
                "success": True,
                "message": f"Document {filename} indexed for search",
                "document_id": doc_id,
                "data": {
                    "filename": filename,
                    "content_length": len(content),
                    "indexed_at": datetime.now().isoformat()
                },
                "duration": 0.1
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    async def search(self, query: str, max_results: int = 10, search_type: str = "semantic", 
                    confidence_threshold: float = 0.5, include_context: bool = True) -> Dict[str, Any]:
        """Search wrapper that uses your existing search_documents method."""
        try:
            # Use your existing search_documents method
            search_result = await self.search_documents(
                query=query,
                limit=max_results
            )
            
            # Transform the results to match the expected format
            transformed_results = []
            for result in search_result.get('results', []):
                transformed_result = {
                    "document_id": result['document_id'],
                    "document_name": result['document_info']['filename'],
                    "content": result['content'][:300],  # Limit content length
                    "confidence": result['relevance_score'],
                    "match_type": search_type,
                    "chunk_id": result['chunk_id']
                }
                
                if include_context:
                    transformed_result["context"] = result['content']
                
                # Only include results above confidence threshold
                if result['relevance_score'] >= confidence_threshold:
                    transformed_results.append(transformed_result)
            
            return {
                "success": True,
                "results": transformed_results[:max_results],
                "search_time": search_result.get('search_time', 0),
                "search_type": search_type,
                "query": query,
                "total_found": len(transformed_results)
            }
            
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "results": []
            }



    async def check_database_structure(self) -> Dict[str, Any]:
        """Check database structure and relationships."""
        try:
            db = next(get_session())
            
            # Check if tables exist and have data
            document_count = db.query(Document).count()
            chunk_count = db.query(DocumentChunk).count()
            
            # Check for orphaned chunks (chunks without documents)
            try:
                orphaned_chunks = db.query(DocumentChunk).filter(
                    ~DocumentChunk.document_id.in_(
                        db.query(Document.id)
                    )
                ).count()
            except Exception:
                orphaned_chunks = 0
            
            # Sample some data
            sample_documents = []
            sample_chunks = []
            
            try:
                docs = db.query(Document).limit(3).all()
                sample_documents = [
                    {
                        "id": str(doc.id),
                        "filename": doc.original_filename,
                        "file_type": doc.file_type,
                        "status": doc.processing_status
                    } for doc in docs
                ]
            except Exception as e:
                sample_documents = [{"error": f"Could not fetch documents: {str(e)}"}]
            
            try:
                chunks = db.query(DocumentChunk).limit(3).all()
                sample_chunks = [
                    {
                        "id": str(chunk.id),
                        "document_id": str(chunk.document_id),
                        "content_preview": chunk.content[:100] + "..." if len(chunk.content) > 100 else chunk.content,
                        "word_count": chunk.word_count
                    } for chunk in chunks
                ]
            except Exception as e:
                sample_chunks = [{"error": f"Could not fetch chunks: {str(e)}"}]
            
            return {
                "success": True,
                "document_count": document_count,
                "chunk_count": chunk_count,
                "orphaned_chunks": orphaned_chunks,
                "sample_documents": sample_documents,
                "sample_chunks": sample_chunks,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        finally:
            try:
                db.close()
            except:
                pass

    async def get_document_analytics(self) -> Dict[str, Any]:
        """Get document corpus analytics."""
        try:
            db = next(get_session())
            
            # Document statistics
            total_docs = db.query(Document).count()
            total_chunks = db.query(DocumentChunk).count()
            
            # File type distribution
            file_type_stats = db.query(
                Document.file_type,
                func.count(Document.id).label('count'),
                func.sum(Document.file_size).label('total_size')
            ).group_by(Document.file_type).all()
            
            # Processing status distribution
            status_stats = db.query(
                Document.processing_status,
                func.count(Document.id).label('count')
            ).group_by(Document.processing_status).all()
            
            # Recent uploads (last 30 days)
            thirty_days_ago = datetime.now() - timedelta(days=30)
            recent_uploads = db.query(Document).filter(
                Document.upload_timestamp >= thirty_days_ago
            ).count()
            
            # Largest documents
            largest_docs = db.query(Document).order_by(desc(Document.file_size)).limit(5).all()
            
            # Most chunked documents
            most_chunked = db.query(
                Document.original_filename,
                func.count(DocumentChunk.id).label('chunk_count')
            ).join(DocumentChunk).group_by(
                Document.id, Document.original_filename
            ).order_by(desc('chunk_count')).limit(5).all()
            
            analytics = {
                'corpus_overview': {
                    'total_documents': total_docs,
                    'total_chunks': total_chunks,
                    'avg_chunks_per_doc': total_chunks / total_docs if total_docs > 0 else 0,
                    'recent_uploads_30d': recent_uploads
                },
                'file_type_distribution': [
                    {
                        'file_type': stat.file_type,
                        'count': stat.count,
                        'total_size_mb': round(stat.total_size / (1024 * 1024), 2) if stat.total_size else 0
                    }
                    for stat in file_type_stats
                ],
                'processing_status': [
                    {
                        'status': stat.processing_status,
                        'count': stat.count
                    }
                    for stat in status_stats
                ],
                'largest_documents': [
                    {
                        'filename': doc.original_filename,
                        'size_mb': round(doc.file_size / (1024 * 1024), 2),
                        'upload_date': doc.upload_timestamp.isoformat()
                    }
                    for doc in largest_docs
                ],
                'most_chunked_documents': [
                    {
                        'filename': result.original_filename,
                        'chunk_count': result.chunk_count
                    }
                    for result in most_chunked
                ]
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"Document analytics error: {e}")
            raise
        finally:
            db.close()
    
    async def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health status."""
        try:
            db = next(get_session())
            
            # Database health
            db_health = {
                'status': 'healthy',
                'total_documents': db.query(Document).count(),
                'processing_queue': db.query(Document).filter(Document.processing_status == 'pending').count(),
                'failed_documents': db.query(Document).filter(Document.processing_status == 'failed').count()
            }
            
            # Search performance
            search_health = {
                'status': 'healthy' if self.performance_metrics['error_count'] < 10 else 'degraded',
                'total_searches': self.performance_metrics['total_searches'],
                'avg_search_time': self.performance_metrics['avg_search_time'],
                'error_rate': self.performance_metrics['error_count'] / max(self.performance_metrics['total_searches'], 1),
                'recent_errors': self.performance_metrics['error_count']
            }
            
            # Overall system status
            overall_status = 'healthy'
            if db_health['failed_documents'] > 5 or search_health['status'] == 'degraded':
                overall_status = 'degraded'
            
            health_report = {
                'overall_status': overall_status,
                'timestamp': datetime.now().isoformat(),
                'components': {
                    'database': db_health,
                    'search_engine': search_health,
                    'file_storage': {
                        'upload_dir_exists': Path(settings.UPLOAD_DIR).exists(),
                        'temp_dir_exists': Path(settings.TEMP_DIR).exists()
                    }
                },
                'recommendations': []
            }
            
            # Add recommendations based on health status
            if db_health['failed_documents'] > 0:
                health_report['recommendations'].append(f"Review {db_health['failed_documents']} failed document(s)")
            
            if search_health['avg_search_time'] > 2.0:
                health_report['recommendations'].append("Search performance is slow - consider optimizing")
            
            return health_report
            
        except Exception as e:
            logger.error(f"System health check error: {e}")
            return {
                'overall_status': 'error',
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }
        finally:
            db.close()

# Global instances
knowledge_search_server = KnowledgeSearchMCPServer()
