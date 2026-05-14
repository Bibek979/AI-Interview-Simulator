from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint

from app.db.models.user import Base


class InterviewResultModel(Base):
    __tablename__ = 'interview_results'
    __table_args__ = (
        UniqueConstraint('attempt_id', name='uq_interview_results_attempt'),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    attempt_id = Column(String, ForeignKey('interview_attempts.id', ondelete='CASCADE'), nullable=False, index=True)
    score = Column(Integer, nullable=False)
    feedback = Column(Text, nullable=False)
    strength = Column(Text, nullable=False)
    improvement = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
