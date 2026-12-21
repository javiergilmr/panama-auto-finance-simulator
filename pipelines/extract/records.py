from dataclasses import dataclass, field


@dataclass
class RawVehicle:
    """One catalog entry exactly as published: every value is still text."""

    slug: str
    brand: str | None = None
    model: str | None = None
    price: str | None = None
    passengers: str | None = None
    doors: str | None = None
    fuel_type: str | None = None
    transmission: str | None = None
    dealership: str | None = None
    badges: list[str] = field(default_factory=list)
    type_code: str | None = None
