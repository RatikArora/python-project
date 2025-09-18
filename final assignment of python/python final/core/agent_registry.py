"""
Enhanced Agent Registry for the Document QA Platform.
Provides centralized agent management with proper integration.
"""

import asyncio
from typing import Dict, List, Optional, Type, Any, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
import inspect
from datetime import datetime

from core.logging_config import get_logger

logger = get_logger(__name__)


class AgentType(Enum):
    """Types of agents available in the system."""
    DOCUMENT_PROCESSOR = "document_processor"
    SUMMARIZATION = "summarization"
    ENTITY_EXTRACTION = "entity_extraction"
    QA_AGENT = "qa_agent"
    VALIDATOR = "validator"
    CONTENT_REVIEWER = "content_reviewer"
    SECURITY_AGENT = "security_agent"
    AUTOGEN_ORCHESTRATOR = "autogen_orchestrator"


class AgentStatus(Enum):
    """Status of agents in the registry."""
    REGISTERED = "registered"
    INITIALIZED = "initialized"
    ACTIVE = "active"
    ERROR = "error"
    DISABLED = "disabled"


@dataclass
class AgentConfig:
    """Configuration for an agent."""
    name: str
    agent_type: AgentType
    description: str
    class_path: str  # Import path to the agent class
    config_params: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    enabled: bool = True
    priority: int = 0  # Higher priority agents are initialized first
    

@dataclass
class AgentInfo:
    """Information about a registered agent."""
    config: AgentConfig
    instance: Optional[Any] = None
    status: AgentStatus = AgentStatus.REGISTERED
    created_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    error_message: Optional[str] = None


