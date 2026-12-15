"""Samenstelling: engine en sessies, concrete adapter en de transactiecontext."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from aimm.ai.claude import ClaudeJsonReader
from aimm.ai.codex import CodexJsonReader
from aimm.analytics.adapters.postgres import PostgresRunStore
from aimm.analytics.leesbehoefte import LEESBEHOEFTE, Leesregel
from aimm.analytics.runs import Runs
from aimm.application.aanbeveling_contracts import AdviesSchrijver
from aimm.application.adapters.aanbevelingen import PostgresOpdrachten
from aimm.application.adapters.eerste_analyses import PostgresEersteAnalyses
from aimm.application.adapters.marktimports import PostgresMarktImports
from aimm.application.config import REPORT_SOURCES, AiSettings, EodhdSettings, Settings
from aimm.application.evidence import Evidence
from aimm.application.herstel import Opstartherstel
from aimm.application.marktgegevens import MarktBronnen
from aimm.application.use_cases import Dossier, FigureRunRecovery, _source_listings
from aimm.backups.adapters.postgres import PostgresBackupsStore
from aimm.backups.api import Backups
from aimm.equity_intelligence.adapters.postgres import PostgresEquityIntelligenceStore
from aimm.equity_intelligence.api import EquityIntelligence
from aimm.evidence.adapters.claude import ClaudeFigureReader
from aimm.evidence.adapters.codex import CodexFigureReader
from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.adapters.pdf_text import PdfText
from aimm.evidence.adapters.postgres import PostgresDeliveryPayloads, PostgresEvidenceStore
from aimm.evidence.api import DocumentStorage
from aimm.evidence.contracts import (
    FigureProvider,
    ImportBusyError,
    PeriodRequirement,
    SourceListings,
)
from aimm.normalization.api import DocumentReader, FigureReader, concepts
from aimm.securities.adapters.postgres import PostgresSecuritiesStore, identity_conflict
from aimm.securities.api import Securities
from aimm.sources.adapters.claude import ClaudeReportFinder, ClaudeSearchJsonReader
from aimm.sources.adapters.codex import CodexReportFinder, CodexSearchJsonReader
from aimm.sources.adapters.eodhd import EodhdClient
from aimm.sources.adapters.esef import EsefSource
from aimm.sources.adapters.sec import SecCompanyFacts, SecReportFinder
from aimm.sources.adapters.web import HttpWebSource
from aimm.sources.api import (
    EodhdPort,
    MarketSearch,
    ReportFinder,
    ReportingSource,
    SearchPort,
    WebSource,
)

# Begrensde wachttijd: een onbereikbare database geeft snel een fout in plaats van te hangen.
_CONNECT_TIMEOUT_SECONDS = 3
_READY_STATEMENT_TIMEOUT = "2s"
# Sleutel van de advisory lock voor "één import tegelijk" (ASCII "AIMMEVID").
_IMPORT_LOCK_KEY = 0x41494D4D45564944
# Eerste sleutel van de advisory lock per documentbestand (ASCII "AIMD"); de tweede komt
# uit de SHA-256. Twee sleutels van 32 bits botsen nooit met de lock van 64 bits hierboven.
_DOCUMENT_FILE_LOCK_SPACE = 0x41494D44
# Marktbegrip en geldigheidsbereik (ASCII "AIMM"). De opslaglock van Evidence gebruikt
# één 64-bits sleutel en deelt deze sleutelruimte met twee 32-bits sleutels niet.
_MARKET_CONCEPT_LOCK_SPACE = 0x41494D4D


def eodhd_client(settings: EodhdSettings) -> EodhdPort:
    """De echte leverancier; alleen het importpad maakt deze aan."""
    return EodhdClient(settings.api_key.get_secret_value(), settings.base_url)


def figure_reader(settings: Settings, ai: AiSettings) -> FigureReader:
    """De lezer van de gekozen provider (`AIMM_AI_PROVIDER`); geen fallback naar een andere."""
    if ai.provider == "claude":
        token = None if ai.claude_token is None else ai.claude_token.get_secret_value()
        return ClaudeFigureReader(token, ai.claude_model, forbidden=ai.anthropic_env)
    return CodexFigureReader(settings.codex_home)


def adviesschrijver(settings: Settings, ai: AiSettings) -> AdviesSchrijver:
    if ai.provider == "claude":
        token = None if ai.claude_token is None else ai.claude_token.get_secret_value()
        return ClaudeJsonReader(token, ai.claude_model, forbidden=ai.anthropic_env)
    return CodexJsonReader(settings.codex_home)


def report_finder(settings: Settings, ai: AiSettings) -> ReportFinder:
    """De zoeker van de gekozen provider (`AIMM_AI_PROVIDER`), zoals `figure_reader`; alleen
    met de zoektool van de provider."""
    if ai.provider == "claude":
        token = None if ai.claude_token is None else ai.claude_token.get_secret_value()
        return ClaudeReportFinder(token, ai.claude_model, forbidden=ai.anthropic_env)
    return CodexReportFinder(settings.codex_home)


def marktzoeker(settings: Settings, ai: AiSettings) -> MarketSearch:
    if ai.provider == "claude":
        token = None if ai.claude_token is None else ai.claude_token.get_secret_value()
        return ClaudeSearchJsonReader(token, ai.claude_model, forbidden=ai.anthropic_env)
    return CodexSearchJsonReader(settings.codex_home)


def reporting_source() -> ReportingSource:
    """De rapportagebron voor zoeken zonder database (CLI)."""
    return EsefSource()


def instrument_search(settings: EodhdSettings | None) -> SearchPort | None:
    """De leverancier voor zoeken in de API; zonder sleutel geen zoekadapter."""
    if settings is None:
        return None
    return EodhdClient(settings.api_key.get_secret_value(), settings.base_url)


def _evidence_listings(session: Session) -> Callable[[UUID], SourceListings]:
    """De bronnoteringen van een effect in dezelfde sessie als Evidence."""

    def find(security_id: UUID) -> SourceListings:
        security = Securities(PostgresSecuritiesStore(session)).get_security(security_id)
        return _source_listings(security, datetime.now(UTC), strict=False)

    return find


def _verplichting(leesbehoefte: tuple[Leesregel, ...]) -> dict[str, PeriodRequirement]:
    """De verplichting per begrip uit de leesbehoefte van de rekenkern (spec 41)."""
    catalogussleutels = {concept.key for concept in concepts()}
    perioden: dict[str, set[str]] = {}
    for regel in leesbehoefte:
        if regel.begrip not in catalogussleutels:
            raise ValueError(f"Onbekend catalogusbegrip in de leesbehoefte: {regel.begrip}")
        if regel.verplicht:
            perioden.setdefault(regel.begrip, set()).add(regel.periode)
    return {
        begrip: PeriodRequirement(
            "verplicht voor de rekenkern: " + ", ".join(sorted(soort)).replace("_", " "),
            fiscal_years=int("laatste_boekjaar" in soort),
            year_ends=int("laatste_jaareinde" in soort),
            reference_date="peildatum" in soort,
        )
        for begrip, soort in perioden.items()
    }


VERPLICHTING = _verplichting(LEESBEHOEFTE)
# Ook optionele begrippen blijven beschikbaar voor de broncontrole.
GELEZEN = frozenset(regel.begrip for regel in LEESBEHOEFTE)


class Runtime:
    def __init__(  # noqa: PLR0913 — elke externe adapter is in tests vervangbaar
        self,
        settings: Settings,
        *,
        alembic_ini: Path = Path("alembic.ini"),
        search: SearchPort | None = None,
        importer: EodhdPort | None = None,
        pdf_text: PdfText | None = None,
        reporting: ReportingSource | None = None,
        web: WebSource | None = None,
        figures: FigureReader | None = None,
        finder: ReportFinder | None = None,
        ai: AiSettings | None = None,
        contact: str = "",
        report_sources: tuple[str, ...] = REPORT_SOURCES,
        advies: AdviesSchrijver | None = None,
        markt: MarketSearch | None = None,
    ) -> None:
        connect_args = {"connect_timeout": _CONNECT_TIMEOUT_SECONDS}
        self._engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            hide_parameters=True,
            connect_args=connect_args,
        )
        # Readiness gebruikt steeds een nieuwe verbinding, zodat een hangende
        # poolverbinding de controle niet blokkeert.
        self._probe_engine = create_engine(
            settings.database_url,
            poolclass=NullPool,
            hide_parameters=True,
            connect_args=connect_args,
        )
        self._sessions = sessionmaker(self._engine, expire_on_commit=False)
        self._alembic_ini = alembic_ini
        self._documents = LocalDocumentFiles(settings.documents_dir)
        # Documentbestanden buiten elke transactie (use_cases.add_document en
        # verwijderen.document_verwijderen).
        self.document_storage = DocumentStorage(self._documents)
        # Tekstextractie buiten elke transactie (use_cases.run_extraction); één
        # pdftotext-adapter per proces, met de standaardlimieten tenzij een test ze zet.
        self.document_reader = DocumentReader(self._documents, pdf_text or PdfText())
        # Zoeken en expliciet importeren in de API; beide None zonder sleutel.
        self.search = search
        self.importer = importer
        # De rapportagebron (ESEF, openbaar en zonder sleutel); alleen zoeken naar de
        # rapportage-identiteit en expliciet importeren roepen die aan, buiten een transactie.
        self.reporting = reporting or EsefSource()
        # De webbron; alleen "document toevoegen vanaf URL" en "Rapporten zoeken" roepen die
        # aan, buiten een transactie. Het contactadres (`AIMM_CONTACT`) staat in de User-Agent.
        self.web_source = web or HttpWebSource(contact=contact)
        self.sec_company_facts = SecCompanyFacts(contact)
        # Cijfers uit documenten: één beurt van de CLI van de gekozen provider per
        # figure-run, buiten een transactie (use_cases.run_figure_run); alleen de
        # paginatekst gaat mee.
        self.figure_reader = figures or figure_reader(settings, ai or AiSettings())
        self.figure_run_recovery = FigureRunRecovery()
        self.opstartherstel = Opstartherstel()
        self.adviesschrijver = advies or adviesschrijver(settings, ai or AiSettings())
        self.marktbronnen = MarktBronnen(
            self.securities,
            self.evidence,
            self.normalization,
            self.document_storage,
            self.document_file_lock,
            self.web_source,
            self.document_reader,
            markt or marktzoeker(settings, ai or AiSettings()),
            self.marktbegrip_lock,
            self.importer,
            self.import_lock,
        )
        # Rapporten zoeken: de bronnenketen (`AIMM_REPORT_SOURCES`) in volgorde, buiten een
        # transactie (use_cases.run_report_search): `sec` leest de SEC-index, `model` is één
        # beurt met alleen de zoektool van de provider. De documenten haalt AIMM zelf op via
        # de webbron. De zoekrun legt de provider van `AIMM_AI_PROVIDER` vast.
        self.report_provider: FigureProvider = (ai or AiSettings()).provider
        named: dict[str, ReportFinder] = {
            "sec": SecReportFinder(contact),
            "model": finder or report_finder(settings, ai or AiSettings()),
        }
        self.report_finders = tuple(named[name] for name in report_sources)

    @contextmanager
    def securities(self) -> Iterator[Securities]:
        """Eén sessie en één transactie: commit bij normaal einde, anders rollback."""
        try:
            with self._sessions.begin() as session:
                yield Securities(PostgresSecuritiesStore(session))
        except IntegrityError as error:
            # Vang ook een gelijktijdige create na de preflight af, ná rollback.
            conflict = identity_conflict(error)
            if conflict is not None:
                raise conflict from None
            raise

    @contextmanager
    def backups(self) -> Iterator[Backups]:
        """Eén sessie en één transactie, zoals `securities`."""
        with self._sessions.begin() as session:
            yield Backups(PostgresBackupsStore(session))

    @contextmanager
    def evidence(self) -> Iterator[Evidence]:
        """Eén sessie en één transactie, zoals `securities`; zonder ruwe leveringen."""
        with self._sessions.begin() as session:
            yield self._evidence(session)

    @contextmanager
    def normalization(self) -> Iterator[Evidence]:
        """Als `evidence`, voor de normalisatiestap (import en hernormaliseren): alleen die
        leest de ruwe leveringen (bugfix trage-leesrequests)."""
        with self._sessions.begin() as session:
            yield self._evidence(session, PostgresDeliveryPayloads(session))

    def _evidence(
        self, session: Session, payloads: PostgresDeliveryPayloads | None = None
    ) -> Evidence:
        return Evidence(
            PostgresEvidenceStore(session),
            self._documents,
            _evidence_listings(session),
            VERPLICHTING,
            GELEZEN,
            payloads=payloads,
        )

    @contextmanager
    def equity_intelligence(self) -> Iterator[EquityIntelligence]:
        """Eén sessie en één transactie, zoals `securities`."""
        with self._sessions.begin() as session:
            yield EquityIntelligence(PostgresEquityIntelligenceStore(session))

    @contextmanager
    def analytics(self) -> Iterator[Runs]:
        """Transactie voor het persoonlijke beslisprofiel."""
        with self._sessions.begin() as session:
            yield Runs(PostgresRunStore(session))

    @contextmanager
    def dossier(self) -> Iterator[Dossier]:
        """De dossiermodules delen één sessie en één transactie."""
        with self._sessions.begin() as session:
            yield Dossier(
                Securities(PostgresSecuritiesStore(session)),
                self._evidence(session),
                EquityIntelligence(PostgresEquityIntelligenceStore(session)),
                Runs(PostgresRunStore(session)),
                PostgresOpdrachten(session),
                PostgresEersteAnalyses(session),
                PostgresMarktImports(session),
            )

    @contextmanager
    def import_lock(self) -> Iterator[None]:
        """Hoogstens één import tegelijk, ook over processen heen.

        Een advisory lock op een eigen verbinding zonder transactie: de leveranciersrequest
        valt zo buiten elke open transactie, en een afgebroken proces geeft de lock vrij
        doordat zijn verbinding sluit.
        """
        with self._probe_engine.connect() as raw:
            connection = raw.execution_options(isolation_level="AUTOCOMMIT")
            params = {"key": _IMPORT_LOCK_KEY}
            if not connection.scalar(text("SELECT pg_try_advisory_lock(:key)"), params):
                raise ImportBusyError
            try:
                yield
            finally:
                connection.execute(text("SELECT pg_advisory_unlock(:key)"), params)

    @contextmanager
    def document_file_lock(self, sha256: str) -> Iterator[None]:
        """Wacht op en houd het alleenrecht op het bestand met deze inhoud, over processen heen.

        Toevoegen (bestand schrijven tot en met de commit van het document) en het
        verwijderen van een ongebruikt bestand (controleren en verwijderen) lopen zo nooit
        door elkaar; zie `verwijderen.document_verwijderen`. Een advisory lock op een eigen
        verbinding zonder transactie, zoals `import_lock`; een afgebroken proces geeft de
        lock vrij doordat zijn verbinding sluit. Een andere inhoud met dezelfde eerste acht
        hextekens wacht onnodig mee; dat is alleen trager.
        """
        params = {
            "space": _DOCUMENT_FILE_LOCK_SPACE,
            "key": int.from_bytes(bytes.fromhex(sha256[:8]), signed=True),
        }
        with self._probe_engine.connect() as raw:
            connection = raw.execution_options(isolation_level="AUTOCOMMIT")
            connection.execute(text("SELECT pg_advisory_lock(:space, :key)"), params)
            try:
                yield
            finally:
                connection.execute(text("SELECT pg_advisory_unlock(:space, :key)"), params)

    @contextmanager
    def marktbegrip_lock(self, scope: str) -> Iterator[None]:
        """Wacht per begrip en valuta/onderneming, van laatste controle tot waarnemingscommit.

        Een aparte autocommitverbinding houdt zoeken en HTTP buiten databasetransacties.
        Bij afbreken sluit de verbinding en komt de sessielock ook vrij. Een hashbotsing
        laat alleen ongerelateerde imports onnodig op elkaar wachten.
        """
        params = {"space": _MARKET_CONCEPT_LOCK_SPACE, "scope": scope}
        with self._probe_engine.connect() as raw:
            connection = raw.execution_options(isolation_level="AUTOCOMMIT")
            connection.execute(text("SELECT pg_advisory_lock(:space, hashtext(:scope))"), params)
            try:
                yield
            finally:
                connection.execute(
                    text("SELECT pg_advisory_unlock(:space, hashtext(:scope))"), params
                )

    def expected_migration_heads(self) -> set[str]:
        script = ScriptDirectory.from_config(Config(str(self._alembic_ini)))
        return set(script.get_heads())

    def database_ready(self, expected_heads: set[str]) -> bool:
        """De database is bereikbaar en staat op de verwachte migratieversie."""
        try:
            with self._probe_engine.connect() as connection:
                connection.execute(
                    text("SELECT set_config('statement_timeout', :timeout, true)"),
                    {"timeout": _READY_STATEMENT_TIMEOUT},
                )
                current_heads = set(MigrationContext.configure(connection).get_current_heads())
        except SQLAlchemyError:
            return False
        return current_heads == expected_heads

    def dispose(self) -> None:
        self._engine.dispose()
        self._probe_engine.dispose()
