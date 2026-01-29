"""
Output Validator - Validate MCQ feedback JSON output using Pydantic

Replaces manual JSON validation with Pydantic models for better type safety.
"""

from typing import Dict, Any
from models import MCQFeedback
from pydantic import ValidationError


class OutputValidator:
    """
    MCQ feedback output validator using Pydantic models
    
    Uses Pydantic MCQFeedback model for automatic validation instead of manual checks.
    """
    
    def __init__(self, **config):
        """
        Initialize the validator
        
        Args:
            **config: Additional configuration (for future extensibility)
        """
        self.config = config
    
    def validate(self, llm_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate MCQ feedback JSON output using Pydantic
        
        Args:
            llm_response: Output from LLMOrchestrator containing parsed JSON content and metadata
            
        Returns:
            Dictionary with validated output and success status:
            {
                "success": bool,
                "data": MCQFeedback,  # Validated Pydantic model
                "error": str,  # Error message if validation failed
                "metadata": Dict  # Additional metadata
            }
        """
        json_data = llm_response.get("content")
        original_metadata = llm_response.get("metadata", {})
        
        try:
            # Validate that we received JSON content
            if json_data is None:
                raise ValueError("No JSON content received from LLM Orchestrator")
            
            if not isinstance(json_data, dict):
                raise ValueError("Expected JSON object, received different type")
            
            # Validate with Pydantic MCQFeedback model
            validated_feedback = MCQFeedback(**json_data)
            
            return {
                "success": True,
                "data": validated_feedback.model_dump(),  # Convert back to dict for compatibility
                "error": None,
                "metadata": {
                    **original_metadata,
                    "validation_passed": True
                }
            }
            
        except ValidationError as e:
            return {
                "success": False,
                "data": None,
                "error": f"Validation error: {str(e)}",
                "metadata": {
                    **original_metadata,
                    "validation_error": str(e)
                }
            }
        except Exception as e:
            return {
                "success": False,
                "data": None,
                "error": str(e),
                "metadata": {
                    **original_metadata,
                    "validation_error": str(e)
                }
            }