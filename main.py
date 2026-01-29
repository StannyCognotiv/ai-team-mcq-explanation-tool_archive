"""
FastAPI MCQ Error Analysis Application

Production-ready FastAPI application with Mangum handler for AWS Lambda deployment.
Simple, focused implementation following production simplicity principles.
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from mangum import Mangum
import settings
from datetime import datetime
from models import MCQRequest, MCQResponse, HealthResponse
from app_orchestrator import LLMAppOrchestrator
from src.input_processor import QuestionInputProcessor
from src.prompt_manager import PromptManager
from src.llm_orchestrator import LLMOrchestrator
from src.output_validator import OutputValidator


# Create FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION,
    docs_url=settings.DOCS_URL,
    redoc_url=settings.REDOC_URL
)

# Middleware placeholder - using FastAPI built-ins and global exception handler


# Initialize LLM application outside handler for container reuse
def _create_mcq_app():
    """Create and configure MCQ Error Analysis application"""
    return LLMAppOrchestrator(
        input_processor=QuestionInputProcessor(),
        prompt_manager=PromptManager(),
        llm_orchestrator=LLMOrchestrator(),
        output_validator=OutputValidator()
    )


# Initialize app (Lambda optimization)
try:
    mcq_app = _create_mcq_app()
    print("MCQ Application initialized successfully")
except Exception as e:
    print(f"Failed to initialize MCQ Application: {str(e)}")
    mcq_app = None


@app.post("/analyze", response_model=MCQResponse)
async def analyze_mcq(request: MCQRequest):
    """
    Analyze MCQ errors and generate educational feedback
    
    Processes a multiple-choice question and generates detailed educational feedback
    for each wrong answer option, helping students understand their misconceptions.
    """
    # Check if app initialized properly
    if mcq_app is None:
        raise HTTPException(
            status_code=500,
            detail="MCQ application failed to initialize"
        )
    
    try:
        # Process through MCQ application (async)
        result = await mcq_app.process(request.model_dump())
        
        # Return structured response
        return MCQResponse(**result)
        
    except Exception as e:
        # Handle unexpected errors
        raise HTTPException(
            status_code=500,
            detail=f"Processing failed: {str(e)}"
        )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint
    
    Returns service status and model information for monitoring and debugging.
    """
    model_info = {}
    if mcq_app:
        try:
            model_info = mcq_app.llm_orchestrator.get_model_info()
        except Exception:
            pass  # Don't fail health check if model info unavailable
    
    return HealthResponse(
        status="healthy" if mcq_app else "unhealthy",
        model_info=model_info
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """
    Global exception handler for unhandled errors
    
    Ensures all errors return proper JSON responses.
    """
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "results": None,
            "errors": {"server": "Internal server error"},
            "metadata": {
                "error_type": "server_error",
                "timestamp": datetime.now().isoformat()
            }
        }
    )


# Create Mangum handler for AWS Lambda
handler = Mangum(app)


# Local development server
if __name__ == "__main__":
    import uvicorn
    
    # Check for API key
    if not settings.OPENAI_API_KEY:
        print("Error: OPENAI_API_KEY environment variable is required")
        print("Set it with: export OPENAI_API_KEY=your-api-key-here")
        exit(1)
    
    print("Starting FastAPI development server...")
    print(f"API Documentation: http://localhost:8000{settings.DOCS_URL}")
    print(f"Health Check: http://localhost:8000/health")
    print(f"Analyze Endpoint: http://localhost:8000/analyze")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )