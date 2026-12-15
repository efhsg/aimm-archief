"""CLI-transport: `aimm seed` maakt het fictieve demo-aandeel aan; `aimm openapi`
schrijft het OpenAPI-schema naar stdout en `aimm begrippen` de begripsnamen
(beide zonder database of configuratie);
`aimm import eodhd` importeert één EODHD-dataset en `aimm import esef` de gedeponeerde
rapportages (de importpaden; de API gebruikt de leverancierssleutel alleen voor zoeken bij
het aanmaken); `aimm identiteit zoek` zoekt de rapportage-identiteit zonder database en
slaat niets op. `aimm bevestiging` toont per begrip en periode de bronwaarden, de waarde die
telt volgens de bronvolgorde (besluit D2), de meldingen en de ESEF-controles;
`aimm waarneming vastleggen|intrekken` beheert handmatige waarnemingen met een
documentvindplaats en `aimm snapshot maken|toon` de onveranderlijke snapshots.
`aimm notities herbouw` leidt de zoektekst van alle notities opnieuw af, nodig na een
wijziging van de extractor. Ze gebruiken alleen lokale gegevens. `aimm cijfers bijwerken`
leest HTML met een oudere uitleesversie opnieuw uit en leest verouderde documenten opnieuw met
de provider uit `load_ai_settings`, net als de API; alleen op afroep, een release start het niet.
`aimm verbruik` toont per dag, soort en provider de AI-beurten met hun tokens en kosten."""

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import fields
from datetime import UTC, date, datetime
from decimal import DecimalException
from time import sleep
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from aimm.analytics.runs import json_tekst, lees_document
from aimm.application import analysis_decisions, analysis_read, use_cases
from aimm.application.aanbeveling_invoer import lees_aanbeveling
from aimm.application.bootstrap import Runtime, eodhd_client, reporting_source
from aimm.application.config import (
    ConfigurationError,
    EodhdSettings,
    load_ai_settings,
    load_contact,
    load_eodhd_settings,
    load_search_settings,
    load_settings,
)
from aimm.application.http import openapi_document
from aimm.equity_intelligence.contracts import (
    AANBEVELING_MAX_LENGTH,
    ONDERBOUWING_MAX_LENGTH,
    TEKST_MIN_LENGTH,
    AanbevelingInput,
    InvalidNoteError,
)
from aimm.evidence.contracts import (
    DATASETS,
    SOURCE_NAMES,
    SOURCE_RULE,
    CombinationKey,
    Confirmation,
    Dataset,
    DisputableSource,
    DisputedValue,
    FilingCheck,
    IdentitySearch,
    ImportBusyError,
    ImportResult,
    InvalidObservationError,
    InvalidSearchQueryError,
    InvalidSnapshotError,
    ManualObservation,
    MissingProviderIdentifierError,
    ObservationInput,
    OverviewRow,
    ReportingPeriod,
    ReportingSourceUnavailableError,
    ReportOutcome,
    Snapshot,
    SnapshotValue,
    SourceKind,
    SourceValue,
)
from aimm.normalization.api import concepts
from aimm.securities.contracts import SecurityNotFoundError
from aimm.sources.api import EodhdPort, ReportingSource, find_reporting_identity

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
    commands.add_parser("begrippen", help="schrijf de begripsnamen als JSON naar stdout")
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
    fetch = eodhd.add_mutually_exclusive_group()
    fetch.add_argument("--force", action="store_true", help="ook als de dataset actueel is")
    fetch.add_argument(
        "--opgeslagen",
        action="store_true",
        help="normaliseer alleen de opgeslagen levering opnieuw, ook als die verouderd is; "
        "geen request en geen sleutel nodig",
    )
    esef = providers.add_parser(
        "esef",
        help="gedeponeerde ESEF-rapportages van de laatste vijf boekjaren, voor de notering "
        "met een geldige esef-identifier (openbaar register, geen sleutel)",
    )
    esef.add_argument("security_id", type=UUID, metavar="effect-id")
    esef.add_argument("--force", action="store_true", help="ook als een filing actueel is")
    esef.add_argument("--filing", metavar="filing-ID", help="alleen deze filing uit de selectie")
    identity = commands.add_parser(
        "identiteit", help="rapportage-identiteit bij de rapportagebron (slaat niets op)"
    )
    identity_commands = identity.add_subparsers(dest="action", required=True)
    search = identity_commands.add_parser(
        "zoek", help="zoek de onderneming op naam, met de controles per kandidaat"
    )
    search.add_argument("name", metavar="naam")
    search.add_argument("--isin", required=True, help="ISIN van het effect")
    confirm = commands.add_parser(
        "bevestiging",
        help="per begrip en periode of ESEF, EODHD en documenten dezelfde waarde geven "
        "(alleen lokaal)",
    )
    confirm.add_argument("security_id", type=UUID, metavar="effect-id")
    _observation_parser(commands)
    _snapshot_parser(commands)
    _analyse_parser(commands)
    advies = commands.add_parser("aanbeveling", help="leg agentadvies vast bij een analyse")
    vastleggen = advies.add_subparsers(dest="action", required=True).add_parser(
        "vastleggen",
        description=(
            "Lees één JSON-object op stdin met uitkomst (KOPEN, HOUDEN, AFBOUWEN, VERKOPEN of "
            "ONVOLDOENDE BASIS), these, dragende_aannames (één tot drie), tegenbewijs en auteur. "
            f"Gebruik per tekst {TEKST_MIN_LENGTH} tot "
            f"{format(AANBEVELING_MAX_LENGTH, ',').replace(',', '.')} tekens "
            "zonder stuurtekens. KOPEN vereist q gehaald. "
            "Een beslissend niet te begrenzen informatiegat wordt ONVOLDOENDE BASIS. "
            "Schrijf maximaal drie thesezinnen. Geef dragende aannames met getallen uit de run. "
            "Bespreek bestaand bewijs en geef aan welk tegenbewijs de these ontkracht. "
            "Optioneel onderbouwing: een object met kwaliteitsoordeel, risico, kans, "
            "volgmoment, omzetblootstelling en/of deeloordelen, elk met tekst "
            f"({TEKST_MIN_LENGTH} tot {ONDERBOUWING_MAX_LENGTH} "
            "tekens) en bronnen: minstens één "
            '{"document_id": "<uuid>", "positie": <pagina of passage vanaf 1>} van een '
            "uitgelezen document van hetzelfde effect. Weglaten of {} is geen onderbouwing."
        ),
    )
    vastleggen.add_argument("run_id", type=UUID, metavar="run")
    figures = commands.add_parser("cijfers", help="cijfers uit documenten")
    figure_actions = figures.add_subparsers(dest="action", required=True)
    figure_actions.add_parser(
        "verouderd",
        help="noem per aandeel het aantal verouderde documenten; leest alleen, geen AI-beurt",
    )
    figure_actions.add_parser(
        "bijwerken",
        help="lees HTML met een oudere uitleesversie opnieuw uit, en elk jaarverslag en "
        "kwartaalbericht zonder geslaagde run onder de huidige catalogusversie opnieuw "
        "(AIMM_AI_PROVIDER)",
    )
    usage = commands.add_parser(
        "verbruik", help="AI-beurten per dag, soort en provider: aantal, tokens en kosten"
    )
    usage.add_argument(
        "--sinds", type=_date, metavar="JJJJ-MM-DD", help="vanaf deze dag (lokale tijd)"
    )
    deliveries = commands.add_parser("leveringen", help="opgeslagen leveringen (alleen lokaal)")
    deliveries.add_subparsers(dest="action", required=True).add_parser(
        "hernormaliseren",
        help="normaliseer opgeslagen leveringen onder een oudere versie opnieuw en sla op wat "
        "leesroutes nodig hebben; geen leveranciersrequest (deploy, vóór de API start)",
    )
    notes = commands.add_parser("notities", help="onderzoeksnotities (alleen lokaal)")
    notes_commands = notes.add_subparsers(dest="action", required=True)
    notes_commands.add_parser(
        "herbouw",
        help="leid de zoektekst van alle notities opnieuw af, na een wijziging van de "
        "extractor; inhoud, revisie en laatst gewijzigd blijven gelijk",
    )
    return parser


