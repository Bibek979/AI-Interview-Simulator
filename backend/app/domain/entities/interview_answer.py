from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class InterviewAnswer:
    id: str
    attempt_id: str
    question_index: int
    transcript: str
    created_at: datetime
