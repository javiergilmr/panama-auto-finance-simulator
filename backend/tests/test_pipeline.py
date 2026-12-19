from decimal import Decimal as D

import httpx
import pytest
from app.core.config import get_settings
from app.models import (
    Brand,
    EtlDataQualityError,
    EtlExecutionLog,
    Vehicle,
    VehiclePriceHistory,
)
from sqlalchemy import func, select

from pipelines import runner
from pipelines.extract.client import AccessDenied, PoliteClient, SourceError
from pipelines.extract.parser import SourceStructureError, parse_listing
from pipelines.runner import run_pipeline
from pipelines.sample import seed_synthetic
from tests.fake_source import BASE, Car, FakeSource, cars


def client_for(source: FakeSource, sleeps: list | None = None, attempts: int = 3) -> PoliteClient:
    sleep = (sleeps if sleeps is not None else []).append
    return PoliteClient(BASE, 1.0, 5, attempts, transport=source, sleep=sleep)


class TestClient:
    def test_retries_are_bounded_and_back_off(self):
        source = FakeSource([])
        source.overrides["page-x"] = httpx.Response(503)
        sleeps: list[float] = []
        with client_for(source, sleeps) as client, pytest.raises(SourceError):
            client.get(BASE + "page-x")
        assert len(source.requests) == 1 + 3  # robots.txt + three attempts
        assert {2, 4} <= set(sleeps)

    def test_recovers_after_connection_error(self):
        source = FakeSource(cars(1))
        outcomes = iter([httpx.ConnectError("down"), httpx.Response(200, html="ok")])
        source.overrides["car-0"] = lambda: next(outcomes)
        with client_for(source) as client:
            assert client.get(BASE + "car-0/") == "ok"

    def test_refusal_is_not_retried(self):
        source = FakeSource([])
        source.overrides["autos-nuevos"] = httpx.Response(403)
        with client_for(source) as client, pytest.raises(AccessDenied):
            client.get(BASE)
        assert len(source.requests) == 2

    def test_robots_rules_are_obeyed(self):
        source = FakeSource(cars(1))
        source.overrides["robots.txt"] = httpx.Response(
            200, text="User-agent: *\nDisallow: /clasificados-bg/"
        )
        with client_for(source) as client, pytest.raises(AccessDenied):
            client.get(BASE)
        assert len(source.requests) == 1

    def test_unavailable_robots_stops_the_crawl(self):
        source = FakeSource(cars(1))
        source.overrides["robots.txt"] = httpx.Response(500)
        with client_for(source) as client, pytest.raises(SourceError):
            client.get(BASE)

    def test_never_leaves_the_source_host(self):
        with client_for(FakeSource([])) as client, pytest.raises(SourceError):
            client.get("https://example.com/")


class TestParser:
    def test_missing_container_is_a_structure_error(self):
        with pytest.raises(SourceStructureError):
            parse_listing("<html><body><p>New design</p></body></html>")

    def test_empty_results_need_the_explicit_message(self):
        box = '<div class="fusion-post-cards-archives-tb">{}</div>'
        assert parse_listing(box.format('<h2 class="fusion-nothing-found">-</h2>')).vehicles == []
        with pytest.raises(SourceStructureError):
            parse_listing(box.format("<ul></ul>"))


# --- whole pipeline against PostgreSQL ---------------------------------------------------------


def execute(db, source: FakeSource) -> EtlExecutionLog:
    run_id = run_pipeline("test", transport=source, sleep=lambda _: None)
    db.expire_all()
    return db.get(EtlExecutionLog, run_id)


