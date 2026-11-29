"""Runopslag, herhaling en varianten via de CLI en echte PostgreSQL-rechten."""

import io
import json
import socket
import sys
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from threading import Event
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import ProgrammingError
from test_analytics import JAAR, _ev_invoer, _invoer, _met_verkoop, _verkoop
from test_evidence_integration import _import as import_market
from test_keuze_snapshot_integration import (
    _NOW,
    _chosen,
    _setup,
    client,
    runtime,
)
from test_security_delete_integration import _execute
from test_security_identity import ASML
from test_waarneming_integration import _HEADERS, _KEY, _app_url, _cli, _client, _scalar, _security

from aimm.analytics.api import CALCULATION_VERSION, CONTRACTVERSIE, bereken
from aimm.analytics.contracts import FcfeVerkoop
from aimm.analytics.run_contracts import Document, Json, Run
from aimm.analytics.runs import json_tekst, json_waarde, lees_document
from aimm.application import use_cases
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.bootstrap import Runtime
from aimm.application.config import Settings
from aimm.equity_intelligence.adapters.postgres import PostgresEquityIntelligenceStore
from aimm.equity_intelligence.contracts import AanbevelingInput
from aimm.evidence.contracts import Snapshot

__all__ = ("client", "runtime")

pytestmark = pytest.mark.integration
_AANNAMES = Path(__file__).parent / "fixtures/analytics-aannamebestand.json"
type Analyse = Callable[..., tuple[int, str, str]]


@pytest.fixture
def analyse(
    runtime: Runtime, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> Analyse:
    def opdracht(*args: str, aannames: Document | None = None) -> tuple[int, str, str]:
        if aannames is not None:
            monkeypatch.setattr(sys, "stdin", io.StringIO(json_tekst(aannames, behoud_schaal=True)))
        return _cli(runtime, capsys, "analyse", *args)

    return opdracht


@pytest.fixture
def app_runtime(test_database_url: str, tmp_path: Path) -> Iterator[Runtime]:
    runtime = Runtime(Settings(database_url=_app_url(test_database_url), documents_dir=tmp_path))
    yield runtime
    runtime.dispose()


def _aannames() -> Document:
    return lees_document(_AANNAMES.read_text())


def _snapshot(runtime: Runtime, effect: UUID, dag: date = date(2026, 11, 3)) -> Snapshot:
    return use_cases.make_snapshot(runtime.securities, runtime.evidence, effect, dag, _NOW).snapshot


def _geslaagd(resultaat: tuple[int, str, str]) -> str:
    status, uitvoer, fout = resultaat
    assert status == 0, fout or uitvoer
    return uitvoer


def _nieuwe_run(analyse: Analyse, snapshot: Snapshot, effect: UUID, aannames: Document) -> str:
    return _geslaagd(
        analyse("run", "--effect", str(effect), "--snapshot", str(snapshot.id), aannames=aannames)
    ).split()[1]


def _variant(analyse: Analyse, ouder: str, aannames: Document, *args: str) -> str:
    return _geslaagd(analyse("variant", ouder, *args, aannames=aannames)).split()[1]


def _rij(url: str, run: str) -> object:
    query = f"SELECT r::text FROM analytics.runs r WHERE id = '{UUID(run)}'"  # noqa: S608
    return _scalar(url, query)


def _marge(aannames: Document, *, met_reden: bool = True) -> None:
    scenarios = aannames["scenarios"]
    assert isinstance(scenarios, list)
    basis = next(s for s in scenarios if isinstance(s, dict) and s["rol"] == "basis")
    assert isinstance(basis, dict)
    jaren = basis["jaren"]
    assert isinstance(jaren, list) and isinstance(jaren[2], dict)
    jaren[2]["ebitmarge"] = (
        {"waarde": ".15", "reden": "Lagere bedrijfskosten"} if met_reden else ".15"
    )


def test_herhaal_en_rechten(
    runtime: Runtime, app_runtime: Runtime, test_database_url: str, analyse: Analyse
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    made = use_cases.analyse_run(
        app_runtime.dossier, _aannames(), effect_id=effect, snapshot_id=snapshot.id
    )
    run = str(made.run.id)
    voor = _rij(test_database_url, run)
    assert "0 verschillen" in _geslaagd(analyse("herhaal", run))
    assert _rij(test_database_url, run) == voor

    for sql in (
        "UPDATE analytics.runs SET calculation_version = 99",
        "DELETE FROM analytics.runs",
        f"SELECT analytics.delete_dossier('{effect}')",
    ):
        with pytest.raises(ProgrammingError) as geweigerd:
            _execute(_app_url(test_database_url), sql)
        assert getattr(geweigerd.value.orig, "sqlstate", None) == "42501"
    assert _rij(test_database_url, run) == voor

    _execute(
        test_database_url,
        """UPDATE analytics.runs SET output =
            jsonb_set(output, '{gewogen,irr,waarde}', '0.259921050'::jsonb)""",
    )
    assert "0 verschillen" in _geslaagd(analyse("herhaal", run))
    _execute(
        test_database_url,
        """UPDATE analytics.runs SET output =
            jsonb_set(jsonb_set(jsonb_set(output, '{gewogen,irr,waarde}', '0.3'::jsonb),
                '{gewogen,irr,status}', '"gewijzigd"'::jsonb),
                '{omgekeerde_toets,vaste_invoer,peildatum,dag}', '20'::jsonb)""",
    )
    status, uitvoer, _ = analyse("herhaal", run)
    assert status == 1 and "3 verschillen" in uitvoer
    assert "gewogen.irr.waarde" in uitvoer and "gewogen.irr.status" in uitvoer
    assert "omgekeerde_toets.vaste_invoer.peildatum.dag" in uitvoer

    _execute(test_database_url, "UPDATE analytics.runs SET calculation_version = 99")
    status, _, fout = analyse("herhaal", run)
    assert status == 1 and "Opgeslagen rekenversie 99" in fout
    assert f"huidige rekenversie {CALCULATION_VERSION}" in fout
    assert f"contractversie {CONTRACTVERSIE}" in fout


def test_vorige_runversies_blijven_ongewijzigd(
    runtime: Runtime, test_database_url: str, analyse: Analyse, client: TestClient
) -> None:
    effect = _security(runtime)
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames())
    _execute(
        test_database_url,
        """UPDATE analytics.runs SET calculation_version = 2, contract_version = '2.0',
            output = jsonb_set(output - 'gewogen_omslagmultiple' - 'omslag_k_e',
                '{scenarios}', (SELECT jsonb_agg(scenario - 'omslagmultiple' - 'horizonbrug'
                    ORDER BY positie) FROM jsonb_array_elements(output->'scenarios')
                    WITH ORDINALITY AS s(scenario, positie)))""",
    )
    voor = _rij(test_database_url, run)
    toon = _geslaagd(analyse("toon", run))
    assert "Rekenversie 2 · contractversie 2.0" in toon
    assert "Multiples van P[H]" in toon and "Gewogen koopgrens K(q)" in toon
    assert "Omslag" not in toon and "omslagmultiple" not in toon
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).json()
    assert detail["rekenversie"] == 2 and detail["contractversie"] == "2.0"
    assert detail["gewogen_omslagmultiple"] is detail["omslag_k_e"] is None
    assert all(s["omslagmultiple"] is s["horizonbrug"] is None for s in detail["scenarios"])
    assert _rij(test_database_url, run) == voor
    status, _, fout = analyse("herhaal", run)
    assert status == 1
    assert "Opgeslagen rekenversie 2 en contractversie 2.0" in fout
    assert f"huidige rekenversie {CALCULATION_VERSION} en contractversie {CONTRACTVERSIE}" in fout
    assert _rij(test_database_url, run) == voor


def test_v5_run_herhaal_weigert_met_beide_rekenversies(
    runtime: Runtime, test_database_url: str, analyse: Analyse
) -> None:
    effect = _security(runtime)
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames())
    _execute(test_database_url, "UPDATE analytics.runs SET calculation_version = 5")
    voor = _rij(test_database_url, run)
    status, _, fout = analyse("herhaal", run)
    assert status == 1 and "Opgeslagen rekenversie 5 en contractversie" in fout
    assert CALCULATION_VERSION == 8 and "huidige rekenversie 8" in fout
    assert _rij(test_database_url, run) == voor


