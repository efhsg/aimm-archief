"""Echte analysevalidatie achter de testprovider, inclusief herstel en transactiegrens."""

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import cast
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from test_marktinvoer import PROFIEL, aannames
from test_marktinvoer import snapshot as markt_snapshot

from aimm.analytics.run_contracts import Document, Run, RunMade
from aimm.analytics.runs import Runs, RunStore, json_tekst
from aimm.application import eerste_analyse
from aimm.application.eerste_analyse_contracts import EersteAnalyseOpdracht
from aimm.application.use_cases import Dossier
from aimm.evidence.contracts import (
    CompletenessResult,
    DocumentPassage,
    HeadlessReading,
    ReportingPeriod,
    Snapshot,
    SnapshotSource,
    SnapshotValue,
)

P = date(2026, 11, 28)
DRAGENDE_REDEN = (
    "Dragende aanname: stabiele EBIT-marge door kostenbeheersing; "
    "Proefrapport, passage 1: stabiele kasstromen."
)


def invoer() -> Document:
    data = aannames()
    for key in ("markt", "q", "houdgrens", "verliesbudget", "concentratiegrens"):
        data.pop(key, None)
    data["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    cast(Document, data["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": P.isoformat(),
    }
    data["h"] = data["n"] = 5
    for scenario in cast(list[Document], data["scenarios"]):
        jaren = cast(list[Document], scenario["jaren"])
        jaren.extend(deepcopy(jaren[-1]) for _ in range(5 - len(jaren)))
        scenario["bufferpad"] = [0] * 6
        scenario["gewicht"] = {"waarde": "0.25", "reden": "Proefrapport, passage 1: evenwicht."}
        if scenario["rol"] == "basis":
            jaren[0]["ebitmarge"] = {"waarde": jaren[0]["ebitmarge"], "reden": DRAGENDE_REDEN}
    data["scenarios"] = [
        {"waarde": scenario, "reden": f"{scenario['rol']}: gemotiveerd groeipad."}
        for scenario in cast(list[Document], data["scenarios"])
    ]
    data["methode"] = {"waarde": data["methode"], "reden": "FCFE past bij de aandeelhouder."}
    return data


def bron() -> Snapshot:
    company = uuid4()
    waarden = []
    for v in markt_snapshot().waarden:
        waarde = SnapshotValue(
            v.begrip,
            None,
            v.datum,
            v.waarde,
            "fractie",
            cast(str | None, v.herkomst.get("valuta")),
            "bevestigd",
            (
                SnapshotSource(
                    "document",
                    "proef",
                    v.begrip + ".txt passage 1",
                    v.waarde,
                    v.handelsdatum or v.datum,
                ),
            ),
            True,
        )
        if v.begrip == "slotkoers":
            waarde = replace(waarde, unit="bedrag_per_aandeel")
        elif v.begrip == "aandelen_uitstaand":
            waarde = replace(waarde, unit="aantal")
        elif v.begrip == "bruto_schuld_totaal":
            waarde = replace(waarde, unit="bedrag")
        waarden.append(waarde)
    waarden.append(
        SnapshotValue(
            "netto_omzet",
            ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28)),
            None,
            Decimal(100),
            "bedrag",
            "EUR",
            "bevestigd",
            (),
            True,
        )
    )
    return Snapshot(
        uuid4(),
        company,
        P,
        16,
        datetime.now(UTC),
        tuple(waarden),
        CompletenessResult(company, P, 16, "volledig", (), ()),
    )


class Omgeving:
    def __init__(self) -> None:
        self.snapshot = bron()
        self.effect = uuid4()
        self.doc = uuid4()
        self.runs: list[Run] = []
        self.opdracht: EersteAnalyseOpdracht | None = None
        self.actief = False
        self.dossier = MagicMock(spec=Dossier)
        self.dossier.securities.get_security.return_value = MagicMock(
            id=self.effect, company_id=self.snapshot.company_id
        )
        self.dossier.evidence.snapshots.return_value = (self.snapshot,)
        self.dossier.evidence.snapshot.return_value = self.snapshot
        self.dossier.evidence.snapshot_year_end_closes.return_value = {}
        self.dossier.evidence.aanbevelingspassages.return_value = (
            (DocumentPassage(self.doc, 1, "Proefrapport: stabiele kasstromen."), uuid4()),
        )
        document = MagicMock(id=self.doc, filename="proefrapport.txt")
        self.dossier.evidence.documents.return_value = [document]
        store = MagicMock(spec=RunStore)
        store.profiel.return_value = PROFIEL
        store.voor_effect.side_effect = lambda _: tuple(self.runs)
        store.add.side_effect = self.add
        self.dossier.analytics = Runs(store)
        self.dossier.eerste_analyses.start.side_effect = self.bewaar
        self.dossier.eerste_analyses.bewaar.side_effect = self.bewaar
        self.dossier.eerste_analyses.laatste.side_effect = lambda _: self.opdracht
        self.vragen: list[str] = []
        self.uitvoer = [invoer()]
        self.schrijver = MagicMock(provider="codex")
        self.schrijver.read_json.side_effect = self.beurt

    def add(self, run: Run) -> RunMade:
        self.runs.append(run)
        return RunMade(run, True)

    def bewaar(self, opdracht: EersteAnalyseOpdracht) -> None:
        self.opdracht = opdracht

    @contextmanager
    def open(self) -> Iterator[Dossier]:
        assert not self.actief
        self.actief = True
        oud = self.runs[:], self.opdracht
        try:
            yield self.dossier
        except Exception:
            self.runs[:], self.opdracht = oud
            raise
        finally:
            self.actief = False

    def beurt(self, schema: dict[str, object], vraag: str) -> HeadlessReading:
        assert not self.actief
        self.vragen.append(vraag)
        data = self.uitvoer[min(len(self.vragen) - 1, len(self.uitvoer) - 1)]
        return HeadlessReading({"aannames_json": json_tekst(data)}, "test-cli", "testmodel")

    def voer_uit(self) -> None:
        opdracht = eerste_analyse.start(self.open, self.effect, "codex")
        assert opdracht.status == "bezig" and opdracht.gestart.tzinfo is not None
        eerste_analyse.uitvoer(self.open, opdracht, self.schrijver)


