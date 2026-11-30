"""Onderbouwing van een aanbeveling met onveranderlijke citaten (R2, Resultaat 2).

Risico's: een ongeldige of vreemde bron die toch een advies oplevert, een citaat dat na een
nieuwe extractie andere tekst toont of bij een andere revisie hoort, en een geciteerd
document dat wordt gewist (ook bij een gelijktijdige vastlegging).
"""

import copy
import io
import json
import sys
import threading
from datetime import date
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from legacy_advies_fixture import vooraf_vullen, vooraf_vullen_cli
from test_aanbevelingsopdracht import advies_json
from test_aanbevelingsopdracht_integration import dekking
from test_keuze_snapshot_integration import client, runtime
from test_runopslag_integration import (
    Analyse,
    _aannames,
    _geslaagd,
    _nieuwe_run,
    _snapshot,
    analyse,
)
from test_security_identity import ASML
from test_waarneming_integration import (
    _HEADERS,
    _NOW,
    _TEXT,
    _calendar,
    _documents,
    _race,
    _scalar,
    _security,
    _upload,
)

from aimm.application import cli
from aimm.application.bootstrap import Runtime
from aimm.application.verwijderen import Bevestiging, Ingetrokken, document_verwijderen
from aimm.equity_intelligence.contracts import (
    Aanbeveling,
    AanbevelingInput,
    InvalidOnderbouwingError,
)
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.evidence.contracts import Document, ExtractedText

__all__ = ("analyse", "client", "runtime")

pytestmark = pytest.mark.integration

_ADVIES = {
    "uitkomst": "HOUDEN",
    "these": "De kasstroom ondersteunt de positie.",
    "dragende_aannames": ["EBIT-marge 10%"],
    "tegenbewijs": "Een terugval onder 8% ontkracht de these.",
    "auteur": "Integratieproef",
}


def _aantallen(url: str) -> object:
    """Aanbevelingen, citaten, intrekkingen van documenten en documenten."""
    return _scalar(
        url,
        "SELECT array[(SELECT count(*) FROM equity_intelligence.recommendations), "
        "(SELECT count(*) FROM evidence.citations), "
        "(SELECT count(*) FROM evidence.document_withdrawals), "
        "(SELECT count(*) FROM evidence.documents)]",
    )


def _risico(document_id: object, positie: object = 2, **veld: object) -> dict[str, object]:
    return {
        "risico": {
            "tekst": "Prijsdruk: raakt de marge.",
            "bronnen": [{"document_id": str(document_id), "positie": positie}],
        }
        | veld
    }


def _veld(veld: str, document_id: object, positie: int) -> dict[str, object]:
    tekst = {"omzetblootstelling": "Omzet: vooral uit de VS.", "deeloordelen": "Deeloordeel: VS."}
    return {
        veld: {
            "tekst": tekst[veld],
            "bronnen": [{"document_id": str(document_id), "positie": positie}],
        }
    }


def _invoer(onderbouwing: object) -> AanbevelingInput:
    return AanbevelingInput(
        "HOUDEN",
        "De kasstroom ondersteunt de positie.",
        ("EBIT-marge 10%",),
        "Een terugval onder 8% ontkracht de these.",
        "Integratieproef",
        onderbouwing=onderbouwing,
    )


def _opzet(runtime: Runtime, client: TestClient, analyse: Analyse) -> tuple[UUID, str, str, str]:
    effect = _security(runtime)
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames())
    document = _upload(client, effect)
    vreemd = _upload(client, _security(runtime, ASML), b"Ander effect.\n\nTweede passage.\n")
    return effect, run, document, vreemd


