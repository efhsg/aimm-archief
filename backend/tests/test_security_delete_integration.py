"""Een aandeel met zijn hele dossier verwijderen, tegen PostgreSQL en een tijdelijke documentmap.

Risico's: een rij van het dossier die achterblijft, een rij of bestand van een ander aandeel
dat verdwijnt of verandert, een half verwijderd dossier na een fout, een verwijdering tijdens
een import, en een losse waarneming, keuze of snapshot die `aimm_app` toch kan wissen. Het
verwijderen zelf draait als `aimm_app`; opzet en controles als eigenaar `aimm_test`.
"""

import hashlib
from collections.abc import Iterator, Mapping
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import ProgrammingError
from test_security_identity import AHOLD, ASML

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import AuthSettings, Settings
from aimm.application.http import build_app
from aimm.evidence.adapters.files import LocalDocumentFiles
from aimm.evidence.api import DocumentStorage
from aimm.securities.adapters.postgres import PostgresSecuritiesStore
from aimm.securities.contracts import Security

pytestmark = pytest.mark.integration

_KEY = "e" * 64
_HEADERS = {"Authorization": f"Bearer {_KEY}"}
_SHARED = b"Jaarverslag 2025, synthetisch.\n\nTweede passage.\n"
_NOW = "2026-11-15T12:00:00+00:00"

# Per tabel de rijen van het dossier (:s aandeel, :c onderneming, :l noteringen). Elke tabel
# in de onderzochte schema's moet hier of bij de globale tabellen staan.
_RUNS = "SELECT id FROM analytics.runs WHERE security_id = :s"
_DOCS = "SELECT id FROM evidence.documents WHERE security_id = :s"
_OF_DOSSIER = {
    "securities.companies": "id = :c",
    "securities.securities": "id = :s",
    "securities.listings": "security_id = :s",
    "securities.provider_identifiers": "listing_id = ANY (:l)",
    "evidence.deliveries": "listing_id = ANY (:l)",
    "evidence.imports": "listing_id = ANY (:l)",
    "evidence.price_observations": "listing_id = ANY (:l)",
    "evidence.capital_actions": "listing_id = ANY (:l)",
    "evidence.financial_observations": "listing_id = ANY (:l)",
    "evidence.documents": "security_id = :s",
    "evidence.document_extractions": f"document_id IN ({_DOCS})",
    "evidence.document_passages": f"document_id IN ({_DOCS})",
    "evidence.document_origins": f"document_id IN ({_DOCS})",
    "evidence.document_withdrawals": f"document_id IN ({_DOCS})",
    "evidence.figure_runs": f"document_id IN ({_DOCS})",
    "evidence.citations": f"document_id IN ({_DOCS})",
    "evidence.report_searches": "security_id = :s",
    "evidence.fiscal_periods": "company_id = :c",
    "evidence.manual_observations": "company_id = :c",
    "evidence.observation_withdrawals": (
        "observation_id IN (SELECT id FROM evidence.manual_observations WHERE company_id = :c)"
    ),
    "evidence.figure_redeliveries": (
        "observation_id IN (SELECT id FROM evidence.manual_observations WHERE company_id = :c)"
    ),
    "evidence.choices": "company_id = :c",
    "evidence.choice_withdrawals": (
        "choice_id IN (SELECT id FROM evidence.choices WHERE company_id = :c)"
    ),
    "evidence.snapshots": "company_id = :c",
    "analytics.runs": "security_id = :s",
    "equity_intelligence.recommendations": f"run_id IN ({_RUNS})",
    "equity_intelligence.decisions": f"run_id IN ({_RUNS})",
    "equity_intelligence.notes": "security_id = :s",
    "securities.dossier_deletions": "security_id = :s",  # na elke commit leeg
}
_GLOBAL = {"analytics.beslisprofiel"}


@pytest.fixture
def runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    (tmp_path / "docs").mkdir()
    runtime = Runtime(Settings(database_url=test_database_url, documents_dir=tmp_path / "docs"))
    yield runtime
    runtime.dispose()


def _client(runtime: Runtime) -> TestClient:
    auth = AuthSettings(api_key=SecretStr(_KEY), web_origin="http://aimm-test.localhost")
    return TestClient(build_app(runtime, auth))


@pytest.fixture
def client(runtime: Runtime) -> TestClient:
    return _client(runtime)


