"""Nieuwe analyse (Resultaat 1): aannames van de ouder op een ander snapshot, zonder database.

Risico's: een P0 of aandelenstand die niet uit het gekozen snapshot komt, een stille
snapshotwijziging zonder reden en een variant op een koers of aandelenstand die niet bij de
ouder past.
"""

from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import cast
from uuid import uuid4

import pytest
from test_basislijn import JAARWAARDEN, boekjaar
from test_marktinvoer import aannames

from aimm.analytics.api import CALCULATION_VERSION, CONTRACTVERSIE
from aimm.analytics.run_contracts import (
    Beslisprofiel,
    Document,
    Json,
    Run,
    RunMade,
    SnapshotGetal,
    SnapshotInvoer,
)
from aimm.analytics.runs import Runs, RunStore
from aimm.analytics.snapshotvariant import snapshotvariant

D = Decimal
_PEIL = date(2026, 11, 21)
_HANDEL = date(2026, 11, 20)


def _herkomst(waarde: str, valuta: str | None = "EUR", bron: str = "levering-2") -> Document:
    return {
        "eenheid": "x",
        "valuta": valuta,
        "oorsprong": "bevestigd",
        "bronnen": [{"bron": "eodhd", "oorsprong": bron, "waarde": D(waarde)}],
    }


def _ouder() -> Run:
    omzet: Document = {"snapshot": "netto_omzet", "periode": "2025"}
    cash: Document = {"snapshot": "liquide_middelen", "periode": "2025"}
    return Run(
        uuid4(),
        uuid4(),
        uuid4(),
        None,
        {
            "p0": {"snapshot": "slotkoers", "datum": "2026-11-03"},
            "opening": {
                "aandelen": {"snapshot": "aandelen_uitstaand", "datum": "2026-11-03"},
                "omzet": {"waarde": omzet, "reden": "Eigen reden"},
                "cash": cash,
                "werkkapitaal": {"waarde": "5", "reden": "Handmatig"},
            },
            "uitkeringen": {"waarde": {"dividend": {"bedrag": 1}}, "reden": "Proef"},
        },
        {
            "waarden": {
                "p0": D("12.34"),
                "peildatum": {"jaar": 2026, "maand": 11, "dag": 2},
                "opening": {"aandelen": D(1), "omzet": D(100), "cash": D(7)},
            },
            "herkomst": {
                "p0": {"verwijzing": {}, **_herkomst("12.34", bron="levering-1")},
                "opening.omzet": {"verwijzing": omzet, "reden": "Eigen reden", **_herkomst("100")},
                "opening.cash": {"verwijzing": cash, **_herkomst("7")},
            },
            "aanvullend": {"uitkeringen": {"dividend": {"bedrag": 1}}},
        },
        {},
        4,
        "3.0",
        "",
        datetime.now(UTC),
    )


def _snapshot(
    koers: str = "13", aandelen: str = "2", valuta: str | None = "EUR", omzet: str = "100"
) -> SnapshotInvoer:
    periode: Document = {"kind": "boekjaar", "label": "2025", "start": "x", "end": "y"}
    return SnapshotInvoer(
        uuid4(),
        _PEIL,
        (
            SnapshotGetal(
                "slotkoers", None, _PEIL, D(koers), "bedrag_per_aandeel",
                _herkomst(koers, valuta), _HANDEL,
            ),
            SnapshotGetal(
                "aandelen_uitstaand", None, _PEIL, D(aandelen), "aantal", _herkomst(aandelen)
            ),
            SnapshotGetal("netto_omzet", periode, None, D(omzet), "bedrag", _herkomst(omzet)),
            SnapshotGetal("liquide_middelen", periode, None, D(7), "bedrag", _herkomst("7")),
        ),
    )  # fmt: skip


def test_p0_en_aandelen_verwijzen_naar_het_snapshot_met_reden() -> None:
    reden = "Nieuwe analyse op snapshot 2026-11-21"
    aannames = snapshotvariant(_ouder(), _snapshot(omzet="120"))
    opening = cast(Document, aannames["opening"])
    assert aannames["p0"] == {
        "waarde": {"snapshot": "slotkoers", "datum": "2026-11-21"},
        "reden": reden,
    }
    assert opening["aandelen"] == {
        "waarde": {"snapshot": "aandelen_uitstaand", "datum": "2026-11-21"},
        "reden": reden,
    }
    assert opening["omzet"] == {
        "waarde": D(100),
        "periode": {"kind": "boekjaar", "label": "2025"},
        "reden": "Eigen reden",
    }
    # Spec 33 (R2-F3): kas die naar het oude snapshot verwees, lost op uit de nieuwe opening.
    assert opening["cash"] == {"waarde": {"snapshot": "openingsdatum"}, "reden": reden}
    assert opening["werkkapitaal"] == {"waarde": "5", "reden": "Handmatig"}
    assert cast(Document, aannames["uitkeringen"])["reden"] == "Proef"


