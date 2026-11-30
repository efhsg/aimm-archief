"""Vaste kasbrug: gecombineerde leasebetaling, rente in CFO en A.13-aansluiting."""

from copy import deepcopy
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from rapport_fixture import rapportinvoer, run_document

from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.contracts import Kasbasis
from aimm.analytics.kasbrug import gerealiseerd
from aimm.analytics.run_contracts import Beslisprofiel, Document, Run, RunMade, SnapshotInvoer
from aimm.analytics.run_output import bereken_run
from aimm.analytics.runs import Runs, RunStore, lees_document
from aimm.application.use_cases import Dossier, snapshot_invoer

D = Decimal
KAS = Kasbasis(
    kascapex=D(8),
    betaalde_rente_buiten_cfo=D(2),
    leasebetalingen_buiten_cfo=D(6),
    rentelast_in_cfo=D(5),
    vindplaats="Jaarverslag p. 10: bruto kascapex; rente en gecombineerde leases buiten CFO.",
)
HISTORIE: Document = {
    "jaar": "2025",
    "begin": "2025-01-01",
    "einde": "2025-12-31",
    "koers": None,
    "waarden": {
        "netto_omzet": D(100),
        "bedrijfsresultaat_ifrs": D(30),
        "underlying_bedrijfsresultaat": D(30),
        "operationele_kasstroom": D(35),
        "capex_totaal": D(7),
        "betaalde_rente_buiten_cfo": D(2),
        "leasebetalingen": D(5),
        "nettowinst_gewone_aandeelhouders": D(20),
        "afschrijvingen_amortisatie": D(9),
        "mutatie_werkkapitaal": D(-1),
        "vrije_kasstroom_onderneming": D(23),
    },
}
BASIS: Document = {"2025": {"leasebetalingen_buiten_cfo": True, "vindplaats": "Jaarverslag p. 10"}}


def proef(
    *,
    kas: Kasbasis | None = KAS,
    historie: Document | None = None,
    grondslag: Document | None = BASIS,
    verklaring: str | None = None,
) -> dict[str, Any]:
    eerste: Any = run_document(
        jaar1={
            "kasbasis": kas,
            "ebitmarge": D(".30"),
            "afschrijvingsratio": D(".1"),
            "schuldrentevoet": D(".05"),
            "werkkapitaalratio": D(".02"),
            "overige_nietkas": D(3),
        },
        opening={"bruto_schuld": D(100), "cash": D(100)},
    )
    opgelost = eerste["_opgelost"]
    opgelost["aanvullend"]["historie"] = [deepcopy(HISTORIE if historie is None else historie)]
    opgelost["aanvullend"]["historische_kasbasis"] = grondslag
    if verklaring is not None:
        opgelost["aanvullend"]["kasbrugafwijking"] = True
        opgelost["herkomst"]["kasbrugafwijking"] = {"reden": verklaring}
    invoer = rekeninvoer({k: v for k, v in opgelost["waarden"].items() if k != "houdgrens"})
    return cast(dict[str, Any], bereken_run(invoer, opgelost) | {"_opgelost": opgelost})


def test_gecombineerde_lease_en_rentelast_tellen_een_keer() -> None:
    run = proef()
    toets = run["kasbrugtoets"]
    assert [(r["gerealiseerd"], r["basis_j1"], r["verschil"]) for r in toets["rijen"]] == [
        (D(20), D(25), D(5)),
        (D(9), D(10), D(1)),
        (D(-1), D(-2), D(-1)),
        (D(7), D(8), D(1)),
        (D(-7), D(-8), D(-1)),
        (D(-7), D(-8), D(-1)),
    ]
    assert (
        toets["gerealiseerd"]["waarde"],
        toets["basis_j1"],
        toets["verschil"],
        toets["definitieverschil"],
    ) == (21, 25, 4, 2)
    assert sum(r["verschil"] for r in toets["rijen"]) == pytest.approx(
        D(4), rel=D("1e-8"), abs=D("1e-9")
    )
    assert run["historie"]["boekjaren"][0]["maatstaven"]["cash_fcf"]["waarde"] == 21
    assert all(s["jaren"][0]["cash_fcf"] == 25 for s in run["scenarios"])
    assert all(p["waarde"] == 25 for p in toets["scenario_op_h"])
    with pytest.raises(ValueError, match="modelrentelast"):
        proef(kas=replace(KAS, rentelast_in_cfo=D(6)))
    with pytest.raises(ValueError, match="kascapex"):
        proef(kas=replace(KAS, kascapex=D(-1)))


@pytest.mark.parametrize(
    "kas,grondslag,begrip,reden",
    [
        (None, BASIS, None, "Modelkasbasis is onbewezen"),
        (replace(KAS, gelijke_kasbasis=False), BASIS, None, "ongelijke kasbasis"),
        (KAS, None, None, "Kasbasis van het boekjaar is onbewezen"),
        (KAS, BASIS, "leasebetalingen", "leasebetalingen ontbreekt"),
        (
            KAS,
            BASIS,
            "nettowinst_gewone_aandeelhouders",
            "nettowinst_gewone_aandeelhouders ontbreekt",
        ),
    ],
)
def test_onbruikbare_invoer(
    kas: Kasbasis | None, grondslag: Document | None, begrip: str | None, reden: str
) -> None:
    historie: Any = deepcopy(HISTORIE)
    if begrip:
        del historie["waarden"][begrip]
    toets = proef(kas=kas, grondslag=grondslag, historie=historie)["kasbrugtoets"]
    assert toets["status"] == "niet van toepassing" and toets["waarde"] is None
    assert reden in toets["redenen"][0]


