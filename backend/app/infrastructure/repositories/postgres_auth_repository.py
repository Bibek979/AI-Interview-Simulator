from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import UserModel
from app.domain.entities.user import User
from app.domain.repositories.auth_repository import AuthRepositoryPort


class PostgresAuthRepository(AuthRepositoryPort):
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_email(self, email: str) -> User | None:
        result = await self.db.execute(select(UserModel).where(UserModel.email == email.strip().lower()))
        user = result.scalar_one_or_none()
        if not user:
            return None

        return User(
            id=user.id,
            full_name=user.full_name,
            username=user.username,
            email=user.email,
            password_hash=user.password_hash,
        )

    async def create_user(
        self,
        *,
        full_name: str,
        username: str,
        email: str,
        password_hash: str,
    ) -> User | None:
        db_user = UserModel(
            email=email.strip().lower(),
            username=username,
            password_hash=password_hash,
            full_name=full_name,
        )

        self.db.add(db_user)
        await self.db.commit()
        await self.db.refresh(db_user)

        return User(
            id=db_user.id,
            full_name=db_user.full_name,
            username=db_user.username,
            email=db_user.email,
            password_hash=db_user.password_hash,
        )