def test_gelijke_omzet_in_het_nieuwe_snapshot_houdt_de_verwijzing() -> None:
    """Broncontrole-opdracht: hetzelfde cijfer voor dezelfde periode blijft een verwijzing, zodat
    de zekerheid de bronnen van het nieuwe snapshot volgt; een ander cijfer blijft vast."""
    opening = cast(Document, snapshotvariant(_ouder(), _snapshot())["opening"])
    assert opening["omzet"] == {
        "waarde": {"snapshot": "netto_omzet", "periode": "2025"},
        "reden": "Eigen reden",
    }


@pytest.mark.parametrize(
    ("snapshot", "fout"),
    [
        (_snapshot(aandelen="1000000"), "opening.aandelen: aandelenstand 1000000 ligt buiten"),
        (_snapshot(valuta="USD"), "p0: de slotkoers luidt in USD; de ouder rekent in EUR"),
    ],
)
def test_weigering_noemt_begrip_en_reden(snapshot: SnapshotInvoer, fout: str) -> None:
    with pytest.raises(ValueError) as gevangen:
        snapshotvariant(_ouder(), snapshot)
    assert str(gevangen.value).startswith(fout), gevangen.value


class _Opslag:
    def profiel(self) -> Beslisprofiel:
        return Beslisprofiel(D("0.1"), None, D("0.1"), D("0.1"))

    def add(self, run: Run) -> RunMade:
        return RunMade(run, created=True)


def test_vervallen_velden_weglaten_vergt_geen_variantreden() -> None:
    """Jaarkasbasis (v10) en terminale k_e (v24) weglaten is geen inhoudelijke wijziging."""
    data = aannames()  # De scenario's en jaarvelden hebben geen omhullende reden.
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], scenario["jaren"]):
            jaar.pop("leaseaflossingsratio")  # De FY-basislijn vult het nieuwe veld aan.
            jaar["kasbasis"] = {"rentelast_in_cfo": 999, "kascapex": 123}
    analyses = Runs(cast(RunStore, _Opslag()))
    snapshot = boekjaar()
    snapshot = replace(
        snapshot,
        historie=tuple(
            {**jaar, "waarden": {k: D(v) for k, v in JAARWAARDEN.items()}, "koers": None}
            for jaar in snapshot.historie
        ),
    )
    ouder = replace(
        analyses.maak(uuid4(), snapshot, data, None).run,
        calculation_version=10,
    )
    origineel = deepcopy(ouder)
    nieuw = deepcopy(data)
    for scenario in cast(list[Document], nieuw["scenarios"]):
        cast(Document, scenario["terminaal"]).pop("eigenvermogenskosten")
        for jaar in cast(list[Document], scenario["jaren"]):
            jaar.pop("kasbasis")
    variant = analyses.maak(ouder.effect_id, snapshot, nieuw, ouder).run
    assert variant.calculation_version == CALCULATION_VERSION and variant.ouder_id == ouder.id
    assert variant.uitvoer == ouder.uitvoer
    assert ouder == origineel
    basis = cast(Document, variant.opgeloste_invoer["basislijn"])
    assert cast(Document, basis["leaseaflossingsratio"])["waarde"] == pytest.approx(
        D(1479) / D(92352)
    )
    # Een echte aannamewijziging blijft een eigen reden vereisen.
    scenario = cast(list[Document], nieuw["scenarios"])[0]
    cast(list[Document], scenario["jaren"])[0]["capexratio"] = "0.11"
    with pytest.raises(
        ValueError, match=r"Gewijzigde variantvelden vereisen een reden: .*capexratio"
    ):
        analyses.maak(ouder.effect_id, snapshot, nieuw, ouder)