def test_v4_run_blijft_leesbaar_en_herhaal_weigert(
    runtime: Runtime, test_database_url: str, analyse: Analyse, client: TestClient
) -> None:
    effect = _security(runtime)
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames())
    _execute(
        test_database_url,
        """UPDATE analytics.runs SET calculation_version = 4,
            output = jsonb_set(
                (output - 'gewicht_verliesscenarios')
                    || jsonb_build_object('modelverlieskans', output->'gewicht_verliesscenarios'),
                '{modelverdeling}',
                ((output->'modelverdeling') - 'gewogen_irr')
                    || jsonb_build_object('mean', output->'modelverdeling'->'gewogen_irr'))""",
    )
    voor = _rij(test_database_url, run)
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).json()
    assert detail["rekenversie"] == 4
    assert detail["uitkeringsrendement"]["totaal"]["status"] == "niet van toepassing"
    assert detail["gevoeligheden"]["status"] == "niet van toepassing"
    status, _, fout = analyse("herhaal", run)
    assert status == 1 and "Opgeslagen rekenversie 4 en contractversie" in fout
    assert f"huidige rekenversie {CALCULATION_VERSION}" in fout
    assert _rij(test_database_url, run) == voor


def test_verkoopverwijzing_zonder_minderheidsbelang_geeft_geen_run(
    runtime: Runtime, test_database_url: str, analyse: Analyse
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    aannames = _aannames()
    scenarios = aannames["scenarios"]
    assert isinstance(scenarios, list) and isinstance(scenarios[0], dict)
    scenarios[0]["verkoopaanname"] = {"naam": "EV/EBITDA", "ev_ebitda": 6}
    aannames["ev_posten"] = {
        begrip: {"snapshot": begrip, "periode": "niet in snapshot"}
        for begrip in ("kortlopende_beleggingen", "minderheidsbelangen")
    }
    status, _, fout = analyse(
        "run", "--effect", str(effect), "--snapshot", str(snapshot.id), aannames=aannames
    )
    assert status == 1
    assert 'ev_posten.minderheidsbelangen: {"periode":"niet in snapshot","snapshot":' in fout
    assert '"minderheidsbelangen"} ontbreekt in het snapshot' in fout
    assert _scalar(test_database_url, "SELECT count(*) FROM analytics.runs") == 0


def test_varianten_en_identiteit(  # noqa: PLR0915 — varianten en hun leesuitkomst delen de ouder
    runtime: Runtime,
    test_database_url: str,
    analyse: Analyse,
    capsys: pytest.CaptureFixture[str],
    client: TestClient,
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    aannames = _aannames()
    ouder = _nieuwe_run(analyse, snapshot, effect, aannames)
    voor = _rij(test_database_url, ouder)
    assert (
        _geslaagd(
            analyse(
                "run", "--effect", str(effect), "--snapshot", str(snapshot.id), aannames=aannames
            )
        ).strip()
        == f"Run {ouder} (bestaand)"
    )
    tweede = _snapshot(runtime, effect, date(2026, 11, 4))
    ouder_twee = _nieuwe_run(analyse, tweede, effect, aannames)
    assert ouder_twee != ouder

    _marge(aannames)
    variant = _variant(analyse, ouder, aannames)
    variant_twee = _variant(analyse, ouder_twee, aannames, "--snapshot", str(snapshot.id))
    assert variant != variant_twee
    for kind, verwacht in ((variant, ouder), (variant_twee, ouder_twee)):
        query = f"SELECT parent_id FROM analytics.runs WHERE id = '{UUID(kind)}'"  # noqa: S608
        assert _scalar(test_database_url, query) == UUID(verwacht)
    toon = _geslaagd(analyse("toon", variant))
    assert _wijzigingen(toon) == [
        '  scenarios[basis].jaren[3].ebitmarge · oud {"waarde":0.1}'
        ' · nieuw {"reden":"Lagere bedrijfskosten","waarde":0.15}'
    ]
    toon_ouder = _geslaagd(analyse("toon", ouder))
    with capsys.disabled():
        print(toon_ouder, toon, sep="\n")

    aannames = _aannames()
    methode = aannames["methode"]
    assert isinstance(methode, dict)
    methode["uitkeringsbasis"] = {"waarde": "capaciteit", "reden": "Toets uitkeringsruimte"}
    methode_run = _variant(analyse, ouder, aannames)
    assert [
        regel.split(" · ")[0] for regel in _wijzigingen(_geslaagd(analyse("toon", methode_run)))
    ] == ["  methode.uitkeringsbasis"]
    del methode["uitkeringsbasis"]
    status, _, fout = analyse(
        "run", "--effect", str(effect), "--snapshot", str(snapshot.id), aannames=aannames
    )
    assert status == 1 and "methode.uitkeringsbasis" in fout

    aannames = _aannames()
    _marge(aannames, met_reden=False)
    status, _, fout = analyse("variant", ouder, aannames=aannames)
    assert status == 1 and "scenarios[basis].jaren[3].ebitmarge" in fout
    assert _scalar(test_database_url, "SELECT count(*) FROM analytics.runs") == 5

    assert _methoderedenwissel(analyse, ouder) == [
        '  methode · oud {"reden":"Beleid als basis"} · nieuw {"reden":"Beleid herbevestigd"}'
    ]

    aannames = _aannames()
    aannames["beslissende_lacunes"] = {
        "waarde": ["Kredietvoorwaarden ontbreken"],
        "reden": "Convenanten opvragen",
    }
    geblokkeerd = _variant(analyse, ouder, aannames)
    toon_geblokkeerd = _geslaagd(analyse("toon", geblokkeerd))
    grensregels = [regel for regel in toon_geblokkeerd.splitlines() if "Gewogen koopgrens" in regel]
    assert len(grensregels) == 2
    assert all(
        "geblokkeerd" in regel and "Kredietvoorwaarden ontbreken" in regel for regel in grensregels
    )
    assert '"waarde"' not in grensregels[0] and '"verschil"' not in grensregels[1]
    detail = client.get(
        f"/api/v1/securities/{effect}/analyses/{geblokkeerd}", headers=_HEADERS
    ).json()
    grens = detail["samenvatting"]["koopgrens"]
    assert grens["status"] == "geblokkeerd" and "waarde" not in grens
    assert any("Kredietvoorwaarden ontbreken" in reden for reden in grens["redenen"])
    assert detail["samenvatting"]["q_bij_p0"] == "geblokkeerd"
    assert all("waarde" not in s["koopgrens"] for s in detail["scenarios"])
    effect_grens = next(e["uitkomst"] for e in detail["effect"] if e["maat"] == "K(q)")
    assert effect_grens["nieuw"] == grens and "verschil" not in effect_grens

    aannames["beslissende_lacunes"] = {"waarde": [], "reden": "Convenanten zijn vastgesteld"}
    vrijgegeven = _variant(analyse, geblokkeerd, aannames)
    wijziging = _wijzigingen(_geslaagd(analyse("toon", vrijgegeven)))
    assert wijziging == [
        '  beslissende_lacunes · oud {"reden":"Convenanten opvragen",'
        '"waarde":["Kredietvoorwaarden ontbreken"]}'
        ' · nieuw {"reden":"Convenanten zijn vastgesteld","waarde":[]}'
    ]
    assert _rij(test_database_url, ouder) == voor
    _assert_liquiditeitsvarianten(analyse, client, snapshot, effect)


def _liquiditeitsvariant_invoer(
    cash: int, buffer: int, *, cashdaling_in_jaar: int | None = None
) -> Document:
    aannames = _aannames()
    opening, scenarios = aannames["opening"], aannames["scenarios"]
    assert isinstance(opening, dict) and isinstance(opening["cash"], dict)
    opening["cash"]["waarde"] = cash
    assert isinstance(scenarios, list)
    basis = next(s for s in scenarios if isinstance(s, dict) and s["rol"] == "basis")
    bufferpad, jaren = basis["bufferpad"], basis["jaren"]
    assert isinstance(bufferpad, list) and isinstance(jaren, list)
    if buffer:
        bufferpad[0] = {"waarde": buffer, "reden": "Andere openingsbuffer"}
    if cashdaling_in_jaar is not None:
        for nummer, jaar in enumerate(jaren, 1):
            assert isinstance(jaar, dict)
            jaar["cashcorrectie"] = (
                {"waarde": -10, "reden": "Eenmalige kasuitgave"}
                if nummer == cashdaling_in_jaar
                else {"waarde": 0, "reden": "Geen kasuitgave in dit jaar"}
            )
    return aannames


def _liquiditeitszijde(waarde: int, soort: str, moment: str = "Opening") -> Document:
    return {
        "waarde": waarde,
        "eenheid": "bedrag",
        "toetsmoment": moment,
        "soort": soort,
        "tekort": max(-waarde, 0),
    }


def _liquiditeitseffect(detail: dict[str, Any], toon: str, verwacht: Document) -> None:
    regels = toon.splitlines()
    rijen = {
        rij["rol"]: rij for rij in detail["effect"] if rij["maat"] == "Kleinste liquiditeitsruimte"
    }
    assert set(rijen) == {"negatief", "bescheiden tegenvaller", "basis", "positief"}
    for rol, rij in rijen.items():
        label = f"  {rol} Kleinste liquiditeitsruimte "
        regel = next(regel for regel in regels if regel.startswith(label))
        uitkomst = lees_document(regel.removeprefix(label))
        assert rij["uitkomst"] == _decimale_api_waarden(uitkomst)
        assert rij["ongewijzigd"] is (rol != "basis")
        if rol == "basis":
            assert uitkomst == verwacht
        else:
            assert uitkomst["oud"] == uitkomst["nieuw"] and uitkomst["verschil"] == 0


def _assert_liquiditeitsvarianten(
    analyse: Analyse, client: TestClient, snapshot: Snapshot, effect: UUID
) -> None:
    def lees(run: str) -> tuple[dict[str, Any], str]:
        respons = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS)
        assert respons.status_code == 200
        return respons.json(), _geslaagd(analyse("toon", run))

    ouder = _nieuwe_run(analyse, snapshot, effect, _liquiditeitsvariant_invoer(25, 0))
    for buffer, soort in ((5, "toereikend"), (30, "buffertekort")):
        variant = _variant(analyse, ouder, _liquiditeitsvariant_invoer(25, buffer))
        detail, toon = lees(variant)
        verwacht: Document = {
            "oud": _liquiditeitszijde(25, "toereikend"),
            "nieuw": _liquiditeitszijde(25 - buffer, soort),
            "verschil": -buffer,
        }
        _liquiditeitseffect(detail, toon, verwacht)
        grens = next(rij["uitkomst"] for rij in detail["effect"] if rij["maat"] == "K(q)")
        assert grens["oud"]["status"] == "bruikbaar"
        if buffer == 5:
            assert grens["nieuw"]["status"] == "bruikbaar"
        else:
            assert grens["nieuw"] == {
                "status": "geblokkeerd",
                "redenen": ["basis: Opening: buffertekort van 5."],
            }

    # Jaar 2 en 3 liggen na H. Beide delen het openingsminimum met financieringstekort.
    invoer = _liquiditeitsvariant_invoer(5, 10)
    invoer["h"] = 1
    ouder = _nieuwe_run(analyse, snapshot, effect, invoer)
    invoer = _liquiditeitsvariant_invoer(5, 10, cashdaling_in_jaar=2)
    invoer["h"] = 1
    variant = _variant(analyse, ouder, invoer)
    _liquiditeitseffect(
        *lees(variant),
        {
            "oud": _liquiditeitszijde(-5, "buffertekort"),
            "nieuw": _liquiditeitszijde(-5, "financieringstekort", "Jaar 2"),
            "verschil": 0,
        },
    )

    # De soort en de ruimte blijven gelijk terwijl het minimum naar jaar 3 verschuift.
    invoer = _liquiditeitsvariant_invoer(5, 10, cashdaling_in_jaar=3)
    invoer["h"] = 1
    later = _variant(analyse, variant, invoer)
    _liquiditeitseffect(
        *lees(later),
        {
            "oud": _liquiditeitszijde(-5, "financieringstekort", "Jaar 2"),
            "nieuw": _liquiditeitszijde(-5, "financieringstekort", "Jaar 3"),
            "verschil": 0,
        },
    )


def test_herhaal_behoudt_decimale_schaal_in_redenen(
    runtime: Runtime, test_database_url: str, analyse: Analyse
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    aannames = _aannames()
    opening, scenarios = aannames["opening"], aannames["scenarios"]
    assert isinstance(opening, dict) and isinstance(scenarios, list)
    cash = opening["cash"]
    assert isinstance(cash, dict)
    cash["waarde"] = Decimal("0.00")
    for scenario in scenarios:
        assert isinstance(scenario, dict)
        bufferpad = scenario["bufferpad"]
        assert isinstance(bufferpad, list)
        bufferpad[0] = Decimal("1.00")

    run = _nieuwe_run(analyse, snapshot, effect, aannames)
    voor = _rij(test_database_url, run)
    assert "Opening: buffertekort van 1.00." in _geslaagd(analyse("toon", run))
    assert f"Run {run}: 0 verschillen" == _geslaagd(analyse("herhaal", run)).strip()
    cash["waarde"] = 0
    assert (
        _geslaagd(
            analyse(
                "run", "--effect", str(effect), "--snapshot", str(snapshot.id), aannames=aannames
            )
        ).strip()
        == f"Run {run} (bestaand)"
    )
    assert _rij(test_database_url, run) == voor
    assert _scalar(test_database_url, "SELECT count(*) FROM analytics.runs") == 1

    _execute(
        test_database_url,
        """UPDATE analytics.runs SET output = jsonb_set(output, '{gewogen,koopgrens,redenen,0}',
            to_jsonb(replace(output #>> '{gewogen,koopgrens,redenen,0}', '1.00', '1')))""",
    )
    status, uitvoer, _ = analyse("herhaal", run)
    assert status == 1 and "1 verschillen" in uitvoer
    assert "gewogen.koopgrens.redenen[0]" in uitvoer


@pytest.mark.parametrize("met_veldreden", [False, True])
def test_omhulde_methodewissel(
    runtime: Runtime, test_database_url: str, analyse: Analyse, met_veldreden: bool
) -> None:
    effect = _security(runtime)
    aannames = _aannames()
    methode = aannames["methode"]
    assert isinstance(methode, dict)
    aannames["methode"] = {"waarde": methode, "reden": "Expliciete methodekeuze"}
    ouder = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, aannames)

    if not met_veldreden:
        methode["uitkeringsbasis"] = "capaciteit"
        aannames["methode"] = {"waarde": methode, "reden": "Andere methodekeuze"}
        status, _, fout = analyse("variant", ouder, aannames=aannames)
        assert status == 1 and "methode.uitkeringsbasis" in fout
        assert _scalar(test_database_url, "SELECT count(*) FROM analytics.runs") == 1
        return

    methode["uitkeringsbasis"] = {"waarde": "capaciteit", "reden": "Toets uitkeringsruimte"}

    variant = _variant(analyse, ouder, aannames)
    assert _wijzigingen(_geslaagd(analyse("toon", variant))) == [
        '  methode.uitkeringsbasis · oud {"waarde":"beleid"}'
        ' · nieuw {"reden":"Toets uitkeringsruimte","waarde":"capaciteit"}'
    ]


def test_omhuld_basisscenario_bewaart_ebitmargereden(
    runtime: Runtime, test_database_url: str, analyse: Analyse
) -> None:
    effect = _security(runtime)
    aannames = _aannames()
    ouder = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, aannames)
    _marge(aannames)
    scenarios = aannames["scenarios"]
    assert isinstance(scenarios, list)
    scenarios[2] = {"waarde": scenarios[2], "reden": "Basisscenario als vertrekpunt"}

    variant = _variant(analyse, ouder, aannames)
    pad = "scenarios[basis].jaren[3].ebitmarge"
    query = f"""SELECT resolved_input -> 'herkomst' -> '{pad}' ->> 'reden'
                FROM analytics.runs WHERE id = '{UUID(variant)}'"""  # noqa: S608
    assert _scalar(test_database_url, query) == "Lagere bedrijfskosten"
    assert _wijzigingen(_geslaagd(analyse("toon", variant))) == [
        f'  {pad} · oud {{"waarde":0.1}} · nieuw {{"reden":"Lagere bedrijfskosten","waarde":0.15}}'
    ]


