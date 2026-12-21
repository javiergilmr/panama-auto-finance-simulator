"""A fictional new-car market that publishes its catalog once a day.

Every brand, model, dealership and price here is invented. The market is deterministic:
the catalog of a given day is always the same, so price history can be rebuilt at any time.
"""

import random
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta

from pipelines.extract.records import RawVehicle

EPOCH = date(2026, 8, 3)  # a Monday: prices may change at the start of each week
WEEKLY_CHANGE_ODDS = 0.12
CHANGES = (-0.06, -0.04, -0.03, 0.02, 0.03, 0.05)


@dataclass(frozen=True)
class Model:
    brand: str
    name: str
    type_code: str
    base_price: int
    seats: int | None
    doors: int | None
    fuel: str
    transmission: str
    dealership: str | None
    since_week: int = 0
    until_week: int | None = None
    # How the brand is written on this listing; the pipeline normalizes it.
    brand_as_published: str | None = None

    @property
    def slug(self) -> str:
        text = unicodedata.normalize("NFKD", f"{self.brand} {self.name}")
        return re.sub(r"[^a-z0-9]+", "-", text.encode("ascii", "ignore").decode().lower()).strip(
            "-"
        )


N, S, E, W = "Concesionario Norte", "Concesionario Sur", "Concesionario Este", "Concesionario Oeste"
AUTO, MANUAL = "Automática", "Manual"
GAS, DIESEL, HYBRID, ELECTRIC = "Gasolina", "Diésel", "Híbrido", "Eléctrico"

MODELS = (
    Model("Altamar", "Costa", "suv", 21_990, 5, 5, GAS, AUTO, N),
    Model("Altamar", "Bruma", "suv", 26_990, 7, 5, GAS, AUTO, N),
    Model("Altamar", "Ola", "hatchback", 14_490, 5, 5, GAS, MANUAL, N),
    Model("Altamar", "Faro", "sedan", 17_990, 5, 4, GAS, AUTO, N),
    Model("Altamar", "Ancla", "pickup", 29_990, 5, 4, DIESEL, MANUAL, W),
    Model("Brisa", "Uno", "hatchback", 11_990, 5, 5, GAS, MANUAL, S),
    Model("Brisa", "Dúo", "sedan", 13_490, 5, 4, GAS, MANUAL, S),
    Model("Brisa", "Aire", "suv", 16_990, 5, 5, GAS, AUTO, S),
    Model("Brisa", "Nube", "sedan", 15_290, 5, 4, GAS, AUTO, S),
    Model("Brisa", "Vela", "mpv", 18_990, 7, 5, GAS, AUTO, S, since_week=10),
    Model("Cumbre", "Roca", "suv", 24_990, 5, 5, DIESEL, AUTO, E),
    Model("Cumbre", "Cima", "pickup", 27_490, 5, 4, DIESEL, MANUAL, E),
    Model("Cumbre", "Valle", "suv", 19_990, 5, 5, GAS, AUTO, E),
    Model("Cumbre", "Risco", "pickup", 32_990, 5, 4, DIESEL, AUTO, E, until_week=14),
    Model("Ístmica", "E-Canal", "hatchback", 29_990, 5, 5, ELECTRIC, AUTO, W),
    Model("Ístmica", "Puente", "suv", 27_990, 5, 5, HYBRID, AUTO, W, brand_as_published="ISTMICA"),
    Model("Ístmica", "Esclusa", "sedan", 23_990, 5, 4, HYBRID, AUTO, W),
    Model("Ístmica", "Bahía", "mpv", 25_990, 7, 5, HYBRID, AUTO, W, since_week=16),
    Model("Coral", "Arrecife", "suv", 22_490, 5, 5, GAS, AUTO, N),
    Model("Coral", "Perla", "sedan", 16_490, 5, 4, GAS, AUTO, N),
    Model("Coral", "Concha", "hatchback", 13_990, 5, 5, GAS, AUTO, N),
    Model("Coral", "Coralito", "hatchback", 12_490, 4, 5, GAS, MANUAL, N),
    Model("Coral", "Atolón", "suv", 20_990, 5, 5, HYBRID, AUTO, N),
    Model("Pinar", "Roble", "suv", 18_490, 5, 5, GAS, AUTO, S),
    Model("Pinar", "Cedro", "sedan", 15_990, 5, 4, GAS, AUTO, S),
    Model("Pinar", "Pino", "hatchback", 12_990, 5, 5, GAS, MANUAL, S),
    Model("Pinar", "Ébano", "suv", 31_990, 7, 5, HYBRID, AUTO, S, since_week=12),
    Model("Pinar", "Laurel", "pickup", 25_490, 5, 4, DIESEL, MANUAL, S),
    Model("Sendero", "Trocha", "suv", 23_490, 5, 5, GAS, AUTO, E),
    Model("Sendero", "Ruta", "sedan", 17_490, 5, 4, GAS, AUTO, E),
    Model("Sendero", "Paso", "hatchback", 14_990, 5, 5, GAS, MANUAL, E, until_week=18),
    # Seats and dealership left out on purpose: the pipeline must store them as NULL.
    Model("Sendero", "Vía", "mpv", 21_490, None, 5, GAS, AUTO, None),
    Model("Solano", "Sol", "suv", 34_990, 5, 5, ELECTRIC, AUTO, W),
    Model("Solano", "Aurora", "sedan", 19_490, 5, 4, GAS, AUTO, W),
    Model("Solano", "Ocaso", "suv", 28_490, 5, 5, HYBRID, AUTO, W),
)


def week_of(day: date) -> int:
    return (day - EPOCH).days // 7


def is_listed(model: Model, day: date) -> bool:
    week = week_of(day)
    return model.since_week <= week and (model.until_week is None or week < model.until_week)


def _round_price(value: float) -> int:
    """Dealers like prices that end in 990."""
    return round(value / 1000) * 1000 - 10


def price_on(model: Model, day: date) -> int:
    price = model.base_price
    low, high = model.base_price * 0.85, model.base_price * 1.12
    for week in range(max(model.since_week, 0) + 1, week_of(day) + 1):
        rng = random.Random(f"{model.slug}:{week}")  # noqa: S311 - simulation, not security
        if rng.random() < WEEKLY_CHANGE_ODDS:
            changed = _round_price(price * (1 + rng.choice(CHANGES)))
            price = changed if low <= changed <= high else price
    return price


def _in_stock(model: Model, day: date) -> bool:
    seed = f"{model.slug}:stock:{week_of(day) // 4}"
    return random.Random(seed).random() < 0.4  # noqa: S311 - simulation, not security


def publish(day: date) -> list[RawVehicle]:
    """The catalog as the fictional market publishes it on ``day``."""
    return [
        RawVehicle(
            slug=m.slug,
            brand=m.brand_as_published or m.brand,
            model=m.name,
            price=f"${price_on(m, day):,}",
            passengers=None if m.seats is None else str(m.seats),
            doors=None if m.doors is None else str(m.doors),
            fuel_type=m.fuel,
            transmission=m.transmission,
            dealership=m.dealership,
            badges=["Entrega inmediata"] if _in_stock(m, day) else [],
            type_code=m.type_code,
        )
        for m in MODELS
        if is_listed(m, day)
    ]


def days_between(first: date, last: date) -> list[date]:
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]
