from typing import Protocol

from app.domain.entities.user import User


class AuthRepositoryPort(Protocol):
    async def create_user(
        self,
        *,
        full_name: str,
        username: str,
        email: str,
        password_hash: str,
    ) -> User | None:
        ...

    async def get_user_by_email(self, email: str) -> User | None:
        ...
