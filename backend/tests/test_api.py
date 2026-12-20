import httpx
import pytest
from app.core.config import get_settings
from app.core.security import RateLimiter
from app.repositories import catalog as repo

from pipelines.runner import run_pipeline
from pipelines.sample import load_sample, seed_synthetic
from tests.conftest import ADMIN_KEY
from tests.fake_source import FakeSource, cars

pytestmark = pytest.mark.integration
API = "/api/v1"


@pytest.fixture
def api(client):
    seed_synthetic()
    return client


def vehicles(api, **params):
    response = api.get(f"{API}/vehicles", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def post(api, path, **body):
    return api.post(f"{API}/financing/{path}", json=body)


def test_catalog_default_order_and_pagination(api):
    page = vehicles(api, limit=5)
    prices = [v["price_usd"] for v in page["items"]]
    assert page["total"] == 12 and len(prices) == 5
    assert prices == sorted(prices)
    rest = vehicles(api, limit=50, offset=5)["items"]
    assert len(rest) == 7


@pytest.mark.parametrize(
    ("params", "check"),
    [
        ({"brand": "Demo Alfa"}, lambda v: v["brand"] == "Demo Alfa"),
        ({"model": "aLfA u"}, lambda v: v["model"] == "Uno"),
        ({"vehicle_type": "suv"}, lambda v: v["vehicle_type"] == "suv"),
        ({"dealership": "Synthetic Dealer A"}, lambda v: v["dealership"] == "Synthetic Dealer A"),
        ({"fuel_type": "Híbrido"}, lambda v: v["fuel_type"] == "Híbrido"),
        ({"min_price": 12000, "max_price": 15000}, lambda v: 12000 <= v["price_usd"] <= 15000),
        ({"availability": "immediate"}, lambda v: v["availability"]),
        ({"availability": "unspecified"}, lambda v: v["availability"] is None),
    ],
)
def test_filters(api, params, check):
    result = vehicles(api, **params)
    assert 0 < result["total"] < 12
    assert result["total"] == len(result["items"])
    assert all(check(v) for v in result["items"])


def test_filter_text_is_not_a_pattern(api):
    assert vehicles(api, model="%")["total"] == 0
    assert vehicles(api, model="' OR 1=1 --")["total"] == 0


@pytest.mark.parametrize(
    "params",
    [
        {"min_price": 5, "max_price": 1},
        {"sort": "x"},
        {"limit": 0},
        {"unknown": 1},
        {"min_price": -1},
    ],
)
def test_invalid_filters(api, params):
    assert api.get(f"{API}/vehicles", params=params).status_code == 422


def test_reference_data(api):
    assert len(api.get(f"{API}/brands").json()) == 4
    assert {t["code"] for t in api.get(f"{API}/vehicle-types").json()} == {
        "suv",
        "sedan",
        "hatchback",
        "pickup",
        "mpv",
    }
    options = api.get(f"{API}/vehicles/options").json()
    assert len(options["dealerships"]) == 2


def test_vehicle_and_history(api):
    vehicle = vehicles(api)["items"][0]
    path = f"{API}/vehicles/{vehicle['vehicle_id']}"
    assert api.get(path).json() == vehicle
    points = api.get(f"{path}/price-history").json()["points"]
    assert [p["previous_price_usd"] for p in points] == [None]
    assert api.get(f"{API}/vehicles/99999").status_code == 404
    assert api.get(f"{API}/vehicles/0").status_code == 422


def test_calculate_every_vehicle(api):
    for vehicle in vehicles(api)["items"]:
        data = post(api, "calculate", vehicle_id=vehicle["vehicle_id"]).json()
        summary = data["summary"]
        assert summary["price"] == vehicle["price_usd"]
        assert summary["down_payment_pct"] == 40
        assert summary["final_cost"] == pytest.approx(summary["price"] + summary["total_interest"])
        assert [t["term_months"] for t in data["by_term"]] == [12, 24, 36, 48, 60, 72, 84, 96]
        assert [round(d["down_payment_pct"]) for d in data["by_down_payment"]] == [
            10,
            20,
            30,
            40,
            50,
            60,
            70,
        ]


def test_custom_price_zero_rate_and_cash(api):
    zero = post(
        api, "calculate", price_usd=12000, down_payment_value=0, annual_rate_pct=0, term_months=12
    ).json()["summary"]
    assert (zero["monthly_payment"], zero["total_interest"]) == (1000, 0)
    cash = post(api, "amortization", price_usd=12000, down_payment_value=100).json()
    assert cash["summary"]["monthly_payment"] == 0 and cash["schedule"] == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"price_usd": 0},
        {"price_usd": -1},
        {"price_usd": 10000, "down_payment_value": -1},
        {"price_usd": 10000, "down_payment_value": 101},
        {"price_usd": 10000, "down_payment_mode": "amount", "down_payment_value": 10000.01},
        {"price_usd": 10000, "annual_rate_pct": -0.5},
        {"price_usd": 10000, "term_months": 13},
        {"price_usd": "abc"},
        {"price_usd": 10000, "surprise": True},
    ],
)
def test_invalid_loans(api, body):
    response = post(api, "calculate", **body)
    assert response.status_code == 422
    assert "detail" in response.json()


