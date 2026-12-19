from decimal import Decimal as D

import pytest
from app.services.analytics import price_buckets

from pipelines.extract.parser import RawVehicle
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
    assert normalize_brand("JAECOO") == normalize_brand("Jaecoo") == "Jaecoo"
    assert normalize_brand("  Changan   Autos ") == "Changan"
    assert normalize_brand("BYD") == "BYD"
    assert normalize_brand(" ") is None


@pytest.mark.parametrize(
    ("model", "brand", "expected"),
    [
        ("Toyota Yaris Sedan", "Toyota", "Yaris Sedan"),
        ("CRONOS", "Fiat", "Cronos"),
        ("CS35", "Changan", "CS35"),
        ("T5 HEV", "Forthing", "T5 HEV"),
        ("Grand i10  HB", "Hyundai", "Grand i10 HB"),
    ],
)
def test_normalize_model(model, brand, expected):
    assert normalize_model(model, brand) == expected


def test_dealership_dash():
    assert normalize_dealership(" Copama – MG ") == "Copama - MG"


def raw(**changes) -> RawVehicle:
    values = {
        "slug": "x",
        "source_url": "https://example.com/x",
        "brand": "Testmobile",
        "model": "One",
        "price": "$15000",
        "passengers": "5",
        "doors": "4",
        "fuel_type": "Gasolina",
        "dealership": "D",
        "type_code": "camioneta",
        "type_label": "Camioneta",
        "image_url": "https://example.com/x.jpg",
    }
    return RawVehicle(**values | changes)


def rules(**changes) -> set[tuple[str, str]]:
    return {(i.severity, i.rule) for i in validate(transform(raw(**changes), False))}


def test_camioneta_is_an_suv_and_keeps_its_label():
    record = transform(raw(), keep_images=False)
    assert (record.type_code, record.type_label) == ("suv", "Camioneta")


def test_images_are_dropped_unless_allowed():
    assert transform(raw(), keep_images=False).image_url is None
    assert transform(raw(), keep_images=True).image_url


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
    record = transform(raw(fuel_type=None, doors=None), False)
    assert (record.fuel_type, record.doors) == (None, None)
    assert rules(type_code="spaceship") == {("WARNING", "unknown_type")}


def test_lookalikes_are_reported():
    records = [transform(raw(slug=s), False) for s in ("a", "b")]
    assert [i.slug for i in find_lookalikes(records)] == ["b"]


def test_price_buckets_cover_every_price():
    prices = [D(12000), D("12999.99"), D(13000), D(24990)]
    buckets = price_buckets(prices)
    assert sum(b.vehicles for b in buckets) == len(prices)
    assert len(buckets) <= 13
    assert price_buckets([]) == []
