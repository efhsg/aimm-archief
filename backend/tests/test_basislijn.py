"""Eén boekjaar, bestaande kerndomeinen en alleen aanvullen wat de analist weglaat."""

from copy import deepcopy
from dataclasses import replace
from datetime import date
from decimal import Decimal, localcontext
from typing import cast

import pytest
from test_marktinvoer import EINDE, PROFIEL, aannames, snapshot

from aimm.analytics.api import bereken
from aimm.analytics.basislijn import JAARVELDEN, basislijn
from aimm.analytics.broncontrole import zekerheid
from aimm.analytics.run_contracts import Document, SnapshotGetal, SnapshotInvoer
from aimm.analytics.runs import los_op

D = Decimal
BELASTINGBEWIJS = "belastinggrondslag_cfo_bevestigd"
JAARWAARDEN = {
    "netto_omzet": 92352000000,
    "bedrijfsresultaat_ifrs": 3542000000,
    "operationele_kasstroom": 6989000000,
    "mutatie_werkkapitaal": 163000000,
    "aandelengebaseerde_beloning": 70000000,
    "betaalde_rente_buiten_cfo": 261000000,
    "leasebetalingen": 1944000000,
    "leaserente": 465000000,
    "capex_totaal": 2564000000,
    "nettowinst_gewone_aandeelhouders": 2239000000,
    "afschrijvingen_amortisatie": 3586000000,
    "voorraden": 4794000000,
    "handelsvorderingen": 2758000000,
    "schulden_aan_leveranciers": 9009000000,
    "belastinglast": 649000000,
    "resultaat_voor_belasting": 2895000000,
    "rentelasten_totaal": 815000000,
    "rentebaten": 159000000,
    "ontvangen_rente_in_cfo": 159000000,
    BELASTINGBEWIJS: 1,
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
            "aantal" if k == BELASTINGBEWIJS else "bedrag",
            {
                "valuta": None if k == BELASTINGBEWIJS else "EUR",
                "bronnen": [
                    {
                        "bron": "document",
                        "vindplaats": "Belastingtoelichting p. 20"
                        if k == BELASTINGBEWIJS
                        else "Kasstroomoverzicht p. 10",
                    }
                ],
            },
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
            "opening.omzet": D(92352000000),
            "ebitmarge": D(3542) / D(92352),
            "capexratio": D(2564) / D(92352),
            "sbc_ratio": D(70) / D(92352),
            "opening.cash": D(3547000000),
            "opening.bruto_schuld": D(18403000000),
            "opening.werkkapitaal": D(-1457000000),
            "leaseaflossingsratio": D(1479) / D(92352),
            "overige_nietkas": D(2444000000) - (D(2886000000) - D(2886000000) * (D(649) / D(2895))),
        }
    assert {k: cast(Document, v)["waarde"] for k, v in basis.items()} == verwacht
    assert all(cast(Document, v)["boekjaar"] == "2025" for v in basis.values())
    assert all("reden" not in cast(Document, v) for v in basis.values())
    eigen = basislijn(boekjaar(), {"cash": D(1590000000), "bruto_schuld": D(8150000000)})
    assert cast(Document, eigen["cashrentevoet"])["waarde"] == D("0.1")
    assert cast(Document, eigen["schuldrentevoet"])["waarde"] == D("0.1")


def _cfo_snapshot(ontbreekt: str | None, kasstromen: tuple[int, ...]) -> SnapshotInvoer:
    waarden = []
    for jaar, ebit, cfo in zip(range(2021, 2026), (30, 30, 0, 30, 30), kasstromen, strict=True):
        periode: Document = {
            "kind": "boekjaar",
            "label": str(jaar),
            "start": f"{jaar}-01-01",
            "end": f"{jaar}-12-31",
        }
        posten = {
            "netto_omzet": 1000,
            "bedrijfsresultaat_ifrs": ebit,
            "operationele_kasstroom": cfo,
            "rentebaten": 29800,
            "mutatie_werkkapitaal": 2,
            "aandelengebaseerde_beloning": 3,
            "afschrijvingen_amortisatie": 5,
            "betaalde_rente_buiten_cfo": 1,
            "leasebetalingen": 2,
            "leaserente": 1,
            "rentelasten_totaal": 10,
            "resultaat_voor_belasting": 20,
            "belastinglast": 5,
        }
        if ontbreekt != "rente":
            posten["ontvangen_rente_in_cfo"] = 4
        if ontbreekt != "belasting":
            posten[BELASTINGBEWIJS] = 1
        for begrip, bedrag in posten.items():
            document = begrip in ("ontvangen_rente_in_cfo", BELASTINGBEWIJS)
            waarden.append(
                SnapshotGetal(
                    begrip,
                    periode,
                    None,
                    D(bedrag),
                    "aantal" if begrip == BELASTINGBEWIJS else "bedrag",
                    {
                        "bronnen": [
                            {
                                "bron": "document" if document else "eodhd",
                                "vindplaats": "Belastingtoelichting p. 20"
                                if begrip == BELASTINGBEWIJS
                                else "Kasstroomoverzicht p. 10",
                            }
                        ],
                    },
                )
            )
    return replace(snapshot(), waarden=tuple(waarden), laatste_boekjaareinde=date(2025, 12, 31))


