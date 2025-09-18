"""
Simple AI-powered document summarizer.
"""

from agents.entity_extractor_agent import entity_extraction_agent
import json
from typing import Dict, Any,List
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import AzureOpenAIChatCompletionClient
from config.settings import settings
from core.logging_config import get_logger

logger = get_logger(__name__)

class DocumentSummarizer:
    """Simple AI-powered summarizer."""
    
    def __init__(self):
        try:
            # Try to initialize AI agent
            model_client = AzureOpenAIChatCompletionClient(
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
                azure_ad_token_provider=None
            )
            
            self.agent = AssistantAgent(
                name="Summarizer",
                model_client=model_client,
                system_message="You are a professional document summarizer. Create clear, well-structured summaries based on the requested type. Always provide complete, meaningful summaries."
            )
            self.ai_enabled = True
            logger.info("AI summarizer initialized successfully")
        except Exception as e:
            logger.warning(f"AI initialization failed: {e}. Using fallback mode.")
            self.ai_enabled = False

    async def generate_summary(self, content: str, summary_type: str = "comprehensive", 
                             max_length: int = 9000) -> Dict[str, Any]:
        """Generate summary using AI or fallback."""
        
        if not content or len(content.strip()) < 20:
            return {
                "summary": "Document is too short to summarize.",
                "summary_type": summary_type,
                "confidence_score": 0.1,
                "word_count": 0,
                "original_word_count": len(content.split()) if content else 0,
                "compression_ratio": 0.0,
                "status": "success",
                "error": None
            }
        
        # Try AI first
        if self.ai_enabled:
            try:
                # Create prompt based on summary type
                if summary_type == "brief":
                    prompt = f"Create a BRIEF summary (2-3 sentences) of this document:\n\n{content}"
                elif summary_type == "executive":
                    prompt = f"Create an EXECUTIVE summary focusing on key decisions, outcomes, and business impact:\n\n{content}"
                elif summary_type == "technical":
                    prompt = f"Create a TECHNICAL summary focusing on processes, methods, and technical details:\n\n{content}"
                else:  # comprehensive
                    prompt = f"Create a COMPREHENSIVE summary covering all major topics and important details:\n\n{content}"
                
                # Get AI response
                message = TextMessage(content=prompt, source="user")
                response = await self.agent.on_messages([message], cancellation_token=None)
                
                if response.chat_message and response.chat_message.content:
                    summary_text = response.chat_message.content.strip()
                    
                    # Calculate metrics
                    original_word_count = len(content.split())
                    summary_word_count = len(summary_text.split())
                    compression_ratio = summary_word_count / original_word_count if original_word_count > 0 else 0
                    
                    logger.info(f"AI generated {summary_type} summary: {summary_word_count} words")
                    
                    return {
                        "summary": summary_text,
                        "summary_type": summary_type,
                        "confidence_score": 0.9,
                        "word_count": summary_word_count,
                        "original_word_count": original_word_count,
                        "compression_ratio": compression_ratio,
                        "status": "success",
                        "error": None
                    }
                    
            except Exception as e:
                logger.error(f"AI summary failed: {e}")
        
        # Fallback to simple summary
        logger.info("Using fallback summary method")
        sentences = content.replace('\n', ' ').split('.')
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        
        if summary_type == "brief":
            summary_sentences = sentences[:2]
        elif summary_type == "executive":
            # Take first, middle, and last sentences
            if len(sentences) >= 3:
                summary_sentences = [sentences[0], sentences[len(sentences)//2], sentences[-1]]
            else:
                summary_sentences = sentences
        elif summary_type == "technical":
            # Look for technical keywords
            tech_sentences = [s for s in sentences if any(word in s.lower() for word in ['system', 'process', 'method', 'implementation', 'technical'])]
            summary_sentences = tech_sentences[:4] if tech_sentences else sentences[:3]
        else:  # comprehensive
            summary_sentences = sentences[:6]
        
        summary_text = '. '.join(summary_sentences) + '.'
        
        if len(summary_text) > max_length:
            summary_text = summary_text[:max_length] + "..."
        
        original_word_count = len(content.split())
        summary_word_count = len(summary_text.split())
        compression_ratio = summary_word_count / original_word_count if original_word_count > 0 else 0
        
        return {
            "summary": summary_text,
            "summary_type": summary_type,
            "confidence_score": 0.6,
            "word_count": summary_word_count,
            "original_word_count": original_word_count,
            "compression_ratio": compression_ratio,
            "status": "success",
            "error": None
        }

    async def generate_key_insights(self, content: str) -> Dict[str, Any]:
        """Generate insights using AI or fallback."""
        
        if not content or len(content.strip()) < 20:
            return {
                "insights": ["Document is too short for insights."],
                "themes": ["Insufficient content"],
                "status": "success",
                "error": None
            }
        
        # Try AI first
        if self.ai_enabled:
            try:
                prompt = f"""Analyze this document and provide insights and themes in JSON format:

{content}

Respond with valid JSON:
{{
    "insights": ["insight 1", "insight 2", "insight 3", "insight 4", "insight 5"],
    "themes": ["theme 1", "theme 2", "theme 3", "theme 4", "theme 5"]
}}"""
                
                message = TextMessage(content=prompt, source="user")
                response = await self.agent.on_messages([message], cancellation_token=None)
                
                if response.chat_message and response.chat_message.content:
                    ai_response = response.chat_message.content.strip()
                    
                    try:
                        parsed = json.loads(ai_response)
                        insights = parsed.get("insights", [])
                        themes = parsed.get("themes", [])
                        
                        if insights and themes:
                            return {
                                "insights": insights[:5],
                                "themes": themes[:5],
                                "status": "success",
                                "error": None
                            }
                    except json.JSONDecodeError:
                        logger.warning("Failed to parse AI insights JSON")
                        
            except Exception as e:
                logger.error(f"AI insights failed: {e}")
        
        # Fallback insights
        word_count = len(content.split())
        content_lower = content.lower()
        
        insights = []
        if word_count > 1000:
            insights.append("This is a comprehensive document with detailed information")
        else:
            insights.append("This document provides focused information")
            
        if 'process' in content_lower or 'step' in content_lower:
            insights.append("Document contains procedural information")
        if 'technical' in content_lower or 'system' in content_lower:
            insights.append("Document includes technical content")
        if 'business' in content_lower or 'management' in content_lower:
            insights.append("Document covers business aspects")
            
        insights.extend([
            "Content is well-structured",
            "Information is presented clearly"
        ])
        
        themes = ["Documentation", "Information Technology", "Business Process", "Technical Guide", "Reference Material"]
        
        return {
            "insights": insights[:5],
            "themes": themes[:5],
            "status": "success",
            "error": None
        }




    async def generate_enhanced_summary_with_entities(self, content: str, summary_type: str = "comprehensive") -> Dict[str, Any]:
        """Generate summary with entity extraction."""
        try:
            # Generate summary using your existing method
            summary_result = await self.generate_summary(content, summary_type)
            
            # Extract entities
            entity_result = await entity_extraction_agent.extract_entities(content)
            
            # Combine results
            return {
                "summary": summary_result.get("summary", ""),
                "summary_type": summary_type,
                "summary_metrics": {
                    "word_count": summary_result.get("word_count", 0),
                    "original_word_count": summary_result.get("original_word_count", 0),
                    "compression_ratio": summary_result.get("compression_ratio", 0.0),
                    "confidence_score": summary_result.get("confidence_score", 0.0)
                },
                "entities": entity_result.get("entities", {}),
                "entity_insights": entity_result.get("insights", []),
                "extraction_info": {
                    "total_entities": entity_result.get("total_entities", 0),
                    "extraction_methods": entity_result.get("extraction_methods", {}),
                    "entity_status": entity_result.get("status", "unknown")
                },
                "combined_insights": self._generate_combined_insights(
                    summary_result, entity_result, content
                ),
                "status": "success" if summary_result.get("status") == "success" and entity_result.get("status") == "success" else "partial",
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Enhanced summary generation failed: {e}")
            return {
                "summary": "",
                "summary_type": summary_type,
                "summary_metrics": {},
                "entities": {},
                "entity_insights": [],
                "extraction_info": {},
                "combined_insights": [],
                "status": "error",
                "error": str(e)
            }

    def _generate_combined_insights(self, summary_result: Dict, entity_result: Dict, content: str) -> List[str]:
        """Generate insights combining summary and entity analysis."""
        insights = []
        
        try:
            # Document overview
            word_count = len(content.split())
            total_entities = entity_result.get("total_entities", 0)
            
            insights.append(f"Document analyzed: {word_count} words with {total_entities} entities extracted")
            
            # Summary insights
            compression_ratio = summary_result.get("compression_ratio", 0)
            if compression_ratio > 0:
                insights.append(f"Summary compression: {compression_ratio:.1%} of original length")
            
            # Entity density analysis
            if word_count > 0 and total_entities > 0:
                entity_density = total_entities / word_count
                if entity_density > 0.05:
                    insights.append("High information density - document contains many key entities")
                elif entity_density > 0.02:
                    insights.append("Moderate information density with relevant entities")
                else:
                    insights.append("Lower entity density - more narrative content")
            
            # Entity category insights
            entities = entity_result.get("entities", {})
            key_categories = []
            
            if entities.get("persons"):
                key_categories.append(f"{len(entities['persons'])} people")
            if entities.get("organizations"):
                key_categories.append(f"{len(entities['organizations'])} organizations")
            if entities.get("dates"):
                key_categories.append(f"{len(entities['dates'])} dates")
            if entities.get("financial"):
                key_categories.append(f"{len(entities['financial'])} financial terms")
            
            if key_categories:
                insights.append(f"Key entity types: {', '.join(key_categories)}")
            
            # Document type prediction
            if entities.get("financial") and entities.get("organizations"):
                insights.append("Document appears to be business/financial in nature")
            elif entities.get("technical_terms"):
                insights.append("Document contains technical content")
            elif entities.get("persons") and entities.get("dates"):
                insights.append("Document may be event or meeting-related")
            
            # Quality assessment
            extraction_methods = entity_result.get("extraction_methods", {})
            if extraction_methods.get("ai_used"):
                insights.append("Enhanced AI extraction provided detailed entity analysis")
            elif extraction_methods.get("spacy_used"):
                insights.append("Standard NLP extraction completed successfully")
            else:
                insights.append("Basic pattern-based extraction performed")
            
        except Exception as e:
            logger.error(f"Failed to generate combined insights: {e}")
            insights.append("Analysis completed with basic extraction")
        
        return insights


    # Global instance
document_summarizer = DocumentSummarizer()
