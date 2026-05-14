from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint

from app.db.models.user import Base


class InterviewAnswerModel(Base):
    __tablename__ = 'interview_answers'
    __table_args__ = (
        UniqueConstraint('attempt_id', 'question_index', name='uq_interview_answers_attempt_index'),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    attempt_id = Column(String, ForeignKey('interview_attempts.id', ondelete='CASCADE'), nullable=False, index=True)
    question_index = Column(Integer, nullable=False)
    transcript = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