def _methoderedenwissel(analyse: Analyse, ouder: str) -> list[str]:
    aannames = _aannames()
    omhulling: Document = {"waarde": aannames["methode"], "reden": "Beleid als basis"}
    aannames["methode"] = omhulling
    omhuld = _variant(analyse, ouder, aannames)
    omhulling["reden"] = "Beleid herbevestigd"
    return _wijzigingen(_geslaagd(analyse("toon", _variant(analyse, omhuld, aannames))))


def _wijzigingen(toon: str) -> list[str]:
    deel = toon.split("Gewijzigde opgeloste invoer\n")[1]
    return deel.split("Effect van de variant", maxsplit=1)[0].splitlines()


def test_snapshotkeuze_en_ontbrekende_verwijzingen(  # noqa: PLR0913, PLR0915, PLR0917 — snapshots en herhaling
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    effect, fake, _ = _setup(runtime, client, capsys)
    import_market(runtime, fake, effect, "eod")
    _chosen(runtime, capsys, effect, source="eodhd", reason="Vergelijkingsbasis leverancier")
    oud = _snapshot(runtime, effect)
    assert oud.completeness.deviations
    _chosen(runtime, capsys, effect)
    nieuw = _snapshot(runtime, effect)
    andere_effect = _security(runtime, ASML)

    def geen_netwerk(*args: object, **kwargs: object) -> None:
        pytest.fail("Analyse opent een netwerkverbinding buiten PostgreSQL")

    monkeypatch.setattr(socket.socket, "connect", geen_netwerk)
    aannames = _aannames()
    opening = aannames["opening"]
    assert isinstance(opening, dict)
    omzet: Document = {"snapshot": "netto_omzet", "periode": "2025"}
    opening["omzet"] = omzet
    aannames["p0"] = {"snapshot": "slotkoers", "datum": "2026-11-03"}
    aannames["alternatieven"] = {
        "beleggersvaluta": "EUR",
        "rijen": [
            {
                "name": "Fictieve brede index",
                "role": "benchmark",
                "return_kind": "historical",
                "currency": "EUR",
                "as_of": "2026-11-01",
                "source_refs": ["Proefreeks 2022-2025"],
                "comparison": {"horizon_years": 3, "costs": "before", "tax": "before"},
                "distribution": {
                    "kind": "historical_annual",
                    "return_basis": "total_return",
                    "period": "2022-2025",
                    "values": [0, 0, 1, 0],
                    "source_refs": ["Proefreeks 2022-2025"],
                },
            },
            {
                "role": "riskfree",
                "return_kind": "ytm",
                "annual_return": Decimal(".03"),
                "currency": "EUR",
                "as_of": "2026-11-03",
                "source_refs": ["Fictieve EUR-rente"],
                "comparison": {"horizon_years": 3, "costs": "before", "tax": "before"},
                "holding_basis": "to_maturity",
                "maturity_date": "2029-11-02",
            },
        ],
    }
    aannames["waarderingsbasis"] = {
        "maatstaf_op_h": 10,
        "netto_brug_op_h": {
            rol: 0 for rol in ("negatief", "bescheiden tegenvaller", "basis", "positief")
        },
    }
    del aannames["peildatum"]
    ouder = _nieuwe_run(analyse, oud, effect, aannames)
    voor = _rij(test_database_url, ouder)
    variant = _variant(analyse, ouder, aannames, "--snapshot", str(nieuw.id))
    toon = _geslaagd(analyse("toon", variant))
    assert "Peildatum snapshot 2026-11-03 · koersdatum P0 2026-11-02" in toon
    assert '"vindplaats":"2026-11-02.close"' in toon
    assert "opening.omzet 999" in toon
    assert len(_wijzigingen(toon)) == 1 and "opening.omzet" in _wijzigingen(toon)[0]
    lijst = client.get(f"/api/v1/securities/{effect}/analyses", headers=_HEADERS).json()
    assert lijst[0]["id"] == variant
    assert lijst[0]["snapshot_peildatum"] == "2026-11-03"
    assert lijst[0]["koersdatum"] == "2026-11-02"
    assert (Decimal(lijst[0]["p0"]), lijst[0]["valuta"]) == (Decimal("12.34"), "EUR")
    respons = client.get(f"/api/v1/securities/{effect}/analyses/{variant}", headers=_HEADERS)
    assert respons.status_code == 200
    assert respons.json()["samenvatting"] == lijst[0]
    assert _rij(test_database_url, ouder) == voor
    assert use_cases.snapshot(runtime.securities, runtime.evidence, effect, oud.id) == oud
    with runtime.dossier() as dossier:
        doel = dossier.analytics.toon(UUID(ouder))
        latere = dossier.analytics.toon(UUID(variant))
    assert doel.opgeloste_invoer["aanvullend"] != latere.opgeloste_invoer["aanvullend"]
    alternatieven = cast(Document, doel.uitvoer["alternatieven"])
    assert alternatieven["status"] == "bruikbaar"
    rente = cast(list[Document], alternatieven["rijen"])[1]
    assert rente["redenen"] == ["Een peildatum uiterlijk op de analysepeildatum is vereist."]
    waardering = cast(Document, doel.uitvoer["waardering"])
    curve = cast(Document, waardering["curve"])
    assert curve["punten"]
    profiel_pad = "/api/v1/beslisprofiel"
    profiel = client.get(profiel_pad, headers=_HEADERS).json()
    assert (
        client.put(profiel_pad, headers=_HEADERS, json=profiel | {"houdgrens": ".04"}).status_code
        == 200
    )
    assert "0 verschillen" in _geslaagd(analyse("herhaal", ouder))
    assert _rij(test_database_url, ouder) == voor

    status, _, fout = analyse(
        "run", "--effect", str(andere_effect), "--snapshot", str(nieuw.id), aannames=aannames
    )
    assert status == 1 and "andere onderneming" in fout
    opening["aandelen"] = omzet
    opening["cash"] = {"snapshot": "onbekend", "periode": "2025"}
    opening["bruto_schuld"] = {"snapshot": "onbekende_stand", "datum": "2026-11-03"}
    status, _, fout = analyse(
        "run", "--effect", str(effect), "--snapshot", str(nieuw.id), aannames=aannames
    )
    assert status == 1 and "opening.aandelen: vereist aantal, snapshot bevat bedrag" in fout
    assert "opening.cash:" in fout and '"snapshot":"onbekend"' in fout
    assert "opening.bruto_schuld:" in fout and '"snapshot":"onbekende_stand"' in fout
    assert _scalar(test_database_url, "SELECT count(*) FROM analytics.runs") == 2


def test_dossierverwijdering_wist_alleen_eigen_runs(
    runtime: Runtime, app_runtime: Runtime, analyse: Analyse, test_database_url: str
) -> None:
    effect, andere_effect = _security(runtime), _security(runtime, ASML)
    ouder = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames())
    aannames = _aannames()
    _marge(aannames)
    _variant(analyse, ouder, aannames)
    andere = _nieuwe_run(analyse, _snapshot(runtime, andere_effect), andere_effect, _aannames())
    voor = _rij(test_database_url, andere)

    use_cases.delete_security(
        app_runtime.dossier,
        app_runtime.evidence,
        app_runtime.import_lock,
        app_runtime.document_storage,
        app_runtime.document_file_lock,
        effect,
    )

    assert _scalar(test_database_url, "SELECT count(*) FROM analytics.runs") == 1
    assert _rij(test_database_url, andere) == voor


