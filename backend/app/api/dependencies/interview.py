from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.interview_service import InterviewService
from app.core.config import settings
from app.db.session import get_db
from app.infrastructure.llm.ollama_client import OllamaClient
from app.infrastructure.repositories.postgres_interview_repository import PostgresInterviewRepository


_ollama_client = OllamaClient(base_url=settings.ollama_base_url)


def get_interview_service(db: AsyncSession = Depends(get_db)) -> InterviewService:
    return InterviewService(
        interview_repository=PostgresInterviewRepository(db),
        ollama_client=_ollama_client,
        question_model=settings.ollama_question_model,
        evaluator_model=settings.ollama_evaluator_model,
        question_count=settings.interview_question_count,
    )