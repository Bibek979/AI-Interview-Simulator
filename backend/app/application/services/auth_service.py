from app.application.exceptions import InvalidCredentialsError, UserAlreadyExistsError, UserCreationError
from app.domain.repositories.auth_repository import AuthRepositoryPort
from app.infrastructure.security.password_hasher import PasswordHasher
from app.infrastructure.security.token_service import TokenService


class AuthService:
    def __init__(
        self,
        auth_repository: AuthRepositoryPort,
        password_hasher: PasswordHasher,
        token_service: TokenService,
    ) -> None:
        self.auth_repository = auth_repository
        self.password_hasher = password_hasher
        self.token_service = token_service

    async def signup(
        self,
        *,
        full_name: str,
        username: str,
        email: str,
        password: str,
    ) -> dict[str, str]:
        existing_user = await self.auth_repository.get_user_by_email(email)
        if existing_user:
            raise UserAlreadyExistsError("A user with this email already exists")

        password_hash = self.password_hasher.hash_password(password)
        created_user = await self.auth_repository.create_user(
            full_name=full_name,
            username=username,
            email=email,
            password_hash=password_hash,
        )

        if not created_user:
            raise UserCreationError("Unable to create user")

        access_token = self.token_service.create_access_token(subject=created_user.email)
        return {
            "message": "Signup successful",
            "access_token": access_token,
            "token_type": "bearer",
        }

    async def login(self, *, email: str, password: str) -> dict[str, str]:
        user = await self.auth_repository.get_user_by_email(email)
        if not user:
            raise InvalidCredentialsError("Invalid email or password")

        is_valid = self.password_hasher.verify_password(password, user.password_hash)
        if not is_valid:
            raise InvalidCredentialsError("Invalid email or password")

        access_token = self.token_service.create_access_token(subject=user.email)
        return {
            "message": "Login successful",
            "access_token": access_token,
            "token_type": "bearer",
        }
