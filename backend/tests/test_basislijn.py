"""Eén boekjaar, bestaande kerndomeinen en alleen aanvullen wat de analist weglaat."""

from copy import deepcopy
from dataclasses import replace
from datetime import date
from decimal import Decimal, localcontext
from typing import cast

import pytest
from test_marktinvoer import EINDE, PROFIEL, aannames, snapshot

from aimm.analytics.basislijn import JAARVELDEN, basislijn
from aimm.analytics.broncontrole import zekerheid
from aimm.analytics.run_contracts import Document, SnapshotGetal, SnapshotInvoer
from aimm.analytics.runs import los_op

D = Decimal
JAARWAARDEN = {
    "netto_omzet": 92352000000,
    "afschrijvingen_amortisatie": 3586000000,
    "voorraden": 4794000000,
    "handelsvorderingen": 2758000000,
    "schulden_aan_leveranciers": 9009000000,
    "belastinglast": 649000000,
    "resultaat_voor_belasting": 2895000000,
    "rentelasten_totaal": 815000000,
    "rentebaten": 159000000,
    "liquide_middelen": 3547000000,
    "bruto_schuld_totaal": 18403000000,
}
BALANS = {
    "voorraden",
    "handelsvorderingen",
    "schulden_aan_leveranciers",
    "liquide_middelen",
    "bruto_schuld_totaal",
}


def boekjaar() -> SnapshotInvoer:
    bron = snapshot()
    periode: Document = {
        "kind": "boekjaar",
        "label": "2025",
        "start": "2024-12-30",
        "end": str(EINDE),
    }
    waarden = tuple(
        SnapshotGetal(
            k,
            None if k in BALANS else periode,
            EINDE if k in BALANS else None,
            D(v),
            "bedrag",
            {"valuta": "EUR"},
        )
        for k, v in JAARWAARDEN.items()
    )
    # Recentere kwartalen mogen nooit het afgesloten boekjaar vervangen.
    afleiding = (
        replace(v, periode={**periode, "kind": "kwartaal", "end": "2026-09-30"})
        if v.periode
        else replace(v, datum=date(2026, 9, 30))
        for v in waarden
    )
    return replace(
        bron,
        waarden=tuple(v for v in bron.waarden if v.begrip not in JAARWAARDEN)
        + waarden
        + tuple(afleiding),
        historie=({"jaar": "2025", "begin": "2024-12-30", "einde": str(EINDE)},),
    )


def test_volledig_boekjaar_en_opgeloste_opening() -> None:
    with localcontext() as context:
        context.prec = 3  # De aanroepcontext mag de verhoudingen niet afronden.
        basis = basislijn(boekjaar())
    with localcontext() as context:
        context.prec = 34
        verwacht = {
            "afschrijvingsratio": D(3586) / D(92352),
            "werkkapitaalratio": D(-1457) / D(92352),
            "belastingtarief": D(649) / D(2895),
            "schuldrentevoet": D(815) / D(18403),
            "cashrentevoet": D(159) / D(3547),
            "opening.werkkapitaal": D(-1457000000),
        }
    assert {k: cast(Document, v)["waarde"] for k, v in basis.items()} == verwacht
    assert all(cast(Document, v)["boekjaar"] == "2025" for v in basis.values())
    assert all("reden" not in cast(Document, v) for v in basis.values())
    eigen = basislijn(boekjaar(), {"cash": D(1590000000), "bruto_schuld": D(8150000000)})
    assert cast(Document, eigen["cashrentevoet"])["waarde"] == D("0.1")
    assert cast(Document, eigen["schuldrentevoet"])["waarde"] == D("0.1")


@pytest.mark.parametrize("resultaat", [0, -1000000000])
def test_niet_positief_resultaat_blijft_analistinvoer(resultaat: int) -> None:
    bron = boekjaar()
    bron = replace(
        bron,
        waarden=tuple(
            replace(v, waarde=D(resultaat)) if v.begrip == "resultaat_voor_belasting" else v
            for v in bron.waarden
        ),
    )
    item = cast(Document, basislijn(bron)["belastingtarief"])
    assert "waarde" not in item and item["reden"] == "De noemer is niet positief."


@pytest.mark.parametrize(
    ("begrip", "veld", "waarde"),
    [
        ("belastinglast", "belastingtarief", 3000000000),
        ("afschrijvingen_amortisatie", "afschrijvingsratio", -1),
        ("voorraden", "werkkapitaalratio", None),
        ("liquide_middelen", "cashrentevoet", 0),
        ("bruto_schuld_totaal", "schuldrentevoet", 0),
    ],
)
def test_geen_ongeldige_basis_of_terugval(begrip: str, veld: str, waarde: int | None) -> None:
    bron = boekjaar()
    bron = replace(
        bron,
        waarden=tuple(
            replace(v, waarde=D(waarde)) if v.begrip == begrip and waarde is not None else v
            for v in bron.waarden
            if v.begrip != begrip or waarde is not None
        ),
    )
    if waarde is None:
        bron = replace(
            bron,
            waarden=(
                *bron.waarden,
                SnapshotGetal(begrip, None, date(2024, 12, 29), D(100), "bedrag", {}),
            ),
        )
    item = cast(Document, basislijn(bron)[veld])
    assert "waarde" not in item and item["reden"]


def test_alle_scenariojaren_en_eigen_waarden_zonder_reden() -> None:
    data = aannames()
    opening = cast(Document, data["opening"])
    opening["cash"] = {"waarde": 3547000000, "reden": "Eigen opening"}
    opening["bruto_schuld"] = {"waarde": 18403000000, "reden": "Eigen opening"}
    opening.pop("werkkapitaal")
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], scenario["jaren"]):
            for veld in JAARVELDEN:
                jaar.pop(veld)
    eerste = cast(list[Document], cast(list[Document], data["scenarios"])[0]["jaren"])[0]
    eerste["belastingtarief"] = D("0.3")
    voor = deepcopy(data)
    invoer, opgelost = los_op(data, boekjaar(), PROFIEL)
    assert data == voor
    assert invoer.opening.werkkapitaal == -1457000000
    assert invoer.scenarios[0].jaren[0].belastingtarief == D("0.3")
    herkomst = cast(Document, opgelost["herkomst"])
    assert zekerheid(herkomst["opening.werkkapitaal"])[0] == "afgeleid"
    basis = cast(Document, opgelost["basislijn"])
    for scenario_invoer in invoer.scenarios:
        for nr, jaar_invoer in enumerate(scenario_invoer.jaren, 1):
            for veld in JAARVELDEN:
                pad = f"scenarios[{scenario_invoer.rol}].jaren[{nr}].{veld}"
                if scenario_invoer is invoer.scenarios[0] and nr == 1 and veld == "belastingtarief":
                    assert pad not in herkomst
                    continue
                item = cast(Document, basis[veld])
                assert getattr(jaar_invoer, veld) == item["waarde"]
                assert herkomst[pad] == {
                    "bron": "basislijn",
                    "boekjaar": "2025",
                    "regel": item["regel"],
                }
    opening["werkkapitaal"] = -123
    assert los_op(data, boekjaar(), PROFIEL)[0].opening.werkkapitaal == -123
    cast(Document, data["methode"])["leases"] = "operationeel"
    with pytest.raises(ValueError, match="afschrijvingsratio ontbreekt"):
        los_op(data, boekjaar(), PROFIEL)
