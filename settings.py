"""
Application settings and configuration

Centralized configuration with environment variable support for different deployments.
All settings can be overridden via environment variables for flexible deployment.
"""

from src.utils import load_openai_api_key

# OpenAI Configuration
OPENAI_API_KEY = load_openai_api_key()
DEFAULT_MODEL = "gpt-4o"
MAX_TOKENS = 4000
TEMPERATURE = 0.5

# Retry Configuration
MAX_RETRY_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 1  # Base delay between retries (exponential backoff)

# Concurrency Configuration
MAX_CONCURRENT_EXPLANATIONS = 3  # Maximum concurrent wrong option processing

# Lambda Configuration
TIMEOUT_SECONDS = 30 # 90  # Increased for OpenAI API processing buffer
MEMORY_MB = 512 # 1024  # Increased for LangChain + OpenAI + FastAPI stack

# FastAPI Configuration
API_TITLE = "MCQ Error Analysis API"
API_DESCRIPTION = "AI-powered educational feedback system for multiple-choice question error analysis"
API_VERSION = "1.0.0"
DOCS_URL = "/docs"  # Set to None to disable in production
REDOC_URL = "/redoc"  # Set to None to disable in production