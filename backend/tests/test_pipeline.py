from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D

import pytest
from app.core.config import get_settings
from app.models import Brand, EtlDataQualityError, EtlExecutionLog, Vehicle, VehiclePriceHistory
from sqlalchemy import func, select

from pipelines import runner
from pipelines.extract import market
from pipelines.extract.records import RawVehicle
from pipelines.runner import run_pipeline
from pipelines.schedule import PANAMA, catch_up, next_due_day, published_at

T0 = datetime(2026, 10, 1, 11, tzinfo=UTC)


def car(slug: str, **changes) -> RawVehicle:
    values = {
        "slug": slug,
        "brand": "Testmobile",
        "model": slug.title(),
        "price": "$10,000",
        "passengers": "5",
        "doors": "4",
        "fuel_type": "Gasolina",
        "transmission": "Manual",
        "dealership": "Concesionario Test",
        "type_code": "suv",
    }
    return RawVehicle(**values | changes)


def cars(n: int) -> list[RawVehicle]:
    return [car(f"car-{i}") for i in range(n)]


def execute(db, vehicles: list[RawVehicle], at: datetime = T0) -> EtlExecutionLog:
    run_id = run_pipeline("test", vehicles, at=at)
    db.expire_all()
    return db.get(EtlExecutionLog, run_id)


