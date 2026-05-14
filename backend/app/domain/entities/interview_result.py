from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class InterviewResult:
    id: str
    attempt_id: str
    score: int
    feedback: str
    strength: str
    improvement: str
    created_at: datetime
