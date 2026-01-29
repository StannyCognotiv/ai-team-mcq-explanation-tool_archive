"""
App Orchestrator - Coordinates the entire LLM application flow

Main application coordinator that orchestrates the predictable 4-step process:
1. Input Processing - Validate and format incoming data
2. Prompt Assembly - Substitute variables into template
3. LLM Generation - Call LLM services with retries and cost tracking
4. Output Validation - Process and validate LLM responses

# Intelligent MCQ Error Analysis Generator
Transform student mistakes into learning opportunities with our AI-powered feedback system. Rather than simply providing the correct answer, this tool analyzes why students chose incorrectly and guides them to discover the right solution through strategic questioning, targeted analogies, and step-by-step reasoning. By helping students think through their misconceptions instead of spoon-feeding answers, it builds genuine understanding and critical thinking skills that last beyond the current question.
"""

from typing import Dict, Any
import asyncio
import time
import settings
from src.input_processor import QuestionInputProcessor
from src.prompt_manager import PromptManager
from src.llm_orchestrator import LLMOrchestrator
from src.output_validator import OutputValidator
from src.utils import save_structured_response
from src.cost_tracker import MetricsAggregator
from models import MCQRequest


class LLMAppOrchestrator:
    """
    Main application coordinator - keeps the process simple and predictable
    
    Orchestrates the entire LLM application flow through a standardized 4-step process
    while maintaining flexibility for customization at each step.
    """
    
    def __init__(
        self,
        input_processor: QuestionInputProcessor,
        prompt_manager: PromptManager,
        llm_orchestrator: LLMOrchestrator,
        output_validator: OutputValidator,
        debug: bool = False,
        save_output: bool = False
    ):
        """
        Initialize with your customized components
        
        Args:
            input_processor: Configured QuestionInputProcessor instance
            prompt_manager: Configured PromptManager instance
            llm_orchestrator: Configured LLMOrchestrator instance
            output_validator: Configured OutputValidator instance
            debug: Enable debug output for troubleshooting (default: False)
            save_output: Save structured response and cost tracking to local files (default: False)
        """
        self.input_processor = input_processor
        self.prompt_manager = prompt_manager
        self.llm_orchestrator = llm_orchestrator
        self.output_validator = output_validator
        self.debug = debug
        self.save_output = save_output
    
    async def process(self, raw_input: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main async processing function - orchestrates the entire flow
        
        Predictable 4-step process:
        1. Input Processing - Validate and clean input data (now uses Pydantic)
        2. Prompt Assembly - Substitute variables into template
        3. LLM Generation - Generate response with retries and cost tracking (async)
        4. Output Validation - Validate and process the response (Pydantic)
        
        Args:
            raw_input: Raw input data (e.g., from FastAPI request, Lambda event)
            
        Returns:
            Standardized response dictionary
        """
        processing_metadata = {}
        
        try:
            # Step 1: Validate input with Pydantic and process for ALL wrong options
            try:
                # Validate with Pydantic first
                validated_request = MCQRequest(**raw_input)
                processed_inputs = self.input_processor.process_all_wrong_options(validated_request)
                processing_metadata["input_processing"] = {
                    "success": True,
                    "wrong_options_found": len(processed_inputs),
                    "options": [inp['wrong_option'].split(':')[0].strip() for inp in processed_inputs]
                }
            except Exception as e:
                return self._create_error_response(
                    f"Input processing failed: {str(e)}", 
                    {"input_processing": {"success": False, "error": str(e)}}
                )
            
            # Step 2-4: Process all wrong options concurrently
            if not processed_inputs:
                return self._create_error_response(
                    "No wrong options found to process",
                    {**processing_metadata, "batch_processing": {"success": False, "error": "No wrong options"}}
                )
            
            # Log which options will be analyzed
            option_keys = [inp['wrong_option'].split(':')[0].strip() for inp in processed_inputs]
            print(f"Starting analysis for {len(option_keys)} wrong option(s): {', '.join(option_keys)}")
            
            try:
                batch_result = await self._process_batch_async(processed_inputs)
                processing_metadata["batch_processing"] = {
                    "success": batch_result["success"],
                    "options_processed": batch_result["metadata"]["options_processed"],
                    "options_failed": batch_result["metadata"].get("options_failed", []),
                    "concurrent_limit": batch_result["metadata"]["concurrent_limit"],
                    "processing_time_ms": batch_result["metadata"]["processing_time_ms"]
                }
                
                # Prepare final response
                final_response = {
                    "success": batch_result["success"],
                    "results": batch_result["results"],
                    "errors": batch_result.get("errors"),
                    "metadata": {
                        "processing_steps": processing_metadata,
                        "total_cost_usd": batch_result["metadata"]["total_cost_usd"],
                        "total_tokens": batch_result["metadata"]["total_tokens"],
                        "model_info": self.llm_orchestrator.get_model_info(),
                        **batch_result["metadata"]
                    }
                }
                
                # Save output if requested
                if self.save_output and batch_result["success"]:
                    try:
                        # Save structured response
                        response_file = save_structured_response(final_response)
                        
                        # Save cost tracking using MetricsAggregator
                        model_name = self.llm_orchestrator.get_model_info()["model"]
                        aggregator = MetricsAggregator(model_name, len(processed_inputs))
                        
                        # Add results to aggregator for cost tracking
                        for option_key, result in batch_result["results"].items():
                            # Mock result and metrics for aggregator
                            aggregator.total_cost += batch_result["metadata"]["total_cost_usd"] / len(batch_result["results"])
                            aggregator.total_input_tokens += batch_result["metadata"]["total_tokens"] // 2  # Rough estimate
                            aggregator.total_output_tokens += batch_result["metadata"]["total_tokens"] // 2  # Rough estimate
                            aggregator.completed += 1
                        
                        cost_file = aggregator.save_metrics("./outputs")
                        
                        # Add save info to metadata
                        final_response["metadata"]["saved_files"] = {
                            "structured_response": response_file,
                            "cost_tracking": cost_file
                        }
                        
                    except Exception as e:
                        # Don't fail the entire operation if saving fails
                        final_response["metadata"]["save_error"] = f"Failed to save output: {str(e)}"
                
                return final_response
                
            except Exception as e:
                return self._create_error_response(
                    f"Batch processing failed: {str(e)}", 
                    {**processing_metadata, "batch_processing": {"success": False, "error": str(e)}}
                )
            
        except Exception as e:
            # Catch-all for any unexpected errors
            return self._create_error_response(
                f"Unexpected error in orchestrator: {str(e)}", 
                {**processing_metadata, "orchestrator_error": str(e)}
            )
    
    def _create_error_response(self, error_message: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create standardized error response
        
        Args:
            error_message: Error description
            metadata: Processing metadata collected so far
            
        Returns:
            Standardized error response
        """
        return {
            "success": False,
            "result": None,
            "error": error_message,
            "metadata": {
                "processing_steps": metadata,
                "model_info": self.llm_orchestrator.get_model_info() if hasattr(self, 'llm_orchestrator') else {},
                "error_occurred": True
            }
        }
    
    async def _process_batch_async(self, processed_inputs):
        """
        Process multiple wrong options asynchronously using asyncio.gather
        
        Args:
            processed_inputs: List of processed inputs from InputProcessor
            
        Returns:
            Batch processing result with aggregated metadata
        """
        start_time = time.time()
        results = {}
        errors = {}
        total_cost = 0.0
        total_tokens = 0
        max_concurrent = getattr(settings, 'MAX_CONCURRENT_EXPLANATIONS', 3)
        
        # Create semaphore to limit concurrent operations
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def process_with_semaphore(processed_input):
            async with semaphore:
                return await self._process_single_option_async(processed_input)
        
        # Create tasks for all inputs
        tasks = []
        option_keys = []
        for processed_input in processed_inputs:
            # Extract option key from wrong_option format "A: Option text"
            wrong_option = processed_input['wrong_option']
            option_key = wrong_option.split(':')[0].strip()
            option_keys.append(option_key)
            
            task = process_with_semaphore(processed_input)
            tasks.append(task)
        
        # Process all tasks concurrently
        task_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Collect results
        for i, result in enumerate(task_results):
            option_key = option_keys[i]
            try:
                if isinstance(result, Exception):
                    errors[option_key] = f"Exception during processing: {str(result)}"
                elif result['success']:
                    results[option_key] = result['result']
                    # Aggregate cost and token data
                    if 'token_usage' in result.get('metadata', {}):
                        total_cost += result['metadata']['token_usage'].get('cost_usd', 0)
                        total_tokens += result['metadata']['token_usage'].get('total_tokens', 0)
                else:
                    errors[option_key] = result.get('error', 'Processing failed')
            except Exception as e:
                errors[option_key] = f"Exception processing result: {str(e)}"
        
        processing_time_ms = int((time.time() - start_time) * 1000)
        overall_success = len(results) > 0 and len(errors) == 0
        
        # Log batch completion summary
        print(f"Batch analysis complete: {len(results)} successful, {len(errors)} failed")
        
        return {
            "success": overall_success,
            "results": results,
            "errors": errors if errors else None,
            "metadata": {
                "options_processed": list(results.keys()),
                "options_failed": list(errors.keys()) if errors else [],
                "total_cost_usd": total_cost,
                "total_tokens": total_tokens,
                "processing_time_ms": processing_time_ms,
                "concurrent_limit": max_concurrent,
                "batch_size": len(processed_inputs)
            }
        }
    
    async def _process_single_option_async(self, processed_input):
        """
        Process a single wrong option through the standard pipeline (async)
        
        Args:
            processed_input: Single processed input with wrong_option field
            
        Returns:
            Standard pipeline result for this option
        """
        option_key = processed_input['wrong_option'].split(':')[0].strip()
        print(f"  Analyzing option {option_key}...")
        
        try:
            # Step 2: Assemble prompt
            prompt = self.prompt_manager.prompt_template.format(**processed_input)
            
            if self.debug:
                print(f"\n=== DEBUG: Option {option_key} - Step 2: Formatted Prompt ===")
                print("--- PROMPT START ---")
                print(prompt)
                print("--- PROMPT END ---")
                print()
            
            # Step 3: Call LLM (now async)
            llm_response = await self.llm_orchestrator.generate(prompt)
            
            if self.debug:
                print(f"=== DEBUG: Option {option_key} - Step 3: Raw LLM Response ===")
                print("--- RAW RESPONSE START ---")
                print(f"Content: {llm_response.get('content', 'No content')}")
                print(f"Metadata: {llm_response.get('metadata', {})}")
                print("--- RAW RESPONSE END ---")
                print()
            
            # Step 4: Validate output
            validation_result = self.output_validator.validate(llm_response)
            
            if self.debug:
                print(f"=== DEBUG: Option {option_key} - Step 4: Validation Result ===")
                print(f"Success: {validation_result['success']}")
                if validation_result['success']:
                    print(f"Validated Data Keys: {list(validation_result.get('data', {}).keys())}")
                    print(f"Data Structure:")
                    data = validation_result.get('data', {})
                    for key, value in data.items():
                        if isinstance(value, dict):
                            print(f"  {key}: {list(value.keys())}")
                        else:
                            print(f"  {key}: {type(value).__name__}({len(str(value))} chars)")
                else:
                    print(f"Validation Error: {validation_result.get('error', 'Unknown error')}")
                print("--- VALIDATION END ---")
                print()
            
            # Log completion status
            if validation_result["success"]:
                print(f"  ✓ Option {option_key} analysis completed successfully")
            else:
                print(f"  ✗ Option {option_key} analysis failed")
            
            # Return structured response
            return {
                "success": validation_result["success"],
                "result": validation_result.get("data"),
                "error": validation_result.get("error"),
                "metadata": {
                    "token_usage": {
                        "input_tokens": llm_response["metadata"].get("input_tokens", 0),
                        "output_tokens": llm_response["metadata"].get("output_tokens", 0),
                        "total_tokens": llm_response["metadata"].get("total_tokens", 0),
                        "cost_usd": llm_response["metadata"].get("cost_usd", 0.0)
                    },
                    "model": llm_response["metadata"]["model"],
                    "attempt": llm_response["metadata"]["attempt"],
                    "latency_ms": llm_response["metadata"]["latency_ms"]
                }
            }
            
        except Exception as e:
            print(f"  ✗ Option {option_key} analysis failed with error: {str(e)}")
            
            if self.debug:
                print(f"=== DEBUG: Option {option_key} - EXCEPTION ===")
                print(f"Exception Type: {type(e).__name__}")
                print(f"Exception Message: {str(e)}")
                print("--- EXCEPTION END ---")
                print()
            
            return {
                "success": False,
                "result": None,
                "error": f"Processing failed: {str(e)}",
                "metadata": {}
            }
    


# Local testing capability
if __name__ == "__main__":
    """
    Built-in local testing - demonstrates the framework in action
    """
    import settings
    
    # Check for API key
    if not settings.OPENAI_API_KEY:
        print("Error: OPENAI_API_KEY environment variable is required")
        print("Set it with: export OPENAI_API_KEY=your-api-key-here")
        exit(1)
    
    # Create test app with direct component instantiation and debug enabled
    app = LLMAppOrchestrator(
        input_processor=QuestionInputProcessor(),
        prompt_manager=PromptManager(),
        llm_orchestrator=LLMOrchestrator(),
        output_validator=OutputValidator(),
        debug=False,  # Enable debug output for troubleshooting
        save_output=True  # Enable saving output to local files
    )
    
    # Test input
    test_input = {
  "subject": "Geography",
  "level": "Secondary School",
  "question": "Which continent is the Sahara Desert located in?",
  "options": {
    "A": "Asia",
    "B": "Africa",
    "C": "Australia",
    "D": "South America"
  },
  "answer": "B"
}


    
    print("Testing Light LLM Application Framework...")
    print(f"Input: {test_input}")
    print("\nProcessing...")
    
    # Process the test using asyncio.run()
    result = asyncio.run(app.process(test_input))
    
    # Display results
    print(f"\nBatch Success: {result['success']}")
    if result['success']:
        print(f"Wrong Options Processed: {result['metadata']['options_processed']}")
        print(f"Results Generated: {len(result['results'])}")
        
        # Show sample result
        if result['results']:
            first_option = list(result['results'].keys())[0]
            print(f"\nSample Result for Option {first_option}:")
            sample_result = result['results'][first_option]
            if isinstance(sample_result, dict) and 'error_analysis' in sample_result:
                print(f"  Error Analysis: {sample_result['error_analysis']['why_you_chose_this'][:100]}...")
            else:
                print(f"  Result: {str(sample_result)[:100]}...")
        
        print(f"\nTotal Cost: ${result['metadata']['total_cost_usd']:.6f}")
        print(f"Total Tokens: {result['metadata']['total_tokens']}")
        print(f"Processing Time: {result['metadata']['processing_time_ms']}ms")
        print(f"Concurrent Limit: {result['metadata']['concurrent_limit']}")
        print(f"Model: {result['metadata']['model_info']['model']}")
        
        # Show saved files info
        if 'saved_files' in result['metadata']:
            print(f"\nFiles Saved:")
            print(f"  Structured Response: {result['metadata']['saved_files']['structured_response']}")
            print(f"  Cost Tracking: {result['metadata']['saved_files']['cost_tracking']}")
        elif 'save_error' in result['metadata']:
            print(f"\nSave Error: {result['metadata']['save_error']}")
        
        if result.get('errors'):
            print(f"\nErrors: {result['errors']}")
    else:
        print(f"Error: {result.get('error', 'Unknown error')}")
        if result.get('errors'):
            print(f"Individual Errors: {result['errors']}")
    
    print("\nMulti-option MCQ Framework test complete!")