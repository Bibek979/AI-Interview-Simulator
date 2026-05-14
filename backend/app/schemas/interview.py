from datetime import datetime

from pydantic import BaseModel, Field


class StartAssessmentRequest(BaseModel):
    topic: str = Field(min_length=1)


class StartAssessmentResponse(BaseModel):
    attempt_id: str
    questions: list[str]


class SubmitAnswerRequest(BaseModel):
    question_index: int = Field(ge=0)
    transcript: str = Field(min_length=1)


class SubmitAnswerResponse(BaseModel):
    message: str
    attempt_id: str
    question_index: int


class InterviewResultResponse(BaseModel):
    attempt_id: str
    topic: str
    score: int
    feedback: str
    strength: str
    improvement: str
    created_at: datetime