def _decimale_api_waarden(waarde: Json) -> Json:
    if isinstance(waarde, bool):
        return waarde
    if isinstance(waarde, int | Decimal):
        return str(waarde)
    if isinstance(waarde, dict):
        return {veld: _decimale_api_waarden(item) for veld, item in waarde.items()}
    if isinstance(waarde, list):
        return [_decimale_api_waarden(item) for item in waarde]
    return waarde


def _assert_analysedetail(detail: dict[str, Any], opgeslagen: Run, op_h: str) -> None:
    uitvoer = opgeslagen.uitvoer
    waarden = opgeslagen.opgeloste_invoer["waarden"]
    herkomst = opgeslagen.opgeloste_invoer["herkomst"]
    assert isinstance(waarden, dict) and isinstance(herkomst, dict)
    samenvatting = detail["samenvatting"]
    assert datetime.fromisoformat(samenvatting["tijdstip"]) == opgeslagen.tijdstip
    gewogen = uitvoer["gewogen"]
    assert isinstance(gewogen, dict)
    for veld in ("koopgrens", "irr"):
        assert samenvatting[veld] == _decimale_api_waarden(gewogen[veld])
    assert detail["effect_id"] == str(opgeslagen.effect_id)
    assert detail["snapshot_id"] == str(opgeslagen.snapshot_id)
    assert detail["rekenversie"] == opgeslagen.calculation_version
    assert detail["contractversie"] == opgeslagen.contractversie
    assert (detail["h"], detail["n"]) == (waarden["h"], waarden["n"])
    assert detail["methode"] == _decimale_api_waarden(waarden["methode"])
    assert detail["k_e_zoekinterval"] == _decimale_api_waarden(waarden.get("k_e_zoekinterval"))
    assert detail["k_e_zoekinterval_bron"] == _decimale_api_waarden(
        herkomst.get("k_e_zoekinterval")
    )
    for veld in (
        "eigenvermogenskosten",
        "omgekeerde_toets",
        "gewogen_omslagmultiple",
        "omslag_k_e",
        "stress",
        "p_fcfe_toets",
    ):
        assert detail[veld] == _decimale_api_waarden(uitvoer.get(veld)), veld
    assert detail["omgekeerde_toets"]["vaste_invoer"]
    assert detail["gewogen_multiplemaat"] is None

    scenarios = uitvoer["scenarios"]
    assert isinstance(scenarios, list)
    verwachte_scenarios: list[Json] = []
    for scenario in scenarios:
        assert isinstance(scenario, dict)
        waardering = scenario["waardering"]
        horizon = scenario["horizonrendement"]
        assert isinstance(waardering, dict) and isinstance(horizon, dict)
        verwacht = {
            veld: scenario[veld]
            for veld in (
                "rol",
                "gewicht",
                "koopgrens",
                "langetermijnrendement",
                "indexvergelijking",
                "gekozen_verkoop",
                "verkoopaanname",
                "omslagmultiple",
                "horizonbrug",
            )
        }
        verwacht.update(
            v0=waardering["v0"],
            p_h=waardering["p_h"],
            modelprijs=horizon["modelprijs"],
            irr=horizon["irr"],
            verkoopsoort="economisch",
            multiplemaat=None,
        )
        verwachte_scenarios.append(verwacht)
    assert detail["scenarios"] == _decimale_api_waarden(verwachte_scenarios)
    assert [Decimal(s["gewicht"]) for s in detail["scenarios"]] == [Decimal(".25")] * 4

    # Het lege synthetische snapshot bevat geen boekjaren.
    assert detail["multiples"] == _decimale_api_waarden(
        {
            "historie": [],
            "laatste_jaar": None,
            "kw_band": lees_document(_GEEN_BAND),
            "ev_band": lees_document(_GEEN_BAND),
            "bij_p0": lees_document(_MULTIPLES_BIJ_P0),
            "op_h": lees_document(op_h),
        }
    )


