"""Integration tests run against a dedicated PostgreSQL database whose name ends in _test."""

import os
import tempfile

TEST_DB = os.environ.get("TEST_DATABASE_URL", "")
ADMIN_KEY = "test-admin-key"
os.environ.update(
    DATABASE_URL=TEST_DB or "postgresql+psycopg://unused:unused@localhost/unused_test",
    ADMIN_API_KEY=ADMIN_KEY,
    CORS_ORIGINS="http://allowed.test",
    DATA_DIR=tempfile.mkdtemp(prefix="pafs-"),
    ETL_REQUEST_DELAY_SECONDS="0",
    RATE_LIMIT_PER_MINUTE="100000",
    WRITE_RATE_LIMIT_PER_MINUTE="1000",
)

import pytest
from alembic import command
from alembic.config import Config
from app.core.database import get_engine, get_session_factory
from app.core.security import limiter
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text

TRUNCATE = text(
    "TRUNCATE dim_vehicle, dim_brand, dim_dealership, fact_vehicle_price_history, "
    "financing_scenarios, etl_execution_logs, etl_data_quality_errors RESTART IDENTITY CASCADE"
)


def alembic_config() -> Config:
    here = os.path.dirname(__file__)
    return Config(os.path.join(here, "..", "alembic.ini"))


@pytest.fixture(scope="session")
def database():
    if not TEST_DB:
        pytest.skip("TEST_DATABASE_URL is not set")
    url = make_url(TEST_DB)
    if not url.database.endswith("_test"):
        pytest.exit("TEST_DATABASE_URL must point to a database whose name ends in _test")
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()
    command.upgrade(alembic_config(), "head")
    yield
    get_engine().dispose()


@pytest.fixture
def db(database):
    with get_engine().begin() as conn:
        conn.execute(TRUNCATE)
    limiter.reset()
    with get_session_factory()() as session:
        yield session


@pytest.fixture
def client(db):
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