def test_amortization_totals(api):
    data = post(api, "amortization", price_usd=17995).json()
    assert len(data["schedule"]) == 60
    assert data["schedule"][-1]["balance"] == 0
    interest = sum(r["interest"] for r in data["schedule"])
    assert interest == pytest.approx(data["summary"]["total_interest"])


def test_extra_payments(api):
    data = post(
        api,
        "extra-payments",
        price_usd=17995,
        monthly_amount=50,
        one_time_amount=1000,
        one_time_month=12,
    ).json()
    assert data["months_saved"] > 0 and data["interest_saved"] > 0
    assert len(data["schedule"]) == data["months_to_payoff"] == 60 - data["months_saved"]
    late = post(
        api, "extra-payments", price_usd=1000, term_months=12, one_time_amount=5, one_time_month=13
    )
    assert late.status_code == 422


def test_compare_applies_the_same_conditions(api):
    data = post(api, "compare", monthly_budget=200, sort="monthly_payment").json()
    assert data["total"] == 12
    assert {r["loan"]["down_payment_pct"] for r in data["items"]} == {40}
    assert {(r["loan"]["term_months"], r["loan"]["annual_rate_pct"]) for r in data["items"]} == {
        (60, 7.95)
    }
    payments = [r["loan"]["monthly_payment"] for r in data["items"]]
    assert payments == sorted(payments)
    for row in data["items"]:
        assert row["within_budget"] == (row["loan"]["monthly_payment"] <= 200)
        assert row["monthly_insurance"] == pytest.approx(row["annual_insurance"] / 12, abs=0.01)
    only = post(api, "compare", monthly_budget=200, within_budget_only=True).json()
    assert only["total"] == only["within_budget_count"] == data["within_budget_count"]


def test_insurance_never_affects_the_budget(api):
    row = post(api, "compare").json()["items"][0]
    exact = post(api, "compare", monthly_budget=row["loan"]["monthly_payment"]).json()
    assert exact["items"][0]["within_budget"] is True
    assert row["loan"]["final_cost"] == pytest.approx(
        row["loan"]["price"] + row["loan"]["total_interest"]
    )


def test_own_insurance_quote_replaces_the_estimate(api):
    rows = post(api, "compare", insurance_overrides={"suv": 1200}).json()["items"]
    premiums = {r["vehicle"]["vehicle_type"]: r["monthly_insurance"] for r in rows}
    assert premiums["suv"] == 100 and premiums["sedan"] == 44.83


@pytest.mark.parametrize(
    ("sort", "key"),
    [
        ("price_asc", lambda r: r["loan"]["price"]),
        ("price_desc", lambda r: -r["loan"]["price"]),
        ("total_interest", lambda r: r["loan"]["total_interest"]),
        ("monthly_insurance", lambda r: r["monthly_insurance"]),
    ],
)
def test_compare_sorting(api, sort, key):
    values = [key(r) for r in post(api, "compare", sort=sort).json()["items"]]
    assert values == sorted(values)


def test_compare_selected_vehicles(api):
    ids = [v["vehicle_id"] for v in vehicles(api)["items"]]
    assert post(api, "compare", vehicle_ids=ids[:3]).json()["total"] == 3
    assert post(api, "compare", vehicle_ids=ids[:4]).status_code == 422
    assert post(api, "compare", vehicle_ids=[99999]).status_code == 404


def test_fixed_amount_above_a_cheap_price_means_cash(api):
    rows = post(api, "compare", down_payment_mode="amount", down_payment_value=11000).json()[
        "items"
    ]
    assert rows[0]["loan"]["monthly_payment"] == 0
    assert rows[-1]["loan"]["down_payment"] == 11000


def test_scenarios_round_trip(api):
    saved = post(api, "scenarios", price_usd=15000, monthly_budget=300)
    assert saved.status_code == 201
    path = f"{API}/financing/scenarios/"
    assert api.get(path + saved.json()["scenario_id"]).json() == saved.json()
    assert api.get(path + "00000000-0000-0000-0000-000000000000").status_code == 404


def test_insurance_rates(api):
    rates = {r["vehicle_type"]: r for r in api.get(f"{API}/insurance/rates").json()}
    assert {k: r["annual_premium_usd"] for k, r in rates.items()} == {
        "hatchback": 500,
        "sedan": 538,
        "suv": 570,
        "pickup": 700,
        "mpv": 570,
    }
    assert rates["suv"]["monthly_premium_usd"] == 47.5