# Vaste referentie uit `toon` in artifacts/analyse-r1-integration.log, regels 206-209, 263-266
# en 271-280: dezelfde synthetische ouder en EBIT-margevariant uit test_varianten_en_identiteit.
# `toon` was voor die rijen byte-gelijk aan main (937e430, artifacts/analyse-r1-toon-diff.log).
_GEEN_BAND = '{"jaren":[],"reden":"Geen boekjaar met een berekenbare multiple."}'
_MULTIPLES_BIJ_P0 = (
    '{"ev_ebitda":{"redenen":["aandelen_uitstaand ontbreekt","bruto_schuld_totaal ontbreekt",'
    '"liquide_middelen ontbreekt","kortlopende_beleggingen ontbreekt",'
    '"minderheidsbelangen ontbreekt","bedrijfsresultaat_ifrs ontbreekt",'
    '"afschrijvingen_amortisatie ontbreekt"],"status":"onbeschikbaar","waarde":null},'
    '"kw":{"redenen":["wpa_verwaterd_underlying ontbreekt"],'
    '"status":"onbeschikbaar","waarde":null}}'
)
_EV_OP_H = (
    '"ev_ebitda":{"redenen":["kortlopende_beleggingen ontbreekt","minderheidsbelangen ontbreekt"],'
    '"status":"onbeschikbaar","waarde":null}'
)
_OP_H_OUDER = "{" + _EV_OP_H + ',"kw":{"redenen":[],"status":"bruikbaar","waarde":10}}'
_OP_H_VARIANT = (
    "{" + _EV_OP_H + ',"kw":{"redenen":[],"status":"bruikbaar",'
    '"waarde":10.33333333333333333333333333333333}}'
)


def _maat(waarde: str) -> str:
    return f'{{"redenen":[],"status":"bruikbaar","waarde":{waarde}}}'


_V0 = "75.1314800901577761081893313298272"


def _gelijk(waarde: str) -> str:
    return f'{{"nieuw":{_maat(waarde)},"oud":{_maat(waarde)},"verschil":0}}'


# K(q) zijn de twee koopgrenzen die test_analyses_per_effect zelf in beide runs opslaat.
_VARIANTEFFECT: list[tuple[str, str | None, str]] = [
    (
        "IRR",
        None,
        f'{{"nieuw":{_maat("0.315206057142812825829227241611681")},'
        f'"oud":{_maat("0.259921049894873164767210607278228")},'
        '"verschil":0.05528500724793966106201663433}',
    ),
    (
        "K(q)",
        None,
        f'{{"nieuw":{_maat("49.99999999999999999999999999999")},"oud":{_maat("50")},'
        '"verschil":-1E-29}',
    ),
    ("V0", "negatief", _gelijk(_V0)),
    ("P[H]", "negatief", _gelijk("100")),
    ("V0", "bescheiden tegenvaller", _gelijk(_V0)),
    ("P[H]", "bescheiden tegenvaller", _gelijk("100")),
    (
        "V0",
        "basis",
        f'{{"nieuw":{_maat("116.4537941397445529676934635612322")},"oud":{_maat(_V0)},'
        '"verschil":41.32231404958677685950413223}',
    ),
    ("P[H]", "basis", f'{{"nieuw":{_maat("155")},"oud":{_maat("100")},"verschil":55}}'),
    ("V0", "positief", _gelijk(_V0)),
    ("P[H]", "positief", _gelijk("100")),
]


