# agents/summary_qa_agent.py
"""
Simple Q&A agent that uses document summaries with human-in-the-loop.
"""

import asyncio
from typing import Dict, Any, List, Optional
from config.database import get_session
from models.document import Document
import logging
import re

logger = logging.getLogger(__name__)

class SummaryQAAgent:
    """Q&A agent that uses document summaries to answer questions."""
    
    def __init__(self):
        self.ai_enabled = True
        logger.info("✅ Summary Q&A Agent initialized")

    async def answer_question(self, question: str, document_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """Answer a question using document summaries."""
        try:
            if not question.strip():
                return {
                    "answer": "Please provide a question.",
                    "confidence_score": 0.0,
                    "sources": [],
                    "status": "error",
                    "error": "No question provided"
                }

            logger.info(f"Processing question: {question[:100]}...")

            # Get document summaries
            summaries_data = await self._get_document_summaries(document_ids)
            
            if not summaries_data:
                return {
                    "answer": "I couldn't find any document summaries. Please make sure documents are processed and have summaries.",
                    "confidence_score": 0.0,
                    "sources": [],
                    "status": "no_summaries",
                    "error": "No summaries found"
                }

            # Generate answer based on summaries
            answer = self._generate_answer_from_summaries(question, summaries_data)
            
            return {
                "answer": answer["text"],
                "confidence_score": answer["confidence"],
                "sources": summaries_data["sources"],
                "summaries_used": summaries_data["summaries"],
                "question": question,
                "total_documents": len(summaries_data["sources"]),
                "status": "success",
                "error": None,
                "human_review_suggested": answer.get("needs_human_review", False)
            }
            
        except Exception as e:
            logger.error(f"Question answering failed: {e}")
            return {
                "answer": "I encountered an error while processing your question. Please try again.",
                "confidence_score": 0.0,
                "sources": [],
                "status": "error",
                "error": str(e)
            }

    async def _get_document_summaries(self, document_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """Get document summaries from database."""
        try:
            db = next(get_session())
            
            # Build query for completed documents
            query = db.query(Document).filter(
                Document.processing_status == 'completed'
            )
            
            # Filter by document IDs if provided
            if document_ids:
                query = query.filter(Document.id.in_(document_ids))
            
            documents = query.all()
            
            if not documents:
                return {}
            
            summaries = []
            sources = []
            
            for doc in documents:
                summary_text = self._extract_summary(doc)
                
                if summary_text:
                    summaries.append({
                        "document_id": str(doc.id),
                        "filename": doc.original_filename,
                        "summary": summary_text,
                        "file_type": doc.file_type
                    })
                    
                    sources.append({
                        "document_id": str(doc.id),
                        "filename": doc.original_filename,
                        "file_type": doc.file_type,
                        "has_summary": True
                    })
                else:
                    sources.append({
                        "document_id": str(doc.id),
                        "filename": doc.original_filename,
                        "file_type": doc.file_type,
                        "has_summary": False
                    })
            
            logger.info(f"Found {len(summaries)} summaries from {len(sources)} documents")
            
            return {
                "summaries": summaries,
                "sources": sources,
                "total_documents": len(sources)
            }
            
        except Exception as e:
            logger.error(f"Failed to get summaries: {e}")
            return {}
        finally:
            db.close()

    def _extract_summary(self, doc) -> str:
        """Extract summary from document metadata."""
        try:
            if not hasattr(doc, 'doc_metadata') or not doc.doc_metadata:
                return ""
            
            metadata = doc.doc_metadata
            if not isinstance(metadata, dict):
                return ""
            
            # Try different possible summary keys
            summary_keys = [
                'auto_generated_summary',
                'summary',
                'document_summary',
                'content_summary',
                'auto_summary'
            ]
            
            for key in summary_keys:
                if key in metadata:
                    summary_data = metadata[key]
                    
                    # Handle different summary formats
                    if isinstance(summary_data, str):
                        return summary_data.strip()
                    elif isinstance(summary_data, dict):
                        # Try to get summary text from dict
                        for sub_key in ['summary', 'text', 'content', 'overview']:
                            if sub_key in summary_data:
                                summary_text = summary_data[sub_key]
                                if isinstance(summary_text, str):
                                    return summary_text.strip()
            
            return ""
            
        except Exception as e:
            logger.warning(f"Error extracting summary from {doc.original_filename}: {e}")
            return ""

    def _generate_answer_from_summaries(self, question: str, summaries_data: Dict) -> Dict[str, Any]:
        """Generate answer based on document summaries."""
        try:
            question_lower = question.lower()
            summaries = summaries_data.get("summaries", [])
            
            if not summaries:
                return {
                    "text": "No document summaries available to answer your question.",
                    "confidence": 0.0,
                    "needs_human_review": True
                }
            
            # Simple keyword matching
            question_keywords = set(re.findall(r'\b\w+\b', question_lower))
            question_keywords = {word for word in question_keywords if len(word) > 2}
            
            # Score summaries based on keyword overlap
            scored_summaries = []
            for summary_item in summaries:
                summary_text = summary_item["summary"].lower()
                summary_keywords = set(re.findall(r'\b\w+\b', summary_text))
                
                # Calculate overlap
                overlap = len(question_keywords.intersection(summary_keywords))
                score = overlap / max(len(question_keywords), 1) if question_keywords else 0
                
                scored_summaries.append({
                    "summary_item": summary_item,
                    "score": score,
                    "overlap_words": question_keywords.intersection(summary_keywords)
                })
            
            # Sort by score
            scored_summaries.sort(key=lambda x: x["score"], reverse=True)
            
            # Generate answer
            if scored_summaries[0]["score"] > 0:
                # Found relevant summaries
                relevant_summaries = [s for s in scored_summaries if s["score"] > 0][:3]
                
                answer_parts = []
                answer_parts.append("Based on the document summaries, here's what I found:\n")
                
                for i, scored_item in enumerate(relevant_summaries, 1):
                    summary_item = scored_item["summary_item"]
                    filename = summary_item["filename"]
                    summary = summary_item["summary"]
                    
                    # Truncate long summaries
                    if len(summary) > 3000:
                        summary = summary[:3000] + "..."
                    
                    answer_parts.append(f"{i}. **From {filename}:**\n{summary}")
                
                answer_text = "\n\n".join(answer_parts)
                confidence = min(0.9, scored_summaries[0]["score"] * 2)
                needs_review = confidence < 0.5
                
            else:
                # No keyword matches, show all summaries
                answer_parts = ["I couldn't find specific matches for your question, but here are the available document summaries:\n"]
                
                for i, summary_item in enumerate(summaries[:3], 1):
                    filename = summary_item["filename"]
                    summary = summary_item["summary"]
                    
                    if len(summary) > 2000:
                        summary = summary[:2000] + "..."
                    
                    answer_parts.append(f"{i}. **{filename}:**\n{summary}")
                
                answer_text = "\n\n".join(answer_parts)
                confidence = 0.3
                needs_review = True
            
            # Add human review suggestion for low confidence
            if needs_review:
                answer_text += "\n\n*💡 Suggestion: You might want to review the full documents for more detailed information.*"
            
            return {
                "text": answer_text,
                "confidence": confidence,
                "needs_human_review": needs_review
            }
            
        except Exception as e:
            logger.error(f"Answer generation failed: {e}")
            return {
                "text": "Error generating answer from summaries.",
                "confidence": 0.0,
                "needs_human_review": True
            }

    async def get_available_documents(self) -> List[Dict[str, Any]]:
        """Get list of available documents with summaries."""
        try:
            summaries_data = await self._get_document_summaries()
            return summaries_data.get("sources", [])
        except Exception as e:
            logger.error(f"Failed to get available documents: {e}")
            return []

    async def get_document_summary(self, document_id: str) -> Dict[str, Any]:
        """Get summary for a specific document."""
        try:
            summaries_data = await self._get_document_summaries([document_id])
            summaries = summaries_data.get("summaries", [])
            
            if summaries:
                return {
                    "status": "success",
                    "summary": summaries[0]
                }
            else:
                return {
                    "status": "not_found",
                    "error": "No summary found for this document"
                }
                
        except Exception as e:
            logger.error(f"Failed to get document summary: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

# Global instance
summary_qa_agent = SummaryQAAgent()
