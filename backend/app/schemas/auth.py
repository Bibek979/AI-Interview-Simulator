from pydantic import AliasChoices, BaseModel, Field


class SignupRequest(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=100,
        validation_alias=AliasChoices("full_name", "fullName"),
    )
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class AuthResponse(BaseModel):
    message: str
    access_token: str | None = None
    token_type: str | None = None


class CurrentUserResponse(BaseModel):
    email: str
    username: str
    full_name: str
