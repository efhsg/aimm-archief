"""CLI-transport: `aimm seed` maakt het fictieve demo-aandeel aan; `aimm openapi`
schrijft het OpenAPI-schema naar stdout (zonder database of configuratie);
`aimm import eodhd` importeert één EODHD-dataset (het enige importpad; de API gebruikt de
leverancierssleutel alleen voor zoeken bij het aanmaken); `aimm identiteit zoek` zoekt de
rapportage-identiteit zonder database en slaat niets op."""

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.exc import OperationalError

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime, eodhd_client, reporting_source
from aimm.application.config import ConfigurationError, load_eodhd_settings, load_settings
from aimm.application.http import openapi_document
from aimm.evidence.api import EodhdPort, ReportingSource, find_reporting_identity
from aimm.evidence.contracts import (
    DATASETS,
    Dataset,
    IdentitySearch,
    ImportBusyError,
    ImportResult,
    InvalidSearchQueryError,
    MissingProviderIdentifierError,
    ReportingSourceUnavailableError,
)
from aimm.securities.contracts import SecurityNotFoundError

_OUTCOME = {"published": "gepubliceerd", "unchanged": "ongewijzigd", "failed": "mislukt"}
_FRESHNESS = {"current": "actueel", "stale": "verouderd", "missing": "ontbreekt"}


def _dataset(value: str) -> Dataset:
    for dataset in DATASETS:
        if dataset == value:
            return dataset
    raise argparse.ArgumentTypeError(f"onbekende dataset: {value}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aimm")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="maak het fictieve demo-aandeel aan (herhaalbaar)")
    commands.add_parser("openapi", help="schrijf het OpenAPI-schema als JSON naar stdout")
    importer = commands.add_parser("import", help="importeer leveranciersdata (expliciet)")
    providers = importer.add_subparsers(dest="provider", required=True)
    eodhd = providers.add_parser(
        "eodhd",
        help="één EODHD-dataset voor de notering met een geldige eodhd-identifier",
        description="Vereist EODHD_API_KEY in de omgeving, bijvoorbeeld via "
        "`docker compose run --rm -e EODHD_API_KEY api aimm import eodhd …`.",
    )
    eodhd.add_argument("security_id", type=UUID, metavar="effect-id")
    eodhd.add_argument(
        "--dataset", required=True, type=_dataset, metavar="{" + ",".join(DATASETS) + "}"
    )
    eodhd.add_argument("--force", action="store_true", help="ook als de dataset actueel is")
    identity = commands.add_parser(
        "identiteit", help="rapportage-identiteit bij de rapportagebron (slaat niets op)"
    )
    identity_commands = identity.add_subparsers(dest="action", required=True)
    search = identity_commands.add_parser(
        "zoek", help="zoek de onderneming op naam, met de controles per kandidaat"
    )
    search.add_argument("name", metavar="naam")
    search.add_argument("--isin", required=True, help="ISIN van het effect")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)

    if args.command == "openapi":
        print(json.dumps(openapi_document(), indent=2, ensure_ascii=False))
        return 0
    if args.command == "identiteit":
        return search_identity(reporting_source(), args.name, args.isin)

    try:
        settings = load_settings()
        eodhd = load_eodhd_settings() if args.command == "import" else None
    except ConfigurationError as error:
        print(error, file=sys.stderr)
        return 2

    runtime = Runtime(settings)
    try:
        if eodhd is not None:
            return _import(runtime, eodhd_client(eodhd), args.security_id, args.dataset, args.force)
        security = use_cases.seed_demo_security(runtime.securities)
    except OperationalError:
        print(f"{args.command} mislukt: database niet beschikbaar", file=sys.stderr)
        return 1
    finally:
        runtime.dispose()

    print(f"Seed gereed: {security.symbol} '{security.name}' (id {security.id})")
    return 0


def _import(
    runtime: Runtime,
    provider: EodhdPort,
    security_id: UUID,
    dataset: Dataset,
    force: bool,
) -> int:
    try:
        result = use_cases.import_eodhd(
            runtime.securities,
            runtime.evidence,
            runtime.import_lock,
            provider,
            security_id=security_id,
            dataset=dataset,
            force=force,
            now=datetime.now(UTC),
        )
    except SecurityNotFoundError as error:
        print(error, file=sys.stderr)
        return 1
    except MissingProviderIdentifierError as error:
        print(error, file=sys.stderr)
        return 1
    except ImportBusyError:
        print("Er loopt al een import; probeer het later opnieuw", file=sys.stderr)
        return 1
    print(_summary(dataset, result))
    return 1 if result.record is not None and result.record.outcome == "failed" else 0


def _summary(dataset: Dataset, result: ImportResult) -> str:
    status = result.status
    freshness = f"status {_FRESHNESS[status.freshness]}"
    if status.current_until is not None:
        freshness += f" tot {status.current_until.isoformat()}"
    record = result.record
    if record is None:
        return (
            f"Import {dataset}: overgeslagen, lokale dataset is actueel; 0 requests ({freshness})"
        )
    line = (
        f"Import {dataset} {record.provider_code}: {_OUTCOME[record.outcome]}, "
        f"{record.fact_count} feiten, HTTP {record.http_status or '-'}, "
        f"{record.request_count} request(s), import {record.id}"
    )
    if record.content_hash is not None:
        line += f", hash {record.content_hash}"
    if record.error is not None:
        line += f"; fout: {record.error}"
    return f"{line} ({freshness})"


def search_identity(source: ReportingSource, name: str, isin: str) -> int:
    """Dezelfde zoekoperatie als de dossierpagina, zonder database; slaat niets op."""
    try:
        search = find_reporting_identity(source, name, isin)
    except InvalidSearchQueryError as error:
        print(error, file=sys.stderr)
        return 2
    except ReportingSourceUnavailableError as error:
        print(f"Zoeken mislukt: de rapportagebron is niet bereikbaar ({error})", file=sys.stderr)
        return 1
    print(_identity_summary(search))
    return 0


def _identity_summary(search: IdentitySearch) -> str:
    lines = [f"Kandidaten: {len(search.candidates)}"]
    for candidate in search.candidates:
        marker = "*" if candidate.identifier == search.preselected else " "
        checks = [
            "ISIN-koppeling" if candidate.isin_linked else "geen ISIN-koppeling",
            "rapportages aanwezig" if candidate.has_reports else "geen rapportages",
        ]
        if not candidate.active:
            checks.append(f"waarschuwing: status {candidate.status}")
        lines.append(
            f"{marker} {candidate.identifier.provider} {candidate.identifier.code}  "
            f"{candidate.legal_name} ({candidate.country or '?'}, {candidate.status}): "
            + ", ".join(checks)
        )
    preselected = search.preselected
    lines.append(
        f"Voorgeselecteerd: {preselected.provider} {preselected.code}"
        if preselected is not None
        else "Geen voorselectie"
    )
    lines.extend(f"Let op: {notice}" for notice in search.notices)
    return "\n".join(lines)
