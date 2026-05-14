from __future__ import annotations

import importlib
import os
import tempfile
from typing import Any


class WhisperTranscriptionService:
    def __init__(
        self,
        *,
        model_size: str = 'base',
        compute_type: str = 'int8',
        interim_decode_options: dict[str, Any] | None = None,
        final_decode_options: dict[str, Any] | None = None,
    ) -> None:
        self.model_size = model_size
        self.compute_type = compute_type
        self._model = None
        self.interim_decode_options: dict[str, Any] = {
            'beam_size': 1,
            'best_of': 1,
            'temperature': 0.0,
            'condition_on_previous_text': True,
            'vad_filter': False,
        }
        self.final_decode_options: dict[str, Any] = {
            'beam_size': 5,
            'best_of': 5,
            'temperature': 0.0,
            'condition_on_previous_text': False,
            'vad_filter': True,
        }

        if interim_decode_options:
            self.interim_decode_options.update(interim_decode_options)
        if final_decode_options:
            self.final_decode_options.update(final_decode_options)

    def _get_model(self):
        try:
            whisper_module = importlib.import_module('faster_whisper')
            whisper_model_class = getattr(whisper_module, 'WhisperModel')
        except ModuleNotFoundError as exc:  # pragma: no cover - optional at runtime
            if exc.name == 'faster_whisper':
                raise RuntimeError('faster-whisper is not installed') from exc
            raise RuntimeError(
                f"faster-whisper import failed due to missing dependency: {exc.name}"
            ) from exc
        except Exception as exc:  # pragma: no cover - optional at runtime
            raise RuntimeError(f'faster-whisper import failed: {type(exc).__name__}: {exc}') from exc

        if self._model is None:
            self._model = whisper_model_class(self.model_size, compute_type=self.compute_type)

        return self._model

    def _transcribe_with_options(self, audio_bytes: bytes, **decode_options: Any) -> str:
        if not audio_bytes:
            return ''

        model = self._get_model()

        temp_path = ''
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as handle:
                handle.write(audio_bytes)
                temp_path = handle.name

            try:
                segments, _ = model.transcribe(temp_path, **decode_options)
            except Exception as exc:
                raise RuntimeError(
                    'Unable to decode audio payload. Send a complete, valid WebM audio blob.'
                ) from exc
            transcript = ' '.join(segment.text.strip() for segment in segments if segment.text)
            return transcript.strip()
        finally:
            if temp_path and os.path.exists(temp_path):
                os.unlink(temp_path)

    def transcribe_interim_bytes(self, audio_bytes: bytes) -> str:
        return self._transcribe_with_options(audio_bytes, **self.interim_decode_options)

    def transcribe_final_bytes(self, audio_bytes: bytes) -> str:
        return self._transcribe_with_options(audio_bytes, **self.final_decode_options)

    def transcribe_bytes(self, audio_bytes: bytes) -> str:
        return self.transcribe_final_bytes(audio_bytes)
