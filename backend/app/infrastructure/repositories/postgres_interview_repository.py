from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.interview_answer import InterviewAnswerModel
from app.db.models.interview_attempt import InterviewAttemptModel
from app.db.models.interview_question import InterviewQuestionModel
from app.db.models.interview_result import InterviewResultModel
from app.domain.entities.interview_answer import InterviewAnswer
from app.domain.entities.interview_attempt import InterviewAttempt
from app.domain.entities.interview_question import InterviewQuestion
from app.domain.entities.interview_result import InterviewResult
from app.domain.repositories.interview_repository import InterviewRepositoryPort


class PostgresInterviewRepository(InterviewRepositoryPort):
    def __init__(self, db: AsyncSession):
        self.db = db

    def _to_entity(self, model: InterviewAttemptModel) -> InterviewAttempt:
        return InterviewAttempt(
            id=model.id,
            user_email=model.user_email,
            topic=model.topic,
            created_at=model.created_at,
            topics=list(model.topics or []),
            question=model.question,
            score=model.score,
            result_summary=model.result_summary,
            transcript_text=model.transcript_text,
            audio_base64=model.audio_base64,
            started_at=model.started_at,
            completed_at=model.completed_at,
        )

    @staticmethod
    def _to_question_entity(model: InterviewQuestionModel) -> InterviewQuestion:
        return InterviewQuestion(
            id=model.id,
            attempt_id=model.attempt_id,
            question_text=model.question_text,
            question_index=model.question_index,
        )

    @staticmethod
    def _to_answer_entity(model: InterviewAnswerModel) -> InterviewAnswer:
        return InterviewAnswer(
            id=model.id,
            attempt_id=model.attempt_id,
            question_index=model.question_index,
            transcript=model.transcript,
            created_at=model.created_at,
        )

    @staticmethod
    def _to_result_entity(model: InterviewResultModel) -> InterviewResult:
        return InterviewResult(
            id=model.id,
            attempt_id=model.attempt_id,
            score=model.score,
            feedback=model.feedback,
            strength=model.strength,
            improvement=model.improvement,
            created_at=model.created_at,
        )

    async def create_attempt(
        self,
        *,
        user_email: str,
        topic: str,
        created_at,
    ) -> InterviewAttempt:
        db_attempt = InterviewAttemptModel(
            user_email=user_email.strip().lower(),
            topic=topic,
            created_at=created_at,
            topics=[topic],
            question='',
            started_at=created_at,
        )

        self.db.add(db_attempt)
        await self.db.commit()
        await self.db.refresh(db_attempt)
        return self._to_entity(db_attempt)

    async def get_attempt_by_id(self, attempt_id: str) -> InterviewAttempt | None:
        result = await self.db.execute(select(InterviewAttemptModel).where(InterviewAttemptModel.id == attempt_id))
        attempt = result.scalar_one_or_none()
        if attempt is None:
            return None

        return self._to_entity(attempt)

    async def save_questions(
        self,
        *,
        attempt_id: str,
        questions: list[str],
    ) -> list[InterviewQuestion]:
        saved_items: list[InterviewQuestionModel] = []

        for index, question in enumerate(questions):
            db_question = InterviewQuestionModel(
                attempt_id=attempt_id,
                question_text=question,
                question_index=index,
            )
            self.db.add(db_question)
            saved_items.append(db_question)

        await self.db.commit()

        for item in saved_items:
            await self.db.refresh(item)

        return [self._to_question_entity(item) for item in saved_items]

    async def get_questions(self, attempt_id: str) -> list[InterviewQuestion]:
        result = await self.db.execute(
            select(InterviewQuestionModel)
            .where(InterviewQuestionModel.attempt_id == attempt_id)
            .order_by(InterviewQuestionModel.question_index.asc())
        )
        rows = result.scalars().all()
        return [self._to_question_entity(row) for row in rows]

    async def save_answer(
        self,
        *,
        attempt_id: str,
        question_index: int,
        transcript: str,
    ) -> InterviewAnswer:
        result = await self.db.execute(
            select(InterviewAnswerModel).where(
                InterviewAnswerModel.attempt_id == attempt_id,
                InterviewAnswerModel.question_index == question_index,
            )
        )
        existing = result.scalar_one_or_none()

        if existing is None:
            existing = InterviewAnswerModel(
                attempt_id=attempt_id,
                question_index=question_index,
                transcript=transcript,
            )
            self.db.add(existing)
        else:
            existing.transcript = transcript

        await self.db.commit()
        await self.db.refresh(existing)
        return self._to_answer_entity(existing)

    async def get_answers(self, attempt_id: str) -> list[InterviewAnswer]:
        result = await self.db.execute(
            select(InterviewAnswerModel)
            .where(InterviewAnswerModel.attempt_id == attempt_id)
            .order_by(InterviewAnswerModel.question_index.asc())
        )
        rows = result.scalars().all()
        return [self._to_answer_entity(row) for row in rows]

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
        result = await self.db.execute(
            select(InterviewResultModel).where(InterviewResultModel.attempt_id == attempt_id)
        )
        existing = result.scalar_one_or_none()

        if existing is None:
            existing = InterviewResultModel(
                attempt_id=attempt_id,
                score=score,
                feedback=feedback,
                strength=strength,
                improvement=improvement,
                created_at=created_at,
            )
            self.db.add(existing)
        else:
            existing.score = score
            existing.feedback = feedback
            existing.strength = strength
            existing.improvement = improvement
            existing.created_at = created_at

        attempt_result = await self.db.execute(
            select(InterviewAttemptModel).where(InterviewAttemptModel.id == attempt_id)
        )
        attempt = attempt_result.scalar_one_or_none()
        if attempt is not None:
            attempt.score = score
            attempt.result_summary = feedback
            attempt.completed_at = datetime.now(timezone.utc)

        await self.db.commit()
        await self.db.refresh(existing)
        return self._to_result_entity(existing)

    async def get_result(self, attempt_id: str) -> InterviewResult | None:
        result = await self.db.execute(
            select(InterviewResultModel).where(InterviewResultModel.attempt_id == attempt_id)
        )
        row = result.scalar_one_or_none()
        if row is None:
            return None

        return self._to_result_entity(row)