def test_overview_follows_filters(api):
    everything = api.get(f"{API}/analytics/overview").json()
    assert everything["kpis"]["vehicles"] == 12 and everything["kpis"]["brands"] == 4
    assert everything["kpis"]["new_vehicles"] == 0  # the first load is the baseline
    assert sum(b["vehicles"] for b in everything["price_distribution"]) == 12
    params = {"brand": "Demo Beta", "term_months": 48, "monthly_budget": 250}
    subset = api.get(f"{API}/analytics/overview", params=params).json()
    assert subset["kpis"]["vehicles"] == 3
    assert [b["brand"] for b in subset["average_price_by_brand"]] == ["Demo Beta"]
    cash = {"down_payment_mode": "amount", "down_payment_value": 900000}
    paid = api.get(f"{API}/analytics/overview", params=cash).json()
    assert paid["kpis"]["within_budget"] == 12
    empty = api.get(f"{API}/analytics/overview", params={"min_price": 900000}).json()
    assert empty["kpis"]["average_price"] is None
    assert api.get(f"{API}/analytics/overview", params={"term_months": 13}).status_code == 422


def test_overview_counts_new_vehicles_and_price_changes(api):
    sample = load_sample()
    sample[0].price = "$9999"
    sample.append(type(sample[0])(**vars(sample[1]) | {"slug": "synthetic-new", "model": "New"}))
    run_pipeline("test", synthetic=sample)
    data = api.get(f"{API}/analytics/overview").json()
    assert (data["kpis"]["new_vehicles"], data["kpis"]["price_changes"]) == (1, 1)
    assert data["recent_price_changes"][0]["change_usd"] == -1


def test_etl_status(client):
    empty = client.get(f"{API}/etl/status").json()
    assert empty["last_run"] is None and empty["refresh_state"] == "pending"
    seed_synthetic()
    status = client.get(f"{API}/etl/status").json()
    assert status["data_source"] == "synthetic" and status["refresh_state"] == "ok"
    assert status["active_vehicles"] == 12


def test_etl_status_reports_the_first_failure(client, db):
    run_pipeline("test", transport=FakeSource(cars(3)), sleep=lambda _: None)
    broken = FakeSource(cars(3))
    broken.overrides["autos-nuevos"] = httpx.Response(404)
    run_pipeline("test", transport=broken, sleep=lambda _: None)
    status = client.get(f"{API}/etl/status").json()
    assert (status["refresh_state"], status["failure_cause"]) == ("failed", "unreachable")
    assert status["active_vehicles"] == 3 and status["catalog_updated_at"]


class TestSecurity:
    def test_admin_needs_the_key(self, api, monkeypatch):
        url = f"{API}/admin/etl/run"
        assert api.post(url).status_code == 401
        assert api.post(url, headers={"X-Admin-Api-Key": "nope"}).status_code == 401
        monkeypatch.setattr(get_settings(), "admin_api_key", "")
        assert api.post(url, headers={"X-Admin-Api-Key": ""}).status_code == 503

    def test_admin_triggers_refresh(self, api, monkeypatch):
        calls = []
        monkeypatch.setattr("app.api.admin.run_pipeline", lambda trigger: calls.append(trigger))
        headers = {"X-Admin-Api-Key": ADMIN_KEY}
        assert api.post(f"{API}/admin/etl/run", headers=headers).status_code == 202
        assert calls == ["api"]

    def test_admin_updates_insurance(self, api):
        url, headers = f"{API}/admin/insurance/rates/suv", {"X-Admin-Api-Key": ADMIN_KEY}
        body = {"annual_premium_usd": 570}
        assert api.put(url, json=body).status_code == 401
        assert api.put(url, json=body, headers=headers).json()["monthly_premium_usd"] == 47.5

    def test_write_rate_limit(self, api, monkeypatch):
        monkeypatch.setattr(get_settings(), "write_rate_limit_per_minute", 2)
        codes = [post(api, "scenarios", price_usd=15000).status_code for _ in range(3)]
        assert codes == [201, 201, 429]

    def test_rate_limiter_window(self):
        now = [0.0]
        limiter = RateLimiter(clock=lambda: now[0])
        assert [limiter.allow("a", 2) for _ in range(3)] == [True, True, False]
        assert limiter.allow("b", 2)
        now[0] = 60
        assert limiter.allow("a", 2)

    def test_cors_is_restricted(self, api):
        allowed = api.get("/health", headers={"Origin": "http://allowed.test"})
        assert allowed.headers["access-control-allow-origin"] == "http://allowed.test"
        other = api.get("/health", headers={"Origin": "http://evil.test"})
        assert "access-control-allow-origin" not in other.headers

    def test_internal_errors_are_hidden(self, api, monkeypatch):
        def boom(_):
            raise RuntimeError("secret connection string")

        monkeypatch.setattr(repo, "brands_with_counts", boom)
        response = api.get(f"{API}/brands")
        assert response.status_code == 500
        assert "secret" not in response.text and response.json()["request_id"]


def test_openapi_documents_every_required_endpoint(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in (
        "/vehicles",
        "/vehicles/{vehicle_id}",
        "/brands",
        "/vehicle-types",
        "/vehicles/{vehicle_id}/price-history",
        "/financing/calculate",
        "/financing/compare",
        "/financing/amortization",
        "/financing/extra-payments",
        "/insurance/rates",
        "/analytics/overview",
        "/etl/status",
    ):
        assert API + path in paths
