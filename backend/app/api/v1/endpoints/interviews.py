import json
import re

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.dependencies.auth import get_auth_repository, get_token_service
from app.api.dependencies.interview import get_interview_service
from app.application.exceptions import AssessmentSessionNotFoundError
from app.application.services.interview_service import InterviewService
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.domain.repositories.auth_repository import AuthRepositoryPort
from app.infrastructure.repositories.postgres_auth_repository import PostgresAuthRepository
from app.infrastructure.transcription.whisper_service import WhisperTranscriptionService
from app.infrastructure.security.token_service import TokenService
from app.schemas.interview import (
    InterviewResultResponse,
    StartAssessmentRequest,
    StartAssessmentResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)

router = APIRouter()
bearer_scheme = HTTPBearer(auto_error=False)
whisper_service = WhisperTranscriptionService(
    model_size=settings.whisper_model_size,
    compute_type=settings.whisper_compute_type,
    interim_decode_options={
        'beam_size': settings.whisper_interim_beam_size,
        'best_of': settings.whisper_interim_best_of,
        'temperature': settings.whisper_interim_temperature,
        'condition_on_previous_text': settings.whisper_interim_condition_on_previous_text,
        'vad_filter': settings.whisper_interim_vad_filter,
    },
    final_decode_options={
        'beam_size': settings.whisper_final_beam_size,
        'best_of': settings.whisper_final_best_of,
        'temperature': settings.whisper_final_temperature,
        'condition_on_previous_text': settings.whisper_final_condition_on_previous_text,
        'vad_filter': settings.whisper_final_vad_filter,
    },
)


def _tokenize_words(text: str) -> list[str]:
    return text.strip().split()


def _normalize_token(token: str) -> str:
    return re.sub(r"[^a-zA-Z0-9']+", '', token).lower()


def _compute_overlap_delta(previous_text: str, current_text: str, max_window: int) -> str:
    previous_tokens = _tokenize_words(previous_text)
    current_tokens = _tokenize_words(current_text)

    if not current_tokens:
        return ''

    if not previous_tokens:
        return ' '.join(current_tokens)

    prev_norm = [_normalize_token(token) for token in previous_tokens]
    curr_norm = [_normalize_token(token) for token in current_tokens]
    max_overlap = min(len(previous_tokens), len(current_tokens), max_window)

    for overlap in range(max_overlap, 0, -1):
        prev_suffix = prev_norm[-overlap:]
        curr_prefix = curr_norm[:overlap]
        if prev_suffix == curr_prefix and all(prev_suffix):
            return ' '.join(current_tokens[overlap:]).strip()

    return ' '.join(current_tokens)


def _collapse_repeated_phrases(text: str, max_phrase_words: int, repeat_run_min: int) -> str:
    tokens = _tokenize_words(text)
    if len(tokens) < 2:
        return text.strip()

    normalized = [_normalize_token(token) for token in tokens]
    cleaned: list[str] = []
    index = 0

    while index < len(tokens):
        current_norm = normalized[index]

        if current_norm:
            run_end = index + 1
            while run_end < len(tokens) and normalized[run_end] == current_norm and normalized[run_end]:
                run_end += 1
            if run_end - index >= repeat_run_min:
                cleaned.append(tokens[index])
                index = run_end
                continue

        collapsed = False
        max_size = min(max_phrase_words, (len(tokens) - index) // 2)
        for size in range(max_size, 1, -1):
            left = normalized[index : index + size]
            right = normalized[index + size : index + (2 * size)]
            if left == right and all(left):
                cleaned.extend(tokens[index : index + size])
                index += 2 * size
                collapsed = True
                break

        if collapsed:
            continue

        cleaned.append(tokens[index])
        index += 1

    return ' '.join(cleaned).strip()


async def _resolve_user_email(
    credentials: HTTPAuthorizationCredentials | None,
    token_service: TokenService,
    auth_repository: AuthRepositoryPort,
) -> str:
    if credentials is None or credentials.scheme.lower() != 'bearer':
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Missing or invalid authorization header',
        )

    try:
        payload = token_service.decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    subject = payload.get('sub')
    if not isinstance(subject, str) or not subject:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token subject')

    user = await auth_repository.get_user_by_email(subject)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')

    return user.email


async def _resolve_user_email_from_token(
    token: str,
    token_service: TokenService,
    auth_repository: AuthRepositoryPort,
) -> str:
    try:
        payload = token_service.decode_access_token(token)
    except ValueError as exc:
        raise RuntimeError(str(exc)) from exc

    subject = payload.get('sub')
    if not isinstance(subject, str) or not subject:
        raise RuntimeError('Invalid token subject')

    user = await auth_repository.get_user_by_email(subject)
    if user is None:
        raise RuntimeError('User not found')

    return user.email


async def _resolve_websocket_user(ws: WebSocket) -> str:
    token = ws.query_params.get('token', '').strip()
    if not token:
        raise RuntimeError('Missing authentication token')

    token_service = TokenService(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
    )

    async with AsyncSessionLocal() as session:
        auth_repository = PostgresAuthRepository(session)
        return await _resolve_user_email_from_token(token, token_service, auth_repository)


