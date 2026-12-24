"""End-to-end tests against the real stack, loaded with the fixed fictional test catalog."""

import re

import pytest
from playwright.sync_api import Page, expect

PAGES = [
    ("Resumen", "Overview", "/"),
    ("Catálogo", "Vehicle Catalog", "/catalog"),
    ("Calculadora", "Loan Calculator", "/calculator"),
    ("Comparar autos", "Compare Vehicles", "/compare"),
    ("Seguro", "Insurance", "/insurance"),
    ("Historial de precios", "Price History", "/history"),
    ("Fuente de datos", "Data Pipeline", "/pipeline"),
    ("Acerca de", "About", "/about"),
]


@pytest.fixture
def browser_context_args(browser_context_args):
    return browser_context_args | {
        "locale": "es-PA",
        "viewport": {"width": 1366, "height": 900},
        "color_scheme": "light",
    }


@pytest.fixture(autouse=True)
def no_console_errors(page: Page):
    problems: list[str] = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
    yield problems
    assert not problems


def amount(text: str) -> float:
    return float(re.sub(r"[^\d.]", "", text))


def payment(page: Page):
    return page.get_by_test_id("monthly-payment")


def test_every_page_loads_and_is_labelled(page: Page):
    page.goto("/")
    for label, _, path in PAGES:
        page.get_by_role("link", name=label, exact=True).click()
        expect(page).to_have_url(re.compile(re.escape(path) + "$"))
        expect(page.get_by_role("heading", level=1)).to_be_visible()
        expect(page.get_by_role("status")).to_have_count(0)
        expect(page.get_by_role("alert")).to_have_count(0)
    expect(page.get_by_test_id("data-notice")).to_contain_text("Catálogo ficticio")
    expect(
        page.get_by_text("Proyecto personal de demostración con datos ficticios")
    ).to_be_visible()


def test_calculator_recalculates(page: Page):
    page.goto("/calculator")
    # Expected values were computed outside the app by bisection on the final balance.
    # Defaults: cheapest test vehicle ($10,000), 40% down, 7.95%, 60 months.
    expect(payment(page)).to_have_text("$121.51")
    page.get_by_role("button", name="20%", exact=True).click()
    expect(payment(page)).to_have_text("$162.02")
    page.get_by_label("Tasa anual estimada").fill("0")
    expect(payment(page)).to_have_text("$133.33")
    page.get_by_role("button", name="96", exact=True).click()
    expect(payment(page)).to_have_text("$83.33")
    expect(page.get_by_test_id("final-cost")).to_have_text("$10,000.00")


def test_insurance_is_separate_from_the_loan(page: Page):
    page.goto("/calculator")
    expect(page.get_by_test_id("monthly-insurance")).to_contain_text("$44.83")
    before = payment(page).inner_text(), page.get_by_test_id("final-cost").inner_text()
    budget = page.get_by_text("Cabe en tu presupuesto, sobran $178.49")
    expect(budget).to_be_visible()
    # The total card is the only place that adds them: $121.51 + $44.83.
    expect(page.get_by_test_id("monthly-total")).to_contain_text("$166.34")
    expect(page.get_by_test_id("biweekly-total")).to_contain_text("$83.17")
    page.get_by_label("Prima anual, Sedán").fill("1200")
    expect(page.get_by_test_id("monthly-insurance")).to_contain_text("$100.00")
    expect(page.get_by_test_id("monthly-total")).to_contain_text("$221.51")
    expect(page.get_by_test_id("biweekly-total")).to_contain_text("$110.76")
    assert before == (payment(page).inner_text(), page.get_by_test_id("final-cost").inner_text())
    expect(budget).to_be_visible()


def test_silhouette_follows_the_vehicle_type(page: Page):
    page.goto("/calculator")
    expect(page.get_by_role("img", name="Ilustración de un Sedán")).to_be_visible()
    page.get_by_role("button", name="Otro precio").click()
    page.get_by_label("Tipo de auto").select_option("pickup")
    expect(page.get_by_role("img", name="Ilustración de un Pickup")).to_be_visible()


