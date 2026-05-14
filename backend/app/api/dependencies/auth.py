from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.auth_service import AuthService
from app.core.config import settings
from app.db.session import get_db
from app.domain.repositories.auth_repository import AuthRepositoryPort
from app.infrastructure.repositories.postgres_auth_repository import PostgresAuthRepository
from app.infrastructure.security.password_hasher import PasswordHasher
from app.infrastructure.security.token_service import TokenService

_password_hasher = PasswordHasher()
_token_service = TokenService(
    secret_key=settings.jwt_secret_key,
    algorithm=settings.jwt_algorithm,
    access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
)


def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    repo = PostgresAuthRepository(db)
    return AuthService(
        auth_repository=repo,
        password_hasher=_password_hasher,
        token_service=_token_service,
    )


def get_auth_repository(db: AsyncSession = Depends(get_db)) -> AuthRepositoryPort:
    return PostgresAuthRepository(db)


def get_token_service() -> TokenService:
    return _token_service
