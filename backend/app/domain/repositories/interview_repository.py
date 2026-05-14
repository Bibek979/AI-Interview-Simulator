from typing import Protocol

from app.domain.entities.interview_answer import InterviewAnswer
from app.domain.entities.interview_attempt import InterviewAttempt
from app.domain.entities.interview_question import InterviewQuestion
from app.domain.entities.interview_result import InterviewResult


class InterviewRepositoryPort(Protocol):
    async def create_attempt(
        self,
        *,
        user_email: str,
        topic: str,
        created_at,
    ) -> InterviewAttempt:
        ...

    async def get_attempt_by_id(self, attempt_id: str) -> InterviewAttempt | None:
        ...

    async def save_questions(
        self,
        *,
        attempt_id: str,
        questions: list[str],
    ) -> list[InterviewQuestion]:
        ...

    async def get_questions(self, attempt_id: str) -> list[InterviewQuestion]:
        ...

    async def save_answer(
        self,
        *,
        attempt_id: str,
        question_index: int,
        transcript: str,
    ) -> InterviewAnswer:
        ...

    async def get_answers(self, attempt_id: str) -> list[InterviewAnswer]:
        ...

    async def upsert_result(
        self,
        *,
        attempt_id: str,
        score: int,
        feedback: str,
        strength: str,
        improvement: str,
        created_at,
    ) -> InterviewResult:
        ...

    async def get_result(self, attempt_id: str) -> InterviewResult | None:
        ...