from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class InterviewAttempt:
    id: str
    user_email: str
    topic: str
    created_at: datetime
    topics: list[str]
    question: str
    score: int | None
    result_summary: str | None
    transcript_text: str | None
    audio_base64: str | None
    started_at: datetime
    completed_at: datetime | None