"""
Utility functions for the MCQ Explainer application

Contains reusable helper functions that can be used across different components.
"""

from typing import Dict, Optional, Any
import json
import re
import os
from datetime import datetime


def extract_json(text: str) -> Optional[Dict]:
    """
    Extract JSON from text content
    
    Handles cases where LLM response includes JSON within other text.
    Tries multiple extraction strategies to robustly parse JSON from LLM outputs.
    
    Args:
        text: Text that may contain JSON
        
    Returns:
        Parsed JSON dictionary or None if no valid JSON found
    """
    try:
        # First, try parsing the entire text as JSON
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    
    try:
        # Look for JSON objects within the text
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except json.JSONDecodeError:
        pass
    
    try:
        # Look for JSON arrays
        json_match = re.search(r'\[.*\]', text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except json.JSONDecodeError:
        pass
    
    return None


def save_structured_response(response_data: Dict[str, Any], output_dir: str = "./outputs", filename: Optional[str] = None) -> str:
    """
    Save structured MCQ response data to a local JSON file
    
    Args:
        response_data: Complete response dictionary from LLMAppOrchestrator.process()
        output_dir: Directory to save the output file (default: "./outputs")
        filename: Optional custom filename (default: mcq_response_YYYYMMDD_HHMMSS.json)
        
    Returns:
        Path to the saved file
        
    Raises:
        OSError: If unable to create directory or write file
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate filename if not provided
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"mcq_response_{timestamp}.json"
    
    # Ensure .json extension
    if not filename.endswith('.json'):
        filename += '.json'
    
    filepath = os.path.join(output_dir, filename)
    
    # Prepare output data with metadata
    output_data = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "file_type": "mcq_structured_response",
            "saved_from": "LLMAppOrchestrator.process()"
        },
        "response": response_data
    }
    
    # Save to file with pretty formatting
    with open(filepath, 'w') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    return filepath


def load_openai_api_key():
    """
    Load OpenAI API key with fallback chain: dotenv -> AWS Secrets Manager -> environment variable
    
    Returns:
        str: The OpenAI API key
        
    Raises:
        ValueError: If API key cannot be loaded from any source
    """
    api_key = None
    
    # Try loading from .env file (development)
    try:
        from dotenv import load_dotenv
        load_dotenv()
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            return api_key
    except ImportError:
        # dotenv not available in production, continue to next method
        pass
    
    # Try loading from AWS Secrets Manager (production)
    try:
        import boto3
        from botocore.exceptions import ClientError
        
        secret_name = "yf/openai_api_key"
        region_name = "ap-southeast-1"
        
        session = boto3.session.Session()
        client = session.client(
            service_name='secretsmanager',
            region_name=region_name
        )
        
        get_secret_value_response = client.get_secret_value(SecretId=secret_name)
        api_key = get_secret_value_response['SecretString']
        if api_key:
            return api_key
            
    except (ImportError, ClientError):
        # boto3 not available or secrets manager failed, continue to next method
        pass
    
    # Try direct environment variable (fallback)
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        return api_key
    
    # All methods failed
    raise ValueError("OpenAI API key not found. Check .env file, AWS Secrets Manager, or OPENAI_API_KEY environment variable.")