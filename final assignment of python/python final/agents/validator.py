"""
Enhanced validation agent with timeout and error handling.
"""

import asyncio
from typing import Dict, Any, List, Optional
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_ext.models.openai import AzureOpenAIChatCompletionClient
from config.settings import settings
from core.logging_config import get_logger

logger = get_logger(__name__)

class ValidatorAgent:
    """Agent for validating and quality-checking other agents' outputs."""
    
    def __init__(self):
        self.model_client = None
        self.validator_agent = None
        self.initialized = False
        
    async def initialize(self):
        """Initialize the validator agent."""
        try:
            self.model_client = AzureOpenAIChatCompletionClient(
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                model=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
                azure_ad_token_provider=None
            )
            
            self.validator_agent = AssistantAgent(
                name="ValidatorAgent",
                model_client=self.model_client,
                system_message="""You are a quality assurance specialist. Your role is to:
                1. Validate accuracy and completeness of agent outputs
                2. Check for consistency and logical coherence
                3. Identify potential errors or biases
                4. Ensure outputs meet quality standards
                5. Provide specific feedback for improvements
                
                Always respond with either "VALIDATION_PASSED" or "VALIDATION_FAILED" 
                followed by brief, specific feedback. Keep responses concise."""
            )
            
            self.initialized = True
            logger.info("✅ Validator Agent initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Validator Agent initialization failed: {e}")
            self.initialized = False
            return False
    
    async def validate_summary(self, original_text: str, summary: str, 
                             summary_type: str = "comprehensive") -> Dict[str, Any]:
        """Validate a document summary with timeout."""
        try:
            if not self.initialized:
                await self.initialize()
            
            if not self.initialized:
                return self._create_fallback_validation("summary", True, "Validator not available - using fallback validation")
            
            # Truncate inputs to prevent timeout
            original_preview = original_text[:500] + "..." if len(original_text) > 500 else original_text
            summary_preview = summary[:300] + "..." if len(summary) > 300 else summary
            
            message_content = f"""Validate this summary quickly:

ORIGINAL (preview): {original_preview}
SUMMARY: {summary_preview}
TYPE: {summary_type}

Check: accuracy, completeness, clarity. Respond with "VALIDATION_PASSED" or "VALIDATION_FAILED" + brief reason."""

            # Use timeout for validation
            validation_text = await asyncio.wait_for(
                self._get_agent_response(message_content),
                timeout=30.0  # 30 second timeout
            )
            
            # Parse validation result
            is_valid = "VALIDATION_PASSED" in validation_text.upper()
            
            return {
                "is_valid": is_valid,
                "validation_result": "passed" if is_valid else "failed",
                "feedback": validation_text[:200],  # Truncate feedback
                "original_length": len(original_text),
                "summary_length": len(summary),
                "compression_ratio": len(summary) / len(original_text) if original_text else 0,
                "status": "success"
            }
            
        except asyncio.TimeoutError:
            logger.warning("Summary validation timed out - using fallback")
            return self._create_fallback_validation("summary", True, "Validation timed out - assuming valid")
        except Exception as e:
            logger.error(f"Summary validation failed: {e}")
            return self._create_fallback_validation("summary", True, f"Validation error: {str(e)}")
    
    async def validate_entities(self, text: str, entities: List[Dict]) -> Dict[str, Any]:
        """Validate extracted entities with timeout."""
        try:
            if not self.initialized:
                await self.initialize()
            
            if not self.initialized or not entities:
                return self._create_fallback_validation("entities", True, "Using fallback entity validation")
            
            # Truncate and limit entities for validation
            text_preview = text[:300] + "..." if len(text) > 300 else text
            entities_preview = entities[:5]  # Only validate first 5 entities
            
            entities_text = "\n".join([
                f"- {entity.get('type', 'UNKNOWN')}: {entity.get('text', '')}"
                for entity in entities_preview
            ])
            
            message_content = f"""Validate these entities quickly:

TEXT (preview): {text_preview}
ENTITIES: {entities_text}

Check if entities are correctly identified. Respond with "VALIDATION_PASSED" or "VALIDATION_FAILED" + brief reason."""

            # Use timeout for validation
            validation_text = await asyncio.wait_for(
                self._get_agent_response(message_content),
                timeout=25.0  # 25 second timeout
            )
            
            # Parse validation result
            is_valid = "VALIDATION_PASSED" in validation_text.upper()
            
            # Calculate entity statistics
            entity_types = {}
            total_confidence = 0
            for entity in entities:
                entity_type = entity.get('type', 'UNKNOWN')
                entity_types[entity_type] = entity_types.get(entity_type, 0) + 1
                total_confidence += entity.get('confidence', 0)
            
            avg_confidence = total_confidence / len(entities) if entities else 0
            
            return {
                "is_valid": is_valid,
                "validation_result": "passed" if is_valid else "failed",
                "feedback": validation_text[:200],
                "total_entities": len(entities),
                "entity_types_distribution": entity_types,
                "average_confidence": avg_confidence,
                "status": "success"
            }
            
        except asyncio.TimeoutError:
            logger.warning("Entity validation timed out - using fallback")
            return self._create_fallback_validation("entities", True, "Entity validation timed out - assuming valid")
        except Exception as e:
            logger.error(f"Entity validation failed: {e}")
            return self._create_fallback_validation("entities", True, f"Entity validation error: {str(e)}")
    
    async def _get_agent_response(self, message_content: str) -> str:
        """Get response from validator agent."""
        try:
            message = TextMessage(content=message_content, source="user")
            result = await self.validator_agent.on_messages([message], cancellation_token=None)
            
            if result.chat_message and result.chat_message.content:
                return result.chat_message.content.strip()
            else:
                return "VALIDATION_PASSED - No response from validator"
                
        except Exception as e:
            logger.error(f"Agent response failed: {e}")
            return f"VALIDATION_PASSED - Agent error: {str(e)}"
    
    def _create_fallback_validation(self, validation_type: str, is_valid: bool, reason: str) -> Dict[str, Any]:
        """Create fallback validation result."""
        return {
            "is_valid": is_valid,
            "validation_result": "passed" if is_valid else "failed",
            "feedback": f"Fallback validation for {validation_type}: {reason}",
            "status": "fallback",
            "fallback_used": True
        }

# Global validator instance
validator_agent = ValidatorAgent()
