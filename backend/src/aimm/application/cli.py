"""CLI-transport: `aimm seed` maakt het fictieve demo-aandeel aan."""

import argparse
import sys
from collections.abc import Sequence

from sqlalchemy.exc import OperationalError

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import ConfigurationError, load_settings


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aimm")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="maak het fictieve demo-aandeel aan (herhaalbaar)")
    parser.parse_args(argv)

    try:
        settings = load_settings()
    except ConfigurationError as error:
        print(error, file=sys.stderr)
        return 2

    runtime = Runtime(settings)
    try:
        security = use_cases.seed_demo_security(runtime.securities)
    except OperationalError:
        print("Seed mislukt: database niet beschikbaar", file=sys.stderr)
        return 1
    finally:
        runtime.dispose()

    print(f"Seed gereed: {security.symbol} '{security.name}' (id {security.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
