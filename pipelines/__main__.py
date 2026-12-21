"""Command line: ``python -m pipelines run | schedule | seed-sample``."""

import argparse
import logging
import sys
import threading

from app.core.config import get_settings
from app.core.logging import configure_logging

from pipelines.runner import PipelineBusy
from pipelines.sample import seed_sample
from pipelines.schedule import catch_up, run_forever

logger = logging.getLogger("pipelines")


def main() -> int:
    parser = argparse.ArgumentParser(prog="pipelines")
    parser.add_argument("command", choices=["run", "schedule", "seed-sample"])
    command = parser.parse_args().command
    configure_logging(get_settings().log_level)
    try:
        if command == "schedule":
            run_forever(threading.Event())
        elif command == "seed-sample":
            seed_sample()
        else:
            logger.info("catalog_caught_up", extra={"runs": catch_up(trigger="manual")})
    except PipelineBusy:
        logger.error("etl_already_running")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
