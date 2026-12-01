"""
Password hashing helpers using bcrypt.
This is the only place in the app that touches bcrypt directly.
"""

import bcrypt


def hash_password(plain_password: str) -> str:
    """
    Hashes a plaintext password for storage. bcrypt generates its own
    random salt internally — never store or manage salts separately.
    """
    hashed_bytes = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed_bytes.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """
    Checks a plaintext password against a stored bcrypt hash.
    Returns False (never raises) on malformed hashes, so a corrupted
    row can't crash the login flow.
    """
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False