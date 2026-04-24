import uuid
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base


class PlatformSettings(Base):
    __tablename__ = "platform_settings"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    langfuse_public_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    langfuse_secret_key: Mapped[str | None] = mapped_column(String(500), nullable=True)  # Fernet encrypted
    langfuse_host: Mapped[str | None] = mapped_column(String(500), nullable=True)
    max_dataset_file_size_mb: Mapped[int] = mapped_column(Integer, nullable=False, default=100, server_default="100")
    max_concurrent_evaluations: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"), onupdate=text("now()"))