def test_custom_price_cash_and_invalid_down_payment(page: Page):
    page.goto("/calculator")
    page.get_by_role("button", name="Otro precio").click()
    page.get_by_label("Precio del auto").fill("12000")
    page.get_by_role("button", name="30%", exact=True).click()
    expect(page.get_by_label("Abono inicial")).to_have_value("3,600")
    page.get_by_label("Abono inicial").fill("12000")
    expect(page.get_by_text("no hay préstamo ni intereses")).to_be_visible()
    page.get_by_label("Precio del auto").fill("9000")
    expect(page.get_by_role("alert").filter(has_text="mayor que el precio")).to_be_visible()


def test_price_filters_show_thousands_separators(page: Page):
    page.goto("/catalog")
    page.get_by_text("Filtros", exact=True).click()
    field = page.get_by_label("Precio máximo")
    field.fill("12500.5")
    expect(page).to_have_url(re.compile(r"max_price=12500\.5"))
    expect(field).to_have_value("12500.5")
    field.blur()
    expect(field).to_have_value("12,500.50")
    page.reload()
    expect(field).to_have_value("12,500.50")


def test_schedule_and_extra_payments(page: Page):
    page.goto("/calculator")
    page.get_by_role("tab", name="Tabla de pagos").click()
    rows = page.get_by_test_id("schedule").locator("tbody tr")
    expect(rows).to_have_count(60)
    expect(rows.last.locator("td").last).to_have_text("$0.00")
    page.get_by_role("tab", name="Abonos extra").click()
    result = page.get_by_test_id("extra-result")
    expect(result).to_contain_text("meses en vez de 60")
    page.get_by_label("Extra cada mes").fill("0")
    expect(result).to_contain_text("0 meses")
    expect(result).to_contain_text("60 meses en vez de 60")


def test_comparison_table(page: Page):
    page.goto("/compare")
    table = page.get_by_test_id("comparison")
    rows = table.locator("tbody tr")
    expect(rows).to_have_count(12)
    prices = [amount(t) for t in table.locator("tbody tr td:nth-child(3)").all_inner_texts()]
    assert prices == sorted(prices)
    table.get_by_role("button", name="Precio").click()
    expect(rows.first).to_contain_text("$22,221")

    page.get_by_label("Presupuesto mensual").fill("150")
    expect(page.get_by_text("3 con letra de $150 o menos")).to_be_visible()
    expect(table.get_by_role("img", name="Supera el presupuesto")).to_have_count(9)
    page.get_by_label("Solo los que caben en mi presupuesto").check()
    expect(rows).to_have_count(3)


def test_side_by_side_allows_three(page: Page):
    page.goto("/compare")
    boxes = page.get_by_test_id("comparison").get_by_role("checkbox")
    for i in range(3):
        boxes.nth(i).check()
    expect(page.get_by_test_id("side-by-side").locator("thead th")).to_have_count(3)
    expect(boxes.nth(3)).to_be_disabled()


def test_pick_from_table_loads_calculator(page: Page):
    page.goto("/compare")
    page.get_by_role("button", name="Calcular Demo Beta Trail").click()
    expect(page).to_have_url(re.compile("/calculator$"))
    expect(page.get_by_label("Auto", exact=True).locator("option:checked")).to_contain_text(
        "Demo Beta Trail"
    )


def test_catalog_filters_live_in_the_url(page: Page):
    page.goto("/catalog")
    expect(page.get_by_text("12 autos")).to_be_visible()
    page.get_by_text("Filtros", exact=True).click()
    page.get_by_label("Marca").select_option("Demo Alfa")
    expect(page.get_by_text("4 autos")).to_be_visible()
    page.reload()
    expect(page.get_by_text("4 autos")).to_be_visible()
    page.get_by_label("Precio mínimo").fill("99999")
    expect(page.get_by_text("Ningún auto coincide")).to_be_visible()
    page.get_by_role("button", name="Quitar filtros").click()
    expect(page.get_by_text("12 autos")).to_be_visible()


