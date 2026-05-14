class AuthError(Exception):
    pass


class UserAlreadyExistsError(AuthError):
    pass


class InvalidCredentialsError(AuthError):
    pass


class UserCreationError(AuthError):
    pass


class AssessmentSessionNotFoundError(Exception):
    pass


class TranscriptionFailedError(Exception):
    pass
