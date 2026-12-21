from pathlib import Path

import pytest
from app.core.config import Settings
from app.main import app, serve_frontend
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "url",
    [
        "postgres://u:p@host:5432/db",
        "postgresql://u:p@host:5432/db",
        "postgresql+psycopg://u:p@host:5432/db",
    ],
)
def test_hosting_urls_use_psycopg(url):
    assert Settings(database_url=url).database_url == "postgresql+psycopg://u:p@host:5432/db"


@pytest.fixture
def site(tmp_path: Path) -> TestClient:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "index.html").write_text("<div id=root></div>")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    (tmp_path.parent / "secret.txt").write_text("nope")
    web = FastAPI()
    serve_frontend(web, tmp_path)
    return TestClient(web)


def test_frontend_routes_get_the_app(site):
    for path in ("/", "/calculator", "/about"):
        response = site.get(path)
        assert response.status_code == 200 and "root" in response.text
        assert response.headers["cache-control"] == "no-cache"
    assert site.get("/favicon.svg").text == "<svg/>"
    assert site.get("/assets/app.js").status_code == 200


def test_frontend_does_not_hide_api_errors_or_leak_files(site):
    assert site.get("/api/v1/missing").status_code == 404
    assert "nope" not in site.get("/../secret.txt").text
    assert "nope" not in site.get("/%2e%2e/secret.txt").text


def test_security_headers():
    client = TestClient(app)
    response = client.get("/openapi.json")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "content-security-policy" not in response.headers  # Swagger needs its CDN
    response = client.get("/api/v1/missing")
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
