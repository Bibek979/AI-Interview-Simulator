from __future__ import annotations

import uuid

from sqlalchemy import Column, ForeignKey, Integer, String, Text, UniqueConstraint

from app.db.models.user import Base


class InterviewQuestionModel(Base):
    __tablename__ = 'interview_questions'
    __table_args__ = (
        UniqueConstraint('attempt_id', 'question_index', name='uq_interview_questions_attempt_index'),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    attempt_id = Column(String, ForeignKey('interview_attempts.id', ondelete='CASCADE'), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    question_index = Column(Integer, nullable=False)
