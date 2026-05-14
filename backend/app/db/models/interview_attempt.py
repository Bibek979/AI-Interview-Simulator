from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, JSON, String, Text

from app.db.models.user import Base


class InterviewAttemptModel(Base):
    __tablename__ = 'interview_attempts'

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_email = Column(String, index=True, nullable=False)
    topic = Column(String, nullable=False, default='General')
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    topics = Column(JSON, nullable=False)
    question = Column(Text, nullable=False)
    score = Column(Integer, nullable=True)
    result_summary = Column(Text, nullable=True)
    transcript_text = Column(Text, nullable=True)
    audio_base64 = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime(timezone=True), nullable=True)