def count(db, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def errors(db, run) -> set[str]:
    stmt = select(EtlDataQualityError.rule).where(EtlDataQualityError.run_id == run.run_id)
    return set(db.scalars(stmt))


def vehicle(db, slug: str) -> Vehicle:
    return db.scalar(select(Vehicle).where(Vehicle.source_slug == slug))


class TestMarket:
    def test_slugs_are_unique(self):
        slugs = [m.slug for m in market.MODELS]
        assert len(slugs) == len(set(slugs))
        assert market.MODELS[14].slug == "istmica-e-canal"

    def test_same_day_same_catalog(self):
        day = date(2026, 11, 20)
        assert market.publish(day) == market.publish(day)

    def test_prices_change_on_mondays_within_bounds(self):
        days = market.days_between(date(2026, 8, 3), date(2027, 8, 3))
        for model in market.MODELS:
            prices = [market.price_on(model, d) for d in days]
            for before, after, day in zip(prices, prices[1:], days[1:], strict=False):
                if before != after:
                    assert day.weekday() == 0
            assert all(0.85 * model.base_price <= p <= 1.12 * model.base_price for p in prices)
            assert all(p % 100 == 90 for p in prices)
        changes = sum(
            market.price_on(m, a) != market.price_on(m, b)
            for m in market.MODELS
            for a, b in zip(days, days[1:], strict=False)
        )
        assert changes > 50

    def test_models_launch_and_retire(self):
        launched = next(m for m in market.MODELS if m.since_week)
        retired = next(m for m in market.MODELS if m.until_week)
        early, late = date(2026, 8, 10), date(2027, 3, 1)
        early_slugs = {v.slug for v in market.publish(early)}
        late_slugs = {v.slug for v in market.publish(late)}
        assert launched.slug not in early_slugs and launched.slug in late_slugs
        assert retired.slug in early_slugs and retired.slug not in late_slugs

    def test_listing_text_is_left_for_the_pipeline(self):
        listing = {v.slug: v for v in market.publish(market.EPOCH)}
        assert listing["istmica-puente"].brand == "ISTMICA"
        assert listing["sendero-via"].passengers is None
        assert listing["altamar-faro"].price == "$17,990"


@pytest.mark.integration
class TestPipeline:
    def test_full_load(self, db):
        run = execute(db, [car("a", price="$18,224.29", badges=["Entrega inmediata"])])
        assert (run.status, run.new_count, run.expected_count) == ("SUCCESS", 1, 1)
        v = vehicle(db, "a")
        assert v.price_usd == D("18224.29")
        assert (v.vehicle_type.code, v.transmission, v.passengers, v.doors) == (
            "suv",
            "Manual",
            5,
            4,
        )
        assert (v.availability, v.fuel_type, v.version) == ("Entrega inmediata", "Gasolina", None)
        assert v.extracted_at == T0
        assert errors(db, run) == set()

    def test_second_run_is_idempotent(self, db):
        execute(db, cars(5))
        second = execute(db, cars(5), T0 + timedelta(days=1))
        assert (second.new_count, second.price_change_count, second.deactivated_count) == (0, 0, 0)
        assert count(db, Vehicle) == count(db, VehiclePriceHistory) == 5

    def test_price_change_is_recorded_at_publication_time(self, db):
        execute(db, [car("a", price="$15,000"), car("b")])
        later = T0 + timedelta(days=7)
        run = execute(db, [car("a", price="$14,500.50"), car("b")], later)
        assert run.price_change_count == 1
        rows = db.scalars(
            select(VehiclePriceHistory).order_by(VehiclePriceHistory.price_history_id)
        ).all()
        last = rows[-1]
        assert (last.previous_price_usd, last.price_usd, last.observed_at) == (
            D(15000),
            D("14500.50"),
            later,
        )
        assert vehicle(db, "a").price_usd == D("14500.50")

    def test_removed_vehicle_is_deactivated_and_can_return(self, db):
        catalog = cars(4)
        execute(db, catalog)
        gone = catalog.pop()
        assert execute(db, catalog).deactivated_count == 1
        assert vehicle(db, gone.slug).is_active is False
        execute(db, [*catalog, gone])
        db.expire_all()
        assert vehicle(db, gone.slug).is_active is True
        assert count(db, VehiclePriceHistory) == 4

    def test_brand_spellings_do_not_duplicate_brands(self, db):
        execute(db, [car("a", brand="ISTMICA"), car("b", brand="Ístmica")])
        assert count(db, Brand) == 1

    def test_suspicious_drop_never_deactivates(self, db):
        execute(db, cars(10))
        run = execute(db, cars(2))
        assert (run.status, run.deactivated_count) == ("PARTIAL", 0)
        assert "suspicious_drop" in errors(db, run)

    def test_empty_catalog_keeps_the_last_one(self, db):
        execute(db, cars(3))
        run = execute(db, [])
        assert run.status == "FAILED" and "SuspiciousCatalog" in run.message
        assert db.scalar(select(func.count()).where(Vehicle.is_active)) == 3

    def test_mostly_invalid_records_abort_the_load(self, db):
        run = execute(db, [car(f"c{i}", price="") for i in range(3)])
        assert run.status == "FAILED"
        assert count(db, Vehicle) == 0

    def test_invalid_price_is_rejected_but_vehicle_survives(self, db):
        execute(db, cars(4))
        catalog = cars(4)
        catalog[0].price = "Consultar"
        run = execute(db, catalog)
        assert (run.status, run.rejected_count) == ("SUCCESS", 1)
        assert "invalid_price" in errors(db, run)
        v = vehicle(db, "car-0")
        assert v.is_active and v.price_usd == D(10000)

    def test_missing_values_are_stored_as_null(self, db):
        run = execute(db, [car("a", passengers=None, dealership=None)])
        assert run.status == "SUCCESS" and errors(db, run) == {"missing_optional"}
        v = vehicle(db, "a")
        assert (v.passengers, v.dealership) == (None, None)

    def test_unexpected_error_is_recorded(self, db, monkeypatch):
        def boom(*_):
            raise RuntimeError("disk on fire")

        monkeypatch.setattr(runner, "load_vehicles", boom)
        run = execute(db, cars(2))
        assert run.status == "FAILED" and run.message == "RuntimeError: disk on fire"
        assert count(db, Vehicle) == 0

    def test_concurrent_runs_are_refused(self, db):
        with runner._exclusive():
            assert runner.is_running()
            with pytest.raises(runner.PipelineBusy):
                run_pipeline("test", cars(1))
        assert not runner.is_running()


@pytest.mark.integration
class TestSchedule:
    NOW = datetime(2026, 12, 20, 15, tzinfo=UTC)  # 10:00 in Panama

    def test_first_start_builds_the_history(self, db, monkeypatch):
        monkeypatch.setattr(get_settings(), "market_history_days", 10)
        assert catch_up(now=self.NOW) == 11  # ten past days and today
        runs = db.scalars(select(EtlExecutionLog).order_by(EtlExecutionLog.run_id)).all()
        assert {r.status for r in runs} == {"SUCCESS"}
        assert runs[-1].started_at == published_at(date(2026, 12, 20))
        assert published_at(date(2026, 12, 20)).astimezone(PANAMA).hour == 6
        assert next_due_day(self.NOW) is None
        assert catch_up(now=self.NOW) == 0
        expected = {v.slug for v in market.publish(date(2026, 12, 20))}
        active = set(db.scalars(select(Vehicle.source_slug).where(Vehicle.is_active)))
        assert active == expected

    def test_waits_for_the_publication_hour(self, db, monkeypatch):
        monkeypatch.setattr(get_settings(), "market_history_days", 1)
        early = datetime(2026, 12, 20, 10, tzinfo=UTC)  # 05:00 in Panama
        assert catch_up(now=early) == 1  # only yesterday
        assert next_due_day(early) is None
        assert next_due_day(early + timedelta(hours=1)) == date(2026, 12, 20)

    def test_history_matches_the_market(self, db, monkeypatch):
        monkeypatch.setattr(get_settings(), "market_history_days", 60)
        catch_up(now=self.NOW)
        days = market.days_between(date(2026, 10, 21), date(2026, 12, 20))
        model = next(m for m in market.MODELS if m.slug == "altamar-bruma")
        changes = sum(
            market.price_on(model, a) != market.price_on(model, b)
            for a, b in zip(days, days[1:], strict=False)
        )
        v = vehicle(db, model.slug)
        rows = db.scalar(select(func.count()).where(VehiclePriceHistory.vehicle_id == v.vehicle_id))
        assert rows == changes + 1
        assert v.price_usd == market.price_on(model, days[-1])

    def test_failure_pauses_and_retries(self, db, monkeypatch):
        # The pause is measured from when the failure really happened.
        now = datetime.now(UTC)
        monkeypatch.setattr(get_settings(), "market_history_days", 3)
        monkeypatch.setattr("pipelines.schedule.publish", lambda day: [])
        assert catch_up(now=now) == 1
        assert next_due_day(now + timedelta(minutes=30)) is None
        assert next_due_day(now + timedelta(hours=2)) is not None
