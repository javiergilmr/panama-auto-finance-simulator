from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Timestamp


class EtlExecutionLog(Base):
    __tablename__ = "etl_execution_logs"
    __table_args__ = (
        CheckConstraint("status IN ('RUNNING','SUCCESS','PARTIAL','FAILED')", name="status"),
        CheckConstraint("data_source IN ('bgeneral','synthetic')", name="data_source"),
    )

    run_id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(10), index=True)
    trigger: Mapped[str] = mapped_column(String(20))
    data_source: Mapped[str] = mapped_column(String(20))
    source_url: Mapped[str] = mapped_column(String(500))
    started_at: Mapped[Timestamp] = mapped_column(index=True)
    finished_at: Mapped[Timestamp | None]
    expected_count: Mapped[int | None]
    extracted_count: Mapped[int] = mapped_column(default=0)
    loaded_count: Mapped[int] = mapped_column(default=0)
    rejected_count: Mapped[int] = mapped_column(default=0)
    new_count: Mapped[int] = mapped_column(default=0)
    price_change_count: Mapped[int] = mapped_column(default=0)
    deactivated_count: Mapped[int] = mapped_column(default=0)
    request_count: Mapped[int] = mapped_column(default=0)
    message: Mapped[str | None] = mapped_column(Text)


class EtlDataQualityError(Base):
    __tablename__ = "etl_data_quality_errors"
    __table_args__ = (CheckConstraint("severity IN ('WARNING','ERROR')", name="severity"),)

    error_id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("etl_execution_logs.run_id", ondelete="CASCADE"), index=True
    )
    source_slug: Mapped[str | None] = mapped_column(String(200))
    rule: Mapped[str] = mapped_column(String(60))
    severity: Mapped[str] = mapped_column(String(10))
    field: Mapped[str | None] = mapped_column(String(60))
    raw_value: Mapped[str | None] = mapped_column(String(300))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[Timestamp]