def _observation_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    observation = commands.add_parser(
        "waarneming",
        help="handmatige waarneming met een vindplaats in een document (alleen lokaal)",
    )
    actions = observation.add_subparsers(dest="action", required=True)
    record = actions.add_parser(
        "vastleggen", help="leg een waarneming vast voor de onderneming van het effect"
    )
    record.add_argument("security_id", type=UUID, metavar="effect-id")
    record.add_argument(
        "--begrip", required=True, metavar="sleutel", help="begrip uit de catalogus"
    )
    record.add_argument(
        "--periode",
        required=True,
        metavar="label",
        help="kalenderlabel, of publicatiedag JJJJ-MM-DD bij een marktbegrip",
    )
    record.add_argument("--waarde", required=True, metavar="getal", help="het volledige getal")
    record.add_argument("--valuta", metavar="code", help="verplicht bij een bedrag, zoals EUR")
    record.add_argument("--document", required=True, type=UUID, metavar="document-id")
    record.add_argument(
        "--positie", required=True, type=int, metavar="n", help="fysieke PDF-pagina of passage"
    )
    record.add_argument("--reden", required=True, metavar="tekst")
    record.add_argument(
        "--corrigeert",
        type=_disputable,
        metavar="esef|sec|eodhd",
        help="betwist de waarde van deze bron voor hetzelfde begrip en dezelfde periode",
    )
    withdraw = actions.add_parser("intrekken", help="trek een waarneming in, met reden")
    withdraw.add_argument("security_id", type=UUID, metavar="effect-id")
    withdraw.add_argument("observation_id", type=UUID, metavar="waarneming-id")
    withdraw.add_argument("--reden", required=True, metavar="tekst")


def _analyse_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    analyse = commands.add_parser("analyse", help="bewaar, herhaal of vergelijk rekenruns")
    acties = analyse.add_subparsers(dest="action", required=True)
    nieuw = acties.add_parser("run", help="lees een aannamebestand op stdin")
    nieuw.add_argument("--effect", required=True, type=UUID)
    nieuw.add_argument("--snapshot", required=True, type=UUID)
    for actie in ("herhaal", "toon", "variant"):
        parser = acties.add_parser(actie)
        parser.add_argument("run_id", type=UUID, metavar="run")
        if actie == "variant":
            parser.add_argument("--snapshot", type=UUID)


def _snapshot_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    snapshot = commands.add_parser(
        "snapshot", help="onveranderlijke snapshots met volledigheidscontrole"
    )
    actions = snapshot.add_subparsers(dest="action", required=True)
    make = actions.add_parser(
        "maken", help="neem de getelde waarden op; dezelfde inhoud geeft het bestaande"
    )
    make.add_argument("security_id", type=UUID, metavar="effect-id")
    make.add_argument(
        "--peildatum", type=_date, metavar="JJJJ-MM-DD", help="standaard vandaag; niet later"
    )
    show = actions.add_parser("toon", help="de lijst, of met ID één snapshot")
    show.add_argument("security_id", type=UUID, metavar="effect-id")
    show.add_argument("snapshot_id", type=UUID, nargs="?", metavar="snapshot-id")


