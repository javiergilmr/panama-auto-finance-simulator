"""Turns published text into typed, normalized values. Unknown values become ``None``."""

import re
from dataclasses import dataclass
from decimal import Decimal

from pipelines.extract.records import RawVehicle

# Published spelling (case-folded) -> canonical brand name.
BRAND_ALIASES = {
    "istmica": "Ístmica",
    "ístmica": "Ístmica",
}

# "Camioneta" is the everyday Panamanian word for an SUV.
TYPE_CODES = {
    "suv": "suv",
    "camioneta": "suv",
    "sedan": "sedan",
    "hatchback": "hatchback",
    "pickup": "pickup",
    "mpv": "mpv",
}

FUELS = {
    "gasolina": "Gasolina",
    "diesel": "Diésel",
    "diésel": "Diésel",
    "híbrido": "Híbrido",
    "hibrido": "Híbrido",
    "eléctrico": "Eléctrico",
    "electrico": "Eléctrico",
}

IMMEDIATE_BADGES = {"entrega inmediata", "disponibilidad inmediata"}

_PRICE = re.compile(r"(?:US)?\$?\s*(\d{1,3}(?:,\d{3})+|\d+)(\.\d{1,2})?", re.ASCII)


@dataclass(frozen=True)
class VehicleRecord:
    slug: str
    brand: str | None
    model: str | None
    price_usd: Decimal | None
    type_code: str | None
    fuel_type: str | None
    transmission: str | None
    passengers: int | None
    doors: int | None
    dealership: str | None
    availability: str | None
    raw: RawVehicle


def _clean(text: str | None) -> str:
    return " ".join((text or "").split())


def parse_price(text: str | None) -> Decimal | None:
    """``"$18,224.29"`` -> ``Decimal("18224.29")``; anything ambiguous -> ``None``."""
    match = _PRICE.fullmatch(_clean(text))
    if not match:
        return None
    return Decimal(match[1].replace(",", "") + (match[2] or ".00")).quantize(Decimal("0.01"))


def parse_count(text: str | None, high: int) -> int | None:
    value = _clean(text)
    if not (value.isascii() and value.isdecimal()):
        return None
    number = int(value)
    return number if 1 <= number <= high else None


def normalize_brand(text: str | None) -> str | None:
    value = _clean(text)
    return BRAND_ALIASES.get(value.casefold(), value) or None


def normalize_model(text: str | None, brand: str | None) -> str | None:
    """Drop a repeated brand prefix and shouty capitals ("RISCO"); keep codes ("GX3", "HEV")."""
    value = _clean(text)
    if brand and value.casefold().startswith(brand.casefold() + " "):
        value = value[len(brand) + 1 :]
    words = (
        w.capitalize() if w.isalpha() and w.isupper() and len(w) >= 5 else w for w in value.split()
    )
    return " ".join(words) or None


def normalize_dealership(text: str | None) -> str | None:
    return _clean(text).replace("–", "-").strip(" -") or None


def transform(raw: RawVehicle) -> VehicleRecord:
    brand = normalize_brand(raw.brand)
    fuel = _clean(raw.fuel_type)
    immediate = any(b.casefold() in IMMEDIATE_BADGES for b in raw.badges)
    return VehicleRecord(
        slug=raw.slug,
        brand=brand,
        model=normalize_model(raw.model, brand),
        price_usd=parse_price(raw.price),
        type_code=TYPE_CODES.get(raw.type_code or ""),
        fuel_type=FUELS.get(fuel.casefold(), fuel) or None,
        transmission=raw.transmission,
        passengers=parse_count(raw.passengers, 60),
        doors=parse_count(raw.doors, 10),
        dealership=normalize_dealership(raw.dealership),
        availability="Entrega inmediata" if immediate else None,
        raw=raw,
    )
