"""
MCQ Explainer Gradio Demo

Professional educational interface for the AI-powered MCQ error analysis system.
Uses accordion-style layout for detailed explanation presentation.
"""

import gradio as gr
import json
import asyncio
import settings
from app_orchestrator import LLMAppOrchestrator
from src.input_processor import QuestionInputProcessor
from src.prompt_manager import PromptManager
from src.llm_orchestrator import LLMOrchestrator
from src.output_validator import OutputValidator
from models import MCQRequest


class MCQExplainerDemo:
    """
    Professional Gradio demo for MCQ error analysis
    """
    
    def __init__(self):
        self.app = self._create_app()
        
    def _create_app(self):
        """Create LLM app using existing production pattern"""
        return LLMAppOrchestrator(
            input_processor=QuestionInputProcessor(),
            prompt_manager=PromptManager(),
            llm_orchestrator=LLMOrchestrator(),
            output_validator=OutputValidator(),
            debug=False,
            save_output=False
        )
    
    def validate_and_parse_json(self, json_text, uploaded_file):
        """
        Validate and parse JSON input from text or file
        
        Returns:
            tuple: (is_valid, parsed_data, error_message, preview_text)
        """
        try:
            # Handle file upload first
            if uploaded_file is not None:
                with open(uploaded_file.name, 'r', encoding='utf-8') as f:
                    json_text = f.read()
            
            if not json_text or json_text.strip() == "":
                return False, None, "Please provide JSON input via text or file upload", ""
            
            # Parse JSON
            data = json.loads(json_text)
            
            # Validate required fields
            required_fields = ["subject", "level", "question", "options", "answer"]
            missing_fields = [field for field in required_fields if field not in data]
            
            if missing_fields:
                return False, None, f"Missing required fields: {', '.join(missing_fields)}", ""
            
            # Validate options structure
            if not isinstance(data["options"], dict) or len(data["options"]) < 2:
                return False, None, "Options must be a dictionary with at least 2 choices", ""
            
            # Create preview text
            preview = self._format_question_preview(data)
            
            return True, data, "", preview
            
        except json.JSONDecodeError as e:
            return False, None, f"Invalid JSON format: {str(e)}", ""
        except Exception as e:
            return False, None, f"Error processing input: {str(e)}", ""
    
    def _format_question_preview(self, data):
        """Format question data for preview display"""
        preview_lines = [
            f"**Subject:** {data['subject']}",
            "",
            f"**Level:** {data['level']}",
            "",
            f"**Question:** {data['question']}",
            "",
            "**Options:**",
            ""
        ]
        
        for key, value in data["options"].items():
            marker = " (Correct Answer)" if key == data["answer"] else ""
            preview_lines.append(f"**{key}:** {value}{marker}")
            preview_lines.append("")  # Add blank line after each option
        
        return "\n".join(preview_lines)
    
    async def process_question(self, json_text, uploaded_file, progress=gr.Progress()):
        """
        Process MCQ question and generate explanations
        
        Returns:
            tuple: (preview_html, results_html, cost_info)
        """
        # Validate input
        is_valid, data, error_msg, preview = self.validate_and_parse_json(json_text, uploaded_file)
        
        if not is_valid:
            return (
                f"**Error:** {error_msg}",
                "Please fix the input and try again.",
                ""
            )
        
        # Check API key
        if not settings.OPENAI_API_KEY:
            return (
                "**Error:** OpenAI API key not configured",
                "Please set the OPENAI_API_KEY environment variable.",
                ""
            )
        
        try:
            progress(0.1, desc="Processing question...")
            
            # Process using async orchestrator
            result = await self.app.process(data)
            
            progress(0.9, desc="Formatting results...")
            
            if not result["success"]:
                error_msg = result.get("error", "Unknown error occurred")
                return (
                    preview,
                    f"**Processing Error:** {error_msg}",
                    ""
                )
            
            # Format results for display
            results_html = self._format_results_accordion(result["results"], data)
            
            # Format cost information
            cost_info = self._format_cost_info(result["metadata"])
            
            progress(1.0, desc="Complete!")
            
            return preview, results_html, cost_info
            
        except Exception as e:
            return (
                preview,
                f"**Unexpected Error:** {str(e)}",
                ""
            )
    
    def _format_results_accordion(self, results, question_data):
        """Format results as professional accordion HTML"""
        if not results:
            return "No explanations generated."
        
        html_parts = [
            '<div style="width: 100%; max-width: 100%; font-family: system-ui, sans-serif; box-sizing: border-box;">',
            '<h3 style="color: #2563eb; margin-bottom: 1rem;">Educational Explanations</h3>'
        ]
        
        for option_key, explanation in results.items():
            option_text = question_data["options"].get(option_key, "Unknown option")
            
            html_parts.extend([
                f'<details style="border: 1px solid #e5e7eb; border-radius: 8px; margin-bottom: 1rem; padding: 0; width: 100%; max-width: 100%; box-sizing: border-box;">',
                f'<summary style="background: #dbeafe; padding: 1rem; cursor: pointer; font-weight: 600; color: #2563eb; word-wrap: break-word; overflow-wrap: break-word; max-width: 100%; box-sizing: border-box;">',
                f'Option {option_key}: {option_text}</summary>',
                '<div style="padding: 1.5rem; width: 100%; max-width: 100%; box-sizing: border-box; overflow-wrap: break-word; word-wrap: break-word;">'
            ])
            
            # Error Analysis Section
            if "error_analysis" in explanation:
                html_parts.extend([
                    '<details style="margin-bottom: 1rem; width: 100%; max-width: 100%; box-sizing: border-box;">',
                    '<summary style="font-weight: 600; color: #7c3aed; cursor: pointer; margin-bottom: 0.5rem; word-wrap: break-word; overflow-wrap: break-word; max-width: 100%; box-sizing: border-box;">Error Analysis - <span style="font-weight: normal; font-style: italic;">Identifies the reasoning pattern that led to the wrong choice and uses guided questions to challenge assumptions</span></summary>',
                    '<div style="margin-left: 1rem; margin-top: 0.5rem; width: 100%; max-width: 100%; box-sizing: border-box; overflow-wrap: break-word; word-wrap: break-word;">',
                    f'<p><strong>Why you chose this:</strong> {explanation["error_analysis"]["why_you_chose_this"]}</p>',
                    f'<p><strong>Think deeper:</strong> {explanation["error_analysis"]["think_deeper"]}</p>',
                    '</div></details>'
                ])
            
            # Analogy Explanation Section
            if "analogy_explanation" in explanation:
                html_parts.extend([
                    '<details style="margin-bottom: 1rem; width: 100%; max-width: 100%; box-sizing: border-box;">',
                    '<summary style="font-weight: 600; color: #ea580c; cursor: pointer; margin-bottom: 0.5rem; word-wrap: break-word; overflow-wrap: break-word; max-width: 100%; box-sizing: border-box;">Analogy Explanation - <span style="font-weight: normal; font-style: italic;">Uses familiar analogies to contrast incorrect vs correct reasoning and clarify the key distinction</span></summary>',
                    '<div style="margin-left: 1rem; margin-top: 0.5rem; width: 100%; max-width: 100%; box-sizing: border-box; overflow-wrap: break-word; word-wrap: break-word;">',
                    f'<p><strong>Main analogy:</strong> {explanation["analogy_explanation"]["analogy"]}</p>',
                    f'<p><strong>Wrong reasoning analogy:</strong> {explanation["analogy_explanation"]["wrong_analogy"]}</p>',
                    f'<p><strong>Correct reasoning analogy:</strong> {explanation["analogy_explanation"]["correct_analogy"]}</p>',
                    '</div></details>'
                ])
            
            # Learning Guidance Section (Combined explanation + takeaway)
            if "correct_explanation" in explanation or "key_takeaway" in explanation:
                html_parts.extend([
                    '<details style="margin-bottom: 1rem; width: 100%; max-width: 100%; box-sizing: border-box;">',
                    '<summary style="font-weight: 600; color: #059669; cursor: pointer; margin-bottom: 0.5rem; word-wrap: break-word; overflow-wrap: break-word; max-width: 100%; box-sizing: border-box;">Learning Guidance - <span style="font-weight: normal; font-style: italic;">Provides the correct explanation and actionable rule for similar future questions</span></summary>',
                    '<div style="margin-left: 1rem; margin-top: 0.5rem; width: 100%; max-width: 100%; box-sizing: border-box; overflow-wrap: break-word; word-wrap: break-word;">',
                ])
                
                if "correct_explanation" in explanation:
                    html_parts.append(f'<p><strong>Correct explanation:</strong> {explanation["correct_explanation"]}</p>')
                
                if "key_takeaway" in explanation:
                    html_parts.append(f'<p><strong>Key takeaway:</strong> {explanation["key_takeaway"]}</p>')
                
                html_parts.append('</div></details>')
            
            html_parts.extend(['</div>', '</details>'])
        
        html_parts.append('</div>')
        
        return "".join(html_parts)
    
    def _format_cost_info(self, metadata):
        """Format cost and processing information"""
        if not metadata:
            return ""
        
        cost = metadata.get("total_cost_usd", 0)
        tokens = metadata.get("total_tokens", 0)
        time_ms = metadata.get("processing_time_ms", 0)
        model = metadata.get("model_info", {}).get("model", "unknown")
        
        return f"**Cost:** ${cost:.4f} | **Tokens:** {tokens:,} | **Time:** {time_ms}ms | **Model:** {model}"
    
    def create_interface(self):
        """Create the Gradio interface"""
        with gr.Blocks(
            title="MCQ Explainer Demo",
            theme=gr.themes.Default(primary_hue="blue"),
            css=".gradio-container {max-width: 1200px !important; margin: 0 auto !important;}"
        ) as demo:
            
            gr.Markdown("""
            # MCQ Explainer Demo
            
            Transform student mistakes into learning opportunities. Upload a multiple-choice question and get detailed explanations for why students might choose wrong answers.
            """)
            
            # Input section - side by side
            gr.Markdown("### Input Question")
            with gr.Row():
                json_input = gr.Textbox(
                    label="JSON Question Data",
                    placeholder='{"subject": "Biology", "level": "High School", "question": "Which structure...", "options": {"A": "Option A", "B": "Option B", ...}, "answer": "C"}',
                    lines=6,
                    max_lines=12,
                    scale=2
                )
                
                file_input = gr.File(
                    label="Upload JSON File",
                    file_types=[".json"],
                    file_count="single",
                    scale=1
                )
            
            process_btn = gr.Button(
                "Generate Explanations",
                variant="primary",
                size="lg"
            )
            
            # Question preview section - full width below inputs
            gr.Markdown("### Question Preview")
            preview_output = gr.Markdown(
                "Upload or paste a question to see preview here."
            )
            
            # Educational explanations section - full width below preview
            gr.Markdown("### Educational Explanations")
            results_output = gr.HTML()
            
            # Processing information section
            gr.Markdown("### Processing Information")
            cost_output = gr.Markdown()
            
            # Event handlers
            process_btn.click(
                fn=self.process_question,
                inputs=[json_input, file_input],
                outputs=[preview_output, results_output, cost_output]
            )
            
            # Auto-preview when JSON is entered
            def update_preview(json_text, uploaded_file):
                is_valid, _, error_msg, preview = self.validate_and_parse_json(json_text, uploaded_file)
                if is_valid:
                    return preview
                elif error_msg:
                    return f"**Error:** {error_msg}"
                else:
                    return "Upload or paste a question to see preview here."
            
            json_input.change(
                fn=update_preview,
                inputs=[json_input, file_input],
                outputs=[preview_output]
            )
            
            file_input.change(
                fn=update_preview,
                inputs=[json_input, file_input],
                outputs=[preview_output]
            )
        
        return demo


def main():
    """Launch the demo"""
    # Check API key
    if not settings.OPENAI_API_KEY:
        print("❌ Error: OPENAI_API_KEY environment variable is required")
        print("Set it with: export OPENAI_API_KEY=your-api-key-here")
        return
    
    # Create and launch demo
    demo_app = MCQExplainerDemo()
    interface = demo_app.create_interface()
    
    print("🚀 Launching MCQ Explainer Demo...")
    print("📖 Upload a JSON question file or paste JSON data to get started")
    
    interface.launch(
        share=False,
        server_name="127.0.0.1",
        server_port=7860,
        show_error=True
    )


if __name__ == "__main__":
    main()