def _disputable(value: str) -> DisputableSource:
    if value == "esef":
        return "esef"
    if value == "sec":
        return "sec"
    if value == "eodhd":
        return "eodhd"
    raise argparse.ArgumentTypeError(f"onbekende bron {value!r}; verwacht esef, sec of eodhd")


def _date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"ongeldige datum {value!r}; verwacht JJJJ-MM-DD"
        ) from None


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)

    if args.command == "openapi":
        print(json.dumps(openapi_document(), indent=2, ensure_ascii=False))
        return 0
    if args.command == "begrippen":
        begrippen = [{"key": concept.key, "name": concept.name} for concept in concepts()]
        print(json.dumps(begrippen, indent=2, ensure_ascii=False))
        return 0
    if args.command == "identiteit":
        return search_identity(reporting_source(), args.name, args.isin)

    importing_eodhd = args.command == "import" and args.provider == "eodhd" and not args.opgeslagen
    try:
        settings = load_settings()
        eodhd = load_eodhd_settings() if importing_eodhd else None
        updating = args.command == "cijfers" and args.action == "bijwerken"
        ai = load_ai_settings() if updating else None
        # "Snapshot maken" importeert eerst verouderde bedrijfsdata; zonder sleutel legt het
        # vast wat lokaal staat.
        snapshotting = args.command == "snapshot" and args.action == "maken"
        snapshot_key = load_search_settings() if snapshotting else None
        contact = load_contact() if snapshotting else ""
    except ConfigurationError as error:
        print(error, file=sys.stderr)
        return 2

    runtime = Runtime(
        settings,
        ai=ai,
        importer=None if snapshot_key is None else eodhd_client(snapshot_key),
        contact=contact,
    )
    try:
        return _run(runtime, args, eodhd)
    except OperationalError:
        print(f"{args.command} mislukt: database niet beschikbaar", file=sys.stderr)
        return 1
    finally:
        runtime.dispose()


def _run(  # noqa: PLR0911 — één handler per CLI-opdracht
    runtime: Runtime, args: argparse.Namespace, eodhd: EodhdSettings | None
) -> int:
    if args.command == "import":
        return _run_import(runtime, args, eodhd)
    if args.command == "analyse":
        return _run_analyse(runtime, args)
    if args.command == "aanbeveling":
        return _run_aanbeveling(runtime, args.run_id)
    if args.command == "waarneming":
        return _run_observation(runtime, args)
    if args.command == "snapshot":
        return _run_snapshot(runtime, args)
    if args.command == "notities":
        return rebuild_notes(runtime)
    if args.command == "leveringen":
        return renormalize_deliveries(runtime)
    if args.command == "cijfers":
        return update_figures(runtime) if args.action == "bijwerken" else outdated_figures(runtime)
    if args.command == "verbruik":
        print_ai_usage(use_cases.ai_usage(runtime.evidence, args.sinds))
        return 0
    if args.command == "bevestiging":
        return _run_confirmation(runtime, args)
    security = use_cases.seed_demo_security(runtime.securities)
    print(f"Seed gereed: {security.symbol} '{security.name}' (id {security.id})")
    return 0


_USAGE_COLUMNS = (
    f"{'Dag':<10}  {'Soort':<16}  {'Provider':<8}  {'Beurten':>7}  {'Zonder verbruik':>15}  "
    f"{'Invoer':>11}  {'Cache gelezen':>13}  {'Cache geschreven':>16}  {'Uitvoer':>9}  "
    f"{'Kosten (USD)':>12}"
)


def print_ai_usage(totals: Sequence[use_cases.AiUsageTotal]) -> None:
    """`aimm verbruik`: één regel per dag, soort en provider; geen vraag of antwoord. Kosten
    `-` als geen beurt ze noemt (Codex)."""
    if not totals:
        print("Geen AI-beurten vastgelegd")
        return
    print(_USAGE_COLUMNS)
    for t in totals:
        cost = "-" if t.cost_usd is None else f"{t.cost_usd:.4f}"
        print(
            f"{t.day.isoformat():<10}  {t.kind:<16}  {t.provider:<8}  {t.turns:>7}  "
            f"{t.unknown:>15}  {t.input_tokens:>11}  {t.cache_read_tokens:>13}  "
            f"{t.cache_write_tokens:>16}  {t.output_tokens:>9}  {cost:>12}"
        )


# Wachttijd tussen pogingen om afgebroken runs af te sluiten terwijl de database wegvalt.
_RECOVERY_PAUSE_SECONDS = 10.0


def outdated_figures(runtime: Runtime) -> int:
    """`aimm cijfers verouderd`: per aandeel met verouderde documenten hun aantal, en het
    totaal. Leest alleen; lezen gebeurt op afroep (Activiteit of `aimm cijfers bijwerken`)."""
    total = 0
    for security in use_cases.list_securities(runtime.securities):
        count = len(use_cases.outdated_figure_documents(runtime.evidence, security.id))
        total += count
        if count:
            print(f"Verouderd {security.symbol}: {count} document(en)")
    print(f"Verouderde documenten: {total}; lezen op afroep (Activiteit of aimm cijfers bijwerken)")
    return 0