def test_onderbouwing_weigert_ongeldige_invoer_en_bewaart_tekst_vindplaats_en_revisie(  # noqa: PLR0913, PLR0917, PLR0915 — CLI-weigeringen en citatenketen
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> None:
    effect, run, document, vreemd = _opzet(runtime, client, analyse)

    def advies(**velden: object) -> tuple[int, str, str]:
        return vooraf_vullen_cli(runtime, run, _ADVIES | velden)

    weigeringen: list[dict[str, Any]] = [
        {"onderbouwing": {"sector": {"tekst": "x", "bronnen": []}}},
        {"onderbouwingg": {}},
        {"onderbouwing": _risico(document, tekst="   ")},
        {"onderbouwing": _risico(document, bronnen=[])},
        {"onderbouwing": _risico(document, tekst="x" * 301)},
        {"onderbouwing": _risico(document, tekst=5)},
        {"onderbouwing": _risico(5)},
        {"onderbouwing": _risico(document, positie=0)},
        {"onderbouwing": _risico(document, positie=2.0)},
        {"onderbouwing": _risico(document, positie="2")},
        {"onderbouwing": _risico(uuid4())},
        {"onderbouwing": _risico(vreemd)},
        {"onderbouwing": _risico(document, positie=3)},
        # Rapport-lacunes: een bron van een ander effect bij een nieuw veld.
        {"onderbouwing": _risico(document) | _veld("omzetblootstelling", vreemd, 1)},
        {"onderbouwing": _veld("deeloordelen", vreemd, 2)},
    ]
    _calendar(runtime, effect)
    dekking(runtime, test_database_url, effect, UUID(document), date(2026, 11, 3))
    basis = advies_json()
    bron = {"document_id": document, "positie": 1}
    basis["dragende_aannames"][0]["bronnen"] = [bron]
    for deel in basis["onderbouwing"].values():
        deel["bronnen"] = [bron]

    def echte_cli(raw: dict[str, Any]) -> tuple[int, str, str]:
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(raw)))
        status = cli._run(
            runtime, cli._parser().parse_args(["aanbeveling", "vastleggen", run]), None
        )
        uitvoer = capsys.readouterr()
        return status, uitvoer.out, uitvoer.err

    for velden in weigeringen:
        raw = copy.deepcopy(basis)
        raw.update(velden)
        if "onderbouwing" in velden:
            raw["onderbouwing"] = basis["onderbouwing"] | velden["onderbouwing"]
        status, uitvoer, reden = echte_cli(raw)
        assert (status, uitvoer) == (1, ""), velden
        assert reden, velden
        assert _aantallen(test_database_url) == [0, 0, 0, 2], velden
    assert _aantallen(test_database_url) == [0, 0, 0, 2]

    assert advies(these="t" * 2000)[0] == 0
    assert advies(onderbouwing={})[0] == 0
    geldig = _geslaagd(
        advies(
            onderbouwing=_risico(document)
            | {"kans": {"tekst": "x" * 300, "bronnen": [{"document_id": document, "positie": 1}]}}
            | _veld("omzetblootstelling", document, 1)
            | _veld("deeloordelen", document, 2)
        )
    )
    assert _aantallen(test_database_url) == [3, 4, 0, 2]

    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).json()
    nieuwste, leeg, lang = detail["aanbevelingen"]
    assert nieuwste["id"] == geldig.split()[1]
    assert (leeg["onderbouwing"], lang["onderbouwing"]) == ([], [])
    assert [(r["veld"], r["tekst"][:5]) for r in nieuwste["onderbouwing"]] == [
        ("risico", "Prijs"),
        ("kans", "xxxxx"),
        ("omzetblootstelling", "Omzet"),
        ("deeloordelen", "Deelo"),
    ]
    citaat = UUID(nieuwste["onderbouwing"][0]["bronnen"][0]["citaat_id"])
    alle = tuple(UUID(r["bronnen"][0]["citaat_id"]) for r in nieuwste["onderbouwing"])
    with runtime.evidence() as evidence:
        voor = evidence.citations((citaat,))[citaat]
        alle_voor = evidence.citations(alle)
        start = evidence.start_extraction(effect, UUID(document), _NOW)
        evidence.record_extraction(
            UUID(document),
            start.run_id,
            ExtractedText("aimm-text", None, ("Herzien eerste deel.", "Herzien tweede deel.")),
            _NOW,
        )
    with runtime.evidence() as evidence:
        na = evidence.citations((citaat,))[citaat]
        alle_na = evidence.citations(alle)
        passage = evidence.passage(effect, UUID(document), 2)
    assert (voor.text, voor.location, voor.position) == ("Netto-omzet 1.000.", "passage 2", 2)
    assert na == voor
    # Beide nieuwe velden: tekst, vindplaats en revisie ongewijzigd na de herextractie.
    assert alle_na == alle_voor and len(alle_na) == 4
    assert [(alle_na[c].location, alle_na[c].extraction_run) for c in alle[2:]] == [
        ("passage 1", voor.extraction_run),
        ("passage 2", voor.extraction_run),
    ]
    opnieuw = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).json()
    assert opnieuw["aanbevelingen"][0]["onderbouwing"] == nieuwste["onderbouwing"]
    assert passage.text == "Herzien tweede deel."
    assert voor.extraction_run != start.run_id
    privileges = _scalar(
        test_database_url,
        "SELECT array_agg(has_table_privilege('aimm_app', 'evidence.citations', p) ORDER BY p) "
        "FROM unnest(array['DELETE', 'INSERT', 'UPDATE']) p",
    )
    assert privileges == [False, True, False]


