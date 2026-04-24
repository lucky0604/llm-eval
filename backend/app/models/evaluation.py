import uuid
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base


class EvaluationConfig(Base):
    __tablename__ = "eval_configs"
    __table_args__ = (
        Index("ix_eval_configs_tenant_project", "tenant_id", "project_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("model_endpoints.id"), nullable=False)
    metrics: Mapped[list] = mapped_column(JSONB, nullable=False)  # ["faithfulness", "answer_relevancy"]
    metric_thresholds: Mapped[dict] = mapped_column(JSONB, nullable=False)  # {"faithfulness": 0.7}
    judge_model_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("judge_models.id"), nullable=False)
    concurrency: Mapped[int] = mapped_column(Integer, nullable=False, default=5, server_default="5")
    timeout_per_sample: Mapped[int] = mapped_column(Integer, nullable=False, default=30, server_default="30")
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"), onupdate=text("now()"))


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"
    __table_args__ = (
        Index("ix_eval_runs_tenant_project", "tenant_id", "project_id"),
        Index("ix_eval_runs_status_created", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    config_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("eval_configs.id"), nullable=True)
    target_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("model_endpoints.id"), nullable=False)
    dataset_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("dataset_versions.id"), nullable=False)
    judge_model_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("judge_models.id"), nullable=True)
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="scored", server_default="scored")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", server_default="pending")  # queued/pending/running/succeeded/failed/cancelled
    summary_results: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # {"faithfulness": {"mean": 0.72, "p50": 0.75}}
    total_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)
    succeeded_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)
    failed_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    langfuse_trace_ids: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))


class SampleResult(Base):
    __tablename__ = "sample_results"
    __table_args__ = (
        Index("ix_sample_results_run", "run_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("evaluation_runs.id", ondelete="CASCADE"), nullable=False)
    sample_index: Mapped[int] = mapped_column(Integer, nullable=False)
    input: Mapped[str] = mapped_column(String, nullable=False)
    actual_output: Mapped[str] = mapped_column(String, nullable=False, default="")
    expected_output: Mapped[str | None] = mapped_column(String, nullable=True)
    retrieval_context: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    metric_scores: Mapped[dict] = mapped_column(JSONB, nullable=False)  # {"faithfulness": 0.8}
    judge_reasons: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # {"faithfulness": "The output..."}
    langfuse_trace_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
