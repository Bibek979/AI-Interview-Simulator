from dataclasses import dataclass


@dataclass(slots=True)
class InterviewQuestion:
    id: str
    attempt_id: str
    question_text: str
    question_index: int