class BaseAgent(ABC):
    """Base class that all agents should inherit from."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.name = self.__class__.__name__
        self.logger = get_logger(self.name)
    
    @abstractmethod
    async def process(self, *args, **kwargs) -> Dict[str, Any]:
        """Main processing method that all agents must implement."""
        pass
    
    async def health_check(self) -> bool:
        """Health check method."""
        try:
            return True
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False
    
    def get_info(self) -> Dict[str, Any]:
        """Get agent information."""
        return {
            "name": self.name,
            "type": self.__class__.__name__,
            "config": self.config
        }


class AgentRegistry:
    """
    Enhanced Agent Registry for managing all agents in the system.
    """
    
    def __init__(self):
        self._agents: Dict[str, AgentInfo] = {}
        self._agent_classes: Dict[str, Type] = {}
        self._initialized = False
        self.logger = get_logger(__name__)
        
        # Setup default agent configurations
        self._setup_default_configs()
    
    def _setup_default_configs(self):
        """Setup default agent configurations."""
        
        default_configs = [
            AgentConfig(
                name="document_processor",
                agent_type=AgentType.DOCUMENT_PROCESSOR,
                description="Processes and parses various document formats",
                class_path="services.document_processor.DocumentProcessor",
                config_params={
                    "supported_formats": [".pdf", ".docx", ".txt", ".html"],
                    "max_file_size": 50 * 1024 * 1024  # 50MB
                },
                priority=10
            ),
            
            AgentConfig(
                name="summarization_agent",
                agent_type=AgentType.SUMMARIZATION,
                description="Creates intelligent summaries of documents",
                class_path="agents.summarization_agent.SummarizationAgent",
                dependencies=["document_processor"],
                config_params={
                    "max_summary_length": 500,
                    "summary_types": ["brief", "detailed", "comprehensive"]
                },
                priority=8
            ),
            
            AgentConfig(
                name="entity_extraction_agent",
                agent_type=AgentType.ENTITY_EXTRACTION,
                description="Extracts named entities from document content",
                class_path="agents.entity_extraction_agent.EntityExtractionAgent",
                dependencies=["document_processor"],
                config_params={
                    "entity_types": ["PERSON", "ORG", "DATE", "MONEY", "GPE"],
                    "confidence_threshold": 0.7
                },
                priority=7
            ),
            
            AgentConfig(
                name="qa_agent",
                agent_type=AgentType.QA_AGENT,
                description="Answers questions based on document corpus",
                class_path="agents.qa_agent.QAAgent",
                dependencies=["document_processor", "entity_extraction_agent"],
                config_params={
                    "max_context_length": 4000,
                    "similarity_threshold": 0.7
                },
                priority=6
            ),
            
            AgentConfig(
                name="validator_agent",
                agent_type=AgentType.VALIDATOR,
                description="Validates outputs from other agents",
                class_path="agents.validator.ValidatorAgent",
                config_params={
                    "validation_rules": ["accuracy", "completeness", "consistency"],
                    "strict_mode": False
                },
                priority=5
            ),
            
            AgentConfig(
                name="autogen_orchestrator",
                agent_type=AgentType.AUTOGEN_ORCHESTRATOR,
                description="Orchestrates AutoGen multi-agent workflows",
                class_path="agents.autogen_orchestrator.AutoGenOrchestrator",
                dependencies=["summarization_agent", "entity_extraction_agent", "validator_agent"],
                config_params={
                    "max_rounds": 10,
                    "enable_validation": True,
                    "enable_rollback": True
                },
                priority=3
            )
        ]
        
        for config in default_configs:
            self.register_agent_config(config)
    
    def register_agent_config(self, config: AgentConfig):
        """Register an agent configuration."""
        agent_info = AgentInfo(
            config=config,
            status=AgentStatus.REGISTERED,
            created_at=datetime.now()
        )
        
        self._agents[config.name] = agent_info
        self.logger.info(f"Registered agent config: {config.name}")
    
    def register_agent_class(self, name: str, agent_class: Type):
        """Register an agent class directly."""
        self._agent_classes[name] = agent_class
        self.logger.info(f"Registered agent class: {name}")
    
    def _import_agent_class(self, class_path: str) -> Type:
        """Dynamically import an agent class."""
        try:
            module_path, class_name = class_path.rsplit('.', 1)
            module = __import__(module_path, fromlist=[class_name])
            agent_class = getattr(module, class_name)
            return agent_class
        except Exception as e:
            self.logger.error(f"Failed to import agent class {class_path}: {e}")
            raise ImportError(f"Could not import agent class: {class_path}")
    
    async def initialize_agent(self, agent_name: str) -> bool:
        """Initialize a specific agent."""
        if agent_name not in self._agents:
            self.logger.error(f"Agent {agent_name} not found in registry")
            return False
        
        agent_info = self._agents[agent_name]
        
        if agent_info.status == AgentStatus.INITIALIZED:
            self.logger.info(f"Agent {agent_name} already initialized")
            return True
        
        try:
            # Check dependencies
            for dep in agent_info.config.dependencies:
                if dep not in self._agents:
                    self.logger.error(f"Dependency {dep} not found for agent {agent_name}")
                    return False
                
                dep_info = self._agents[dep]
                if dep_info.status != AgentStatus.INITIALIZED:
                    self.logger.info(f"Initializing dependency {dep} for {agent_name}")
                    if not await self.initialize_agent(dep):
                        return False
            
            # Import and create agent instance
            if agent_info.config.class_path in self._agent_classes:
                agent_class = self._agent_classes[agent_info.config.class_path]
            else:
                agent_class = self._import_agent_class(agent_info.config.class_path)
            
            # Create instance with config
            if inspect.iscoroutinefunction(agent_class.__init__):
                agent_instance = await agent_class(agent_info.config.config_params)
            else:
                agent_instance = agent_class(agent_info.config.config_params)
            
            agent_info.instance = agent_instance
            agent_info.status = AgentStatus.INITIALIZED
            agent_info.error_message = None
            
            self.logger.info(f"Successfully initialized agent: {agent_name}")
            return True
            
        except Exception as e:
            agent_info.status = AgentStatus.ERROR
            agent_info.error_message = str(e)
            self.logger.error(f"Failed to initialize agent {agent_name}: {e}")
            return False
    
    async def initialize_all_agents(self) -> Dict[str, bool]:
        """Initialize all registered agents in priority order."""
        results = {}
        
        # Sort agents by priority (higher priority first)
        sorted_agents = sorted(
            self._agents.items(),
            key=lambda x: x[1].config.priority,
            reverse=True
        )
        
        for agent_name, agent_info in sorted_agents:
            if agent_info.config.enabled:
                results[agent_name] = await self.initialize_agent(agent_name)
            else:
                results[agent_name] = False
                self.logger.info(f"Skipping disabled agent: {agent_name}")
        
        self._initialized = True
        return results
    
    def get_agent(self, agent_name: str) -> Optional[Any]:
        """Get an initialized agent instance."""
        if agent_name not in self._agents:
            return None
        
        agent_info = self._agents[agent_name]
        if agent_info.status == AgentStatus.INITIALIZED:
            agent_info.last_used = datetime.now()
            return agent_info.instance
        
        return None
    
    async def get_or_initialize_agent(self, agent_name: str) -> Optional[Any]:
        """Get an agent, initializing it if necessary."""
        agent = self.get_agent(agent_name)
        if agent is None:
            if await self.initialize_agent(agent_name):
                agent = self.get_agent(agent_name)
        return agent
    
    def list_agents(self) -> List[str]:
        """List all registered agent names."""
        return list(self._agents.keys())
    
    def list_initialized_agents(self) -> List[str]:
        """List all initialized agent names."""
        return [
            name for name, info in self._agents.items()
            if info.status == AgentStatus.INITIALIZED
        ]
    
    def get_agent_info(self, agent_name: str) -> Optional[AgentInfo]:
        """Get detailed information about an agent."""
        return self._agents.get(agent_name)
    
    def get_agents_by_type(self, agent_type: AgentType) -> List[str]:
        """Get all agents of a specific type."""
        return [
            name for name, info in self._agents.items()
            if info.config.agent_type == agent_type
        ]
    
    async def health_check(self) -> Dict[str, bool]:
        """Perform health check on all initialized agents."""
        health_status = {}
        
        for agent_name, agent_info in self._agents.items():
            if agent_info.status == AgentStatus.INITIALIZED and agent_info.instance:
                try:
                    if hasattr(agent_info.instance, 'health_check'):
                        health_status[agent_name] = await agent_info.instance.health_check()
                    else:
                        health_status[agent_name] = True
                except Exception as e:
                    self.logger.error(f"Health check failed for {agent_name}: {e}")
                    health_status[agent_name] = False
            else:
                health_status[agent_name] = False
        
        return health_status
    
    def enable_agent(self, agent_name: str) -> bool:
        """Enable an agent."""
        if agent_name in self._agents:
            self._agents[agent_name].config.enabled = True
            return True
        return False
    
    def disable_agent(self, agent_name: str) -> bool:
        """Disable an agent."""
        if agent_name in self._agents:
            agent_info = self._agents[agent_name]
            agent_info.config.enabled = False
            agent_info.status = AgentStatus.DISABLED
            agent_info.instance = None
            return True
        return False
    
    def remove_agent(self, agent_name: str) -> bool:
        """Remove an agent from the registry."""
        if agent_name in self._agents:
            del self._agents[agent_name]
            self.logger.info(f"Removed agent: {agent_name}")
            return True
        return False
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """Get statistics about the agent registry."""
        stats = {
            "total_agents": len(self._agents),
            "initialized_agents": len(self.list_initialized_agents()),
            "enabled_agents": len([a for a in self._agents.values() if a.config.enabled]),
            "agent_types": {},
            "status_breakdown": {}
        }
        
        for agent_info in self._agents.values():
            # Count by type
            agent_type = agent_info.config.agent_type.value
            stats["agent_types"][agent_type] = stats["agent_types"].get(agent_type, 0) + 1
            
            # Count by status
            status = agent_info.status.value
            stats["status_breakdown"][status] = stats["status_breakdown"].get(status, 0) + 1
        
        return stats
    
    def clear_agents(self):
        """Clear all agents from the registry."""
        self._agents.clear()
        self._initialized = False
        self.logger.info("Cleared all agents from registry")
    
    async def shutdown(self):
        """Shutdown all agents gracefully."""
        for agent_name, agent_info in self._agents.items():
            if agent_info.instance and hasattr(agent_info.instance, 'shutdown'):
                try:
                    await agent_info.instance.shutdown()
                    self.logger.info(f"Shutdown agent: {agent_name}")
                except Exception as e:
                    self.logger.error(f"Error shutting down agent {agent_name}: {e}")
        
        self.clear_agents()


# Global registry instance
agent_registry = AgentRegistry()


# Utility functions for easy access
async def get_agent(agent_name: str):
    """Get an agent from the global registry."""
    return await agent_registry.get_or_initialize_agent(agent_name)


async def initialize_all_agents():
    """Initialize all agents in the global registry."""
    return await agent_registry.initialize_all_agents()


def list_available_agents():
    """List all available agents."""
    return agent_registry.list_agents()


def get_agent_stats():
    """Get agent registry statistics."""
    return agent_registry.get_registry_stats()