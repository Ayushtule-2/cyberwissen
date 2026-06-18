"""Symmetric encryption for sensitive PII at rest.

A Fernet key is derived deterministically from ``SECRET_KEY`` so that encrypted
columns remain readable across restarts without storing a separate key. In a
real deployment the key would live in a KMS / secrets manager; deriving it here
keeps the prototype self-contained while still encrypting identity data at rest.
"""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _derive_key(secret: str) -> bytes:
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


_fernet = Fernet(_derive_key(settings.SECRET_KEY))


def encrypt(plaintext: str) -> str:
    """Encrypt a string, returning a URL-safe token suitable for DB storage."""
    return _fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(token: str) -> str:
    """Decrypt a token produced by :func:`encrypt`."""
    try:
        return _fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:  # pragma: no cover - defensive
        raise ValueError("Failed to decrypt ciphertext") from exc


def mask_document(document_number: str) -> str:
    """Return a masked representation safe to log or return in responses."""
    cleaned = document_number.strip()
    if len(cleaned) <= 4:
        return "*" * len(cleaned)
    return f"{'*' * (len(cleaned) - 4)}{cleaned[-4:]}"
