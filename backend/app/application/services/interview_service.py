from __future__ import annotations

import json
from datetime import datetime, timezone

from app.application.exceptions import AssessmentSessionNotFoundError
from app.infrastructure.llm.ollama_client import OllamaClient
from app.domain.repositories.interview_repository import InterviewRepositoryPort


class InterviewService:
    def __init__(
        self,
        interview_repository: InterviewRepositoryPort,
        ollama_client: OllamaClient,
        question_model: str,
        evaluator_model: str,
        question_count: int,
    ) -> None:
        self.interview_repository = interview_repository
        self.ollama_client = ollama_client
        self.question_model = question_model
        self.evaluator_model = evaluator_model
        self.question_count = max(1, question_count)
        self.max_json_retries = 3

    @staticmethod
    def _normalize_topic(topic: str) -> str:
        value = topic.strip()
        if not value:
            raise ValueError('A topic is required')

        return value

    @staticmethod
    def _extract_json_dict(raw: str) -> dict[str, object] | None:
        text = raw.strip()

        if text.startswith('```'):
            lines = text.splitlines()
            if len(lines) >= 3 and lines[-1].strip() == '```':
                text = '\n'.join(lines[1:-1]).strip()

        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

        start = text.find('{')
        end = text.rfind('}')
        if start >= 0 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                return None

        return None

    def _validate_questions_payload(self, payload: dict[str, object]) -> list[str] | None:
        questions = payload.get('questions')
        if not isinstance(questions, list):
            return None

        cleaned: list[str] = []
        for item in questions:
            if not isinstance(item, str):
                return None
            value = item.strip()
            if not value:
                return None
            cleaned.append(value)

        if len(cleaned) != self.question_count:
            return None

        return cleaned

    @staticmethod
    def _single_line(value: str) -> bool:
        return '\n' not in value and '\r' not in value and bool(value.strip())

    @staticmethod
    def _line_count(value: str) -> int:
        return len([line for line in value.splitlines() if line.strip()])

    def _validate_evaluator_payload(self, payload: dict[str, object]) -> dict[str, object] | None:
        score_value = payload.get('score')
        feedback_value = payload.get('feedback')
        strength_value = payload.get('strength')
        improvement_value = payload.get('improvement')

        if not isinstance(score_value, int):
            return None
        if score_value < 0 or score_value > 10:
            return None

        if not isinstance(feedback_value, str):
            return None
        feedback = feedback_value.strip()
        if not feedback:
            return None
        feedback_lines = self._line_count(feedback)
        if feedback_lines < 2 or feedback_lines > 3:
            return None

        if not isinstance(strength_value, str):
            return None
        strength = strength_value.strip()
        if not self._single_line(strength):
            return None

        if not isinstance(improvement_value, str):
            return None
        improvement = improvement_value.strip()
        if not self._single_line(improvement):
            return None

        return {
            'score': score_value,
            'feedback': feedback,
            'strength': strength,
            'improvement': improvement,
        }

    async def _generate_questions(self, topic: str) -> list[str]:
        prompt = (
            f'Generate exactly {self.question_count} interview questions for topic: {topic}.\n'
            'Return ONLY valid JSON, without markdown, in exactly this format:\n'
            '{"questions": ["Q1", "Q2", "Q3", "Q4", "Q5"]}'
        )

        for _ in range(self.max_json_retries):
            raw = await self.ollama_client.generate(model=self.question_model, prompt=prompt)
            parsed = self._extract_json_dict(raw)
            if parsed is None:
                continue

            validated = self._validate_questions_payload(parsed)
            if validated is not None:
                return validated

        raise RuntimeError('Question generator did not return valid JSON format after retries')

    async def _evaluate_answers(
        self,
        *,
        topic: str,
        questions: list[str],
        answers: list[str],
    ) -> tuple[int, str, str, str]:
        qa_lines: list[str] = []
        for index, question in enumerate(questions):
            answer = answers[index] if index < len(answers) else ''
            qa_lines.append(f'Q{index + 1}: {question}\nA{index + 1}: {answer}')

        prompt = (
            'Evaluate the following interview attempt and return ONLY valid JSON without markdown.\n'
            'The response must exactly match this schema:\n'
            '{"score": number (0-10), "feedback": "2-3 lines", "strength": "1 line", "improvement": "1 line"}\n\n'
            f'Topic: {topic}\n\n'
            + '\n\n'.join(qa_lines)
        )

        for _ in range(self.max_json_retries):
            raw = await self.ollama_client.generate(model=self.evaluator_model, prompt=prompt)
            parsed = self._extract_json_dict(raw)
            if parsed is None:
                continue

            validated = self._validate_evaluator_payload(parsed)
            if validated is not None:
                return (
                    int(validated['score']),
                    str(validated['feedback']),
                    str(validated['strength']),
                    str(validated['improvement']),
                )

        raise RuntimeError('Interview evaluator did not return valid JSON format after retries')

    async def start_assessment(self, *, user_email: str, topic: str) -> dict[str, object]:
        normalized_topic = self._normalize_topic(topic)
        created_at = datetime.now(timezone.utc)

        attempt = await self.interview_repository.create_attempt(
            user_email=user_email,
            topic=normalized_topic,
            created_at=created_at,
        )

        questions = await self._generate_questions(normalized_topic)
        await self.interview_repository.save_questions(attempt_id=attempt.id, questions=questions)

        return {
            'attempt_id': attempt.id,
            'questions': questions,
        }

    async def submit_answer(
        self,
        *,
        user_email: str,
        attempt_id: str,
        question_index: int,
        transcript: str,
    ) -> dict[str, object]:
        attempt = await self.interview_repository.get_attempt_by_id(attempt_id)
        if attempt is None:
            raise AssessmentSessionNotFoundError('Assessment session not found')

        if attempt.user_email != user_email.strip().lower():
            raise AssessmentSessionNotFoundError('Assessment session not found')

        questions = await self.interview_repository.get_questions(attempt_id)
        if question_index < 0 or question_index >= len(questions):
            raise ValueError('Invalid question index')

        text = transcript.strip()
        if not text:
            raise ValueError('Transcript is required')

        await self.interview_repository.save_answer(
            attempt_id=attempt_id,
            question_index=question_index,
            transcript=text,
        )

        return {
            'attempt_id': attempt_id,
            'question_index': question_index,
            'message': 'Answer saved',
        }

    async def get_result(
        self,
        *,
        user_email: str,
        attempt_id: str,
    ) -> dict[str, object]:
        attempt = await self.interview_repository.get_attempt_by_id(attempt_id)
        if attempt is None:
            raise AssessmentSessionNotFoundError('Assessment session not found')

        if attempt.user_email != user_email.strip().lower():
            raise AssessmentSessionNotFoundError('Assessment session not found')

        existing_result = await self.interview_repository.get_result(attempt_id)
        if existing_result is not None:
            return {
                'attempt_id': attempt_id,
                'topic': attempt.topic,
                'score': existing_result.score,
                'feedback': existing_result.feedback,
                'strength': existing_result.strength,
                'improvement': existing_result.improvement,
                'created_at': existing_result.created_at,
            }

        questions = await self.interview_repository.get_questions(attempt_id)
        if not questions:
            raise ValueError('No generated questions found for this interview')

        answers = await self.interview_repository.get_answers(attempt_id)
        answer_map = {item.question_index: item.transcript for item in answers}
        ordered_answers = [answer_map.get(question.question_index, '') for question in questions]

        if not all(answer.strip() for answer in ordered_answers):
            raise ValueError('All questions must be answered before requesting result')

        score, feedback, strength, improvement = await self._evaluate_answers(
            topic=attempt.topic,
            questions=[item.question_text for item in questions],
            answers=ordered_answers,
        )

        created_at = datetime.now(timezone.utc)
        result = await self.interview_repository.upsert_result(
            attempt_id=attempt_id,
            score=score,
            feedback=feedback,
            strength=strength,
            improvement=improvement,
            created_at=created_at,
        )

        return {
            'attempt_id': attempt_id,
            'topic': attempt.topic,
            'score': result.score,
            'feedback': result.feedback,
            'strength': result.strength,
            'improvement': result.improvement,
            'created_at': result.created_at,
        }