@router.post('/start', response_model=StartAssessmentResponse)
async def start_assessment(
    payload: StartAssessmentRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    token_service: TokenService = Depends(get_token_service),
    auth_repository: AuthRepositoryPort = Depends(get_auth_repository),
    interview_service: InterviewService = Depends(get_interview_service),
) -> StartAssessmentResponse:
    try:
        user_email = await _resolve_user_email(credentials, token_service, auth_repository)
        result = await interview_service.start_assessment(user_email=user_email, topic=payload.topic)
        return StartAssessmentResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post('/{attempt_id}/answer', response_model=SubmitAnswerResponse)
async def submit_answer(
    attempt_id: str,
    payload: SubmitAnswerRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    token_service: TokenService = Depends(get_token_service),
    auth_repository: AuthRepositoryPort = Depends(get_auth_repository),
    interview_service: InterviewService = Depends(get_interview_service),
) -> SubmitAnswerResponse:
    user_email = await _resolve_user_email(credentials, token_service, auth_repository)

    try:
        result = await interview_service.submit_answer(
            user_email=user_email,
            attempt_id=attempt_id,
            question_index=payload.question_index,
            transcript=payload.transcript,
        )
        return SubmitAnswerResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AssessmentSessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get('/{attempt_id}/result', response_model=InterviewResultResponse)
async def get_interview_result(
    attempt_id: str,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    token_service: TokenService = Depends(get_token_service),
    auth_repository: AuthRepositoryPort = Depends(get_auth_repository),
    interview_service: InterviewService = Depends(get_interview_service),
) -> InterviewResultResponse:
    user_email = await _resolve_user_email(credentials, token_service, auth_repository)

    try:
        result = await interview_service.get_result(user_email=user_email, attempt_id=attempt_id)
        return InterviewResultResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AssessmentSessionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.websocket('/ws/transcribe')
async def websocket_transcribe(ws: WebSocket) -> None:
    try:
        await _resolve_websocket_user(ws)
    except RuntimeError:
        await ws.close(code=4401)
        return

    await ws.accept()

    # WebM chunks are often not independently decodable. Keep an aggregate buffer,
    # run periodic interim transcription on the full buffer, then finalize on command.
    audio_buffer = bytearray()
    last_sent_text = ''
    chunk_counter = 0
    min_buffer_bytes = max(1, settings.transcription_min_buffer_bytes)
    interim_every_n_chunks = max(1, settings.transcription_interim_every_n_chunks)
    overlap_max_window_words = max(1, settings.transcription_overlap_max_window_words)
    dedup_max_phrase_words = max(2, settings.transcription_dedup_max_phrase_words)
    dedup_repeat_run_min = max(2, settings.transcription_dedup_repeat_run_min)

    try:
        while True:
            message = await ws.receive()

            if message.get('type') == 'websocket.disconnect':
                return

            message_bytes = message.get('bytes')
            if message_bytes is not None:
                if not message_bytes:
                    continue

                audio_buffer.extend(message_bytes)
                chunk_counter += 1

                # Only attempt interim decode once enough bytes accumulate and at a throttle cadence.
                if len(audio_buffer) < min_buffer_bytes or (chunk_counter % interim_every_n_chunks != 0):
                    continue

                try:
                    text = whisper_service.transcribe_interim_bytes(bytes(audio_buffer))
                except RuntimeError as exc:
                    # Early/intermediate decode attempts may fail until a valid segment boundary appears.
                    if 'Unable to decode audio payload' in str(exc):
                        continue
                    await ws.send_json({'error': str(exc)})
                    continue
                except Exception:
                    await ws.send_json({'error': 'Unexpected transcription error'})
                    continue

                if text == last_sent_text:
                    continue

                delta = _compute_overlap_delta(
                    last_sent_text,
                    text,
                    max_window=overlap_max_window_words,
                )

                last_sent_text = text
                await ws.send_json({'text': text, 'delta': delta, 'is_final': False})
                continue

            message_text = message.get('text')
            if message_text is None:
                continue

            try:
                payload = json.loads(message_text)
            except json.JSONDecodeError:
                await ws.send_json({'error': 'Invalid control message JSON'})
                continue

            event = str(payload.get('event', '')).strip().lower()

            if event in {'ping'}:
                await ws.send_json({'event': 'pong'})
                continue

            if event in {'reset'}:
                audio_buffer.clear()
                last_sent_text = ''
                chunk_counter = 0
                await ws.send_json({'event': 'reset-ack'})
                continue

            if event in {'end', 'finalize', 'stop'}:
                if not audio_buffer:
                    await ws.send_json({'text': '', 'delta': '', 'is_final': True})
                    continue

                try:
                    final_text = whisper_service.transcribe_final_bytes(bytes(audio_buffer))
                except RuntimeError as exc:
                    await ws.send_json({'error': str(exc)})
                    continue
                except Exception:
                    await ws.send_json({'error': 'Unexpected transcription error'})
                    continue

                cleaned_final_text = _collapse_repeated_phrases(
                    final_text,
                    max_phrase_words=dedup_max_phrase_words,
                    repeat_run_min=dedup_repeat_run_min,
                )
                delta = _compute_overlap_delta(
                    last_sent_text,
                    cleaned_final_text,
                    max_window=overlap_max_window_words,
                )

                last_sent_text = cleaned_final_text
                await ws.send_json({'text': cleaned_final_text, 'delta': delta, 'is_final': True})
                continue

            await ws.send_json({'error': 'Unsupported control event'})
    except WebSocketDisconnect:
        return