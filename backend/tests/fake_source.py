"""A fake Clasificados BG built from synthetic vehicles.

It reproduces the real markup the parser relies on and the real site's habit of shuffling
results on every request. Nothing here is copied market data.
"""

import random
from dataclasses import dataclass, replace
from urllib.parse import parse_qs, urlsplit

import httpx

BASE = "https://www.bgeneral.com/clasificados-bg/autos-nuevos/"
TYPES = {
    "suv": "SUV",
    "camioneta": "Camioneta",
    "hatchback": "Hatchback",
    "sedan": "Sedán",
    "pickup": "Pick up",
}


@dataclass
class Car:
    slug: str
    brand: str = "Testmobile"
    model: str = "One"
    price: str = "$15000"
    type: str | None = "suv"
    passengers: str = "5"
    doors: str = "4"
    fuel: str = "Gasolina"
    gearbox: str = "Manual"
    dealer: str = "Synthetic Dealer"
    badge: str = ""
    detail_price: str | None = None

    def but(self, **changes) -> "Car":
        return replace(self, **changes)


def cars(n: int, **kwargs) -> list[Car]:
    return [Car(f"car-{i}", model=f"Model {i}", price=f"${10000 + i}", **kwargs) for i in range(n)]


def _value(text: str) -> str:
    return f'<div class="fusion-title"><p class="title-heading-tag">{text}</p></div>'


def card_html(car: Car) -> str:
    badge = f'<a><span class="fusion-button-text">{car.badge}</span></a>' if car.badge else ""
    price = f'<div class="title-heading-tag">{car.price}</div>' if car.price else ""
    return f"""
    <li class="fusion-layout-column post-card">
      <a class="fusion-column-anchor" href="{BASE}{car.slug}/"></a>{badge}
      <div class="fusion-image-element"><img src="https://www.bgeneral.com/{car.slug}.jpg"></div>
      <h1 class="fusion-title-heading">{car.brand}</h1>
      <h1 class="fusion-title-heading">{car.model}</h1>
      <i class="fa-user far"></i>{_value(car.passengers) if car.passengers else ""}
      <div class="fusion-image-element"><img src="/x/car-door.png"></div>{_value(car.doors)}
      <div class="fusion-image-element"><img src="/x/car-fuel.png"></div>{_value(car.fuel)}
      <div class="fusion-title"><div class="title-heading-tag">Desde</div></div>
      <div class="fusion-title format-price">{price}</div>
      <div class="single-agent2"><h3> {car.dealer} </h3></div>
    </li>"""


def listing_html(page: list[Car], next_url: str | None = None) -> str:
    options = "".join(f'<option value="{c}">{n}</option>' for c, n in TYPES.items())
    body = (
        f"<ul>{''.join(card_html(c) for c in page)}</ul>"
        if page
        else '<h2 class="fusion-nothing-found">No hay autos disponibles</h2>'
    )
    pager = f'<a class="pagination-next" href="{next_url}">Siguiente</a>' if next_url else ""
    return f"""<html><body>
      <select name="tipo-de-auto"><option value="">Tipo</option>{options}</select>
      <ul><li class="post-card"><p>Promo</p></li></ul>
      <div class="fusion-post-cards-archives-tb">{body}{pager}</div></body></html>"""


def detail_html(car: Car) -> str:
    """Like the real page, it also lists a related car with a different price."""
    return f"""<html><body>
      <div class="format-price" id="price-data"><h4 class="fusion-title-heading">
      {car.detail_price or car.price}</h4></div>
      <img src="/x/car-gearbox.png">{_value(car.gearbox)}
      <img src="/x/car-fuel.png">{_value(car.fuel)}
      <ul>{card_html(Car("related", price="$17900"))}</ul></body></html>"""


class FakeSource(httpx.BaseTransport):
    """``overrides`` maps a URL substring to a response, an exception or a callable."""

    def __init__(self, catalog: list[Car], page_size: int = 35, seed: int = 1) -> None:
        self.catalog = catalog
        self.page_size = page_size
        self.random = random.Random(seed)
        self.overrides: dict[str, object] = {}
        self.requests: list[str] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.requests.append(url)
        for fragment, outcome in self.overrides.items():
            if fragment in url:
                outcome = outcome() if callable(outcome) else outcome
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome
        parts = urlsplit(url)
        if parts.path == "/robots.txt":
            return httpx.Response(404)
        tail = parts.path.removeprefix(urlsplit(BASE).path).strip("/")
        page = 1
        if tail.startswith("page/"):
            page = int(tail.split("/")[1])
        elif tail:
            car = next((c for c in self.catalog if c.slug == tail), None)
            return httpx.Response(200, html=detail_html(car)) if car else httpx.Response(404)
        wanted = parse_qs(parts.query).get("tipo-de-auto", [""])[0]
        found = [c for c in self.catalog if not wanted or c.type == wanted]
        self.random.shuffle(found)
        start = (page - 1) * self.page_size
        more = len(found) > start + self.page_size
        following = f"{BASE}page/{page + 1}/?{parts.query}" if more else None
        html = listing_html(found[start : start + self.page_size], following)
        return httpx.Response(200, html=html)
