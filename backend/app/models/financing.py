import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, Money, Percent, Timestamp
from app.models.vehicle import VehicleType


class InsuranceRate(Base):
    __tablename__ = "insurance_rates"
    __table_args__ = (CheckConstraint("annual_premium_usd >= 0", name="premium_not_negative"),)

    insurance_rate_id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_type_id: Mapped[int] = mapped_column(
        ForeignKey("dim_vehicle_type.vehicle_type_id"), unique=True
    )
    annual_premium_usd: Mapped[Money]
    updated_at: Mapped[Timestamp] = mapped_column(server_default=func.now())

    vehicle_type: Mapped[VehicleType] = relationship(lazy="joined", innerjoin=True)


class FinancingScenario(Base):
    """An anonymous simulation saved to be shared by link. Holds no personal data."""

    __tablename__ = "financing_scenarios"
    __table_args__ = (
        CheckConstraint("price_usd > 0", name="price_positive"),
        CheckConstraint("down_payment_usd BETWEEN 0 AND price_usd", name="down_payment_range"),
        CheckConstraint("annual_rate_pct BETWEEN 0 AND 100", name="rate_range"),
        CheckConstraint("term_months BETWEEN 12 AND 96", name="term_range"),
    )

    scenario_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    vehicle_id: Mapped[int | None] = mapped_column(
        ForeignKey("dim_vehicle.vehicle_id", ondelete="SET NULL"), index=True
    )
    price_usd: Mapped[Money]
    down_payment_usd: Mapped[Money]
    annual_rate_pct: Mapped[Percent]
    term_months: Mapped[int]
    monthly_budget_usd: Mapped[Money | None]
    monthly_payment_usd: Mapped[Money]
    total_interest_usd: Mapped[Money]
    vehicle_type_code: Mapped[str | None] = mapped_column(String(30))
    created_at: Mapped[Timestamp] = mapped_column(server_default=func.now(), index=True)