def update_figures(runtime: Runtime) -> int:
    """`aimm cijfers bijwerken`: per aandeel eerst elk HTML-document met een oudere
    uitleesversie opnieuw uitlezen uit de bewaarde bytes, met daarna zijn figure-run zoals na
    elke uitleesronde (documentketen 3); dan een figure-run voor elk verouderd document, na
    elkaar: een document gaat pas op `bezig` als de run van het vorige is afgehandeld. De
    lezer is die van de runtime: de provider uit `load_ai_settings`, net als de API.

    Een run die niet vast te leggen is, gaat naar `FigureRunRecovery`; die run gaat op
    `mislukt` (bij een onbereikbare database na herstel) voordat het volgende document start.
    Dat register leeft alleen in dit proces; ook aan het einde sluit de opdracht daarom de
    afgebroken runs af.
    """
    failed = False
    try:
        for security in use_cases.list_securities(runtime.securities):
            for document_id in use_cases.outdated_html_documents(runtime.evidence, security.id):
                try:
                    _reread_html(runtime, security.id, document_id)
                except Exception as error:
                    failed = True
                    print(
                        f"Cijfers bijwerken {security.symbol}: document {document_id} niet "
                        f"opnieuw uitgelezen ({type(error).__name__})",
                        file=sys.stderr,
                        flush=True,
                    )
                    _close_abandoned_figure_runs(runtime)
            outdated = use_cases.outdated_figure_documents(runtime.evidence, security.id)
            print(
                f"Cijfers bijwerken {security.symbol}: {len(outdated)} document(en) verouderd",
                flush=True,
            )
            for document_id in outdated:
                # Eén run tegelijk op `bezig`: het volgende document start pas na deze uitkomst.
                run = use_cases.start_outdated_figure_run(
                    runtime.evidence,
                    security.id,
                    document_id,
                    runtime.figure_reader.provider,
                    datetime.now(UTC),
                )
                if run is None:
                    continue
                try:
                    use_cases.run_figure_run(
                        runtime.securities,
                        runtime.evidence,
                        runtime.figure_reader,
                        security.id,
                        run.document_id,
                        run.id,
                        lambda: datetime.now(UTC),
                        recovery=runtime.figure_run_recovery,
                    )
                except Exception as error:
                    failed = True
                    print(
                        f"Cijfers bijwerken {security.symbol}: run {run.id} niet vastgelegd "
                        f"({type(error).__name__})",
                        file=sys.stderr,
                        flush=True,
                    )
                    # Ook de foutstatus kon niet worden vastgelegd: sluit deze run af (zo nodig
                    # na het herstel van de database) voordat het volgende document start.
                    _close_abandoned_figure_runs(runtime)
    finally:
        _close_abandoned_figure_runs(runtime)
    return 1 if failed else 0


def _reread_html(runtime: Runtime, security_id: UUID, document_id: UUID) -> None:
    """De bestaande uitleesroute (`_extract_in_background` in de API): een nieuwe ronde uit
    de bewaarde bytes, daarna de figure-run van een jaarverslag of kwartaalbericht."""
    started = use_cases.start_extraction(
        runtime.evidence, security_id, document_id, datetime.now(UTC)
    )
    extraction = use_cases.run_extraction(
        runtime.evidence,
        runtime.document_reader,
        security_id,
        document_id,
        started.run_id,
        lambda: datetime.now(UTC),
    )
    use_cases.read_figures_after_extraction(
        runtime.securities,
        runtime.evidence,
        runtime.figure_reader,
        security_id,
        document_id,
        extraction,
        lambda: datetime.now(UTC),
        recovery=runtime.figure_run_recovery,
    )


def _close_abandoned_figure_runs(runtime: Runtime) -> None:
    """Zet de afgebroken runs van dit proces op `mislukt`; bij een onbereikbare database
    opnieuw na een pauze, tot het lukt."""
    while True:
        try:
            runtime.figure_run_recovery.recover(runtime.evidence, datetime.now(UTC))
        except OperationalError:
            print("Cijfers bijwerken: database niet bereikbaar; afsluiten volgt", file=sys.stderr)
            sleep(_RECOVERY_PAUSE_SECONDS)
        else:
            return


def renormalize_deliveries(runtime: Runtime) -> int:
    """`aimm leveringen hernormaliseren`: één transactie, nooit een leveranciersrequest."""
    try:
        fundamentals, reports, extracts = use_cases.renormalize_stored(
            runtime.normalization, runtime.import_lock
        )
    except ImportBusyError:
        print("Er loopt al een import; probeer het later opnieuw", file=sys.stderr)
        return 1
    print(
        f"Leveringen hernormaliseerd: {fundamentals} fundamentals, {reports} rapportages; "
        f"afleiding opgeslagen voor {extracts} leveringen; 0 requests"
    )
    return 0


def rebuild_notes(runtime: Runtime) -> int:
    """`aimm notities herbouw`: één transactie; een geweigerde inhoud wijzigt niets."""
    try:
        rebuilt = use_cases.rebuild_note_search(runtime.equity_intelligence)
    except InvalidNoteError as error:
        print(f"Herbouw mislukt, niets gewijzigd: {error}", file=sys.stderr)
        return 1
    print(f"Herbouwd: {rebuilt.notes} notities, {rebuilt.changed} gewijzigd")
    return 0


def _run_import(runtime: Runtime, args: argparse.Namespace, eodhd: EodhdSettings | None) -> int:
    if args.provider == "eodhd" and args.opgeslagen:
        return _import(runtime, None, args.security_id, args.dataset, False)
    if eodhd is None:
        return _import_reports(runtime, args.security_id, args.force, args.filing)
    return _import(runtime, eodhd_client(eodhd), args.security_id, args.dataset, args.force)


