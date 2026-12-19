"""HTML parsing for Clasificados BG. Every site-specific selector lives in this file."""

from dataclasses import dataclass, field
from urllib.parse import urlsplit

from bs4 import BeautifulSoup, Tag

VEHICLE_PATH = "/clasificados-bg/autos-nuevos/"
_ARCHIVE = ".fusion-post-cards-archives-tb"
_VALUE = "title-heading-tag"
# The site labels each attribute only with an icon.
_ICONS = {"car-door": "doors", "car-fuel": "fuel_type", "car-gearbox": "transmission"}


class SourceStructureError(Exception):
    """The page no longer looks like the catalog this parser was written for."""


@dataclass
class RawVehicle:
    """Values exactly as published (whitespace collapsed)."""

    slug: str
    source_url: str
    brand: str | None = None
    model: str | None = None
    price: str | None = None
    passengers: str | None = None
    doors: str | None = None
    fuel_type: str | None = None
    transmission: str | None = None
    dealership: str | None = None
    image_url: str | None = None
    badges: list[str] = field(default_factory=list)
    type_code: str | None = None
    type_label: str | None = None
    detail_fetched: bool = False


@dataclass
class ListingPage:
    vehicles: list[RawVehicle]
    next_url: str | None


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def _text(node: Tag | None) -> str | None:
    return (" ".join(node.get_text(" ").split()) or None) if node else None


def _slug(url: str) -> str | None:
    path = urlsplit(url).path
    if VEHICLE_PATH not in path:
        return None
    slug = path.split(VEHICLE_PATH, 1)[1].strip("/")
    return slug if slug and "/" not in slug else None


def _icon_key(node: Tag) -> str | None:
    if node.name == "i" and "fa-user" in node.get("class", []):
        return "passengers"
    if node.name == "img":
        src = node.get("src") or ""
        return next((key for name, key in _ICONS.items() if name in src), None)
    return None


def _icon_values(root: Tag) -> dict[str, str | None]:
    """Pair each attribute icon with the value that follows it, before the next icon."""
    values: dict[str, str | None] = {}
    pending: str | None = None
    for node in root.find_all(["i", "img", "p"]):
        if key := _icon_key(node):
            pending = key
        elif pending and node.name == "p" and _VALUE in node.get("class", []):
            values.setdefault(pending, _text(node))
            pending = None
    return values


def _image(card: Tag) -> str | None:
    for img in card.select(".fusion-image-element img"):
        src = img.get("data-orig-src") or img.get("src") or ""
        if src.startswith("https://") and _icon_key(img) is None:
            return src
    return None


def _card(card: Tag) -> RawVehicle | None:
    link = card.select_one("a.fusion-column-anchor[href]")
    slug = _slug(link["href"]) if link else None
    if not slug:
        return None
    headings = [_text(h) for h in card.select("h1.fusion-title-heading")]
    return RawVehicle(
        slug=slug,
        source_url=link["href"],
        brand=headings[0] if headings else None,
        model=headings[1] if len(headings) > 1 else None,
        price=_text(card.select_one(f".format-price .{_VALUE}")),
        dealership=_text(card.select_one(".single-agent2 h3")),
        image_url=_image(card),
        badges=[t for b in card.select(".fusion-button-text") if (t := _text(b))],
        **_icon_values(card),
    )


def parse_listing(html: str) -> ListingPage:
    archives = _soup(html).select(_ARCHIVE)
    if not archives:
        raise SourceStructureError("The results container is missing from the listing page")
    vehicles = [v for a in archives for c in a.select("li.post-card") if (v := _card(c))]
    if not vehicles and not any(a.select_one(".fusion-nothing-found") for a in archives):
        raise SourceStructureError("The listing has neither vehicles nor a 'no results' message")
    links = (a.select_one("a.pagination-next[href]") for a in archives)
    following = next((link for link in links if link), None)
    return ListingPage(vehicles, following["href"] if following else None)


def parse_type_options(html: str) -> dict[str, str]:
    """Vehicle types offered by the search form: ``{"suv": "SUV", ...}``."""
    options = _soup(html).select("select[name=tipo-de-auto] option[value]")
    types = {o["value"]: _text(o) or o["value"] for o in options if o["value"]}
    if not types:
        raise SourceStructureError("The vehicle type filter is missing from the search form")
    return types


def parse_detail(html: str) -> dict[str, str | None]:
    """Attributes published only on the vehicle page, plus its price for cross-checking."""
    soup = _soup(html)
    # The id matters: "related cars" further down reuse the .format-price class.
    price = soup.select_one("#price-data .fusion-title-heading")
    if price is None:
        raise SourceStructureError("The price is missing from the vehicle page")
    return {"transmission": _icon_values(soup).get("transmission"), "price": _text(price)}
