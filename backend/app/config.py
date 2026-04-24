from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+psycopg2://ipsa:ipsa@localhost:5432/ipsa_eval"

    # JWT
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Encryption (Fernet key for API key storage)
    ENCRYPTION_KEY: str = "PwRa3sa6IBNnVmR0jIdXpvSnIiYe46tcutr_Wi3U3bQ="

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "ipsa-eval"
    MINIO_SECURE: bool = False

    # App
    APP_NAME: str = "IPSA-Eval"
    APP_VERSION: str = "0.1.0.0"
    DEBUG: bool = True

    model_config = {"env_file": (".env", "../.env"), "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
