# MCQ Error Analysis API - Analyze Endpoint Manual

## Overview

The MCQ Error Analysis API `/analyze` endpoint is an AI-powered educational feedback system that analyzes student errors in multiple-choice questions and generates comprehensive explanations to correct misconceptions. This endpoint transforms wrong MCQ selections into detailed learning opportunities using advanced pedagogical principles.

### Core Functionality
- **Error Analysis**: Identifies the logical reasoning that led to incorrect answers
- **Educational Feedback**: Generates targeted explanations addressing root misconceptions  
- **Socratic Questioning**: Guides students to discover correct understanding through progressive questions
- **Analogical Learning**: Uses paired analogies to contrast incorrect vs. correct reasoning
- **Batch Processing**: Analyzes all wrong options concurrently with automatic cost tracking

---

## How to Use the Analyze Endpoint

**POST** `/analyze`

**Base URL**: `https://your-lambda-function-url.amazonaws.com/analyze`

**Authentication**: Set the `OPENAI_API_KEY` environment variable in your Lambda function configuration.

### Usage Flow
1. Prepare your MCQ data with subject, level, question, options, and correct answer
2. Send a POST request to `/analyze` with the question data
3. Receive detailed educational feedback for each wrong option
4. Use the structured feedback to help students understand their misconceptions

---

## Request Body
```json
{
  "subject": "Biology",
  "level": "High School", 
  "question": "Which structure in a plant cell is responsible for maintaining turgor pressure?",
  "options": {
    "A": "Nucleus",
    "B": "Chloroplast", 
    "C": "Vacuole",
    "D": "Mitochondrion"
  },
  "answer": "C"
}
```

### Request Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `subject` | string | Yes | Academic subject (e.g., "Biology", "Physics", "Chemistry") |
| `level` | string | Yes | Student education level (e.g., "High School", "Undergraduate", "Middle School") |
| `question` | string | Yes | The complete question text (minimum 10 characters) |
| `options` | object | Yes | Dictionary mapping option keys to option text (minimum 2 options) |
| `answer` | string | Yes | The correct answer key (must exist in options) |

---

## Responses

### Success Response
```json
{
  "success": true,
  "results": {
    "A": {
      "error_analysis": {
        "why_you_chose_this": "Detailed explanation of misconception...",
        "think_deeper": "Socratic questions challenging the assumption..."
      },
      "paired_analogies": {
        "wrong_analogy": "Familiar analogy showing the error...",
        "correct_analogy": "Contrasting analogy showing correct reasoning..."
      },
      "correct_explanation": "Clear explanation of the actual concept...",
      "key_takeaway": "Memorable rule for future application..."
    },
    "B": { /* Similar structure for option B */ },
    "D": { /* Similar structure for option D */ }
  },
  "errors": null,
  "metadata": {
    "processing_steps": {
      "input_processing": {
        "success": true,
        "wrong_options_found": 3,
        "options": ["A", "B", "D"]
      },
      "batch_processing": {
        "success": true,
        "options_processed": ["A", "B", "D"],
        "options_failed": [],
        "concurrent_limit": 3,
        "processing_time_ms": 4250
      }
    },
    "total_cost_usd": 0.045,
    "total_tokens": 8500,
    "model_info": {
      "model": "gpt-4o",
      "max_tokens": 1000,
      "temperature": 0.7
    },
    "options_processed": ["A", "B", "D"],
    "batch_size": 3
  }
}
```

**Status Code**: `200`

### Error Response
```json
{
  "success": false,
  "results": null,
  "errors": {
    "A": "Processing failed: timeout",
    "server": "Internal server error"
  },
  "metadata": {
    "processing_steps": { /* partial processing info */ },
    "error_occurred": true
  }
}
```

**Status Codes for Errors:**
- `422`: Validation Error - Invalid request format  
- `500`: Internal Server Error - Processing failure

### Response Fields

**Success Response:**
- `success`: Always `true` for successful requests
- `results`: Object containing feedback for each wrong option (keyed by option letter)
- `errors`: `null` when successful
- `metadata`: Processing information, costs, and performance metrics

**Error Response:**
- `success`: Always `false` for failed requests
- `results`: `null` when failed
- `errors`: Object containing error messages for failed options or server errors
- `metadata`: Partial processing information and error details

### Educational Feedback Structure

Each wrong option generates structured feedback:

**Error Analysis:**
- `why_you_chose_this`: Explains the logical reasoning and misconception pattern
- `think_deeper`: 2-3 Socratic questions progressing from challenging assumptions to connecting correct theory

**Paired Analogies:**
- `wrong_analogy`: Familiar analogy showing why their reasoning seems right but is limited
- `correct_analogy`: Contrasting analogy highlighting the key conceptual difference

**Core Learning:**
- `correct_explanation`: Clear explanation of underlying mechanisms and correct concept
- `key_takeaway`: Concise, memorable rule with parallel structure for future questions

---

## Error Examples

### Validation Error (422)
```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "answer"],
      "msg": "Answer 'E' must be one of: ['A', 'B', 'C', 'D']"
    }
  ]
}
```

### Processing Failure (500)
```json
{
  "success": false,
  "errors": {
    "A": "Processing failed: timeout",
    "C": "Validation error: Invalid JSON structure"
  },
  "metadata": {
    "options_processed": ["B"],
    "options_failed": ["A", "C"]
  }
}
```

### Service Unavailable (500)
```json
{
  "success": false,
  "results": null,
  "errors": {"server": "Internal server error"},
  "metadata": {"error_occurred": true}
}
```

---

*API Version: 1.0.0 | Last Updated: September 2025*