def test_verwijderen_trekt_een_alleen_door_advies_geciteerd_document_in(
    runtime: Runtime, client: TestClient, analyse: Analyse, test_database_url: str
) -> None:
    effect, run, document, _ = _opzet(runtime, client, analyse)
    advies = _invoer(_risico(document))
    vooraf_vullen(runtime.dossier, UUID(run), advies)

    verwijderd = client.delete(_documents(effect, document), headers=_HEADERS)
    bestand = client.get(_documents(effect, document), headers=_HEADERS)
    lijst = client.get(_documents(effect), headers=_HEADERS).json()

    assert verwijderd.status_code == 200
    assert verwijderd.json()["withdrawn_at"] is not None
    assert [(t["soort"], t["analysenummer"]) for t in verwijderd.json()["tegenhouders"]] == [
        ("citaat", 1)
    ]
    assert (bestand.status_code, bestand.content) == (200, _TEXT)
    (bewaard,) = (d for d in lijst if d["id"] == document)
    assert bewaard["gevolgen"]["tegenhouders"] == verwijderd.json()["tegenhouders"]
    assert (bewaard["filename"], bewaard["source_type"]) == ("bron.txt", "jaarverslag")
    assert _aantallen(test_database_url) == [1, 1, 1, 2]


@pytest.mark.parametrize("delete_first", [False, True])
def test_gelijktijdig_vastleggen_en_verwijderen_laat_geen_citaat_zonder_document(  # noqa: PLR0913, PLR0917 — fixtures
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
    delete_first: bool,
) -> None:
    effect, run, document, _ = _opzet(runtime, client, analyse)
    advies = _invoer(_risico(document))
    uitkomsten: dict[str, object] = {}

    def vastleggen() -> None:
        try:
            uitkomsten["advies"] = vooraf_vullen(runtime.dossier, UUID(run), advies)
        except InvalidOnderbouwingError as error:
            uitkomsten["advies"] = error

    def verwijderen() -> None:
        uitkomsten["verwijderen"] = document_verwijderen(
            runtime.dossier,
            runtime.evidence,
            runtime.document_storage,
            runtime.document_file_lock,
            effect,
            UUID(document),
            Bevestiging("verwijderen"),
        )

    _race(
        runtime,
        monkeypatch,
        delete_first,
        threading.Thread(target=vastleggen),
        threading.Thread(target=verwijderen),
    )

    if delete_first:
        assert uitkomsten["verwijderen"] is None
        assert isinstance(uitkomsten["advies"], InvalidOnderbouwingError)
        assert _aantallen(test_database_url) == [0, 0, 0, 1]
    else:
        assert isinstance(uitkomsten["advies"], Aanbeveling)
        ingetrokken = uitkomsten["verwijderen"]
        assert isinstance(ingetrokken, Ingetrokken)
        assert ingetrokken.document.withdrawn_at is not None
        assert [t.soort for t in ingetrokken.tegenhouders] == ["citaat"]
        assert _aantallen(test_database_url) == [1, 1, 1, 2]
    wezen = _scalar(
        test_database_url,
        "SELECT count(*) FROM evidence.citations c "
        "LEFT JOIN evidence.documents d ON d.id = c.document_id WHERE d.id IS NULL",
    )
    assert wezen == 0


def test_herextractie_tijdens_vastleggen_houdt_tekst_bij_de_vastgelegde_revisie(
    runtime: Runtime, client: TestClient, analyse: Analyse, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Een nieuwe extractie die tussen de controle en het citeren vastlegt: het citaat
    bewaart de tekst en vindplaats van precies de revisie die het noemt."""
    effect, run, document, _ = _opzet(runtime, client, analyse)
    origineel = PostgresEvidenceStore.lock_document
    revisie: dict[str, UUID] = {}

    def met_herextractie(
        store: PostgresEvidenceStore, security_id: UUID, document_id: UUID, *, exclusive: bool
    ) -> Document | None:
        gevonden = origineel(store, security_id, document_id, exclusive=exclusive)
        if not exclusive and not revisie:

            def herextraheer() -> None:
                with runtime.evidence() as evidence:
                    start = evidence.start_extraction(effect, document_id, _NOW)
                with runtime.evidence() as evidence:
                    evidence.record_extraction(
                        document_id,
                        start.run_id,
                        ExtractedText("aimm-text", None, ("Eerste.", "Tweede, herzien.")),
                        _NOW,
                    )
                revisie["run"] = start.run_id

            thread = threading.Thread(target=herextraheer)
            thread.start()
            thread.join(30)
        return gevonden

    monkeypatch.setattr(PostgresEvidenceStore, "lock_document", met_herextractie)
    advies = _invoer(_risico(document))
    vastgelegd = vooraf_vullen(runtime.dossier, UUID(run), advies)

    citaat_id = vastgelegd.onderbouwing[0].bronnen[0].citaat_id
    with runtime.evidence() as evidence:
        citaat = evidence.citations((citaat_id,))[citaat_id]
    assert (citaat.extraction_run, citaat.text, citaat.location) == (
        revisie["run"],
        "Tweede, herzien.",
        "passage 2",
    )