def _execute(url: str, statements: str, **params: object) -> None:
    """Opdrachten gescheiden door een puntkomma, in één transactie."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            for statement in filter(str.strip, statements.split(";")):
                connection.execute(text(statement), params)
    finally:
        engine.dispose()


def _upload(client: TestClient, security_id: UUID, content: bytes) -> UUID:
    response = client.post(
        f"/api/v1/securities/{security_id}/documents",
        params={"filename": "bron.txt", "source_type": "jaarverslag"},
        content=content,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code == 201, response.text
    return UUID(response.json()["id"])


def _fill(client: TestClient, url: str, security: Security, unique: bytes) -> None:
    """Een volledig dossier: imports met koersen, dividenden en ESEF-waarnemingen, een
    boekjaar, een gedeeld document met herkomst, een uniek en ingetrokken document,
    waarnemingen en keuzes (ook ingetrokken), een snapshot en een notitie. Leveringen en
    feiten komen rechtstreeks in de tabellen: het verwijderen kijkt alleen naar de rijen, niet
    naar hoe ze ontstonden."""
    shared = _upload(client, security.id, _SHARED)
    withdrawn_document = _upload(client, security.id, unique)
    listing = security.listings[0].id
    company = security.company_id
    eod, esef = uuid4(), uuid4()
    observation, withdrawn_observation = uuid4(), uuid4()
    choice, withdrawn_choice = uuid4(), uuid4()
    _execute(
        url,
        """
        INSERT INTO evidence.deliveries
            (id, provider, listing_id, provider_code, dataset, content_hash, payload, fetched_at,
             report_id)
        VALUES (:eod, 'eodhd', :listing, 'AD.AS', 'eod', repeat('a', 64), '[]', :now, NULL),
               (:esef, 'esef', :listing, 'LEI', 'esef', repeat('b', 64), '[]', :now, 'r1');
        INSERT INTO evidence.imports
            (id, provider, listing_id, provider_code, dataset, endpoint, parameters, fetched_at,
             http_status, request_count, outcome, delivery_id, fact_count, normalization_version)
        VALUES (gen_random_uuid(), 'eodhd', :listing, 'AD.AS', 'eod', 'eod', '{}', :now,
                200, 1, 'published', :eod, 2, 1),
               (gen_random_uuid(), 'esef', :listing, 'LEI', 'esef', 'filings', '{}', :now,
                200, 1, 'published', :esef, 1, 1);
        INSERT INTO evidence.price_observations
            (delivery_id, normalization_version, listing_id, trade_date, close, currency)
        VALUES (:eod, 1, :listing, '2026-11-13', 30.5, 'EUR');
        INSERT INTO evidence.capital_actions
            (delivery_id, normalization_version, position, listing_id, kind, ex_date, amount,
             currency)
        VALUES (:eod, 1, 1, :listing, 'dividend', '2026-04-20', 0.6, 'EUR');
        INSERT INTO evidence.financial_observations
            (delivery_id, normalization_version, position, listing_id, concept, period_kind,
             provider_key, value, unit, currency, source_path, period_start, report_id)
        VALUES (:esef, 1, 1, :listing, 'netto_omzet', 'boekjaar', '2025-12-28', 1000, 'bedrag',
                'EUR', 'ifrs-full_Revenue', '2024-12-30', 'r1');
        INSERT INTO evidence.fiscal_periods
            (id, company_id, kind, label, start_date, end_date, source)
        VALUES (gen_random_uuid(), :company, 'boekjaar', '2025', '2024-12-30', '2025-12-28',
                'handmatig');
        INSERT INTO evidence.document_origins (document_id, requested_url, final_url, fetched_at)
        VALUES (:shared, 'https://example.org/jv', 'https://example.org/jv', :now);
        INSERT INTO evidence.document_withdrawals (document_id) VALUES (:withdrawn_document);
        INSERT INTO evidence.manual_observations
            (id, company_id, concept, period_kind, period_label, period_end, value, unit,
             currency, document_id, position, reason, recorded_at)
        VALUES (:observation, :company, 'netto_omzet', 'boekjaar', '2025', '2025-12-28', 1000,
                'bedrag', 'EUR', :shared, 1, 'jaarverslag', :now);
        INSERT INTO evidence.manual_observations
            (id, company_id, concept, period_kind, period_label, period_end, value, unit,
             currency, document_id, position, reason, recorded_at, figure_run_id, figure_line,
             figure_column, figure_shown, figure_scale)
        SELECT :withdrawn_observation, :company, 'eigen_vermogen', 'boekjaar', '2025',
               '2025-12-28', 400, 'bedrag', 'EUR', :shared, 2, 'automatisch', :now, f.id,
               'Equity 400', '2025', '400', 1
        FROM evidence.figure_runs f WHERE f.document_id = :shared;
        INSERT INTO evidence.figure_redeliveries (observation_id, run_id)
        SELECT :withdrawn_observation, f.id FROM evidence.figure_runs f
        WHERE f.document_id = :shared;
        INSERT INTO evidence.observation_withdrawals (observation_id, reason)
        VALUES (:withdrawn_observation, 'tikfout');
        INSERT INTO evidence.choices
            (id, company_id, concept, period_kind, period_label, period_end, value, unit,
             currency, source, origin, source_path, reason, recorded_at)
        VALUES (:choice, :company, 'netto_omzet', 'boekjaar', '2025', '2025-12-28', 1000,
                'bedrag', 'EUR', 'document', CAST(:observation AS text), 'positie 1', 'leidend',
                :now),
               (:withdrawn_choice, :company, 'netto_omzet', 'boekjaar', '2025', '2025-12-28',
                1000, 'bedrag', 'EUR', 'esef', 'r1', 'ifrs-full_Revenue', 'eerst', :now);
        INSERT INTO evidence.choice_withdrawals (choice_id, reason)
        VALUES (:withdrawn_choice, 'toch het document');
        INSERT INTO evidence.snapshots
            (id, company_id, reference_date, catalog_version, outcome, fingerprint,
             snapshot_values, completeness, recorded_at)
        VALUES (gen_random_uuid(), :company, '2026-11-15', 1, 'onvolledig', repeat('c', 64),
                '[]', '{}', :now);
        INSERT INTO analytics.runs
            (id, security_id, snapshot_id, assumptions, resolved_input, output,
             calculation_version, contract_version, input_hash, recorded_at)
        SELECT :run, :security, id, '{}', '{}', '{}', 1, '1.0', 'proef', :now
            FROM evidence.snapshots WHERE company_id = :company;
        INSERT INTO equity_intelligence.recommendations
            (id, run_id, tijdstip, uitkomst, these, dragende_aannames, tegenbewijs, auteur)
        VALUES (:advice, :run, :now, 'HOUDEN', 'Proefthese', ARRAY['Proefaanname'],
                'Proeftegenbewijs', 'Proef');
        INSERT INTO evidence.citations
            (id, document_id, position, extraction_run, location, text, cited_at)
        VALUES (gen_random_uuid(), :shared, 1, gen_random_uuid(), 'pagina 1', 'Proef', :now);
        INSERT INTO equity_intelligence.decisions
            (id, run_id, tijdstip, keuze, reden, aanbeveling_id)
        VALUES (gen_random_uuid(), :run, :now, 'HOUDEN', 'Proefreden', :advice);
        INSERT INTO equity_intelligence.notes
            (id, security_id, title, content, schema_version, revision, search_text,
             created_at, updated_at)
        VALUES (gen_random_uuid(), :security, 'Proef', '{"type": "doc"}', 1, 1, 'proef',
                :now, :now);
        INSERT INTO evidence.report_searches (id, security_id, status, started_at, finished_at,
            provider, candidates)
        VALUES (gen_random_uuid(), :security, 'gereed', :now, :now, 'codex',
                '[{"url": "https://example.org/jv", "period": "2025", "outcome": "toegevoegd"}]');
        """,
        run=uuid4(),
        advice=uuid4(),
        eod=eod,
        esef=esef,
        listing=listing,
        company=company,
        security=security.id,
        shared=shared,
        withdrawn_document=withdrawn_document,
        observation=observation,
        withdrawn_observation=withdrawn_observation,
        choice=choice,
        withdrawn_choice=withdrawn_choice,
        now=_NOW,
    )


def _dump(url: str) -> dict[str, set[str]]:
    """Elke rij van elke tabel in de dossierschema's, als JSON-tekst."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            tables = connection.execute(
                text(
                    "SELECT table_schema || '.' || table_name FROM information_schema.tables "
                    "WHERE table_schema IN "
                    "('securities', 'evidence', 'equity_intelligence', 'analytics') "
                    "AND table_type = 'BASE TABLE'"
                )
            ).scalars()
            return {
                table: set(
                    connection.execute(
                        text(f"SELECT to_jsonb(t)::text FROM {table} t")  # noqa: S608 — catalogus
                    ).scalars()
                )
                for table in tables
            }
    finally:
        engine.dispose()


