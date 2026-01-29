"""
Pydantic Models for MCQ Error Analysis API

Essential models only - following production simplicity principles.
"""

from typing import Dict, Optional
from pydantic import BaseModel, Field, field_validator


# Request Model
class MCQRequest(BaseModel):
    """MCQ input validation model"""
    subject: str = Field(..., min_length=1, description="Academic subject")
    level: str = Field(..., min_length=1, description="Student education level") 
    question: str = Field(..., min_length=10, description="The complete question text")
    options: Dict[str, str] = Field(..., description="Dictionary of option keys to option text")
    answer: str = Field(..., min_length=1, description="The correct answer key")
    
    @field_validator('options')
    @classmethod
    def validate_options(cls, v):
        if len(v) < 2:
            raise ValueError("Must have at least 2 options")
        return v
    
    @field_validator('answer')
    @classmethod
    def validate_answer(cls, v, info):
        if 'options' in info.data:
            options = info.data['options']
            if v not in options:
                raise ValueError(f"Answer '{v}' must be one of: {list(options.keys())}")
        return v


# LLM Output Models (from prompt.md structure)
class ErrorAnalysis(BaseModel):
    """Error analysis section"""
    why_you_chose_this: str = Field(..., min_length=10)
    think_deeper: str = Field(..., min_length=10)


class AnalogyExplanation(BaseModel):
    """Paired analogies section"""
    analogy: str = Field(..., min_length=10)
    wrong_analogy: str = Field(..., min_length=10)
    correct_analogy: str = Field(..., min_length=10)


class MCQFeedback(BaseModel):
    """Complete LLM response structure from prompt.md"""
    error_analysis: ErrorAnalysis
    analogy_explanation: AnalogyExplanation  
    correct_explanation: str = Field(..., min_length=10)
    key_takeaway: str = Field(..., min_length=10)


# API Response Models
class MCQResponse(BaseModel):
    """Main API response"""
    success: bool
    results: Optional[Dict[str, MCQFeedback]] = None
    errors: Optional[Dict[str, str]] = None
    metadata: Dict = Field(default_factory=dict)


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = "healthy"
    model_info: Dict = Field(default_factory=dict)