def _import(
    runtime: Runtime,
    provider: EodhdPort | None,
    security_id: UUID,
    dataset: Dataset,
    force: bool,
) -> int:
    """Met `provider` None alleen de opgeslagen levering opnieuw normaliseren."""
    try:
        if provider is None:
            result = use_cases.renormalize_eodhd(
                runtime.securities,
                runtime.normalization,
                runtime.import_lock,
                security_id=security_id,
                dataset=dataset,
                now=datetime.now(UTC),
            )
        else:
            result = use_cases.import_eodhd(
                runtime.securities,
                runtime.normalization,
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
    if provider is None and result.record is None:
        print(f"Import {dataset}: geen opgeslagen levering onder een oudere versie; 0 requests")
    else:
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


def _import_reports(runtime: Runtime, security_id: UUID, force: bool, report_id: str | None) -> int:
    """Uitkomst per filing; een niet-nul exitstatus zodra één filing faalt."""
    try:
        outcomes = use_cases.import_reports(
            runtime.securities,
            runtime.normalization,
            runtime.import_lock,
            runtime.reporting,
            security_id=security_id,
            force=force,
            report_id=report_id,
            now=datetime.now(UTC),
        )
    except (SecurityNotFoundError, MissingProviderIdentifierError) as error:
        print(error, file=sys.stderr)
        return 1
    except ImportBusyError:
        print("Er loopt al een import; probeer het later opnieuw", file=sys.stderr)
        return 1
    except ReportingSourceUnavailableError as error:
        print(f"Import esef mislukt: het register is niet bereikbaar ({error})", file=sys.stderr)
        return 1
    except use_cases.ReportNotSelectedError:
        print(
            f"Filing {report_id} zit niet in de selectie van de laatste vijf boekjaren",
            file=sys.stderr,
        )
        return 1
    if not outcomes:
        print(
            "Import esef: geen filings in het register voor de laatste vijf boekjaren",
            file=sys.stderr,
        )
        return 1
    for outcome in outcomes:
        print(_report_summary(outcome))
    return 1 if any(outcome.failed for outcome in outcomes) else 0


def _report_summary(outcome: ReportOutcome) -> str:
    report = outcome.report
    line = f"Import esef filing {report.source_id} (boekjaar tot {report.period_end})"
    record = outcome.record
    if record is None:
        if outcome.error is not None:
            return f"{line}: mislukt; fout: {outcome.error}"
        return f"{line}: overgeslagen, actueel; 0 requests"
    line += (
        f": {_OUTCOME[record.outcome]}, {record.fact_count} waarnemingen, "
        f"{record.request_count} request(s), import {record.id}"
    )
    if record.download_hash is not None:
        line += f", download-hash {record.download_hash}"
    if record.normalization_version is not None:
        line += f", normalisatieversie {record.normalization_version}"
    if record.error is not None:
        line += f"; fout: {record.error}"
    return f"{line}; pakket {report.location}"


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


def _run_confirmation(runtime: Runtime, args: argparse.Namespace) -> int:
    """`bevestiging`: alleen lokaal; een fout geeft exit 1 met de reden."""
    try:
        print(_confirmation_summary(runtime, args.security_id, datetime.now(UTC)))
    except (SecurityNotFoundError, MissingProviderIdentifierError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _missing(sources: tuple[str, ...]) -> list[str]:
    return [
        f"{source.upper()} ontbreekt: het effect heeft geen geldige {source}-identifier"
        for source in sources
    ]


_ORIGIN: dict[SourceKind, str] = {
    "esef": "filing",
    "sec": "10-K",
    "eodhd": "levering",
    "document": "waarneming",
}


def _source_line(value: SourceValue) -> str:
    """Waarde en vindplaats; bij een correctie ook de betwiste waarde met haar vindplaats."""
    observation = value.observation
    unit = observation.currency or observation.unit
    line = (
        f"{value.source} {observation.value} {unit} — {_ORIGIN[value.source]} {value.origin}, "
        f"{observation.source_path}"
    )
    return line + _disputed(value.disputed)


def _disputed(disputed: DisputedValue | None) -> str:
    if disputed is None:
        return ""
    return (
        f"; corrigeert {disputed.source} {disputed.value} — "
        f"{_ORIGIN[disputed.source]} {disputed.origin}, {disputed.source_path}"
    )


def _where(period: ReportingPeriod | None, on_date: date | None) -> str:
    if period is not None:
        return f"{period.kind} {period.label}"
    return f"op {on_date}" if on_date is not None else "zonder publicatiedag"


def _confirmation_line(item: Confirmation, row: OverviewRow | None) -> str:
    line = f"{item.concept} {_where(item.period, item.on_date)}: {item.status}"
    if item.status == "afgeleid" and item.value is not None:
        return f"{line} — {item.value}"  # de formule staat in de melding
    if item.status == "afgeleid":
        return f"{line} — 0, niet gemeld: volgt uit het jaar en de andere kwartalen"
    if item.values:
        return f"{line} — {SOURCE_NAMES[item.values[0].source]} telt"
    return line


def _check_line(check: FilingCheck) -> str:
    line = check.describe()
    return f"{line}; bronpaden: {', '.join(check.paths)}" if check.paths else line


def _rule_lines(item: Confirmation, row: OverviewRow | None) -> list[str]:
    """Bronregel per combinatie: melding, controles en toepassing."""
    lines = [] if item.notice is None else [f"  {item.notice}"]
    lines += [f"  {_check_line(check)}" for check in item.checks]
    return lines + ([] if row is None else _row_lines(row))


def _row_lines(row: OverviewRow) -> list[str]:
    """De toepassing, zoals Evidence haar voor de regel afleidt."""
    applied = "telt in een nieuw snapshot" if row.usable else "telt niet"
    attention = "" if row.attention is None else f"; aandacht nodig: {row.attention}"
    return [f"  toepassing: {applied}{attention}"]


def _confirmation_summary(runtime: Runtime, security_id: UUID, now: datetime) -> str:
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, now)
    security = view.security
    result = view.result
    lines = [f"Bevestiging voor {security.company_name} (onderneming {security.company_id})"]
    lines += _missing(view.missing)
    if view.overview.primary_listing is not None:
        lines.append(f"Fundamentals van hoofdnotering {view.overview.primary_listing}")
    if not view.calendar:
        lines.append("Geen boekjaren uit ESEF of EODHD: niets is gekoppeld")
    gaps = view.overview.gaps
    if gaps:
        lines.append(f"Tekorten aan boekjaren ({len(gaps)}):")
        lines += [f"  {gap.reason} ({', '.join(gap.concepts)})" for gap in gaps]
    checks = view.overview.checks
    lines.append(f"Bronregel {SOURCE_RULE}; controles ({len(checks)}):")
    lines += [f"  {_check_line(check)}" for check in checks]
    rows: dict[tuple[str, ReportingPeriod | date | None], OverviewRow] = {
        (row.concept, row.period or row.on_date): row for row in view.overview.rows
    }
    shown: set[CombinationKey] = set()
    for item in result.confirmations:
        key = (item.concept, item.period or _on_date(item))
        lines.append(_confirmation_line(item, rows.get(key)))
        lines += [f"  {_source_line(value)}" for value in item.values]
        shown.add(key)
        lines += _rule_lines(item, rows.get(key))
    # Zonder bronwaarde: ontbrekend.
    for row_key, row in rows.items():
        if row_key not in shown:
            lines.append(f"{row.concept} {_where(row.period, row.on_date)}: {row.status}")
            if row.reason is not None:
                lines.append(f"  {row.reason}")
            lines += [f"  {_source_line(value.value)}" for value in row.values]
            if row.notice is not None:
                lines.append(f"  {row.notice}")
            lines += _row_lines(row)
    if result.uncoupled:
        lines.append(f"Niet gekoppeld ({len(result.uncoupled)}):")
        for value in result.uncoupled:
            observation = value.observation
            period = (
                f"{observation.period_start} t/m {observation.provider_key}"
                if observation.period_start is not None
                else f"sleutel {observation.provider_key}"
                if value.source == "eodhd"
                else f"op {observation.provider_key}"
            )
            lines.append(
                f"  {observation.concept} {observation.period_kind} {period}: {_source_line(value)}"
            )
    counts = [
        f"{status} {sum(item.status == status for item in result.confirmations)}"
        for status in ("leidend", "bevestigd", "afgeleid", "conflict", "één bron")
    ]
    overview = view.overview.rows
    lines.append(
        f"Bruikbaar in een nieuw snapshot: {sum(row.usable for row in overview)} van "
        f"{len(overview)} combinaties; aandacht nodig: "
        f"{sum(row.attention is not None for row in overview)}"
    )
    lines.append(f"Totaal: {', '.join(counts)}, niet gekoppeld {len(result.uncoupled)}")
    return "\n".join(lines)


def _run_observation(runtime: Runtime, args: argparse.Namespace) -> int:
    """`waarneming vastleggen|intrekken`: alleen lokaal; een fout geeft exit 1 met de reden."""
    try:
        if args.action == "vastleggen":
            observation = use_cases.record_observation(
                runtime.securities,
                runtime.evidence,
                args.security_id,
                ObservationInput(
                    args.begrip,
                    args.periode,
                    args.waarde,
                    args.valuta,
                    args.document,
                    args.positie,
                    args.reden,
                    args.corrigeert,
                ),
                datetime.now(UTC),
                marktbegrip_lock=runtime.marktbegrip_lock,
            )
            print(f"Vastgelegd: {_observation_line(observation)}")
        else:
            observation = use_cases.withdraw_observation(
                runtime.securities,
                runtime.evidence,
                args.security_id,
                args.observation_id,
                args.reden,
            )
            print(
                f"Ingetrokken: {_observation_line(observation)}; ingetrokken op "
                f"{observation.withdrawn_at}, reden: {observation.withdrawal_reason}"
            )
    except (
        SecurityNotFoundError,
        MissingProviderIdentifierError,
        InvalidObservationError,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _observation_line(observation: ManualObservation) -> str:
    """ID, begrip, periode, waarde, vindplaats en reden; bij een correctie de betwiste waarde."""
    span = (
        f"{observation.period_start} t/m {observation.period_end}"
        if observation.period_start is not None
        else f"op {observation.period_end}"
    )
    unit = observation.currency or observation.unit
    return (
        f"waarneming {observation.id}: {observation.concept} {observation.period_kind} "
        f"{observation.period_label} ({span}) {observation.value} {unit} — "
        f"{observation.location}, reden: {observation.reason}"
    ) + _disputed(observation.disputed)


def _on_date(item: Confirmation | OverviewRow | SnapshotValue) -> date:
    if item.on_date is None:
        raise ValueError(f"{item.concept}: zonder periode en datum")
    return item.on_date


def _run_snapshot(runtime: Runtime, args: argparse.Namespace) -> int:
    """`snapshot`: `maken` importeert eerst verouderde bedrijfsdata; een fout geeft exit 1."""
    try:
        print(_snapshot_command(runtime, args, datetime.now(UTC)))
    except (
        SecurityNotFoundError,
        MissingProviderIdentifierError,
        InvalidSnapshotError,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _snapshot_command(runtime: Runtime, args: argparse.Namespace, now: datetime) -> str:
    if args.action == "maken":
        use_cases.import_before_snapshot(
            runtime.securities,
            runtime.normalization,
            runtime.import_lock,
            runtime.importer,
            runtime.sec_company_facts.fetch,
            security_id=args.security_id,
            now=now,
        )
        # Vastgelegd na de imports, zodat geen import nieuwer lijkt dan het snapshot.
        made = use_cases.make_snapshot(
            runtime.securities,
            runtime.normalization,
            args.security_id,
            args.peildatum,
            datetime.now(UTC),
        )
        snapshot = made.snapshot
        deviations = snapshot.completeness.deviations
        lines = [
            f"Snapshot {snapshot.id} ({'nieuw' if made.created else 'bestaand'}): "
            f"{_snapshot_summary(snapshot)}, {len(snapshot.values)} opgenomen waarden"
        ]
        lines.append(f"Afwijkingen ({len(deviations)}):")
        lines += [f"  {c.describe()}" for c in deviations]
        return "\n".join(lines)
    if args.snapshot_id is None:
        found = use_cases.snapshots(runtime.securities, runtime.evidence, args.security_id)
        lines = [f"Snapshots ({len(found)}):"]
        lines += [f"  {s.id}: {_snapshot_summary(s)}" for s in found]
        return "\n".join(lines)
    snapshot = use_cases.snapshot(
        runtime.securities, runtime.evidence, args.security_id, args.snapshot_id
    )
    deviations = snapshot.completeness.deviations
    lines = [f"Snapshot {snapshot.id}: {_snapshot_summary(snapshot)}"]
    lines.append(f"Opgenomen waarden ({len(snapshot.values)}):")
    lines += [f"  {_snapshot_value_line(value)}" for value in snapshot.values]
    lines.append(f"Volledigheid: {snapshot.outcome}; afwijkingen ({len(deviations)}):")
    lines += [f"  {c.describe()}" for c in deviations]
    if snapshot.rule is not None:
        lines.append(f"Bronregel {snapshot.rule.version}; controles ({len(snapshot.rule.checks)}):")
        lines += [f"  {_check_line(check)}" for check in snapshot.rule.checks]
    return "\n".join(lines)


def _snapshot_summary(snapshot: Snapshot) -> str:
    return (
        f"peildatum {snapshot.reference_date}, catalogusversie {snapshot.catalog_version}, "
        f"{snapshot.outcome}, vastgelegd {snapshot.recorded_at.isoformat()}"
    )


def _snapshot_value_line(value: SnapshotValue) -> str:
    """Combinatie, waarde en herkomst: alle dragende bronwaarden; bij een snapshot van vóór
    besluit D2 ook de keuze met reden."""
    where = f"{value.period.kind} {value.period.label}" if value.period else f"op {_on_date(value)}"
    sources = "; ".join(
        f"{s.source} {s.value} ({_ORIGIN[s.source]} {s.origin}, {s.source_path})"
        for s in value.sources
    )
    head = f"{value.concept} {where}: {value.value} {value.currency or value.unit}"
    if value.origin == "keuze":
        return f"{head} — keuze {value.choice_id}: {value.choice_reason} ({sources})"
    line = f"{head} — {value.origin}: {sources}"
    return line if value.notice is None else f"{line} · melding: {value.notice}"


def _analyse_regels(run: analysis_read.Analyse) -> list[str]:
    kop = run.samenvatting
    toets = {k: v for k, v in run.omgekeerde_toets.items() if k != "vaste_invoer"}
    regels = [
        f"Run {kop.id} · effect {run.effect_id} · snapshot {run.snapshot_id}",
        f"Rekenversie {run.rekenversie} · contractversie {run.contractversie}",
        f"Methode {json_tekst(run.methode)}",
        f"H {run.h} jaar · N {run.n} jaar · q {json_tekst(kop.q)}"
        f" · k_e {json_tekst(run.eigenvermogenskosten)}",
        f"Peildatum snapshot {kop.snapshot_peildatum} · koersdatum P0 {kop.koersdatum}",
        f"P0 {json_tekst(kop.p0)} · {json_tekst(run.p0_bron)}",
        *(
            f"opening.{veld} {json_tekst(waarde)} · {json_tekst(run.openingsherkomst[veld])}"
            for veld, waarde in run.opening.items()
        ),
        f"Gewogen koopgrens K(q) {json_tekst(kop.koopgrens)}",
        f"Gewogen IRR {json_tekst(kop.irr)}",
        f"Omgekeerde toets {json_tekst(toets)}",
    ]
    if run.rekenversie >= 4:
        regels.extend(
            (
                f"Houdgrens {json_tekst(run.houdgrens)}",
                f"Gewogen K(houdgrens) {json_tekst(run.houdprijs)}",
                f"Modelzone {json_tekst(run.modelzone)}",
            )
        )
    if run.gewogen_omslagmultiple is not None:
        regels.extend(
            (
                "Gewogen omslagmultiple " + json_tekst(run.gewogen_omslagmultiple),
                "Omslag-k_e " + json_tekst(run.omslag_k_e),
            )
        )
        if run.k_e_zoekinterval is not None:
            regels.append(
                f"k_e-zoekinterval {json_tekst(run.k_e_zoekinterval)} · "
                f"{json_tekst(run.k_e_zoekinterval_bron)}"
            )
    if run.omslaggewicht is not None:
        regels.append("Omslaggewicht " + json_tekst(run.omslaggewicht))
    if run.gevoeligheidsraster is not None:
        regels.append("Gevoeligheidsraster " + json_tekst(run.gevoeligheidsraster))
    if run.broncontrole is not None:
        regels.append("Eerste broncontrole " + json_tekst(run.broncontrole))
    if (stress := run.stress) is not None:
        regels.extend(
            (
                f"Stresspad {stress['rol']} · verlies bij P0 {json_tekst(stress['verlies_p0'])}",
                f"Stressverlies bij K(q) {json_tekst(stress['verlies_koopgrens'])}",
                "Positielimiet "
                + (
                    "niet vastgesteld"
                    if stress["positielimiet"] is None
                    else json_tekst(stress["positielimiet"])
                    + " · concentratiegrens bindt: "
                    + ("ja" if stress["concentratiegrens_bindt"] else "nee")
                ),
            )
        )
    if run.p_fcfe_toets is not None:
        regels.append("P/FCFE op H zonder herwaardering " + json_tekst(run.p_fcfe_toets))
    for scenario in run.scenarios:
        grens = scenario.koopgrens
        bruikbaar = grens["status"] == "bruikbaar"
        voorwaarde = "bindend M(q)" if bruikbaar else "blokkerende voorwaarde"
        verkoopregels: tuple[str, ...] = ()
        if scenario.omslagmultiple is not None:
            verkoopregels = (
                f"  Verkoop op H {json_tekst(scenario.gekozen_verkoop)}"
                f" · {json_tekst(scenario.verkoopaanname)}",
                f"  Omslagmultiple {json_tekst(scenario.omslagmultiple)}",
                f"  Jaar-H-brug {json_tekst(scenario.horizonbrug)}",
            )
        regels.extend(
            (
                f"Scenario {scenario.rol}",
                f"  V0 {json_tekst(scenario.v0)} · P[H] {json_tekst(scenario.p_h)}",
                *verkoopregels,
                f"  M(q) {json_tekst(scenario.modelprijs)} · IRR {json_tekst(scenario.irr)}",
                f"  K_s {json_tekst(grens)} · {voorwaarde}",
                f"  Impliciet LT-rendement {json_tekst(scenario.langetermijnrendement)}"
                f" · indexvergelijking {json_tekst(scenario.indexvergelijking)}",
            )
        )
    return regels


def _multipleregels(vergelijking: analysis_read.AnalyseMultiples) -> list[str]:
    jaar = vergelijking.laatste_jaar or "onbekend"
    ev = vergelijking.bij_p0.get("ev_ebitda")
    periode = ev.get("periode") if isinstance(ev, dict) else None
    bij_p0 = (
        f"Multiples bij P0 (K/W op boekjaar {jaar}, EV/EBITDA twaalf maanden t/m {periode['end']}) "
        if isinstance(periode, dict) and periode.get("kind") == "ttm"
        else f"Multiples bij P0 op boekjaar {jaar} "
    )
    return [
        *(
            f"Multiples boekjaar {item.jaar} "
            + json_tekst({"koers": item.koers, "multiples": item.multiples})
            for item in vergelijking.historie
        ),
        "Bandbreedte K/W " + json_tekst(vergelijking.kw_band),
        "Bandbreedte EV/EBITDA " + json_tekst(vergelijking.ev_band),
        bij_p0 + json_tekst(vergelijking.bij_p0),
        "Multiples van P[H] in de basis (kortlopende beleggingen en minderheidsbelangen "
        "uit de EV-brug van de analyse, modelnettowinst per aandeel als underlying) "
        + json_tekst(vergelijking.op_h),
    ]


def _variant_regels(run: analysis_read.Analyse) -> list[str]:
    regels = [f"Ouderrun {run.ouder_id}", "Gewijzigde opgeloste invoer"]
    regels.extend(
        f"  {verschil.pad} · oud {json_tekst(verschil.oud)} · nieuw {json_tekst(verschil.nieuw)}"
        for verschil in run.invoerverschillen
    )
    regels.append("Effect van de variant")
    for effect in run.effect:
        if effect.rol is not None:
            label = f"{effect.rol} {effect.maat}"
        else:
            label = "Gewogen IRR" if effect.maat == "IRR" else "Gewogen koopgrens K(q)"
        regels.append(f"  {label} {json_tekst(effect.uitkomst)}")
    return regels


def _run_analyse(runtime: Runtime, args: argparse.Namespace) -> int:
    try:
        if args.action in {"run", "variant"}:
            aannames = lees_document(sys.stdin.read())
            nieuw = args.action == "run"
            made = use_cases.analyse_run(
                runtime.dossier,
                aannames,
                effect_id=args.effect if nieuw else None,
                snapshot_id=args.snapshot,
                ouder_id=None if nieuw else args.run_id,
            )
            print(f"Run {made.run.id} ({'nieuw' if made.created else 'bestaand'})")
            if reden := made.run.geen_oordeel:
                print(reden, file=sys.stderr)
            return 0

        if args.action == "herhaal":
            with runtime.dossier() as dossier:
                verschillen = dossier.analytics.herhaal(args.run_id)
            print(f"Run {args.run_id}: {len(verschillen)} verschillen")
            for verschil in verschillen:
                print(
                    f"  {verschil.pad}: {json_tekst(verschil.oud)} → {json_tekst(verschil.nieuw)}"
                )
            return int(bool(verschillen))
        run = analysis_read.analyse(runtime.dossier, args.run_id)
        regels = _analyse_regels(run)
        regels.extend(_multipleregels(run.multiples))
        if run.ouder_id is not None:
            regels.extend(_variant_regels(run))
        print("\n".join(regels))
    except (ValueError, SecurityNotFoundError, DecimalException) as error:
        print(f"Analyse mislukt: {error}", file=sys.stderr)
        return 1
    return 0


def _run_aanbeveling(runtime: Runtime, run_id: UUID) -> int:
    invoer = sys.stdin.read()
    try:
        velden = json.loads(invoer)
        if not isinstance(velden, dict):
            raise ValueError("Geef één JSON-object")
        onbekend = sorted(set(velden) - {f.name for f in fields(AanbevelingInput)})
        if onbekend:
            raise ValueError(f"Onbekend veld: {', '.join(onbekend)}")
        advice = lees_aanbeveling(velden, modeluitvoer=False)
        record = analysis_decisions.aanbeveling_vastleggen(runtime.dossier, run_id, advice)
    except ValidationError as error:
        print(error.json(include_input=False, include_url=False), file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"Aanbeveling mislukt: {error}", file=sys.stderr)
        return 1
    print(f"Aanbeveling {record.id}")
    return 0
