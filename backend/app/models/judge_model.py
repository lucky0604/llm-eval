import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, text
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base


class JudgeModel(Base):
    __tablename__ = "judge_models"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key: Mapped[str | None] = mapped_column(String(500), nullable=True)  # Fernet encrypted
    provider_type: Mapped[str] = mapped_column(String(30), nullable=False, default="openai_compatible", server_default="openai_compatible")
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default="0")
    max_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=1024, server_default="1024")
    timeout: Mapped[int] = mapped_column(Integer, nullable=False, default=60, server_default="60")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active", server_default="active")
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