def test_overview_follows_filters_and_budget(page: Page):
    page.goto("/?brand=Demo+Gama")
    kpis = page.get_by_test_id("kpis")
    expect(kpis).to_contain_text("de 4 autos")
    page.get_by_label("Presupuesto mensual").fill("1")
    expect(kpis.locator("dd").first).to_have_text("0")


def test_shared_link_restores_the_simulation(page: Page, context):
    page.goto("/calculator")
    page.get_by_role("button", name="72", exact=True).click()
    expect(payment(page)).not_to_have_text("$121.51")
    expected = payment(page).inner_text()
    page.get_by_role("button", name="Crear enlace").click()
    link = page.locator("#share-link").input_value()
    page.evaluate("localStorage.clear()")
    other = context.new_page()
    other.goto(link)
    expect(payment(other)).to_have_text(expected)
    expect(other).to_have_url(re.compile("/calculator$"))


def test_language_and_theme_persist(page: Page):
    page.goto("/")
    page.get_by_role("button", name="English").click()
    for _, label, _ in PAGES:
        expect(page.get_by_role("link", name=label, exact=True)).to_be_visible()
    page.get_by_role("button", name="Dark mode").click()
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(page.locator("html")).to_have_attribute("lang", "en")


def show_status(page: Page, **changes):
    """Serve the real status response with some fields changed."""

    def handle(route):
        response = route.fetch()
        route.fulfill(response=response, json=response.json() | changes)

    page.route("**/api/v1/etl/status", handle)


def test_failed_refresh_warns_on_every_page(page: Page):
    show_status(page, refresh_state="failed")
    page.goto("/calculator")
    notice = page.get_by_test_id("data-notice")
    expect(notice).to_contain_text("La última actualización falló")
    notice.get_by_role("link", name="Ver detalles").click()
    health = page.get_by_test_id("health")
    expect(health).to_contain_text("La última actualización falló")
    expect(health).to_contain_text("Sigues viendo los precios del")
    expect(notice).to_contain_text("Catálogo ficticio")  # the page itself explains the failure


def test_fresh_data_is_confirmed_without_a_warning(page: Page):
    show_status(page, refresh_state="ok")
    page.goto("/pipeline")
    expect(page.get_by_test_id("health")).to_contain_text("Los datos están actualizados")
    page.goto("/")
    expect(page.get_by_text("Precio promedio", exact=True)).to_be_visible()
    notice = page.get_by_test_id("data-notice")
    expect(notice).to_contain_text("Catálogo ficticio")
    expect(notice.get_by_role("link")).to_have_count(0)


def test_server_failure_is_explained(page: Page, no_console_errors):
    page.route("**/api/v1/financing/compare", lambda route: route.fulfill(status=503, body="{}"))
    page.goto("/compare")
    expect(page.get_by_text("No pudimos conectar con el servidor")).to_be_visible(timeout=15_000)
    page.unroute("**/api/v1/financing/compare")
    page.get_by_role("button", name="Reintentar").click()
    expect(page.get_by_test_id("comparison")).to_be_visible()
    no_console_errors.clear()  # the browser logs the simulated 503


@pytest.mark.parametrize("path", [p for _, _, p in PAGES])
def test_mobile_has_no_horizontal_scroll(page: Page, path: str):
    page.set_viewport_size({"width": 375, "height": 800})
    page.goto(path)
    expect(page.get_by_role("heading", level=1)).to_be_visible()
    expect(page.get_by_role("status")).to_have_count(0)
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width <= 375
    page.get_by_role("button", name="Menú").click()
    expect(page.get_by_role("link", name="Calculadora", exact=True)).to_be_visible()


def test_admin_is_disabled_without_a_key(page: Page):
    response = page.request.post("/api/v1/admin/etl/run", headers={"X-Admin-Api-Key": "x"})
    assert response.status == 503


def test_about_explains_the_project(page: Page):
    page.goto("/about")
    expect(page.get_by_role("heading", name="Quién soy")).to_be_visible()
    expect(page.get_by_text("no tiene ninguna afiliación con Banco General")).to_be_visible()
    expect(page.get_by_role("link", name="Ver el código")).to_have_attribute(
        "href", "https://github.com/javiergilmr/panama-auto-finance-simulator"
    )
