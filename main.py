from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.concurrency import run_in_threadpool
from openai import files
from llm_ import analyze_resume, extract_job_skills
from response_model import SingleResumeResponse, BulkResumeResponse
from fastapi.middleware.cors import CORSMiddleware

from docx import Document
import pymupdf

import os
import uuid
import zipfile
import io

from logger_config import logger


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Maximum allowed file size: 5 MB
MAX_FILE_SIZE = 5 * 1024 * 1024

# Maximum resumes per request
MAX_RESUMES = 20


# Get API status
@app.get("/")
def home():
    return {
        "message": "Resume Analyzer API is running"
    }


# Clean extracted resume text
def clean_resume_text(text):

    lines = text.splitlines()

    cleaned_lines = []

    for line in lines:
        line = line.strip()

        if line:
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


# Validate actual file format
def validate_file(contents, extension):

    # Validate PDF signature
    if extension == ".pdf":

        if b"%PDF-" not in contents[:1024]:
            raise HTTPException(status_code=415, detail="Invalid PDF file")

    # Validate DOCX format
    elif extension == ".docx":

        try:
            with zipfile.ZipFile(io.BytesIO(contents)) as docx:

                if "word/document.xml" not in docx.namelist():
                    raise HTTPException(status_code=415, detail="Invalid DOCX file")

                # Check ZIP archive corruption
                if docx.testzip() is not None:
                    raise HTTPException(status_code=415, detail="Corrupted DOCX file")

        except zipfile.BadZipFile:
            raise HTTPException(status_code=415, detail="Invalid DOCX file")


# Extract text from PDF
def extract_pdf_text(file_path):

    with pymupdf.open(file_path) as doc:

        text = ""

        for page in doc:
            text += page.get_text() + "\n"

    return text


# Extract text from DOCX
def extract_docx_text(file_path):

    doc = Document(file_path)

    text = ""

    # Extract normal paragraphs
    for para in doc.paragraphs:
        text += para.text + "\n"

    # Extract tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text += cell.text + "\n"

    return text


# Process individual resume
async def process_resume(file, job_description, job_skills):

    filename = file.filename

    # Validate filename
    if not filename:
        raise HTTPException(status_code=400, detail="Filename is missing")

    # Validate extension
    #- [0] → Filename without extension. - [1] → File extension.
    extension = os.path.splitext(filename)[1].lower()

    if extension not in (".pdf", ".docx"):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")

    # Read uploaded file
    contents = await file.read(MAX_FILE_SIZE + 1)
    if not contents:
        raise HTTPException(
        status_code=400,
        detail="Uploaded file is empty"
    )

    # Validate file size
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File size must be 5 MB or less")

    logger.info("Received %s file of %d bytes", extension, len(contents))

    # Validate actual file format
    validate_file(contents, extension)

    # Create uploads directory
    os.makedirs("uploads", exist_ok=True)

    # Generate unique filename
    file_path = os.path.join("uploads", f"{uuid.uuid4().hex}{extension}")

    try:
        # Save uploaded file
        with open(file_path, "wb") as f:
            f.write(contents)

        # Choose the extractor for this file type
        extract = extract_pdf_text if extension == ".pdf" else extract_docx_text

        try:
            extracted_text = await run_in_threadpool(extract, file_path)

        except Exception:
            raise HTTPException(status_code=400, detail="Could not read the file. It may be corrupted.")

        # Clean extracted text
        cleaned_text = clean_resume_text(extracted_text)

        # Check empty resume
        if not cleaned_text:
            raise HTTPException(status_code=422, detail="No text found in the resume")

        # Analyze resume using LLM
        logger.info("Sending %d characters to the LLM", len(cleaned_text))

        analysis = await run_in_threadpool(
            analyze_resume,
            cleaned_text,
            job_description,
            job_skills
        )

        return {
            "filename": filename,
            "analysis": analysis.model_dump()
        }

    finally:

        # Delete temporary uploaded file
        if os.path.exists(file_path):
            os.remove(file_path)


# Upload and analyze single or multiple resumes
@app.post(
    "/resume/upload",
    response_model=SingleResumeResponse | BulkResumeResponse
)
async def upload_resume(
    files: list[UploadFile] = File(...),  # UploadFile represents uploaded files; File(...) tells FastAPI to receive files as multipart/form-data
    job_description: str = Form(...)     # Receives job description as form data
):

    # Validate job description
    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty")
     
    # Check whether at least one resume was uploaded
    if not files:
        raise HTTPException(
        status_code=400,
        detail="At least one resume must be uploaded"
    )

    # Validate number of resumes
    if len(files) > MAX_RESUMES:
        raise HTTPException(status_code=400, detail=f"Maximum {MAX_RESUMES} resumes allowed")
    

    # Read the job skills once for all resumes
    try:
        job_skills = await run_in_threadpool(extract_job_skills, job_description)

    except Exception as e:
        logger.error("Job description analysis failed: %s", type(e).__name__)
        raise HTTPException(status_code=502, detail="Could not analyze the job description")

    results = []

    # Resumes that could not be processed
    failed = []

    # Process every uploaded resume
    for file in files:

        try:
            results.append(await process_resume(file, job_description, job_skills))

        except HTTPException as e:

            logger.warning("Resume rejected: %s", e.detail)

            # For a single resume, return the error directly
            if len(files) == 1:
                raise

            failed.append({"filename": file.filename, "reason": e.detail})

        except Exception as e:

            # Log only the error type, details may contain resume data
            logger.error("Resume processing failed: %s", type(e).__name__)

            if len(files) == 1:
                raise HTTPException(status_code=502, detail="Resume analysis failed")

            failed.append({"filename": file.filename, "reason": "Resume analysis failed"})

        finally:

            # Close individual uploaded file
            await file.close()

    # SINGLE RESUME MODE
    if len(files) == 1:

        return {
            "mode": "single_analysis",
            "message": "Resume analyzed successfully",
            "filename": results[0]["filename"],
            "analysis": results[0]["analysis"]
        }

    # BULK RESUME SCREENING

    # Sort candidates by match score
    results.sort(key=lambda x: x["analysis"]["match_score"] or 0,reverse=True)

    return {
        "mode": "bulk_screening",
        "message": "Resume screening completed",
        "total_resumes": len(files),
        "analyzed_count": len(results),
        "shortlisted_count": len(results[:3]),
        "shortlisted_candidates": [
            {"rank": index + 1, **candidate}
            for index, candidate in enumerate(results[:3])
        ],
        # Everyone else, so a person can review them too
        "other_candidates": results[3:],
        "failed_resumes": failed
    }


