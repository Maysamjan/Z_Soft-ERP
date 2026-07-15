"""Secure password hashing using bcrypt.

Passwords are never stored in plain text. bcrypt automatically salts each hash
and embeds the cost factor, so ``verify_password`` needs only the stored hash.
"""

from __future__ import annotations

import bcrypt

# bcrypt operates on the first 72 bytes of the password; longer inputs are
# truncated. We pre-hash nothing but guard the byte length to be explicit.
_BCRYPT_ROUNDS = 12
_MAX_BCRYPT_BYTES = 72


def _to_bytes(password: str) -> bytes:
    data = password.encode("utf-8")
    return data[:_MAX_BCRYPT_BYTES]


def hash_password(password: str) -> str:
    """Return a bcrypt hash string for ``password``."""
    if not password:
        raise ValueError("password must not be empty")
    salt = bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    return bcrypt.hashpw(_to_bytes(password), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Constant-time verification of ``password`` against ``password_hash``."""
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(_to_bytes(password), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """True if the stored hash uses a weaker cost than the current setting."""
    try:
        cost = int(password_hash.split("$")[2])
    except (IndexError, ValueError):
        return True
    return cost < _BCRYPT_ROUNDS