def _assert_varianteffect(effect: list[dict[str, Any]]) -> None:
    # De liquiditeitsrijen worden apart gecontroleerd met buffervarianten.
    effect = [rij for rij in effect if rij["maat"] != "Kleinste liquiditeitsruimte"]
    assert [(rij["maat"], rij["rol"]) for rij in effect] == [
        (maat, rol) for maat, rol, _ in _VARIANTEFFECT
    ]
    for rij, (maat, rol, tekst) in zip(effect, _VARIANTEFFECT, strict=True):
        verwacht = lees_document(tekst)
        uitkomst = rij["uitkomst"]
        assert set(uitkomst) == set(verwacht)
        for zijde in ("oud", "nieuw"):
            assert uitkomst[zijde] == _decimale_api_waarden(verwacht[zijde]), (maat, rol)
        # De referentie laat overtollige nullen weg. Vergelijk de decimale tekst op exacte waarde.
        assert isinstance(uitkomst["verschil"], str)
        assert Decimal(uitkomst["verschil"]) == verwacht["verschil"], (maat, rol)
        assert rij["ongewijzigd"] is (
            rol is not None and verwacht["verschil"] == 0 and verwacht["oud"] == verwacht["nieuw"]
        )


def _exacte_koopgrenzen(test_database_url: str, ouder: str, variant: str) -> None:
    # De prijzen zijn op centen gelijk. Alleen de exacte gelijkheid haalt de norm.
    for run, grens in (
        (ouder, Decimal("50")),
        (variant, Decimal("49.99999999999999999999999999999")),
    ):
        _execute(
            test_database_url,
            """UPDATE analytics.runs SET calculation_version = 3,
                resolved_input = (resolved_input #- '{waarden,houdgrens}')
                    - ARRAY['aanvullend', 'oudernormen'],
                output = jsonb_set(
                    jsonb_set(output, '{gewogen,koopgrens,waarde}', CAST(:grens AS jsonb)),
                    '{calculation_version}', '3'
                ) - ARRAY['houdgrens', 'houdprijs', 'modelzone', 'q_toets', 'zonevergelijking',
                    'grensafstanden', 'uitkeringsrendement', 'alternatieven',
                    'gewicht_verliesscenarios', 'positielimiet', 'gevoeligheden', 'historie',
                    'modelverdeling', 'waardering']
                WHERE id = :id""",
            grens=str(grens),
            id=UUID(run),
        )


def test_analyses_per_effect(
    runtime: Runtime,
    client: TestClient,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    effect = _security(runtime)
    ander_effect = _security(runtime, ASML)
    leeg_effect = _security(
        runtime,
        replace(
            ASML,
            isin="US0378331005",
            name="USD",
            listings=(replace(ASML.listings[0], symbol="USD"),),
        ),
    )
    snapshot = _snapshot(runtime, effect)
    aannames = _aannames()
    ouder = _nieuwe_run(analyse, snapshot, effect, aannames)
    _marge(aannames)
    variant = _variant(analyse, ouder, aannames)
    ander = _nieuwe_run(analyse, _snapshot(runtime, ander_effect), ander_effect, _aannames())

    _exacte_koopgrenzen(test_database_url, ouder, variant)
    voor = {run: _rij(test_database_url, run) for run in (ouder, variant, ander)}
    with runtime.dossier() as dossier:
        opgeslagen_runs = {run: dossier.analytics.toon(UUID(run)) for run in (ouder, variant)}

    def geen_netwerk(*args: object, **kwargs: object) -> None:
        pytest.fail("Lezen opent een netwerkverbinding buiten PostgreSQL")

    monkeypatch.setattr(socket.socket, "connect", geen_netwerk)
    basispad = f"/api/v1/securities/{effect}/analyses"
    assert client.get(basispad).status_code == 401
    assert client.get(f"{basispad}/{ouder}").status_code == 401
    assert client.get(f"/api/v1/securities/{uuid4()}/analyses", headers=_HEADERS).status_code == 404
    for onbekend in (ander, str(uuid4())):
        assert client.get(f"{basispad}/{onbekend}", headers=_HEADERS).status_code == 404
    assert (
        client.get(f"/api/v1/securities/{uuid4()}/analyses/{ouder}", headers=_HEADERS).status_code
        == 404
    )
    assert client.get(f"/api/v1/securities/{leeg_effect}/analyses", headers=_HEADERS).json() == []

    lijst = client.get(basispad, headers=_HEADERS).json()
    assert [(rij["id"], rij["nummer"], rij["ouder_nummer"]) for rij in lijst] == [
        (variant, 2, 1),
        (ouder, 1, None),
    ]
    assert [rij["q_bij_p0"] for rij in lijst] == ["q niet gehaald", "q gehaald"]
    assert lijst[0]["koopgrens"]["waarde"] == "49.99999999999999999999999999999"
    assert lijst[1]["koopgrens"]["waarde"] == "50"
    assert lijst[0]["gewijzigde_aannames"] == [
        {"scenario": "basis", "aanname": "ebitmarge", "jaar": None}
    ]
    assert lijst[1]["gewijzigde_aannames"] == []
    for rij in lijst:
        run = rij["id"]
        respons = client.get(f"{basispad}/{run}", headers=_HEADERS)
        assert respons.status_code == 200
        detail = respons.json()
        assert detail["samenvatting"] == rij
        assert detail["rekenversie"] == 3
        for veld in ("houdgrens", "houdprijs", "modelzone"):
            assert detail[veld]["status"] == "niet in deze versie"
        assert rij["snapshot_peildatum"] == "2026-11-03" and rij["koersdatum"] == "2026-11-21"
        assert rij["p0"] == "50" and Decimal(rij["q"]) == Decimal(".1")
        assert rij["valuta"] is None and rij["verkoopmethode"] == "economisch"
        # Waarden uit analytics-aannamebestand.json, gedeeld door beide runs.
        assert detail["opening"] == {
            "omzet": "100",
            "cash": "0",
            "bruto_schuld": "0",
            "aandelen": "1",
            "werkkapitaal": "0",
        }
        assert (detail["p0_bron"], detail["openingsherkomst"]) == (
            {"reden": "Synthetische aankoopkoers"},
            {
                veld: {"reden": "Synthetische openingsstand"}
                for veld in ("omzet", "cash", "bruto_schuld", "aandelen", "werkkapitaal")
            },
        )
        op_h = _OP_H_OUDER if run == ouder else _OP_H_VARIANT
        _assert_analysedetail(detail, opgeslagen_runs[run], op_h)
        if run == ouder:
            assert detail["ouder_id"] is None
            assert detail["invoerverschillen"] == detail["effect"] == []
        else:
            _assert_margevariant(detail, ouder)
    assert {run: _rij(test_database_url, run) for run in voor} == voor


def _assert_margevariant(detail: dict[str, Any], ouder: str) -> None:
    assert detail["ouder_id"] == ouder
    assert detail["invoerverschillen"] == [
        {
            "pad": "scenarios[basis].jaren[3].ebitmarge",
            "aannamepad": {"scenario": "basis", "aanname": "ebitmarge", "jaar": 2028},
            "oud": {"waarde": "0.1"},
            "nieuw": {"waarde": "0.15", "reden": "Lagere bedrijfskosten"},
        }
    ]
    _assert_varianteffect(detail["effect"])


def test_analysedetail_gemengde_multiplematen(
    runtime: Runtime, client: TestClient, analyse: Analyse, test_database_url: str
) -> None:
    effect = _security(runtime)
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames())
    invoer = _ev_invoer()
    scenarios = tuple(
        replace(s, verkoopaanname=FcfeVerkoop(naam="P/FCFE", p_fcfe="zonder herwaardering"))
        if s.rol == "basis"
        else s
        for s in invoer.scenarios
    )
    uitvoer = json_tekst(json_waarde(bereken(replace(invoer, scenarios=scenarios))))
    _execute(
        test_database_url,
        "UPDATE analytics.runs SET output = output || CAST(:uitvoer AS jsonb)",
        uitvoer=uitvoer,
    )
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).json()
    assert detail["samenvatting"]["verkoopmethode"] == "gemengd"
    assert detail["gewogen_multiplemaat"] is None
    assert detail["gewogen_omslagmultiple"] == {
        "status": "niet van toepassing",
        "redenen": ["Gemengde maten voor multipleverkoop."],
        "waarde": None,
    }


