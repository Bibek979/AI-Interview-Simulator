import os

from dotenv import load_dotenv


load_dotenv()


class Settings:
    def __init__(self) -> None:
        def _get_bool(name: str, default: str) -> bool:
            return os.getenv(name, default).strip().lower() in {'1', 'true', 'yes', 'on'}

        self.app_name = "AI Interview Simulator Backend"
        self.app_version = "0.1.0"

        cors_origins = os.getenv("CORS_ALLOW_ORIGINS", "http://100.88.155.101:5173")
        self.cors_allow_origins = [origin.strip() for origin in cors_origins.split(",") if origin.strip()]
        self.cors_allow_credentials = _get_bool("CORS_ALLOW_CREDENTIALS", "true")
        self.cors_allow_methods = ["*"]
        self.cors_allow_headers = ["*"]

        self.jwt_secret_key = os.getenv("JWT_SECRET_KEY", "dev-secret-change-in-production")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_access_token_expire_minutes = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

        self.database_url = os.getenv(
            "DATABASE_URL",
        )

        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://local-server:11434")
        self.ollama_question_model = os.getenv("OLLAMA_QUESTION_MODEL", "interview-question-generator")
        self.ollama_evaluator_model = os.getenv("OLLAMA_EVALUATOR_MODEL", "interview-evaluator")
        self.interview_question_count = int(os.getenv("INTERVIEW_QUESTION_COUNT", "5"))

        self.whisper_model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
        self.whisper_compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

        self.whisper_interim_beam_size = int(os.getenv("WHISPER_INTERIM_BEAM_SIZE", "1"))
        self.whisper_interim_best_of = int(os.getenv("WHISPER_INTERIM_BEST_OF", "1"))
        self.whisper_interim_temperature = float(os.getenv("WHISPER_INTERIM_TEMPERATURE", "0.0"))
        self.whisper_interim_condition_on_previous_text = _get_bool(
            "WHISPER_INTERIM_CONDITION_ON_PREVIOUS_TEXT", "true"
        )
        self.whisper_interim_vad_filter = _get_bool("WHISPER_INTERIM_VAD_FILTER", "true") # This is modified to True to reduce junk output

        self.whisper_final_beam_size = int(os.getenv("WHISPER_FINAL_BEAM_SIZE", "5"))
        self.whisper_final_best_of = int(os.getenv("WHISPER_FINAL_BEST_OF", "5"))
        self.whisper_final_temperature = float(os.getenv("WHISPER_FINAL_TEMPERATURE", "0.0"))
        self.whisper_final_condition_on_previous_text = _get_bool(
            "WHISPER_FINAL_CONDITION_ON_PREVIOUS_TEXT", "false"
        )
        self.whisper_final_vad_filter = _get_bool("WHISPER_FINAL_VAD_FILTER", "true")

        self.transcription_min_buffer_bytes = int(os.getenv("TRANSCRIPTION_MIN_BUFFER_BYTES", "4096"))
        self.transcription_interim_every_n_chunks = int(
            os.getenv("TRANSCRIPTION_INTERIM_EVERY_N_CHUNKS", "3")
        )
        self.transcription_overlap_max_window_words = int(
            os.getenv("TRANSCRIPTION_OVERLAP_MAX_WINDOW_WORDS", "24")
        )
        self.transcription_dedup_max_phrase_words = int(
            os.getenv("TRANSCRIPTION_DEDUP_MAX_PHRASE_WORDS", "8")
        )
        self.transcription_dedup_repeat_run_min = int(
            os.getenv("TRANSCRIPTION_DEDUP_REPEAT_RUN_MIN", "3")
        )


settings = Settings()
