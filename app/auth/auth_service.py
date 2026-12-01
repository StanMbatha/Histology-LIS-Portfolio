"""
Authentication service. The UI calls ONLY this — never the password
helpers or UserRepository directly — so all login rules live in one
place.
"""

from dataclasses import dataclass
from typing import Optional

from app.auth.password import verify_password
from app.db.repositories.user_repo import UserRepository


@dataclass(frozen=True)
class AuthenticatedUser:
    """What a successful login produces. This becomes the session."""
    user_id: int
    username: str
    full_name: str
    role: str  # 'admin' or 'staff'


class AuthenticationError(Exception):
    """Raised for any login failure. Message is always safe to show the user."""
    pass


class AuthService:

    def __init__(self) -> None:
        self._users = UserRepository()

    def login(self, username: str, password: str) -> AuthenticatedUser:
        username = (username or "").strip().lower()
        password = password or ""

        if not username or not password:
            raise AuthenticationError("Please enter both a username and password.")

        record = self._users.get_by_username(username)

        # Deliberately identical error for "no such user" and "wrong password" —
        # never reveal which one it was, so the login form can't be used to
        # enumerate valid usernames.
        if record is None:
            raise AuthenticationError("Incorrect username or password.")

        if not record["is_active"]:
            raise AuthenticationError(
                "This account has been disabled. Contact your administrator."
            )

        if not verify_password(password, record["password_hash"]):
            raise AuthenticationError("Incorrect username or password.")

        return AuthenticatedUser(
            user_id=record["id"],
            username=record["username"],
            full_name=record["full_name"],
            role=record["role"],
        )