def test_zelfde_snapshot_mag_alleen_onder_een_nieuwere_rekenversie(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # De rekenkern zelf valt buiten deze regel; `maak` krijgt de opgeloste invoer van de ouder.
    oud = _ouder()
    monkeypatch.setattr(
        "aimm.analytics.runs.los_op", lambda *_: (None, deepcopy(oud.opgeloste_invoer))
    )
    monkeypatch.setattr("aimm.analytics.runs.bereken_run", lambda *_: {})
    analyses = Runs(cast(RunStore, _Opslag()))
    snapshot = replace(_snapshot(), id=oud.snapshot_id)
    assert oud.calculation_version < CALCULATION_VERSION
    nieuw = analyses.maak(oud.effect_id, snapshot, oud.aannames, oud).run
    assert (nieuw.calculation_version, nieuw.contractversie) == (
        CALCULATION_VERSION,
        CONTRACTVERSIE,
    )
    assert (nieuw.snapshot_id, nieuw.ouder_id) == (oud.snapshot_id, oud.id)
    with pytest.raises(
        ValueError,
        match=r"^Een variant vereist een nieuw aannamebestand, "
        r"snapshot, normen of rekenversie$",
    ):
        analyses.maak(nieuw.effect_id, snapshot, nieuw.aannames, nieuw)


def _kasbrugsnapshot(cfo: int = 35) -> SnapshotInvoer:
    """Een snapshot met een afwijkende kasbrug en een voorbehoud dat AIMM zelf per run toevoegt."""
    from test_kasbrug import HISTORIE  # noqa: PLC0415 — test_kasbrug importeert dit bestand

    jaar = {
        **HISTORIE,
        "waarden": {**cast(Document, HISTORIE["waarden"]), "operationele_kasstroom": D(cfo)},
    }
    return SnapshotInvoer(
        uuid4(),
        _PEIL,
        (
            SnapshotGetal(
                "slotkoers", None, _PEIL, D(50), "bedrag_per_aandeel", _herkomst("50"), _HANDEL
            ),
            SnapshotGetal("aandelen_uitstaand", None, _PEIL, D(1), "aantal", _herkomst("1")),
        ),
        laatste_boekjaareinde=date(2025, 12, 31),
        historie=(jaar,),
        opening_reden="geen kwartaalbalans",
    )  # fmt: skip


def test_variant_houdt_verklaring_en_lacunes_alleen_bij_hun_berekening_en_snapshot() -> None:
    """Een kasbrugverklaring hoort bij haar berekening (zoals `_KasbrugContext`), beslissende
    lacunes van de agent bij hun snapshot; het voorbehoud van AIMM komt per run terug."""
    from test_kasbrug import BASIS  # noqa: PLC0415 — test_kasbrug importeert dit bestand

    data = aannames()
    data["historische_kasbasis"] = BASIS
    data["p0"] = {"snapshot": "slotkoers", "datum": str(_PEIL)}
    cast(Document, data["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": str(_PEIL),
    }
    data["kasbrugafwijking"] = {"waarde": True, "reden": "Verklaring van de ouder"}
    lacune: Document = {"tekst": "Lacune van de ouder", "bron": "Agent"}
    data["beslissende_lacunes"] = [lacune]
    analyses = Runs(cast(RunStore, _Opslag()))
    snapshot = _kasbrugsnapshot()
    ouder = analyses.maak(uuid4(), snapshot, data, None).run

    def toets(run: Run) -> tuple[Json, Json]:
        kasbrug = cast(Document, run.uitvoer["kasbrugtoets"])
        return kasbrug["duiding"], kasbrug["redenen"]

    def lacunes(run: Run) -> list[Json]:
        return cast(
            list[Json], cast(Document, run.opgeloste_invoer["waarden"])["beslissende_lacunes"]
        )

    assert toets(ouder) == ("verklaard", ["Verklaring van de ouder"])
    # Een ander snapshot met dezelfde kasbrugberekening: de verklaring blijft, de lacune niet.
    zelfde = analyses.nieuwe_analyse(ouder.effect_id, replace(snapshot, id=uuid4()), ouder).run
    assert toets(zelfde) == toets(ouder)
    assert lacune not in lacunes(zelfde)
    assert any(
        str(cast(Document, item)["tekst"]).startswith("Geen kwartaalopening")
        for item in lacunes(zelfde)
    )
    # Een andere kasbrugberekening: de verklaring vervalt.
    ander = analyses.nieuwe_analyse(ouder.effect_id, _kasbrugsnapshot(cfo=40), ouder).run
    assert toets(ander) == (
        "onverklaard",
        ["Verschil groter dan 10%; geen kasbrugafwijking opgegeven."],
    )
    assert "kasbrugafwijking" not in ander.aannames
    # Hetzelfde snapshot met andere kansen houdt de lacunes van de ouder.
    kansen = {"negatief": D(1), "bescheiden tegenvaller": D(1), "basis": D(2), "positief": D(1)}
    eigen = analyses.nieuwe_analyse(
        ouder.effect_id, snapshot, ouder, kansen=kansen, reden="Andere kansen"
    ).run
    assert lacune in lacunes(eigen)
    assert toets(eigen) == toets(ouder)
