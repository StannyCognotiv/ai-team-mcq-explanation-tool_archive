"""
Light LLM Application Framework

A lightweight, structured approach for building LLM applications that deploy to AWS Lambda.
Provides a predictable 4-step pattern with LangChain integration and built-in cost tracking.

Framework Components:
- QuestionInputProcessor: Validate and format incoming MCQ data
- PromptManager: Build prompts with LangChain templates  
- LLMOrchestrator: Call LLM services with built-in retry logic and cost tracking
- OutputValidator: Process and validate LLM responses
- AppOrchestrator: Main coordinator tying components together
- CostTracker: Track and calculate LLM operation costs

Usage:
    from llm_framework import LLMAppOrchestrator
    
    app = LLMAppOrchestrator.create_simple_app(
        prompt_template="Answer this question: {query}"
    )
    
    result = app.process({"query": "What is machine learning?"})
"""

from .cost_tracker import CostTracker, MetricsAggregator
from .input_processor import QuestionInputProcessor
from .prompt_manager import PromptManager
from .llm_orchestrator import LLMOrchestrator
from .output_validator import OutputValidator

__version__ = "1.0.0"
__all__ = [
    "CostTracker", 
    "MetricsAggregator",
    "QuestionInputProcessor",
    "PromptManager", 
    "LLMOrchestrator",
    "OutputValidator"
]