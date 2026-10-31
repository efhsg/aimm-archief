"""CLI-transport: `aimm seed` maakt het fictieve demo-aandeel aan; `aimm openapi`
schrijft het OpenAPI-schema naar stdout (zonder database of configuratie)."""

import argparse
import json
import sys
from collections.abc import Sequence

from sqlalchemy.exc import OperationalError

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import ConfigurationError, load_settings
from aimm.application.http import openapi_document


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aimm")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="maak het fictieve demo-aandeel aan (herhaalbaar)")
    commands.add_parser("openapi", help="schrijf het OpenAPI-schema als JSON naar stdout")
    args = parser.parse_args(argv)

    if args.command == "openapi":
        print(json.dumps(openapi_document(), indent=2, ensure_ascii=False))
        return 0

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
