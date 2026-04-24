"""Fernet encryption utilities for API key storage at rest."""

import base64
import hashlib
from cryptography.fernet import Fernet
from app.config import get_settings


def get_fernet() -> Fernet:
    raw_key = get_settings().ENCRYPTION_KEY.encode()
    try:
        return Fernet(raw_key)
    except ValueError:
        derived_key = base64.urlsafe_b64encode(hashlib.sha256(raw_key).digest())
        return Fernet(derived_key)


def encrypt(plaintext: str) -> str:
    if not plaintext:
        return ""
    return get_fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    return get_fernet().decrypt(ciphertext.encode()).decode()
