from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, Money, Timestamp


class Brand(Base):
    __tablename__ = "dim_brand"

    brand_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)


class VehicleType(Base):
    __tablename__ = "dim_vehicle_type"

    vehicle_type_id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(60))


class Dealership(Base):
    __tablename__ = "dim_dealership"

    dealership_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)


class Vehicle(Base):
    __tablename__ = "dim_vehicle"
    __table_args__ = (
        CheckConstraint("price_usd > 0", name="price_positive"),
        CheckConstraint("passengers IS NULL OR passengers BETWEEN 1 AND 60", name="passengers"),
        CheckConstraint("doors IS NULL OR doors BETWEEN 1 AND 10", name="doors"),
        Index("ix_dim_vehicle_active_price", "is_active", "price_usd"),
    )

    vehicle_id: Mapped[int] = mapped_column(primary_key=True)
    source_slug: Mapped[str] = mapped_column(String(200), unique=True)
    source_url: Mapped[str] = mapped_column(String(500))
    brand_id: Mapped[int] = mapped_column(ForeignKey("dim_brand.brand_id"), index=True)
    vehicle_type_id: Mapped[int | None] = mapped_column(
        ForeignKey("dim_vehicle_type.vehicle_type_id"), index=True
    )
    dealership_id: Mapped[int | None] = mapped_column(
        ForeignKey("dim_dealership.dealership_id"), index=True
    )
    model: Mapped[str] = mapped_column(String(160))
    version: Mapped[str | None] = mapped_column(String(160))
    source_type_label: Mapped[str | None] = mapped_column(String(60))
    price_usd: Mapped[Money]
    fuel_type: Mapped[str | None] = mapped_column(String(40))
    transmission: Mapped[str | None] = mapped_column(String(60))
    passengers: Mapped[int | None]
    doors: Mapped[int | None]
    image_url: Mapped[str | None] = mapped_column(String(500))
    availability: Mapped[str | None] = mapped_column(String(60))
    first_seen_at: Mapped[Timestamp]
    extracted_at: Mapped[Timestamp]
    last_seen_at: Mapped[Timestamp]
    detail_extracted_at: Mapped[Timestamp | None]
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))

    brand: Mapped[Brand] = relationship(lazy="joined", innerjoin=True)
    vehicle_type: Mapped[VehicleType | None] = relationship(lazy="joined")
    dealership: Mapped[Dealership | None] = relationship(lazy="joined")


class VehiclePriceHistory(Base):
    """One row per observed price *change* (the first row is the initial price)."""

    __tablename__ = "fact_vehicle_price_history"
    __table_args__ = (
        UniqueConstraint("vehicle_id", "observed_at"),
        CheckConstraint("price_usd > 0", name="price_positive"),
        Index("ix_fact_vehicle_price_history_observed_at", "observed_at"),
    )

    price_history_id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("dim_vehicle.vehicle_id", ondelete="CASCADE")
    )
    run_id: Mapped[int | None] = mapped_column(
        ForeignKey("etl_execution_logs.run_id", ondelete="SET NULL"), index=True
    )
    price_usd: Mapped[Money]
    previous_price_usd: Mapped[Money | None]
    observed_at: Mapped[Timestamp]

    vehicle: Mapped[Vehicle] = relationship()
