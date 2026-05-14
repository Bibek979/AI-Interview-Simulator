from dataclasses import dataclass


@dataclass(slots=True)
class User:
    id: str
    full_name: str
    username: str
    email: str
    password_hash: str