def _of_dossier(url: str, security: Security) -> dict[str, int]:
    params = {
        "s": security.id,
        "c": security.company_id,
        "l": [listing.id for listing in security.listings],
    }
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            return {
                table: int(
                    connection.execute(
                        text(f"SELECT count(*) FROM {table} WHERE {where}"),  # noqa: S608 — vast
                        params,
                    ).scalar_one()
                )
                for table, where in _OF_DOSSIER.items()
            }
    finally:
        engine.dispose()


def _files(tmp_path: Path) -> list[Path]:
    return sorted(path for path in (tmp_path / "docs").rglob("*") if path.is_file())


def _file(tmp_path: Path, content: bytes) -> Path:
    sha256 = hashlib.sha256(content).hexdigest()
    return tmp_path / "docs" / sha256[:2] / sha256


def _app_url(url: str) -> str:
    """De test-URL waarmee elke verbinding omschakelt naar aimm_app, zoals de dienst `api`."""
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection:
            membership = tuple(
                connection.execute(
                    text(
                        "SELECT pg_has_role(current_user, 'aimm_app', 'SET'), "
                        "pg_has_role(current_user, 'aimm_app', 'USAGE')"
                    )
                ).one()
            )
    finally:
        engine.dispose()
    if membership != (True, False):
        pytest.fail(
            f"aimm_test moet zonder overerving kunnen omschakelen naar aimm_app, maar is "
            f"(SET, overerving) = {membership}; zie README: Databaserollen (AIMM_DB_TEST_AS_APP)"
        )
    as_app = make_url(url).update_query_dict({"options": "-c role=aimm_app"})
    return as_app.render_as_string(hide_password=False)