@pytest.mark.parametrize("weigeringen", [0, 2, 3])
def test_een_run_of_laatste_weigering_zonder_run(weigeringen: int) -> None:
    env = Omgeving()
    ongeldig = invoer()
    # De bestaande analysevalidatie levert beide ontbrekende openingsvelden terug.
    del cast(Document, ongeldig["opening"])["cash"]
    del cast(Document, ongeldig["opening"])["omzet"]
    env.uitvoer = [ongeldig] * weigeringen + [invoer()]
    env.voer_uit()
    assert env.opdracht is not None
    assert len(env.vragen) == min(weigeringen + 1, 3)
    if weigeringen == 3:
        assert env.opdracht.status == "mislukt"
        assert env.opdracht.reden is not None
        assert "opening.cash" in env.opdracht.reden and "opening.omzet" in env.opdracht.reden
        assert env.runs == []
        return
    assert env.opdracht.status == "gereed" and env.opdracht.reden is None
    assert len(env.runs) == 1 and env.opdracht.run_id == env.runs[0].id
    run = env.runs[0]
    assert run.snapshot_id == env.snapshot.id and run.ouder_id is None
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    assert str(waarden["p0"]) == "10" and str(waarden["q"]) == str(PROFIEL.q)
    assert len(cast(list[object], run.uitvoer["scenarios"])) == 4
    assert run.aannames == invoer()
    assert env.opdracht.cli_versie == "test-cli" and env.opdracht.model == "testmodel"
    if weigeringen:
        assert all("opening.cash" in v and "opening.omzet" in v for v in env.vragen[1:])


def test_nieuwste_snapshot_en_geen_actualiteitspoort() -> None:
    env = Omgeving()
    ouder = replace(
        env.snapshot, id=uuid4(), recorded_at=env.snapshot.recorded_at - timedelta(days=1)
    )
    env.dossier.evidence.snapshots.return_value = (env.snapshot, ouder)
    assert eerste_analyse.stand(env.open, env.effect).snapshot_id == env.snapshot.id
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.snapshot_id == env.snapshot.id
    prompt = env.vragen[0]
    assert (
        str(env.doc) in prompt and "proefrapport.txt" in prompt and "stabiele kasstromen" in prompt
    )
    assert '"aannamevorm"' in prompt and '"beslisprofiel"' in prompt
    env.dossier.evidence.document_actualiteit.assert_not_called()
    with pytest.raises(ValueError, match="al een analyse"):
        eerste_analyse.start(env.open, env.effect, "codex")


def test_zonder_passages_en_opnieuw_na_mislukking() -> None:
    env = Omgeving()
    env.dossier.evidence.aanbevelingspassages.return_value = ()
    env.uitvoer = [{}]
    env.voer_uit()
    assert env.opdracht is not None and env.opdracht.status == "mislukt"
    mislukt = env.opdracht
    env.uitvoer = [invoer()]
    env.voer_uit()
    laatste = eerste_analyse.stand(env.open, env.effect).opdracht
    assert laatste is not None and laatste.id != mislukt.id and laatste.status == "gereed"
    assert len(env.runs) == 1


@pytest.mark.parametrize("veld", ["p0", "aandelen", "methode", "scenario", "gewicht", "markt"])
def test_uitvoer_behoudt_snapshot_en_gemotiveerde_scenarios(veld: str) -> None:
    data = invoer()
    if veld == "p0":
        data["p0"] = {"waarde": "50", "reden": "Eigen koers"}
    elif veld == "aandelen":
        cast(Document, data["opening"])["aandelen"] = {"waarde": 1, "reden": "Eigen aandelen"}
    elif veld == "methode":
        data["methode"] = cast(Document, data["methode"])["waarde"]
    elif veld == "markt":
        data["markt"] = {}
    else:
        scenarios = cast(list[Document], data["scenarios"])
        if veld == "scenario":
            scenarios[0]["reden"] = " "
        else:
            cast(Document, scenarios[0]["waarde"])["gewicht"] = "0.25"
    with pytest.raises(ValueError):
        eerste_analyse._aannames({"aannames_json": json_tekst(data)}, P.isoformat())