_ADVIES = {
    "uitkomst": "HOUDEN",
    "these": "De kasstroom ondersteunt de positie.",
    "dragende_aannames": ["EBIT-marge 10%"],
    "tegenbewijs": "Een terugval onder 8% ontkracht de these.",
    "auteur": "Integratieproef",
}


def test_advies_en_beslissing_per_run(  # noqa: PLR0913, PLR0915, PLR0917 — transports en DB-rechten in één proef
    runtime: Runtime,
    app_runtime: Runtime,
    analyse: Analyse,
    test_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    effect = _security(runtime)
    ander_effect = _security(runtime, ASML)
    snapshot = _snapshot(runtime, effect)
    aannames = _aannames()
    ouder = _nieuwe_run(analyse, snapshot, effect, aannames)
    _marge(aannames)
    variant = _variant(analyse, ouder, aannames)
    ander = _nieuwe_run(analyse, _snapshot(runtime, ander_effect), ander_effect, _aannames())
    _exacte_koopgrenzen(test_database_url, ouder, variant)

    def advies(run: str, **overrides: object) -> tuple[int, str, str]:
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_ADVIES | overrides)))
        return _cli(app_runtime, capsys, "aanbeveling", "vastleggen", run)

    client = _client(app_runtime)
    basis = f"/api/v1/securities/{effect}/analyses"
    ouderpad = f"{basis}/{ouder}"
    besluitpad = f"{ouderpad}/decisions"

    def detail(pad: str = ouderpad) -> dict[str, Any]:
        response = client.get(pad, headers=_HEADERS)
        assert response.status_code == 200, response.text
        return cast("dict[str, Any]", response.json())

    def besluit(pad: str, keuze: str, reden: str, advies_id: str | None = None) -> dict[str, Any]:
        response = client.post(
            pad,
            headers=_HEADERS,
            json={
                "keuze": keuze,
                "reden": reden,
                "aanbeveling_id": advies_id,
            },
        )
        assert response.status_code == 201, response.text
        return cast("dict[str, Any]", response.json())

    toon_voor = _geslaagd(analyse("toon", ouder))
    los = besluit(besluitpad, "HOUDEN", "Eerst zonder advies")
    assert (los["keuze"], los["reden"], los["aanbeveling_id"]) == (
        "HOUDEN",
        "Eerst zonder advies",
        None,
    )
    assert advies(variant, uitkomst="KOPEN")[0] == 1
    assert advies(ouder, dragende_aannames=["a", "b", "c", "d"])[0] == 1
    assert advies(ouder, these="Regel\nmet stuurteken")[0] == 1
    a_id = _geslaagd(advies(ouder, uitkomst="KOPEN")).split()[1]
    a = detail()["aanbevelingen"][0]
    assert a == _ADVIES | {
        "uitkomst": "KOPEN",
        "id": a_id,
        "tijdstip": a["tijdstip"],
        "onderbouwing": [],
    }
    eerste = besluit(besluitpad, "KOPEN", "Op de koopgrens", a_id)
    b_id = _geslaagd(advies(ouder, these="Herziene aanhoudthese.")).split()[1]
    tweede = besluit(besluitpad, "NIET KOPEN", "Ik wacht op nieuwe cijfers", b_id)
    resultaat = detail()
    assert [row["id"] for row in resultaat["aanbevelingen"]] == [b_id, a_id]
    assert resultaat["aanbevelingen"][0]["these"] == "Herziene aanhoudthese."
    assert resultaat["aanbevelingen"][1] == a
    assert resultaat["beslissingen"] == [tweede, eerste, los]
    assert _geslaagd(analyse("toon", ouder)) == toon_voor
    lijst = client.get(basis, headers=_HEADERS).json()
    assert lijst[1] == resultaat["samenvatting"]
    assert (lijst[1]["uitkomst"], lijst[1]["keuze"]) == ("HOUDEN", "NIET KOPEN")
    assert {"aanbevelingen", "beslissingen"}.isdisjoint(lijst[1])

    _execute(
        test_database_url,
        """
        UPDATE analytics.runs SET output = jsonb_set(output, '{gewogen,koopgrens}',
            '{"status":"geblokkeerd","redenen":["Proefblokkade"]}'::jsonb) WHERE id = :id
        """,
        id=UUID(variant),
    )
    assert advies(variant, uitkomst="KOPEN")[0] == 1
    variant_id = _geslaagd(advies(variant)).split()[1]
    assert (
        besluit(f"{basis}/{variant}/decisions", "KOPEN", "Eigen afweging", variant_id)["keuze"]
        == "KOPEN"
    )

    invoer = {"keuze": "HOUDEN", "reden": "Proef"}
    assert client.post(besluitpad, json=invoer).status_code == 401
    assert (
        client.post(f"{basis}/{ander}/decisions", headers=_HEADERS, json=invoer).status_code == 404
    )
    assert (
        client.post(
            besluitpad,
            headers=_HEADERS,
            json=invoer
            | {
                "aanbeveling_id": variant_id,
            },
        ).status_code
        == 404
    )
    assert (
        client.post(besluitpad, headers=_HEADERS, json=invoer | {"reden": " \t\n "}).status_code
        == 422
    )
    origin = "http://aimm-test.localhost"
    assert (
        client.post(
            "/api/v1/auth/unlock", headers={"Origin": origin}, json={"key": _KEY}
        ).status_code
        == 204
    )
    assert (
        client.post(
            besluitpad, headers={"Origin": "http://elders.localhost"}, json=invoer
        ).status_code
        == 403
    )
    assert (
        client.post(
            besluitpad,
            headers={"Origin": origin, "Content-Type": "text/plain"},
            content=json.dumps(invoer),
        ).status_code
        == 415
    )
    assert detail() == resultaat

    ander_pad = f"/api/v1/securities/{ander_effect}/analyses/{ander}"
    ander_id = _geslaagd(advies(ander)).split()[1]
    besluit(f"{ander_pad}/decisions", "HOUDEN", "Tweede dossier", ander_id)
    ander_voor = detail(ander_pad)
    for sql in (
        "UPDATE equity_intelligence.recommendations SET these = 'gewijzigd'",
        "UPDATE equity_intelligence.decisions SET reden = 'gewijzigd'",
        "DELETE FROM equity_intelligence.recommendations",
        "DELETE FROM equity_intelligence.decisions",
        f"SELECT equity_intelligence.delete_analysis_records('{effect}')",
    ):
        with pytest.raises(ProgrammingError) as geweigerd:
            _execute(_app_url(test_database_url), sql)
        assert getattr(geweigerd.value.orig, "sqlstate", None) == "42501"
    assert detail() == resultaat
    assert client.delete(f"/api/v1/securities/{effect}", headers=_HEADERS).status_code == 204
    assert client.get(ouderpad, headers=_HEADERS).status_code == 404
    assert detail(ander_pad) == ander_voor
    for table in ("recommendations", "decisions"):
        assert _scalar(test_database_url, f"SELECT count(*) FROM equity_intelligence.{table}") == 1  # noqa: S608


def test_verwijderen_overlapt_met_advies(
    runtime: Runtime, app_runtime: Runtime, analyse: Analyse, monkeypatch: pytest.MonkeyPatch
) -> None:
    effect = _security(runtime)
    run = UUID(_nieuwe_run(analyse, _snapshot(runtime, effect), effect, _aannames()))
    deleting = Event()
    original_delete = PostgresEquityIntelligenceStore.delete_analysis_records

    def vertraag_verwijderen(store: PostgresEquityIntelligenceStore, security_id: UUID) -> None:
        deleting.set()
        original_delete(store, security_id)

    monkeypatch.setattr(
        PostgresEquityIntelligenceStore, "delete_analysis_records", vertraag_verwijderen
    )
    client = _client(app_runtime)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with app_runtime.dossier() as dossier:
            dossier.equity_intelligence.recommend(
                run,
                AanbevelingInput("HOUDEN", "Proefthese", ("10% marge",), "8% marge", "Proef"),
                _NOW,
            )
            pending = pool.submit(client.delete, f"/api/v1/securities/{effect}", headers=_HEADERS)
            assert deleting.wait(timeout=5)
        assert pending.result(timeout=10).status_code == 204
    with app_runtime.dossier() as dossier:
        assert dossier.equity_intelligence.recommendations(run) == ()
    assert (
        client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).status_code
        == 404
    )


