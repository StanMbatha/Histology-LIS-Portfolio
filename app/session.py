"""
Holds the currently logged-in user for the lifetime of the running app.
Set exactly once, by main.py, immediately after a successful login.
Nothing else should ever assign to CURRENT_USER directly.
"""

from typing import Optional
from app.auth.auth_service import AuthenticatedUser

CURRENT_USER: Optional[AuthenticatedUser] = None


def set_current_user(user: AuthenticatedUser) -> None:
    global CURRENT_USER
    CURRENT_USER = user


def get_current_user() -> AuthenticatedUser:
    if CURRENT_USER is None:
        raise RuntimeError(
            "session.get_current_user() called before login completed. "
            "This means a screen was opened without going through the login flow."
        )
    return CURRENT_USER


def is_admin() -> bool:
    return CURRENT_USER is not None and CURRENT_USER.role == "admin"


def clear() -> None:
    """Used on logout, if/when that's added later."""
    global CURRENT_USER
    CURRENT_USER = None