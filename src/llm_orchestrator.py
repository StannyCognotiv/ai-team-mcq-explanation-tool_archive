"""
LLM Orchestrator - Handles LLM communication using LangChain with retry logic and cost tracking

Built on LangChain's ChatOpenAI with exponential backoff retry strategy and integrated cost tracking.
Provides automatic token counting and cost calculation for all LLM operations.
"""

from langchain_openai import ChatOpenAI
from typing import Dict, Any
import time
import asyncio
import random
import settings
from .cost_tracker import CostTracker
from .utils import extract_json


class LLMOrchestrator:
    """
    CUSTOMIZE THIS: Configure for your preferred LLM settings
    
    Built on LangChain with built-in retry logic, error handling, and cost tracking.
    Automatically tracks tokens and costs for all LLM operations.
    """
    
    def __init__(self, model: str = None, **llm_config):
        """
        Initialize LLM orchestrator with cost tracking
        
        Args:
            model: Model name (defaults to settings.DEFAULT_MODEL)
            **llm_config: Additional LangChain ChatOpenAI configuration
        """
        self.model = model or settings.DEFAULT_MODEL
        self.max_retries = settings.MAX_RETRY_ATTEMPTS
        self.base_delay = settings.RETRY_DELAY_SECONDS
        
        # Initialize cost tracker
        self.cost_tracker = CostTracker(self.model)
        
        # Merge settings with any custom config
        config = {
            "model": self.model,
            "max_tokens": settings.MAX_TOKENS,
            "temperature": settings.TEMPERATURE,
            "api_key": settings.OPENAI_API_KEY,
            **llm_config
        }
        
        # Validate API key
        if not config.get("api_key"):
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable.")
        
        self.client = ChatOpenAI(**config)
    
    async def generate(self, prompt: str) -> Dict[str, Any]:
        """
        Generate response with automatic retry logic and cost tracking (async)
        
        Args:
            prompt: The prompt to send to the LLM
            
        Returns:
            Dictionary with response content, metadata, and cost information
            
        Raises:
            RuntimeError: If all retry attempts fail
        """
        start_time = time.time()
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                # Run synchronous client.invoke in thread pool to make it async
                response = await asyncio.get_event_loop().run_in_executor(
                    None, self.client.invoke, prompt
                )
                
                # Extract token usage from response
                token_usage = getattr(response, 'usage_metadata', None) or {}
                input_tokens = token_usage.get('input_tokens', 0)
                output_tokens = token_usage.get('output_tokens', 0)
                
                # Calculate cost
                cost_data = self.cost_tracker.calculate_cost(input_tokens, output_tokens)
                
                # Extract JSON from LLM response
                raw_content = response.content
                json_content = extract_json(raw_content)
                
                if json_content is None:
                    raise ValueError(f"LLM response does not contain valid JSON: {raw_content[:200]}...")
                
                return {
                    "content": json_content,
                    "metadata": {
                        "model": self.model,
                        "attempt": attempt + 1,
                        "latency_ms": int((time.time() - start_time) * 1000),
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": input_tokens + output_tokens,
                        "cost_usd": cost_data["total_cost_usd"],
                        "cost_breakdown": cost_data,
                        "raw_content_length": len(raw_content)
                    }
                }
                
            except Exception as e:
                last_error = e
                
                # Don't retry on the last attempt
                if attempt == self.max_retries - 1:
                    break
                
                # Calculate delay with exponential backoff and jitter
                delay = self.base_delay * (2 ** attempt) + random.uniform(0, 1)
                await asyncio.sleep(delay)  # Use async sleep
        
        # All retries failed
        raise RuntimeError(f"LLM generation failed after {self.max_retries} attempts. Last error: {str(last_error)}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the current model and its pricing
        
        Returns:
            Dictionary with model information and cost details
        """
        model_costs = self.cost_tracker.get_model_costs()
        
        return {
            "model": self.model,
            "provider": "openai",
            "max_tokens": settings.MAX_TOKENS,
            "temperature": settings.TEMPERATURE,
            "max_retries": self.max_retries,
            "retry_delay_base": self.base_delay,
            "pricing": model_costs
        }
    
