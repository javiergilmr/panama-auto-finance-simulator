"""A small fixed catalog for automated tests. Fictional, like everything in this project."""

import json
from pathlib import Path

from pipelines.extract.records import RawVehicle
from pipelines.runner import run_pipeline

SAMPLE_FILE = Path(__file__).parent.parent / "data" / "sample" / "test_catalog.json"


def load_sample() -> list[RawVehicle]:
    rows = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))["vehicles"]
    return [RawVehicle(**row) for row in rows]


def seed_sample() -> int:
    return run_pipeline("seed", load_sample())
