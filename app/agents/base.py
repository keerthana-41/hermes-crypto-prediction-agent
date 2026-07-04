"""Base class for all Hermes collaborating agents."""
import time
from typing import Any, Dict, List, Optional
from loguru import logger
from app.config.settings import get_settings, Settings
from app.providers.openrouter import get_openrouter_client, OpenRouterClient
from app.core.metrics import get_metrics, MetricsCollector
from app.storage.memory_store import get_memory_store, MemoryStore

class BaseHermesAgent:
    """Base agent providing access to LLM, configuration, metrics, and memory."""
    
    def __init__(self, name: str, role: str, system_prompt: str):
        self.name: str = name
        self.role: str = role
        self.default_system_prompt: str = system_prompt
        self.settings: Settings = get_settings()
        self.llm: OpenRouterClient = get_openrouter_client()
        self.metrics: MetricsCollector = get_metrics()
        self.store: MemoryStore = get_memory_store()
        logger.info(f"Agent '{self.name}' ({self.role}) initialized.")
        
    async def get_system_prompt(self) -> str:
        """Retrieves system prompt, applying dynamic feedback modifications if any exist."""
        adjusted = await self.store.get_prompt_adjustment(self.name)
        if adjusted:
            logger.info(f"Applying adjusted prompt for agent {self.name}")
            return adjusted
        return self.default_system_prompt

    async def execute_task(self, user_prompt: str, schema_description: Optional[str] = None) -> Dict[str, Any]:
        """Execute a task by sending system and user prompts to the agent's LLM brain."""
        start_time = time.time()
        error = False
        try:
            system_prompt = await self.get_system_prompt()
            if schema_description:
                system_prompt += f"\n\nExpected Response Schema:\n{schema_description}"
                
            response = await self.llm.analyze_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
            return response
        except Exception as e:
            error = True
            logger.error(f"Error executing agent {self.name} task: {e}")
            return {"error": str(e)}
        finally:
            duration = time.time() - start_time
            await self.metrics.record(f"agent_{self.name}", duration, error)