@pytest.fixture
def two_dossiers(
    runtime: Runtime, client: TestClient, test_database_url: str
) -> tuple[Security, Security]:
    ahold = use_cases.create_security(runtime.securities, AHOLD)
    asml = use_cases.create_security(runtime.securities, ASML)
    _fill(client, test_database_url, ahold, b"Alleen bij Ahold.\n")
    _fill(client, test_database_url, asml, b"Alleen bij ASML.\n")
    return ahold, asml


def test_delete_removes_the_whole_dossier_and_leaves_the_other_untouched(
    two_dossiers: tuple[Security, Security],
    runtime: Runtime,
    client: TestClient,
    test_database_url: str,
    tmp_path: Path,
) -> None:
    ahold, asml = two_dossiers
    before = _dump(test_database_url)
    assert set(before) == set(_OF_DOSSIER) | _GLOBAL
    assert len(before["analytics.beslisprofiel"]) == 1
    of_ahold = _of_dossier(test_database_url, ahold)
    empty = [table for table, count in of_ahold.items() if count == 0]
    assert empty == ["securities.dossier_deletions"]  # alleen binnen de verwijdertransactie
    assert _files(tmp_path) == sorted(
        _file(tmp_path, content)
        for content in (_SHARED, b"Alleen bij Ahold.\n", b"Alleen bij ASML.\n")
    )

    app_runtime = Runtime(
        Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path / "docs")
    )
    try:
        response = _client(app_runtime).delete(f"/api/v1/securities/{ahold.id}", headers=_HEADERS)
    finally:
        app_runtime.dispose()

    assert response.status_code == 204, response.text
    assert set(_of_dossier(test_database_url, ahold).values()) == {0}
    after = _dump(test_database_url)
    for table, rows in after.items():
        assert rows <= before[table], f"{table}: een rij is veranderd of bijgekomen"
        assert len(before[table]) - len(rows) == (0 if table in _GLOBAL else of_ahold[table]), table
    assert _files(tmp_path) == sorted(
        [_file(tmp_path, _SHARED), _file(tmp_path, b"Alleen bij ASML.\n")]
    )
    listed = client.get(f"/api/v1/securities/{asml.id}/documents", headers=_HEADERS).json()
    assert len(listed) == 2

    again = use_cases.create_security(runtime.securities, AHOLD)
    new_id = again.id
    assert client.get(f"/api/v1/securities/{new_id}/documents", headers=_HEADERS).json() == []
    assert client.get(f"/api/v1/securities/{new_id}/notes", headers=_HEADERS).json() == []