def count(db, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def errors(db, run) -> set[str]:
    stmt = select(EtlDataQualityError.rule).where(EtlDataQualityError.run_id == run.run_id)
    return set(db.scalars(stmt))


def vehicle(db, slug: str) -> Vehicle:
    return db.scalar(select(Vehicle).where(Vehicle.source_slug == slug))


@pytest.mark.integration
class TestPipeline:
    def test_full_load(self, db):
        run = execute(db, FakeSource([Car("a", price="$18224.29", badge="Entrega inmediata")]))
        assert (run.status, run.new_count, run.expected_count) == ("SUCCESS", 1, 1)
        v = vehicle(db, "a")
        assert v.price_usd == D("18224.29")
        assert (v.vehicle_type.code, v.transmission, v.passengers, v.doors) == (
            "suv",
            "Manual",
            5,
            4,
        )
        assert (v.availability, v.fuel_type) == ("Entrega inmediata", "Gasolina")
        assert v.image_url is None and v.version is None
        assert errors(db, run) == set()  # related cars on the page are not mistaken for it

    @pytest.mark.parametrize("seed", range(5))
    def test_shuffled_pagination_is_complete_and_free_of_duplicates(self, db, seed):
        run = execute(db, FakeSource(cars(49), page_size=20, seed=seed))
        assert (run.status, run.extracted_count) == ("SUCCESS", 49)
        assert count(db, Vehicle) == 49

    def test_vehicles_without_type_are_found(self, db):
        source = FakeSource(cars(30) + [Car("odd", type=None)], page_size=10)
        run = execute(db, source)
        assert (run.status, count(db, Vehicle)) == ("SUCCESS", 31)
        assert vehicle(db, "odd").vehicle_type is None

    def test_second_run_is_idempotent(self, db):
        source = FakeSource(cars(5))
        first = execute(db, source)
        requests = len(source.requests)
        second = execute(db, source)
        assert (second.new_count, second.price_change_count, second.deactivated_count) == (0, 0, 0)
        assert count(db, Vehicle) == count(db, VehiclePriceHistory) == 5
        assert len(source.requests) - requests == first.request_count - 5  # details are cached
        assert vehicle(db, "car-0").transmission == "Manual"

    def test_price_change_is_recorded(self, db):
        source = FakeSource([Car("a", price="$15000"), Car("b")])
        execute(db, source)
        source.catalog[0] = Car("a", price="$14500.50")
        run = execute(db, source)
        assert run.price_change_count == 1
        rows = db.scalars(
            select(VehiclePriceHistory).order_by(VehiclePriceHistory.price_history_id)
        ).all()
        assert (rows[-1].previous_price_usd, rows[-1].price_usd) == (D(15000), D("14500.50"))
        assert vehicle(db, "a").price_usd == D("14500.50")

    def test_removed_vehicle_is_deactivated_and_can_return(self, db):
        source = FakeSource(cars(4))
        execute(db, source)
        gone = source.catalog.pop()
        assert execute(db, source).deactivated_count == 1
        assert vehicle(db, gone.slug).is_active is False
        source.catalog.append(gone)
        execute(db, source)
        db.expire_all()
        assert vehicle(db, gone.slug).is_active is True
        assert count(db, VehiclePriceHistory) == 4

    def test_brand_spellings_do_not_duplicate_brands(self, db):
        execute(db, FakeSource([Car("a", brand="JAECOO"), Car("b", brand="Jaecoo")]))
        assert count(db, Brand) == 1

    def test_incomplete_pagination_never_deactivates(self, db):
        source = FakeSource(cars(30), page_size=10)
        execute(db, source)
        source.catalog = source.catalog[:25]
        source.overrides["page/3"] = httpx.Response(404)
        source.overrides["tipo-de-auto=suv"] = httpx.Response(500)
        run = execute(db, source)
        # The expected total itself could not be read, so nothing may change.
        assert run.status == "FAILED"
        assert db.scalar(select(func.count()).where(Vehicle.is_active)) == 30

    def test_failed_type_listing_is_reported_as_partial(self, db):
        source = FakeSource(cars(6) + cars(0))
        source.catalog += [Car("s", type="sedan")]
        execute(db, source)
        source.catalog.pop(0)
        source.overrides["tipo-de-auto=sedan"] = httpx.Response(500)
        run = execute(db, source)
        assert run.status == "PARTIAL"
        assert {"type_listing_failed", "incomplete_extraction"} <= errors(db, run)
        assert vehicle(db, "car-0").is_active is True

    def test_suspicious_drop_never_deactivates(self, db):
        source = FakeSource(cars(10))
        execute(db, source)
        source.catalog = source.catalog[:2]
        run = execute(db, source)
        assert (run.status, run.deactivated_count) == ("PARTIAL", 0)
        assert "suspicious_drop" in errors(db, run)

    def test_offline_source_keeps_last_catalog(self, db):
        source = FakeSource(cars(3))
        execute(db, source)
        source.overrides["bgeneral"] = httpx.ConnectTimeout("offline")
        run = execute(db, source)
        assert run.status == "FAILED" and "Could not reach" in run.message
        assert db.scalar(select(func.count()).where(Vehicle.is_active)) == 3

    def test_changed_layout_keeps_last_catalog(self, db):
        source = FakeSource(cars(3))
        execute(db, source)
        source.overrides["autos-nuevos"] = httpx.Response(200, html="<main>redesign</main>")
        run = execute(db, source)
        assert run.status == "FAILED" and "SourceStructureError" in run.message

    def test_mostly_invalid_records_abort_the_load(self, db):
        run = execute(db, FakeSource([c.but(price="") for c in cars(3)]))
        assert run.status == "FAILED"
        assert count(db, Vehicle) == 0

    def test_invalid_price_is_rejected_but_vehicle_survives(self, db):
        source = FakeSource(cars(4))
        execute(db, source)
        source.catalog[0] = source.catalog[0].but(price="Consultar")
        run = execute(db, source)
        assert (run.status, run.rejected_count) == ("SUCCESS", 1)
        assert "invalid_price" in errors(db, run)
        v = vehicle(db, "car-0")
        assert v.is_active and v.price_usd == D(10000)

    def test_detail_failure_is_only_a_warning(self, db):
        source = FakeSource(cars(2))
        source.overrides["car-1/"] = httpx.Response(404)
        run = execute(db, source)
        assert run.status == "SUCCESS" and "detail_unavailable" in errors(db, run)
        assert vehicle(db, "car-1").transmission is None

    def test_price_mismatch_is_reported(self, db):
        run = execute(db, FakeSource([Car("a", detail_price="$16000")]))
        assert errors(db, run) == {"price_mismatch"}

    def test_concurrent_runs_are_refused(self, db):
        with runner._exclusive():
            assert runner.is_running()
            with pytest.raises(runner.PipelineBusy):
                run_pipeline("test", transport=FakeSource([]))
        assert not runner.is_running()

    def test_synthetic_and_real_data_never_mix(self, db):
        seed_synthetic()
        run = execute(db, FakeSource(cars(2)))
        assert run.status == "FAILED" and "synthetic" in run.message

    def test_synthetic_seed_refuses_a_real_catalog(self, db):
        execute(db, FakeSource(cars(1)))
        with pytest.raises(SystemExit):
            seed_synthetic()

    def test_images_need_permission(self, db, monkeypatch):
        monkeypatch.setattr(get_settings(), "store_image_urls", True)
        execute(db, FakeSource([Car("a")]))
        assert vehicle(db, "a").image_url == "https://www.bgeneral.com/a.jpg"
