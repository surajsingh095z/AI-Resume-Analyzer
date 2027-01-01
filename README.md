# AI Resume Analyzer

An AI-powered resume screening application built with Python, FastAPI, and Large Language Models (LLMs).

The application analyzes resumes against a given job description, identifies matching skills, calculates match scores, and ranks candidates to simplify the recruitment process.

## Features

- Upload single or multiple resumes.
- Supports PDF and DOCX formats.
- Extracts resume text automatically.
- Uses an LLM to analyze candidate profiles.
- Extracts required and preferred skills from job descriptions.
- Calculates resume match scores.
- Ranks candidates based on their match scores.
- Shortlists the top 3 candidates in bulk screening.
- Reports failed resume processing.
- Validates file types and file sizes.
- Provides a web-based frontend.

## Tech Stack

**Backend**

- Python
- FastAPI
- Pydantic
- OpenAI-compatible API

**AI**

- Large Language Models (LLMs)

**Frontend**

- HTML
- CSS
- JavaScript

**Document Processing**

- PyMuPDF
- python-docx

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/surajsingh095z/AI-Resume-Analyzer.git
cd AI-Resume-Analyzer
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows:

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
OPENAI_BASE_URL=your_api_base_url
OPENAI_API_KEY=your_api_key
MODEL_NAME=your_model_name
```

Replace the values with your actual LLM provider configuration.

### 6. Start the FastAPI server

```bash
uvicorn main:app --reload
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 7. Run the frontend

### 7. Run the frontend

Open a terminal in the project root and run:

```bash
python -m http.server 5500
```

Open the frontend:

`http://localhost:5500/frontend/`

## Project Workflow

1. User uploads resumes and enters a job description.
2. The backend validates uploaded files.
3. Resume text is extracted from PDF or DOCX documents.
4. The LLM extracts relevant skills from the job description.
5. Each resume is analyzed against the job requirements.
6. Match scores are calculated.
7. Candidates are ranked and shortlisted.
8. Results are returned to the frontend.

## Future Improvements

- Automated testing.
- Concurrent resume processing.
- Deployment to a cloud platform.
- Improved candidate ranking and evaluation.

## Author

Suraj Singh
