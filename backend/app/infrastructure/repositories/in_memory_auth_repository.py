from uuid import uuid4

from app.domain.entities.user import User


class InMemoryAuthRepository:
    _users_by_email: dict[str, User] = {}

    async def create_user(
        self,
        *,
        full_name: str,
        username: str,
        email: str,
        password_hash: str,
    ) -> User | None:
        normalized_email = email.strip().lower()
        if normalized_email in self._users_by_email:
            return None

        user = User(
            id=str(uuid4()),
            full_name=full_name,
            username=username,
            email=normalized_email,
            password_hash=password_hash,
        )
        self._users_by_email[normalized_email] = user
        return user

    async def get_user_by_email(self, email: str) -> User | None:
        return self._users_by_email.get(email.strip().lower())