@pytest.mark.parametrize("ontbreekt", [None, "rente", "belasting"])
def test_overige_nietkas_gebruikt_mediaan_op_bewezen_cfo_grondslag(
    ontbreekt: str | None,
) -> None:
    bron = _cfo_snapshot(ontbreekt, (27, 29, 9, 33, 35))
    item = cast(Document, basislijn(bron, {"omzet": D(2000)})["overige_nietkas"])

    if ontbreekt is None:
        assert item["mediaan"] == D(".003")
        assert item["waarde"] == D(6)
        assert item["bronjaren"] == list(map(str, range(2021, 2026)))
    else:
        assert "waarde" not in item and "grondslag in CFO en modelwinst" in str(item["reden"])


def test_overige_nietkas_houdt_leaserente_bij_apart_gerapporteerde_hoofdsom() -> None:
    bron = _cfo_snapshot(None, (25, 27, 7, 31, 33))
    hoofdsommen = tuple(
        replace(post, begrip="leaseaflossingen", waarde=D(1))
        for post in bron.waarden
        if post.begrip == "leasebetalingen"
    )
    for snapshot_ in (bron, replace(bron, waarden=(*bron.waarden, *hoofdsommen))):
        item = cast(Document, basislijn(snapshot_, {"omzet": D(2000)})["overige_nietkas"])
        assert item["waarde"] == D(2)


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
        ("leasebetalingen", "leaseaflossingsratio", None),
        ("leasebetalingen", "leaseaflossingsratio", -1),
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
                verwacht: Document = {
                    "bron": "basislijn",
                    "boekjaar": "2025",
                    "regel": item["regel"],
                }
                verwacht.update({k: item[k] for k in ("mediaan", "bronjaren") if k in item})
                assert herkomst[pad] == verwacht
    opening["werkkapitaal"] = -123
    assert los_op(data, boekjaar(), PROFIEL)[0].opening.werkkapitaal == -123
    cast(Document, data["methode"])["leases"] = "operationeel"
    with pytest.raises(ValueError, match="afschrijvingsratio ontbreekt"):
        los_op(data, boekjaar(), PROFIEL)


@pytest.mark.parametrize(
    "hoofdsom,rente,teller,rentedeel",
    [
        (None, 465000000, 1479000000, 465000000),
        (1479000000, 465000000, 1479000000, 465000000),
        (1944000000, 465000000, 1944000000, 0),
        (None, None, 1944000000, 0),
        (2000000000, 465000000, 2000000000, None),
    ],
)
def test_leasebasis_volgt_hoofdsom_en_anders_betalingen(
    hoofdsom: int | None, rente: int | None, teller: int, rentedeel: int | None
) -> None:
    bron = boekjaar()
    bron = replace(
        bron,
        waarden=tuple(v for v in bron.waarden if rente is not None or v.begrip != "leaserente"),
    )
    # Bij afwezigheid van leaserente bewaart de bron een bewezen nul.
    if rente is None:
        betaling = next(v for v in bron.waarden if v.begrip == "leasebetalingen")
        bron = replace(
            bron, waarden=(*bron.waarden, replace(betaling, begrip="leaserente", waarde=D(0)))
        )
    if hoofdsom is not None:
        betaling = next(v for v in bron.waarden if v.begrip == "leasebetalingen")
        bron = replace(
            bron,
            waarden=(
                *bron.waarden,
                replace(betaling, begrip="leaseaflossingen", waarde=D(hoofdsom)),
            ),
        )
    basis = basislijn(bron)
    assert cast(Document, basis["leaseaflossingsratio"])["waarde"] == pytest.approx(
        D(teller) / D(92352000000)
    )
    overige = cast(Document, basis["overige_nietkas"])
    if rentedeel is None:
        assert "waarde" not in overige and overige["reden"]
    else:
        verwacht = D(2909000000 - rentedeel) - D(2886000000) * (1 - D(649) / D(2895))
        assert overige["waarde"] == pytest.approx(verwacht)


def test_oude_jaar_kasbasis_vervalt_zonder_subvelden_te_valideren() -> None:
    data = aannames()
    invoer, _ = los_op(data, boekjaar(), PROFIEL)
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], scenario["jaren"]):
            jaar["kasbasis"] = {
                "waarde": {"rentelast_in_cfo": {"waarde": "ongeldig"}, "kascapex": -999},
                "reden": "",
            }
    origineel = deepcopy(data)
    oud, opgelost = los_op(data, boekjaar(), PROFIEL)
    assert oud == invoer and bereken(oud) == bereken(invoer)
    assert data == origineel
    herkomst = cast(Document, opgelost["herkomst"])
    assert all(
        "kasbasis verwijderd" in str(herkomst[f"scenarios[{s.rol}].jaren[{nr}].kasbasis"])
        for s in oud.scenarios
        for nr in range(1, len(s.jaren) + 1)
    )
    methode = cast(Document, data["methode"])
    methode["leases"] = "operationeel"
    for scenario in cast(list[Document], data["scenarios"]):
        for jaar in cast(list[Document], scenario["jaren"]):
            jaar.pop("leaseaflossingsratio")
    operationeel, _ = los_op(data, boekjaar(), PROFIEL)
    assert all(j.leaseaflossingsratio == 0 for s in operationeel.scenarios for j in s.jaren)
    methode["leases"] = "financiering"
    zonder = replace(
        boekjaar(),
        waarden=tuple(
            v for v in boekjaar().waarden if v.begrip not in ("leaseaflossingen", "leasebetalingen")
        ),
    )
    with pytest.raises(ValueError, match="leaseaflossingsratio ontbreekt"):
        los_op(data, zonder, PROFIEL)
