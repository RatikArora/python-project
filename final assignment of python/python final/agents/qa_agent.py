"""
Enhanced Question-answering agent using AutoGen and RAG.
"""

import asyncio
from typing import Dict, Any, List, Optional
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import AzureOpenAIChatCompletionClient
from database.vector_store import vector_store
from config.settings import settings
from core.logging_config import get_logger

logger = get_logger(__name__)

class DocumentQAAgent:
    """Enhanced agent for answering questions about documents using RAG."""
    
    def __init__(self):
        try:
            self.model_client = AzureOpenAIChatCompletionClient(
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
                azure_ad_token_provider=None
            )
            
            self.qa_agent = AssistantAgent(
                name="DocumentQA",
                model_client=self.model_client,
                system_message="""You are an expert document analyst and question-answering assistant. 
                Your task is to provide accurate, comprehensive answers based on the provided document context.
                
                Guidelines:
                1. Base your answers strictly on the provided context
                2. If information is not available in the context, clearly state this
                3. Provide specific references to relevant sections when possible
                4. Use clear, professional language
                5. Structure your answers logically with bullet points or numbered lists when appropriate
                6. Include relevant quotes or data points from the documents
                7. If the question requires information from multiple sources, synthesize appropriately
                8. Always indicate your confidence level in the answer
                9. Cite specific document sections using [Source: filename] format
                
                Response Format:
                - Start with a direct answer
                - Provide supporting details with citations
                - End with confidence level (High/Medium/Low)"""
            )
            
            self.ai_enabled = True
            logger.info("✅ Q&A Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"Q&A Agent initialization failed: {e}")
            self.ai_enabled = False

    async def answer_question(self, question: str, document_ids: Optional[List[str]] = None,
                            max_context_chunks: int = 10, similarity_threshold: float = 0.6) -> Dict[str, Any]:
        """Answer a question using document context retrieved via RAG."""
        try:
            if not self.ai_enabled:
                return {
                    "answer": "Q&A service is currently unavailable. Please try again later.",
                    "confidence_score": 0.0,
                    "sources": [],
                    "status": "error",
                    "error": "AI service not available"
                }

            if not question.strip():
                return {
                    "answer": "",
                    "confidence_score": 0.0,
                    "sources": [],
                    "status": "error",
                    "error": "No question provided"
                }

            logger.info(f"Processing question: {question[:100]}...")

            # Retrieve relevant context using vector search
            search_results = await vector_store.similarity_search(
                query=question,
                limit=max_context_chunks,
                document_ids=document_ids,
                similarity_threshold=similarity_threshold
            )

            if not search_results:
                return {
                    "answer": "I couldn't find relevant information in the available documents to answer your question. Please try rephrasing your question or check if the relevant documents have been uploaded.",
                    "confidence_score": 0.0,
                    "sources": [],
                    "context_used": [],
                    "status": "no_context",
                    "error": None
                }

            # Prepare context from search results
            context_chunks = []
            sources = []
            
            for result in search_results:
                context_chunks.append({
                    "content": result["content"],
                    "source": result["original_filename"],
                    "similarity": result["similarity_score"],
                    "chunk_index": result["chunk_index"]
                })
                
                # Track unique sources
                source_info = {
                    "document_id": result["document_id"],
                    "filename": result["original_filename"],
                    "chunk_index": result["chunk_index"],
                    "similarity_score": result["similarity_score"]
                }
                if source_info not in sources:
                    sources.append(source_info)

            # Create the context string
            context_text = "\n\n".join([
                f"[Source: {chunk['source']} - Chunk {chunk['chunk_index']}]\n{chunk['content']}"
                for chunk in context_chunks
            ])

            # Generate the answer
            prompt = f"""Based on the following document context, please answer this question: {question}

DOCUMENT CONTEXT:
{context_text}

Please provide a comprehensive answer based on the context above. Structure your response as follows:
1. Direct answer to the question
2. Supporting details with specific citations
3. Any limitations or missing information
4. Confidence level (High/Medium/Low)

If the context doesn't contain enough information to fully answer the question, clearly indicate what information is missing."""

            message = TextMessage(content=prompt, source="user")
            result = await self.qa_agent.on_messages([message], cancellation_token=None)
            
            answer_text = ""
            if result.chat_message and result.chat_message.content:
                answer_text = result.chat_message.content.strip()

            # Calculate confidence score
            confidence_score = self._calculate_answer_confidence(
                question, answer_text, context_chunks
            )

            logger.info(f"Generated answer with confidence: {confidence_score:.2f}")

            return {
                "answer": answer_text,
                "confidence_score": confidence_score,
                "sources": sources,
                "context_used": context_chunks,
                "question": question,
                "total_chunks_found": len(search_results),
                "status": "success",
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Question answering failed: {e}")
            return {
                "answer": "I encountered an error while processing your question. Please try again.",
                "confidence_score": 0.0,
                "sources": [],
                "context_used": [],
                "status": "error",
                "error": str(e)
            }

    async def answer_multiple_questions(self, questions: List[str], 
                                      document_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Answer multiple questions efficiently."""
        try:
            logger.info(f"Processing {len(questions)} questions")
            answers = []
            
            for i, question in enumerate(questions, 1):
                logger.info(f"Processing question {i}/{len(questions)}")
                answer = await self.answer_question(
                    question=question,
                    document_ids=document_ids
                )
                answers.append(answer)
            
            return answers
            
        except Exception as e:
            logger.error(f"Multiple question answering failed: {e}")
            return []

    async def generate_follow_up_questions(self, original_question: str, 
                                         answer: str, context: List[Dict]) -> List[str]:
        """Generate relevant follow-up questions based on the answer and context."""
        try:
            if not self.ai_enabled:
                return []

            context_summary = "\n".join([
                f"- {chunk['content'][:200]}..."
                for chunk in context[:3]
            ])

            prompt = f"""Based on the following question, answer, and document context, generate 3-5 relevant follow-up questions that would help explore the topic further.

ORIGINAL QUESTION: {original_question}

ANSWER: {answer}

CONTEXT SUMMARY:
{context_summary}

Please generate follow-up questions that:
1. Dive deeper into specific aspects mentioned in the answer
2. Explore related topics that might be in the documents
3. Clarify or expand on key points
4. Are specific and actionable

Format as a numbered list of questions."""

            message = TextMessage(content=prompt, source="user")
            result = await self.qa_agent.on_messages([message], cancellation_token=None)
            
            follow_up_text = ""
            if result.chat_message and result.chat_message.content:
                follow_up_text = result.chat_message.content.strip()

            # Parse the follow-up questions
            questions = self._parse_follow_up_questions(follow_up_text)
            
            logger.info(f"Generated {len(questions)} follow-up questions")
            return questions
            
        except Exception as e:
            logger.error(f"Follow-up question generation failed: {e}")
            return []

    def _calculate_answer_confidence(self, question: str, answer: str, 
                                   context_chunks: List[Dict]) -> float:
        """Calculate confidence score for the generated answer."""
        try:
            if not answer.strip():
                return 0.0

            # Base confidence on context relevance
            if not context_chunks:
                return 0.1
                
            avg_similarity = sum(chunk["similarity"] for chunk in context_chunks) / len(context_chunks)

            # Check answer quality indicators
            quality_indicators = [
                len(answer.split()) >= 20,  # Sufficient length
                any(word in answer.lower() for word in ['according', 'based on', 'document', 'source']),
                not answer.lower().startswith(('i don\'t', 'i cannot', 'i\'m not')),  # Not negative response
                '?' not in answer or answer.count('?') <= 2,  # Not too many questions
                len(context_chunks) >= 3,  # Sufficient context
                '[source:' in answer.lower() or 'source:' in answer.lower()  # Has citations
            ]

            quality_score = sum(quality_indicators) / len(quality_indicators)

            # Combine scores (weighted average)
            confidence = (avg_similarity * 0.7 + quality_score * 0.3)
            return min(1.0, max(0.0, confidence))
            
        except Exception:
            return 0.5

    def _parse_follow_up_questions(self, follow_up_text: str) -> List[str]:
        """Parse follow-up questions from the generated text."""
        try:
            questions = []
            lines = follow_up_text.split('\n')
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Remove numbering and bullet points
                if line.startswith(('1.', '2.', '3.', '4.', '5.', '-', '•', '*')):
                    line = line[2:].strip()
                elif line.startswith(tuple(f"{i}." for i in range(1, 10))):
                    line = line[2:].strip()
                
                # Check if it's a question
                if line.endswith('?') and len(line) > 10:
                    questions.append(line)
            
            return questions[:5]  # Return max 5 questions
            
        except Exception:
            return []

    async def get_conversation_summary(self, qa_history: List[Dict[str, str]]) -> str:
        """Generate a summary of the Q&A conversation."""
        try:
            if not qa_history or not self.ai_enabled:
                return ""

            conversation_text = "\n\n".join([
                f"Q: {item['question']}\nA: {item['answer']}"
                for item in qa_history[-5:]  # Last 5 Q&As
            ])

            prompt = f"""Please provide a brief summary of this Q&A conversation, highlighting the main topics discussed and key insights discovered:

{conversation_text}

Summary should be 2-3 sentences focusing on the main themes and conclusions."""

            message = TextMessage(content=prompt, source="user")
            result = await self.qa_agent.on_messages([message], cancellation_token=None)
            
            if result.chat_message and result.chat_message.content:
                return result.chat_message.content.strip()
            
            return ""
            
        except Exception as e:
            logger.error(f"Conversation summary failed: {e}")
            return ""

# Global QA agent instance
qa_agent = DocumentQAAgent()
