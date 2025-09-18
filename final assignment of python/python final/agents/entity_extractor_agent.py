"""
Enhanced Entity Extraction Agent using spaCy NER and AI-powered analysis.
"""

import asyncio
import spacy
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import re
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import AzureOpenAIChatCompletionClient
from config.settings import settings
from core.logging_config import get_logger

logger = get_logger(__name__)

class EntityExtractionAgent:
    """Advanced entity extraction using spaCy NER + AI analysis."""
    
    def __init__(self):
        self.nlp = None
        self.ai_agent = None
        self.initialized = False
        self.model_name = "en_core_web_sm"
        
    async def initialize(self):
        """Initialize spaCy model and AI agent."""
        try:
            logger.info("Initializing Entity Extraction Agent...")
            
            # Load spaCy model
            try:
                self.nlp = spacy.load(self.model_name)
                logger.info(f"✅ spaCy model '{self.model_name}' loaded")
            except OSError:
                logger.warning(f"spaCy model '{self.model_name}' not found. Using basic extraction.")
                self.nlp = None
            
            # Initialize AI agent for enhanced extraction
            try:
                model_client = AzureOpenAIChatCompletionClient(
                    azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                    api_key=settings.AZURE_OPENAI_API_KEY,
                    api_version=settings.AZURE_OPENAI_API_VERSION,
                    model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
                    azure_ad_token_provider=None
                )
                
                self.ai_agent = AssistantAgent(
                    name="EntityExtractor",
                    model_client=model_client,
                    system_message="""You are an expert entity extraction specialist. Extract and categorize entities from documents with high accuracy. Always respond in valid JSON format."""
                )
                logger.info("✅ AI agent initialized for enhanced extraction")
            except Exception as e:
                logger.warning(f"AI agent initialization failed: {e}. Using spaCy only.")
                self.ai_agent = None
            
            self.initialized = True
            logger.info("✅ Entity Extraction Agent initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Entity Extraction Agent initialization failed: {e}")
            return False
    
    async def extract_entities(self, text: str, use_ai_enhancement: bool = True) -> Dict[str, Any]:
        """Extract entities using spaCy + AI enhancement."""
        if not self.initialized:
            await self.initialize()
        
        try:
            # Step 1: spaCy NER extraction
            spacy_entities = await self._extract_spacy_entities(text)
            
            # Step 2: Pattern-based extraction
            pattern_entities = await self._extract_pattern_entities(text)
            
            # Step 3: AI-enhanced extraction (if available)
            ai_entities = {}
            if use_ai_enhancement and self.ai_agent:
                ai_entities = await self._extract_ai_entities(text)
            
            # Step 4: Merge and deduplicate
            merged_entities = self._merge_entities(spacy_entities, pattern_entities, ai_entities)
            
            # Step 5: Generate insights
            insights = self._generate_entity_insights(merged_entities, text)
            
            return {
                "entities": merged_entities,
                "insights": insights,
                "extraction_methods": {
                    "spacy_used": self.nlp is not None,
                    "ai_used": self.ai_agent is not None and use_ai_enhancement,
                    "patterns_used": True
                },
                "total_entities": sum(len(entities) for entities in merged_entities.values()),
                "status": "success",
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")
            return {
                "entities": {},
                "insights": [],
                "extraction_methods": {},
                "total_entities": 0,
                "status": "error",
                "error": str(e)
            }
    
    async def _extract_spacy_entities(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """Extract entities using spaCy NER."""
        if not self.nlp:
            return {}
        
        try:
            # Process text with spaCy
            doc = await asyncio.to_thread(self.nlp, text)
            
            entities = {
                "persons": [],
                "organizations": [],
                "locations": [],
                "dates": [],
                "money": [],
                "miscellaneous": []
            }
            
            for ent in doc.ents:
                entity_info = {
                    "text": ent.text,
                    "label": ent.label_,
                    "start": ent.start_char,
                    "end": ent.end_char,
                    "confidence": 0.8,  # spaCy confidence
                    "source": "spacy"
                }
                
                # Categorize entities
                if ent.label_ in ["PERSON"]:
                    entities["persons"].append(entity_info)
                elif ent.label_ in ["ORG"]:
                    entities["organizations"].append(entity_info)
                elif ent.label_ in ["GPE", "LOC"]:
                    entities["locations"].append(entity_info)
                elif ent.label_ in ["DATE", "TIME"]:
                    entities["dates"].append(entity_info)
                elif ent.label_ in ["MONEY"]:
                    entities["money"].append(entity_info)
                else:
                    entities["miscellaneous"].append(entity_info)
            
            return entities
            
        except Exception as e:
            logger.error(f"spaCy entity extraction failed: {e}")
            return {}
    
    async def _extract_pattern_entities(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """Extract entities using regex patterns."""
        entities = {
            "emails": [],
            "phone_numbers": [],
            "urls": [],
            "dates": [],
            "numbers": []
        }
        
        try:
            # Email pattern
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            for match in re.finditer(email_pattern, text):
                entities["emails"].append({
                    "text": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                    "confidence": 0.9,
                    "source": "regex"
                })
            
            # Phone pattern
            phone_pattern = r'(\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
            for match in re.finditer(phone_pattern, text):
                entities["phone_numbers"].append({
                    "text": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                    "confidence": 0.85,
                    "source": "regex"
                })
            
            # URL pattern
            url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
            for match in re.finditer(url_pattern, text):
                entities["urls"].append({
                    "text": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                    "confidence": 0.95,
                    "source": "regex"
                })
            
            # Date patterns
            date_patterns = [
                r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',  # MM/DD/YYYY
                r'\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b',    # YYYY/MM/DD
                r'\b[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}\b'  # Month DD, YYYY
            ]
            
            for pattern in date_patterns:
                for match in re.finditer(pattern, text):
                    entities["dates"].append({
                        "text": match.group(),
                        "start": match.start(),
                        "end": match.end(),
                        "confidence": 0.8,
                        "source": "regex"
                    })
            
            return entities
            
        except Exception as e:
            logger.error(f"Pattern entity extraction failed: {e}")
            return {}
    
    async def _extract_ai_entities(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """Extract entities using AI agent."""
        if not self.ai_agent:
            return {}
        
        try:
            prompt = f"""Extract entities from this text and categorize them. Focus on:
- Key people and their roles
- Organizations and companies
- Important dates and deadlines
- Financial amounts and contracts
- Technical terms and concepts
- Locations and addresses

Text:
{text[:2000]}...

Respond with valid JSON in this format:
{{
    "persons": [
        {{"text": "John Smith", "role": "CEO", "confidence": 0.9}}
    ],
    "organizations": [
        {{"text": "Acme Corp", "type": "company", "confidence": 0.95}}
    ],
    "dates": [
        {{"text": "December 2024", "type": "deadline", "confidence": 0.8}}
    ],
    "financial": [
        {{"text": "$1.5M", "type": "amount", "confidence": 0.9}}
    ],
    "technical_terms": [
        {{"text": "API integration", "domain": "technology", "confidence": 0.85}}
    ],
    "locations": [
        {{"text": "New York", "type": "city", "confidence": 0.9}}
    ]
}}"""
            
            message = TextMessage(content=prompt, source="user")
            response = await self.ai_agent.on_messages([message], cancellation_token=None)
            
            if response.chat_message and response.chat_message.content:
                ai_response = response.chat_message.content.strip()
                
                try:
                    parsed_entities = json.loads(ai_response)
                    
                    # Add source and standardize format
                    for category, entities in parsed_entities.items():
                        for entity in entities:
                            entity["source"] = "ai"
                            if "confidence" not in entity:
                                entity["confidence"] = 0.8
                    
                    return parsed_entities
                    
                except json.JSONDecodeError:
                    logger.warning("Failed to parse AI entity extraction JSON")
                    return {}
            
            return {}
            
        except Exception as e:
            logger.error(f"AI entity extraction failed: {e}")
            return {}
    
    def _merge_entities(self, *entity_dicts) -> Dict[str, List[Dict[str, Any]]]:
        """Merge entities from different sources and deduplicate."""
        merged = {}
        
        for entity_dict in entity_dicts:
            for category, entities in entity_dict.items():
                if category not in merged:
                    merged[category] = []
                
                for entity in entities:
                    # Simple deduplication by text
                    if not any(existing["text"].lower() == entity["text"].lower() 
                             for existing in merged[category]):
                        merged[category].append(entity)
        
        return merged
    
    def _generate_entity_insights(self, entities: Dict[str, List], text: str) -> List[str]:
        """Generate insights about extracted entities."""
        insights = []
        
        try:
            total_entities = sum(len(entity_list) for entity_list in entities.values())
            insights.append(f"Extracted {total_entities} entities from the document")
            
            # Category insights
            for category, entity_list in entities.items():
                if entity_list:
                    insights.append(f"Found {len(entity_list)} {category.replace('_', ' ')}")
            
            # Specific insights
            if "persons" in entities and entities["persons"]:
                insights.append(f"Key people mentioned: {', '.join([e['text'] for e in entities['persons'][:3]])}")
            
            if "organizations" in entities and entities["organizations"]:
                insights.append(f"Organizations involved: {', '.join([e['text'] for e in entities['organizations'][:3]])}")
            
            if "dates" in entities and entities["dates"]:
                insights.append(f"Important dates identified: {len(entities['dates'])} date references")
            
            # Document complexity
            word_count = len(text.split())
            entity_density = total_entities / word_count if word_count > 0 else 0
            
            if entity_density > 0.05:
                insights.append("Document is entity-rich with high information density")
            elif entity_density > 0.02:
                insights.append("Document contains moderate entity information")
            else:
                insights.append("Document has low entity density")
            
        except Exception as e:
            logger.error(f"Failed to generate entity insights: {e}")
            insights.append("Entity analysis completed with basic extraction")
        
        return insights

# Global instance
entity_extraction_agent = EntityExtractionAgent()
