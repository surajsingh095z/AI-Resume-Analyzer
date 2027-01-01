from pydantic import BaseModel
from llm_ import ResumeAnalysis

# Represents one analyzed candidate
class CandidateResult(BaseModel):
    filename: str
    analysis: ResumeAnalysis

# Represents a shortlisted candidate with ranking
class RankedCandidateResult(BaseModel):
    rank: int
    filename: str
    analysis: ResumeAnalysis


# Response for single resume analysis
class SingleResumeResponse(BaseModel):
    mode: str
    message: str
    filename: str
    analysis: ResumeAnalysis


# Response for bulk resume screening
class BulkResumeResponse(BaseModel):
    mode: str
    message: str
    total_resumes: int
    analyzed_count: int
    shortlisted_count: int
    shortlisted_candidates: list[RankedCandidateResult]
    other_candidates: list[CandidateResult]
    failed_resumes: list[dict]