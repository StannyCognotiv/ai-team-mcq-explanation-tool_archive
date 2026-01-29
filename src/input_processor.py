from typing import Dict, Any, List
from models import MCQRequest


class QuestionInputProcessor:
    """
    Process single question inputs and format them for prompt substitution
    Uses Pydantic models for validation instead of manual validation.
    """
    
    def __init__(self):
        pass  # No manual validation needed - Pydantic handles it
    
    def process(self, validated_request: MCQRequest) -> Dict[str, str]:
        """
        Process a validated MCQ request and return formatted prompt components
        
        Args:
            validated_request: Pydantic-validated MCQRequest instance
            
        Returns:
            Dict with formatted components for prompt substitution:
            {
                "subject": "Chemistry",
                "level": "Secondary School",
                "question_formatted": "...",
            }
        """
        # Extract components from validated model
        subject = validated_request.subject
        level = validated_request.level
        question = validated_request.question
        options = validated_request.options
        correct_answer = validated_request.answer
        
        # Format the complete question section
        question_formatted = self._format_question_section(
            subject, level, question, options, correct_answer
        )
        
        return {
            "subject": subject,
            "level": level, 
            "question_formatted": question_formatted,
        }
    
    def _format_question_section(self, subject: str, level: str, question: str, 
                               options: Dict[str, str], correct_answer: str) -> str:
        """Format the complete question section"""
        
        formatted_options = "\n".join([
            f"{key}) {value}" for key, value in sorted(options.items())
        ])
        
        formatted_question = f"""
**Question**: {question}

**Options**:
{formatted_options}

**Correct Answer**: {correct_answer}: {options[correct_answer]}"""
        
        return formatted_question

    def process_all_wrong_options(self, validated_request: MCQRequest) -> List[Dict[str, str]]:
        """
        Process a validated MCQ request and return formatted inputs for ALL wrong options
        
        Args:
            validated_request: Pydantic-validated MCQRequest instance
            
        Returns:
            List of processed inputs, one for each wrong option:
            [
                {
                    "subject": "Chemistry",
                    "level": "Secondary School",
                    "question_formatted": "...",
                    "wrong_option": "A: Option A text"
                },
                ...
            ]
        """
        # Extract components from validated model
        subject = validated_request.subject
        level = validated_request.level
        question = validated_request.question
        options = validated_request.options
        correct_answer = validated_request.answer
        
        # Format the complete question section (same for all wrong options)
        question_formatted = self._format_question_section(
            subject, level, question, options, correct_answer
        )
        
        # Generate list of wrong options (exclude correct answer)
        wrong_options = []
        for option_key, option_value in options.items():
            if option_key != correct_answer:
                wrong_option_formatted = f"{option_key}: {option_value}"
                wrong_options.append({
                    "subject": subject,
                    "level": level,
                    "question_formatted": question_formatted,
                    "wrong_option": wrong_option_formatted
                })
        
        return wrong_options


# Example usage and testing
if __name__ == "__main__":
    processor = QuestionInputProcessor()
    
    # Test with the chemistry example using Pydantic model
    test_data = {
        "subject": "Chemistry",
        "level": "Secondary School",
        "question": "When dilute hydrochloric acid is added to zinc granules, which of the following observations is correct?",
        "options": {
            "A": "A colorless gas is produced which extinguishes a lighted splint.",
            "B": "A colorless gas is produced which pops with a lighted splint.",
            "C": "Effervescence occurs and a brown gas is produced.",
            "D": "No visible reaction occurs."
        },
        "answer": "B",
    }
    
    try:
        # Validate with Pydantic first
        validated_request = MCQRequest(**test_data)
        result = processor.process(validated_request)
        
        print("=== PROCESSED OUTPUT ===")
        print("\nSubject:", result["subject"])
        print("Level:", result["level"])
        print("\nFormatted Question:")
        print(result["question_formatted"])
        
        print("\n=== FINAL PROMPT CONTEXT ===")
        context = f"""## CONTEXT
- **Subject**: {result["subject"]}
- **Student Level**: {result["level"]}

{result["question_formatted"]}"""
        
        print(context)
        
    except Exception as e:
        print(f"Error: {e}")