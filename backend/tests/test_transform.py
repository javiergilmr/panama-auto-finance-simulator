from decimal import Decimal as D

import pytest
from app.services.analytics import price_buckets

from pipelines.extract.records import RawVehicle
from pipelines.transform.normalize import (
    normalize_brand,
    normalize_dealership,
    normalize_model,
    parse_count,
    parse_price,
    transform,
)
from pipelines.validation.rules import find_lookalikes, validate


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("$17995", D("17995.00")),
        ("$18224.29", D("18224.29")),
        ("$18,224.29", D("18224.29")),
        ("US$ 1,017,995", D("1017995.00")),
        ("", None),
        (None, None),
        ("Consultar", None),
        ("$17.995", None),  # ambiguous: thousands or decimals?
        ("$17,99", None),
        ("-$5000", None),
        ("$17995 - $19995", None),
    ],
)
def test_parse_price(text, expected):
    assert parse_price(text) == expected


def test_parse_count():
    assert [parse_count(t, 10) for t in ("5", " 4 ", "0", "11", "x", None, "²")] == [
        5,
        4,
        None,
        None,
        None,
        None,
        None,
    ]


def test_brands_are_unified():
    assert normalize_brand("ISTMICA") == normalize_brand("Ístmica") == "Ístmica"
    assert normalize_brand("  Coral  ") == "Coral"
    assert normalize_brand("XYZ") == "XYZ"
    assert normalize_brand(" ") is None


@pytest.mark.parametrize(
    ("model", "brand", "expected"),
    [
        ("Altamar Costa Sport", "Altamar", "Costa Sport"),
        ("RISCO", "Cumbre", "Risco"),
        ("GX3", "Pinar", "GX3"),
        ("T5 HEV", "Solano", "T5 HEV"),
        ("Ola  HB", "Altamar", "Ola HB"),
    ],
)
def test_normalize_model(model, brand, expected):
    assert normalize_model(model, brand) == expected


def test_dealership_dash():
    assert normalize_dealership(" Autos Norte – Coral ") == "Autos Norte - Coral"


def raw(**changes) -> RawVehicle:
    values = {
        "slug": "x",
        "brand": "Testmobile",
        "model": "One",
        "price": "$15000",
        "passengers": "5",
        "doors": "4",
        "fuel_type": "Gasolina",
        "dealership": "D",
        "type_code": "camioneta",
    }
    return RawVehicle(**values | changes)


def rules(**changes) -> set[tuple[str, str]]:
    return {(i.severity, i.rule) for i in validate(transform(raw(**changes)))}


def test_camioneta_is_an_suv():
    assert transform(raw()).type_code == "suv"


def test_clean_record_has_no_issues():
    assert rules() == set()


def test_price_problems_are_errors():
    assert rules(price=None) == {("ERROR", "missing_price")}
    assert rules(price="Consultar") == {("ERROR", "invalid_price")}
    assert rules(price="$1") == {("ERROR", "price_out_of_range")}
    assert rules(model=None) == {("ERROR", "missing_required")}


def test_optional_gaps_are_warnings_and_stay_empty():
    assert rules(passengers="many", fuel_type=None) == {
        ("WARNING", "invalid_count"),
        ("WARNING", "missing_optional"),
    }
    record = transform(raw(fuel_type=None, doors=None))
    assert (record.fuel_type, record.doors) == (None, None)
    assert rules(type_code="spaceship") == {("WARNING", "unknown_type")}


def test_lookalikes_are_reported():
    records = [transform(raw(slug=s)) for s in ("a", "b")]
    assert [i.slug for i in find_lookalikes(records)] == ["b"]


def test_price_buckets_cover_every_price():
    prices = [D(12000), D("12999.99"), D(13000), D(24990)]
    buckets = price_buckets(prices)
    assert sum(b.vehicles for b in buckets) == len(prices)
    assert len(buckets) <= 13
    assert price_buckets([]) == []
