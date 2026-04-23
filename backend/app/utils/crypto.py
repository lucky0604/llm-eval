"""Fernet encryption utilities for API key storage at rest."""

from cryptography.fernet import Fernet
from app.config import get_settings


def get_fernet() -> Fernet:
    return Fernet(get_settings().ENCRYPTION_KEY.encode())


def encrypt(plaintext: str) -> str:
    if not plaintext:
        return ""
    return get_fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    return get_fernet().decrypt(ciphertext.encode()).decode()