def test_statussen_en_nulnoemer() -> None:
    assert proef()["kasbrugtoets"]["duiding"] == "onverklaard"
    assert (
        proef(verklaring="Hogere omzet uit uitbreiding.")["kasbrugtoets"]["duiding"] == "verklaard"
    )
    historie: Any = deepcopy(HISTORIE)
    historie["waarden"]["operationele_kasstroom"] = D(39)
    assert proef(historie=historie)["kasbrugtoets"]["status"] == "aansluitend"
    # Precies 10% hoort bij aansluitend; ook bij een negatieve gerealiseerde kasstroom.
    for echt, model in ((20, 22), (-20, -22)):
        historie["waarden"]["operationele_kasstroom"] = D(echt + 14)
        kas = replace(KAS, kascapex=D(33 - model))
        assert proef(kas=kas, historie=historie)["kasbrugtoets"]["status"] == "aansluitend"
    historie["waarden"]["operationele_kasstroom"] = D(14)
    toets = proef(historie=historie)["kasbrugtoets"]
    assert toets["status"] == "niet van toepassing" and "nulnoemer" in toets["redenen"][0]
    assert len(toets["scenario_op_h"]) == 4  # Definitie bewezen, ook zonder bruikbare noemer.


def test_leases_in_cfo_niet_nogmaals_aftrekken_en_ontbrekend_is_geen_nul() -> None:
    waarden = cast(Document, HISTORIE["waarden"])
    assert (
        gerealiseerd(waarden, {"leasebetalingen_buiten_cfo": False, "vindplaats": "p. 10"})[
            "waarde"
        ]
        == 26
    )
    binnen: Document = {"leasebetalingen_buiten_cfo": False, "vindplaats": "p. 10"}
    zonder_lease = {k: v for k, v in waarden.items() if k != "leasebetalingen"}
    assert gerealiseerd(zonder_lease, binnen) == gerealiseerd(waarden, binnen)
    assert gerealiseerd(zonder_lease, binnen)["status"] == "bruikbaar"
    assert gerealiseerd(waarden, {"vindplaats": "p. 10"})["waarde"] is None
    zonder = {k: v for k, v in waarden.items() if k != "betaalde_rente_buiten_cfo"}
    assert gerealiseerd(zonder, BASIS["2025"])["waarde"] is None
    assert (
        gerealiseerd(waarden | {"betaalde_rente_buiten_cfo": D(0)}, BASIS["2025"])["waarde"] == 23
    )


class Opslag:
    run: Run

    def profiel(self) -> Beslisprofiel:
        return Beslisprofiel(D(".1"), None, D(".1"), D(".1"))

    def add(self, run: Run) -> RunMade:
        self.run = run
        return RunMade(run, True)

    def get(self, _id: object) -> Run:
        return self.run


def test_onverklaard_wordt_opgeslagen_v7_herhaalt_en_v6_weigert() -> None:
    aannames: Any = lees_document(
        (Path(__file__).parent / "fixtures/analytics-aannamebestand.json").read_text()
    )
    for scenario in aannames["scenarios"]:
        for jaar in scenario["jaren"]:
            jaar["kasbasis"] = {
                "kascapex": 1,
                "betaalde_rente_buiten_cfo": 0,
                "leasebetalingen_buiten_cfo": 0,
                "rentelast_in_cfo": 0,
                "vindplaats": "p. 10",
            }
    aannames["historische_kasbasis"] = BASIS
    snapshot = SnapshotInvoer(uuid4(), date(2026, 11, 21), (), historie=(HISTORIE,))
    opslag = Opslag()
    runs = Runs(cast(RunStore, opslag))
    nieuw = runs.maak(uuid4(), snapshot, aannames, None).run
    assert cast(dict[str, Any], nieuw.uitvoer)["kasbrugtoets"]["duiding"] == "onverklaard"
    assert nieuw.calculation_version == 8 and runs.herhaal(nieuw.id) == ()
    opslag.run = replace(nieuw, calculation_version=6)
    with pytest.raises(ValueError, match="Opgeslagen rekenversie 6"):
        runs.herhaal(nieuw.id)


def test_v13_snapshot_levert_generieke_vrije_kasstroom_zonder_mutatie() -> None:
    origineel = rapportinvoer().snapshot
    waarde = replace(origineel.values[0], concept="vrije_kasstroom_ahold", value=D(23))
    snapshot = replace(origineel, catalog_version=13, values=(waarde,))
    dossier = cast(
        Dossier, SimpleNamespace(evidence=SimpleNamespace(snapshot_year_end_closes=lambda *_: {}))
    )
    nieuw = snapshot_invoer(dossier, snapshot)
    assert nieuw.waarden[0].begrip == "vrije_kasstroom_onderneming"
    assert cast(Document, nieuw.historie[0]["waarden"])["vrije_kasstroom_onderneming"] == 23
    assert snapshot.catalog_version == 13 and snapshot.values[0].concept == "vrije_kasstroom_ahold"