def test_beslisprofiel_http(app_runtime: Runtime) -> None:
    client = _client(app_runtime)
    pad = "/api/v1/beslisprofiel"
    standaard = {
        "q": "0.10",
        "houdgrens": "0.05",
        "verliesbudget": "0.04",
        "concentratiegrens": "0.10",
    }
    gewijzigd = standaard | {"q": "0.08", "houdgrens": None}
    origin = {"Origin": "http://aimm-test.localhost"}

    assert client.get(pad).status_code == client.put(pad, json=gewijzigd).status_code == 401
    assert client.get(pad, headers=_HEADERS).json() == standaard
    assert client.post("/api/v1/auth/unlock", headers=origin, json={"key": _KEY}).status_code == 204

    for status, headers, body in (
        (403, {"Origin": "http://elders.localhost"}, gewijzigd),
        (415, origin | {"Content-Type": "text/plain"}, gewijzigd),
        (422, origin, gewijzigd | {"verliesbudget": "0"}),
        (422, origin, gewijzigd | {"houdgrens": "0.09"}),
    ):
        assert client.put(pad, headers=headers, json=body).status_code == status
        assert client.get(pad).json() == standaard

    respons = client.put(pad, headers=origin, json=gewijzigd)
    assert respons.status_code == 200 and respons.json() == gewijzigd
    assert client.get(pad).json() == gewijzigd
    assert respons.headers["Cache-Control"] == "no-store"


def _h1_invoer(verkoop: str | None = None) -> Document:
    invoer = _invoer(jaren=(replace(JAAR, ebitmarge=Decimal(".11")),))
    if verkoop is not None:
        invoer = _met_verkoop(invoer, _verkoop(verkoop))
    document = cast(Document, json_waarde(replace(invoer, p0=Decimal(100))))
    document.pop("verliesbudget")
    document.pop("concentratiegrens")
    document["p0"] = {"waarde": 100, "reden": "Proefkoers"}
    document["opening"] = {
        veld: {"waarde": waarde, "reden": "Proefstand"}
        for veld, waarde in cast(Document, document["opening"]).items()
    }
    for veld in ("stresspad", "core_fcfe_referentie"):
        document[veld] = {"waarde": document[veld], "reden": "Proefinvoer"}
    return document


def test_profielwijziging_en_variant(
    runtime: Runtime, client: TestClient, analyse: Analyse, test_database_url: str
) -> None:
    effect = _security(runtime)
    snapshot = _snapshot(runtime, effect)
    aannames = _h1_invoer()
    ouder = _nieuwe_run(analyse, snapshot, effect, aannames)
    ouder_voor = _rij(test_database_url, ouder)
    profiel_pad = "/api/v1/beslisprofiel"
    profiel = client.get(profiel_pad, headers=_HEADERS).json()
    assert client.put(profiel_pad, headers=_HEADERS, json=profiel | {"q": ".08"}).status_code == 200

    del aannames["q"]
    scenarios = cast(list[Document], aannames["scenarios"])
    for scenario in scenarios:
        (jaar,) = cast(list[Document], scenario["jaren"])
        jaar["ebitmarge"] = {"waarde": ".109", "reden": "Verwachte marge daalt"}
    geweigerd = aannames | {"q": ".09"}
    assert analyse("variant", ouder, aannames=geweigerd)[0] == 1
    assert analyse("variant", ouder, aannames=aannames | {"houdgrens": ".09"})[0] == 1
    assert _scalar(test_database_url, "SELECT count(*) FROM analytics.runs") == 1

    variant = _variant(analyse, ouder, aannames)
    assert _variant(analyse, ouder, aannames) == variant
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{variant}", headers=_HEADERS).json()
    vergelijking = detail["zonevergelijking"]
    assert vergelijking["oud"]["modelzone"]["waarde"] == "HOUDEN"
    assert vergelijking["nieuw"]["modelzone"]["waarde"] == "KOPEN"
    assert Decimal(vergelijking["oud"]["normen"]["q"]) == Decimal(".10")
    assert Decimal(vergelijking["nieuw"]["normen"]["q"]) == Decimal(".08")
    verschillen = {verschil["pad"]: verschil for verschil in detail["invoerverschillen"]}
    assert verschillen["q"]["nieuw"] == {"waarde": "0.08", "bron": "beslisprofiel"}
    assert (
        verschillen["scenarios[basis].jaren[1].ebitmarge"]["nieuw"]["reden"]
        == "Verwachte marge daalt"
    )
    assert _rij(test_database_url, ouder) == ouder_voor

    assert client.put(profiel_pad, headers=_HEADERS, json=profiel | {"q": ".07"}).status_code == 200
    assert _variant(analyse, ouder, aannames) != variant
    assert "0 verschillen" in _geslaagd(analyse("herhaal", variant))

    _exacte_koopgrenzen(test_database_url, ouder, variant)
    assert client.put(profiel_pad, headers=_HEADERS, json=profiel | {"q": ".06"}).status_code == 200
    nieuwe_variant = _variant(analyse, ouder, aannames)
    detail = client.get(
        f"/api/v1/securities/{effect}/analyses/{nieuwe_variant}", headers=_HEADERS
    ).json()
    assert detail["zonevergelijking"]["oud"]["modelzone"]["status"] == "niet in deze versie"
    assert "Opgeslagen rekenversie 3" in analyse("herhaal", ouder)[2]


@pytest.mark.parametrize(
    ("verkoop", "houdgrens", "lacune", "zone", "toets"),
    (
        ("109.99999995", ".05", False, "KOPEN", "q gehaald"),
        ("109.99999995", ".10", False, "KOPEN", "q gehaald"),
        ("109.99999980", ".05", False, "HOUDEN", "q niet gehaald"),
        ("111", None, False, None, "q gehaald"),
        ("111", None, True, None, "geblokkeerd"),
        ("111", ".05", True, None, "geblokkeerd"),
    ),
)
def test_v4_advies_volgt_opgeslagen_q_toets(  # noqa: PLR0913, PLR0917 — fixtures en grensgevallen
    runtime: Runtime,
    analyse: Analyse,
    client: TestClient,
    verkoop: str,
    houdgrens: str | None,
    lacune: bool,
    zone: str | None,
    toets: str,
) -> None:
    effect = _security(runtime)
    aannames = _h1_invoer(verkoop)
    aannames["houdgrens"] = houdgrens
    if lacune:
        aannames["beslissende_lacunes"] = ["Kredietvoorwaarden ontbreken."]
    run = _nieuwe_run(analyse, _snapshot(runtime, effect), effect, aannames)
    detail = client.get(f"/api/v1/securities/{effect}/analyses/{run}", headers=_HEADERS).json()
    assert detail["modelzone"]["waarde"] == zone
    assert detail["samenvatting"]["q_bij_p0"] == toets
    if lacune:
        assert detail["modelzone"]["status"] == detail["houdprijs"]["status"] == toets
        assert (
            detail["modelzone"]["redenen"]
            == detail["houdprijs"]["redenen"]
            == aannames["beslissende_lacunes"]
        )
    elif houdgrens is None:
        assert (
            detail["modelzone"]["status"] == detail["houdprijs"]["status"] == "niet van toepassing"
        )
    with runtime.dossier() as dossier:
        opgeslagen = dossier.analytics.toon(UUID(run))
    assert cast(Document, opgeslagen.uitvoer["q_toets"])["status"] == toets
    advies = AanbevelingInput("KOPEN", "Proefthese", ("Proefaanname",), "Tegenbewijs", "Proef")
    if toets == "q gehaald":
        assert aanbeveling_vastleggen(runtime.dossier, UUID(run), advies).uitkomst == "KOPEN"
    else:
        with pytest.raises(ValueError, match="KOPEN vereist q gehaald"):
            aanbeveling_vastleggen(runtime.dossier, UUID(run), advies)
