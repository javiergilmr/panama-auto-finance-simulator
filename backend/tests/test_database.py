from datetime import UTC, datetime

import pytest
from alembic import command
from app.models import Brand, Vehicle
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from tests.conftest import alembic_config

pytestmark = pytest.mark.integration
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def make_vehicle(db, **changes) -> Vehicle:
    brand = Brand(name="Testmobile")
    db.add(brand)
    db.flush()
    values = {
        "source_slug": "a",
        "source_url": "https://example.com/a",
        "brand_id": brand.brand_id,
        "model": "One",
        "price_usd": 10000,
        "first_seen_at": NOW,
        "extracted_at": NOW,
        "last_seen_at": NOW,
    }
    return Vehicle(**values | changes)


def test_migrations_match_the_models(db):
    command.check(alembic_config())


def test_required_tables_exist(db):
    assert {
        "dim_vehicle",
        "dim_brand",
        "dim_vehicle_type",
        "dim_dealership",
        "fact_vehicle_price_history",
        "insurance_rates",
        "financing_scenarios",
        "etl_execution_logs",
        "etl_data_quality_errors",
    } <= set(inspect(db.get_bind()).get_table_names())


@pytest.mark.parametrize(
    "changes", [{"price_usd": 0}, {"price_usd": -5}, {"brand_id": 999}, {"passengers": 0}]
)
def test_invalid_rows_are_refused(db, changes):
    db.add(make_vehicle(db, **changes))
    with pytest.raises(IntegrityError):
        db.flush()


def test_slug_is_unique(db):
    vehicle = make_vehicle(db)
    db.add(vehicle)
    db.flush()
    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "INSERT INTO dim_vehicle (source_slug, source_url, brand_id, model, price_usd,"
                " first_seen_at, extracted_at, last_seen_at)"
                " SELECT source_slug, source_url, brand_id, model, price_usd,"
                " first_seen_at, extracted_at, last_seen_at FROM dim_vehicle"
            )
        )