def test_a_failed_file_cleanup_leaves_only_an_orphan_file(
    two_dossiers: tuple[Security, Security],
    runtime: Runtime,
    test_database_url: str,
    tmp_path: Path,
) -> None:
    ahold, _ = two_dossiers

    class FailingFiles(LocalDocumentFiles):
        def remove(self, storage_ref: str) -> None:
            raise PermissionError(storage_ref)

    use_cases.delete_security(
        runtime.dossier,
        runtime.evidence,
        runtime.import_lock,
        DocumentStorage(FailingFiles(tmp_path / "docs")),
        runtime.document_file_lock,
        ahold.id,
    )

    assert set(_of_dossier(test_database_url, ahold).values()) == {0}
    assert _file(tmp_path, b"Alleen bij Ahold.\n").exists()  # een wees-bestand, aanvaardbaar


def test_a_failure_while_deleting_the_securities_rows_deletes_nothing(
    two_dossiers: tuple[Security, Security],
    runtime: Runtime,
    test_database_url: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ahold, _ = two_dossiers
    before = (_dump(test_database_url), _files(tmp_path))

    def failing(self: PostgresSecuritiesStore, security_id: UUID) -> bool:
        raise RuntimeError("opgewekte fout")

    monkeypatch.setattr(PostgresSecuritiesStore, "delete_security", failing)
    with pytest.raises(RuntimeError, match="opgewekte fout"):
        use_cases.delete_security(
            runtime.dossier,
            runtime.evidence,
            runtime.import_lock,
            runtime.document_storage,
            runtime.document_file_lock,
            ahold.id,
        )

    assert (_dump(test_database_url), _files(tmp_path)) == before


def test_a_running_import_or_another_security_refuses_and_changes_nothing(
    two_dossiers: tuple[Security, Security],
    runtime: Runtime,
    client: TestClient,
    test_database_url: str,
    tmp_path: Path,
) -> None:
    ahold, _ = two_dossiers
    url = f"/api/v1/securities/{ahold.id}"
    _execute(
        test_database_url,
        "INSERT INTO securities.securities (id, company_id, name, is_fictitious) "
        "VALUES (gen_random_uuid(), :company, 'Ahold preferent', false)",
        company=ahold.company_id,
    )
    before = (_dump(test_database_url), _files(tmp_path))

    with runtime.import_lock():
        busy = client.delete(url, headers=_HEADERS)
    shared = client.delete(url, headers=_HEADERS)

    # Twee weigeringen, elk herkenbaar aan het woord van de regel die gold.
    assert busy.status_code == shared.status_code == 409
    assert "import" in busy.json()["detail"]
    assert "aandeel" in shared.json()["detail"]
    assert (_dump(test_database_url), _files(tmp_path)) == before


def test_the_api_role_still_cannot_delete_a_single_observation_choice_or_snapshot(
    two_dossiers: tuple[Security, Security], test_database_url: str
) -> None:
    before = _dump(test_database_url)
    engine = create_engine(_app_url(test_database_url), hide_parameters=True)
    try:
        for table in (
            "evidence.choices",
            "evidence.snapshots",
            "evidence.manual_observations",
            "evidence.deliveries",
            "securities.securities",
            "securities.dossier_deletions",
        ):
            with engine.begin() as connection, pytest.raises(ProgrammingError) as refused:
                connection.execute(text(f"DELETE FROM {table}"))  # noqa: S608 — vaste lijst
            assert "permission denied" in str(refused.value), table
    finally:
        engine.dispose()
    assert _dump(test_database_url) == before


_SECURITIES_FN = "SELECT securities.delete_security(CAST(:s AS uuid))"
_EVIDENCE_FN = (
    "SELECT * FROM evidence.delete_dossier(CAST(:c AS uuid), CAST(:s AS uuid), CAST(:l AS uuid[]))"
)


def test_the_database_functions_only_delete_a_whole_dossier_together(
    two_dossiers: tuple[Security, Security], test_database_url: str
) -> None:
    """Beide functies los aangeroepen als aimm_app: alleen samen, in één transactie en met
    precies de scope die Securities wiste, verdwijnt iets; elke andere volgorde, combinatie of
    transactiegrens faalt en wijzigt niets (keuze 4)."""
    ahold, asml = two_dossiers
    company, listings = ahold.company_id, [listing.id for listing in ahold.listings]
    whole: Mapping[str, object] = {"c": company, "s": ahold.id, "l": listings}
    before = _dump(test_database_url)
    of_asml = _of_dossier(test_database_url, asml)
    engine = create_engine(_app_url(test_database_url), hide_parameters=True)

    def refused(*steps: tuple[str, Mapping[str, object]], immediate: bool = False) -> None:
        with pytest.raises(ProgrammingError) as error, engine.begin() as connection:
            if immediate:
                connection.execute(text("SET CONSTRAINTS securities.whole_dossier IMMEDIATE"))
            for statement, params in steps:
                connection.execute(text(statement), params)
        assert "heel dossier" in str(error.value)
        assert _dump(test_database_url) == before

    try:
        # Evidence zonder Securities, met elke scope, ook de volledige.
        alone: list[Mapping[str, object]] = [
            {"c": company, "s": None, "l": []},
            {"c": None, "s": ahold.id, "l": []},
            {"c": None, "s": None, "l": listings},
            whole,
        ]
        for scope in alone:
            refused((_EVIDENCE_FN, scope))
        # De reproductie uit de review: eerst Securities, dan Evidence met alleen de onderneming.
        securities: tuple[str, Mapping[str, object]] = (_SECURITIES_FN, {"s": ahold.id})
        refused(securities, (_EVIDENCE_FN, {"c": company, "s": None, "l": []}))
        # Onvolledige of gemengde scopes na Securities.
        wrong: list[Mapping[str, object]] = [
            {"c": company, "s": ahold.id, "l": []},
            {"c": company, "s": ahold.id, "l": None},
            {"c": company, "s": asml.id, "l": listings},
            {"c": asml.company_id, "s": ahold.id, "l": listings},
            {"c": company, "s": ahold.id, "l": [*listings, asml.listings[0].id]},
        ]
        for scope in wrong:
            refused(securities, (_EVIDENCE_FN, scope))
        records = "SELECT equity_intelligence.delete_analysis_records(:s)"
        runs = "SELECT analytics.delete_dossier(:s)"
        ahold_scope = {"s": ahold.id}
        asml_scope = {"s": asml.id}
        refused(securities, (records, asml_scope))
        # Ruim ook de runs op, zodat bij commit de onvolledige toestemming de fout bepaalt.
        refused(securities, (records, ahold_scope), (runs, ahold_scope))
        refused(
            securities,
            (_SECURITIES_FN, asml_scope),
            (records, ahold_scope),
            (runs, ahold_scope),
            (records, asml_scope),
            (runs, asml_scope),
            (_EVIDENCE_FN, whole),
        )
        # Een zelf ingevoegde toestemming kan aimm_app niet maken.
        with (
            pytest.raises(ProgrammingError, match="permission denied"),
            engine.begin() as connection,
        ):
            connection.execute(
                text(
                    "INSERT INTO securities.dossier_deletions "
                    "(security_id, company_id, listing_ids) VALUES (:s, :c, :l)"
                ),
                whole,
            )
        # De toestemming verbruiken zonder Evidence kan aimm_app ook niet: alleen Evidence
        # roept die afgeschermde Securities-functie aan.
        with (
            pytest.raises(ProgrammingError, match="permission denied"),
            engine.begin() as connection,
        ):
            connection.execute(text(_SECURITIES_FN), {"s": ahold.id})
            connection.execute(
                text(
                    "SELECT securities.consume_dossier_deletion("
                    "CAST(:c AS uuid), CAST(:s AS uuid), CAST(:l AS uuid[]))"
                ),
                whole,
            )
        assert _dump(test_database_url) == before
        # Evidence twee keer of de controle direct laten gelden helpt niet. De runs gaan eerst:
        # een run verwijst naar haar snapshot (migratie 0031).
        refused(
            securities,
            (records, ahold_scope),
            (runs, ahold_scope),
            (_EVIDENCE_FN, whole),
            (_EVIDENCE_FN, whole),
        )
        refused(securities, (_EVIDENCE_FN, whole), immediate=True)

        # Samen, met precies de scope, in één transactie: het dossier verdwijnt.
        with engine.begin() as connection:
            connection.execute(text(_SECURITIES_FN), {"s": ahold.id})
            connection.execute(text(records), ahold_scope)
            connection.execute(text(runs), ahold_scope)
            connection.execute(text(_EVIDENCE_FN), whole)
    finally:
        engine.dispose()
    left = {table: n for table, n in _of_dossier(test_database_url, ahold).items() if n}
    assert left == {"equity_intelligence.notes": 1}  # notities wist Equity Intelligence zelf
    assert _of_dossier(test_database_url, asml) == of_asml
    after = _dump(test_database_url)
    assert all(after[table] <= before[table] for table in before)
