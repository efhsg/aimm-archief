"""Eén boekjaar, bestaande kerndomeinen en alleen aanvullen wat de analist weglaat."""

from copy import deepcopy
from dataclasses import replace
from datetime import date
from decimal import Decimal, localcontext
from typing import cast

import pytest
from test_marktinvoer import EINDE, PROFIEL, P, aannames, snapshot

from aimm.analytics.api import bereken
from aimm.analytics.basislijn import (
    ALLEEN_PER_BOEKJAAR,
    CONTRACTREGEL,
    JAARVELDEN,
    OVERLAP,
    WERKKAPITAALREGEL,
    basislijn,
)
from aimm.analytics.broncontrole import zekerheid
from aimm.analytics.run_contracts import Document, SnapshotGetal, SnapshotInvoer
from aimm.analytics.runs import los_op
from aimm.evidence.contracts import CONTRACT_NOTICE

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
            "overige_nietkas": D(2444000000) - (D(2895000000) - D(649000000)),
        }
    assert {k: cast(Document, v)["waarde"] for k, v in basis.items()} == verwacht
    assert all(cast(Document, v)["boekjaar"] == "2025" for v in basis.values())
    assert all("reden" not in cast(Document, v) for v in basis.values())
    # AF-08: een andere openingsbalans verandert de rentevoeten op het boekjaar niet.
    eigen = basislijn(boekjaar(), {"cash": D(1590000000), "bruto_schuld": D(8150000000)})
    assert cast(Document, eigen["cashrentevoet"])["waarde"] == verwacht["cashrentevoet"]
    assert cast(Document, eigen["schuldrentevoet"])["waarde"] == verwacht["schuldrentevoet"]
    assert cast(Document, eigen["schuldrentevoet"])["regel"] == (
        "rentelasten_totaal / bruto_schuld_totaal"
    )


def _cfo_snapshot(kasstromen: tuple[int, ...]) -> SnapshotInvoer:
    waarden = []
    for jaar, cfo in zip(range(2021, 2026), kasstromen, strict=True):
        periode: Document = {
            "kind": "boekjaar",
            "label": str(jaar),
            "start": f"{jaar}-01-01",
            "end": f"{jaar}-12-31",
        }
        posten = {
            "netto_omzet": 1000,
            "operationele_kasstroom": cfo,
            "rentebaten": 29800,
            "mutatie_werkkapitaal": 2,
            "aandelengebaseerde_beloning": 3,
            "afschrijvingen_amortisatie": 5,
            "betaalde_rente_buiten_cfo": 1,
            "leasebetalingen": 2,
            "leaserente": 1,
            "resultaat_voor_belasting": 20,
            "belastinglast": 5,
        }
        for begrip, bedrag in posten.items():
            waarden.append(
                SnapshotGetal(
                    begrip,
                    periode,
                    None,
                    D(bedrag),
                    "bedrag",
                    {"bronnen": [{"bron": "eodhd", "vindplaats": "Kasstroomoverzicht p. 10"}]},
                )
            )
    return replace(snapshot(), waarden=tuple(waarden), laatste_boekjaareinde=date(2025, 12, 31))


def test_overige_nietkas_gebruikt_mediaan_zonder_documentbewijs() -> None:
    bron = _cfo_snapshot((27, 29, 9, 33, 35))
    item = cast(Document, basislijn(bron, {"omzet": D(2000)})["overige_nietkas"])
    assert item["mediaan"] == D(".002")
    assert item["waarde"] == D(4)
    assert item["bronjaren"] == list(map(str, range(2021, 2026)))
    assert "reden" not in item


@pytest.mark.parametrize("opening", [{}, {"omzet": 0}])
def test_overige_nietkas_zonder_positieve_openingsomzet(opening: Document) -> None:
    bron = _cfo_snapshot((27, 29, 9, 33, 35))
    item = cast(Document, basislijn(bron, opening)["overige_nietkas"])
    assert item["waarde"] == 0 and item["reden"] == "Een positieve openingsomzet ontbreekt."


@pytest.mark.parametrize("gebruik_basislijn", [True, False])
def test_overige_nietkas_zonder_resultaat_voor_belasting(gebruik_basislijn: bool) -> None:
    data = aannames()
    data["beslissende_lacunes"] = ["Eigen voorbehoud."]
    scenario = cast(list[Document], data["scenarios"])[0]
    jaren = cast(list[Document], scenario["jaren"])
    jaren[0]["overige_nietkas"] = {"waarde": 17, "reden": "Eigen kasaanname."}
    if gebruik_basislijn:
        for jaar in jaren[1:]:
            jaar.pop("overige_nietkas")
    bron = _cfo_snapshot((27, 29, 9, 33, 35))
    bron = replace(
        bron, waarden=tuple(v for v in bron.waarden if v.begrip != "resultaat_voor_belasting")
    )

    invoer, opgelost = los_op(data, bron, PROFIEL)

    item = cast(Document, cast(Document, opgelost["basislijn"])["overige_nietkas"])
    assert item["waarde"] == 0 and item["reden"]
    assert invoer.scenarios[0].jaren[0].overige_nietkas == 17
    herkomst = cast(Document, opgelost["herkomst"])
    pad = f"scenarios[{scenario['rol']}].jaren"
    assert herkomst[f"{pad}[1].overige_nietkas"] == {
        "reden": "Eigen kasaanname.",
        "bron": "aannamebestand",
    }
    lacunes = [v.tekst for v in invoer.beslissende_lacunes]
    if gebruik_basislijn:
        assert all(j.overige_nietkas == 0 for j in invoer.scenarios[0].jaren[1:])
        for nr in range(2, len(jaren) + 1):
            bronveld = cast(Document, herkomst[f"{pad}[{nr}].overige_nietkas"])
            assert bronveld["voorbehoud"] == item["reden"]
        assert str(item["reden"]) in lacunes.pop(0)
    assert len(lacunes) == 2 and lacunes[0].startswith("Geen kwartaalopening")
    assert lacunes[1] == "Eigen voorbehoud."


def test_overige_nietkas_houdt_leaserente_bij_apart_gerapporteerde_hoofdsom() -> None:
    bron = _cfo_snapshot((27, 29, 9, 33, 35))
    hoofdsommen = tuple(
        replace(post, begrip="leaseaflossingen", waarde=D(1))
        for post in bron.waarden
        if post.begrip == "leasebetalingen"
    )
    for snapshot_ in (bron, replace(bron, waarden=(*bron.waarden, *hoofdsommen))):
        item = cast(Document, basislijn(snapshot_, {"omzet": D(2000)})["overige_nietkas"])
        assert item["waarde"] == D(4)


@pytest.mark.parametrize(
    ("resultaat", "belasting", "reden"),
    [
        (0, 649000000, "De noemer is niet positief."),
        (-1000000000, -200000000, "De noemer is niet positief."),
        (2895000000, -200000000, "De uitkomst valt buiten het domein van de rekenkern."),
    ],
)
def test_belastingfilter_geldt_alleen_voor_belastingtarief(
    resultaat: int, belasting: int, reden: str
) -> None:
    bron = boekjaar()
    posten = {"resultaat_voor_belasting": resultaat, "belastinglast": belasting}
    bron = replace(
        bron,
        waarden=tuple(
            replace(v, waarde=D(posten[v.begrip])) if v.begrip in posten else v
            for v in bron.waarden
        ),
    )
    basis = basislijn(bron)
    item = cast(Document, basis["belastingtarief"])
    assert "waarde" not in item and item["reden"] == reden
    overige = cast(Document, basis["overige_nietkas"])
    assert overige["bronjaren"] == ["2025"]
    assert overige["waarde"] == pytest.approx(D(2444000000 - resultaat + belasting))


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


def test_scenario_meldt_ontbrekende_waarde_en_beide_ontbrekende_redenen() -> None:
    data = aannames()
    scenario = cast(list[Document], data["scenarios"])[0]
    jaren = cast(list[Document], scenario["jaren"])
    jaren[0].pop("sbc_ratio")
    jaren[1]["sbc_ratio"] = {"waarde": 0}
    jaren[2]["capexratio"] = {"waarde": 0, "reden": " "}
    bron = boekjaar()
    zonder = replace(
        bron, waarden=tuple(v for v in bron.waarden if v.begrip != "aandelengebaseerde_beloning")
    )
    with pytest.raises(ValueError) as fout:
        los_op(data, zonder, PROFIEL)
    pad = f"scenarios[{scenario['rol']}].jaren"
    assert set(str(fout.value).splitlines()) == {
        f"{pad}[1].sbc_ratio ontbreekt",
        f"{pad}[2].sbc_ratio vereist een waarde met een reden",
        f"{pad}[3].capexratio vereist een waarde met een reden",
    }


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
                verwacht["reden"] = f"volgt de basislijn: {item['regel']}, boekjaar 2025"
                verwacht.update(
                    {k: item[k] for k in ("mediaan", "bronjaren", "bronnen") if k in item}
                )
                assert herkomst[pad] == verwacht
    opening["werkkapitaal"] = -123
    with pytest.raises(ValueError, match=r"opening\.werkkapitaal"):
        los_op(data, boekjaar(), PROFIEL)
    opening["werkkapitaal"] = {"waarde": -123, "reden": "Seizoenscorrectie"}
    _, zonder_bron = los_op(data, boekjaar(), PROFIEL)
    assert "opening.werkkapitaal mist een bron" in str(zonder_bron["geen_oordeel"])
    assert "opening.werkkapitaal" not in cast(Document, zonder_bron["advies_aannames"])
    opening["werkkapitaal"] = {
        "waarde": -123,
        "reden": "Seizoenscorrectie",
        "bron": "Eigen balans, p. 8",
    }
    invoer, opgelost = los_op(data, boekjaar(), PROFIEL)
    assert invoer.opening.werkkapitaal == -123
    assert cast(Document, opgelost["advies_aannames"])["opening.werkkapitaal"] == {
        "reden": "Seizoenscorrectie",
        "bron": "Eigen balans, p. 8",
    }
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
        assert overige["waarde"] == 0 and overige["reden"]
    else:
        verwacht = D(2909000000 - rentedeel) - D(2895000000 - 649000000)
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


# ASML-run 667bf5e0: werkkapitaalposten en omzet over 2025 (Controle ASML, M3).
ASML = {
    "voorraden": 11429300000,
    "handelsvorderingen": 4166000000,
    "schulden_aan_leveranciers": 3521800000,
    "netto_omzet": 32667300000,
}
KWARTAAL = date(2026, 9, 30)
CONTRACTTAG = "ifrs-full:CurrentContractLiabilities"


def _jaar(
    posten: dict[str, int], contract: int | None = None, *, kwartaal: bool = False
) -> SnapshotInvoer:
    """Het boekjaar met andere posten, kortlopende contractverplichtingen op het jaareinde en
    desgewenst de kwartaalbalans en TTM-omzet (+10%) die Evidence op de peildatum zet."""
    bron = boekjaar()
    waarden = tuple(
        replace(v, waarde=D(posten[v.begrip])) if v.begrip in posten else v for v in bron.waarden
    )
    if contract is not None:
        waarden += (
            SnapshotGetal(
                "contractverplichtingen",
                None,
                EINDE,
                D(contract),
                "bedrag",
                {"bronnen": [{"bron": "esef", "oorsprong": "23718", "vindplaats": CONTRACTTAG}]},
            ),
        )
    if kwartaal:
        jaar = {v.begrip: v.waarde for v in waarden if v.datum == EINDE or v.periode}
        waarden += tuple(
            SnapshotGetal(begrip, None, P, jaar[begrip] * factor, "bedrag", {}, KWARTAAL)
            for begrip, factor in (
                *((b, D(1)) for b in sorted(BALANS)),
                ("netto_omzet", D("1.1")),
            )
        )
    return replace(bron, waarden=waarden)


def test_asml_trekt_kortlopende_contractverplichtingen_af_met_voorbehoud() -> None:
    basis = basislijn(_jaar(ASML, 16006300000))
    ratio = cast(Document, basis["werkkapitaalratio"])
    opening = cast(Document, basis["opening.werkkapitaal"])

    # 11.429,3 + 4.166,0 - max(3.521,8; 16.006,3) = -411,0 mln, -1,26% van 32.667,3 mln.
    assert (opening["waarde"], opening["regel"]) == (D(-411000000), CONTRACTREGEL)
    with localcontext() as context:
        context.prec = 34
        assert ratio["waarde"] == D(-411000000) / D(32667300000)
    assert round(cast(Decimal, ratio["waarde"]) * 100, 2) == D("-1.26")
    assert ratio["regel"] == f"({CONTRACTREGEL}) / netto_omzet"
    assert ratio["voorbehoud"] == OVERLAP


@pytest.mark.parametrize(
    ("contract", "werkkapitaal", "opening_regel"),
    [
        (None, 400, WERKKAPITAALREGEL),
        (40, 400, WERKKAPITAALREGEL),  # zit aantoonbaar in schulden aan leveranciers 100
        (100, 400, WERKKAPITAALREGEL),  # aftrek 100: de bestaande opening
        (140, 360, CONTRACTREGEL),  # aftrek 140
    ],
)
def test_aftrek_is_het_grootste_van_leveranciers_en_contractverplichtingen(
    contract: int | None, werkkapitaal: int, opening_regel: str
) -> None:
    posten = {
        "voorraden": 300,
        "handelsvorderingen": 200,
        "schulden_aan_leveranciers": 100,
        "netto_omzet": 1000,
    }
    basis = basislijn(_jaar(posten, contract))
    ratio = cast(Document, basis["werkkapitaalratio"])
    opening = cast(Document, basis["opening.werkkapitaal"])

    assert (opening["waarde"], opening["regel"]) == (D(werkkapitaal), opening_regel)
    assert ratio["waarde"] == D(werkkapitaal) / D(1000)
    if contract is None:
        # Zonder contractpost exact de oude regel, zonder voorbehoud.
        assert ratio == {
            "boekjaar": "2025",
            "regel": f"({WERKKAPITAALREGEL}) / netto_omzet",
            "waarde": D("0.4"),
        }
    else:
        assert ratio["regel"] == f"({CONTRACTREGEL}) / netto_omzet"
        assert ratio["voorbehoud"] == OVERLAP


def test_melding_zonder_kortlopend_bedrag_wordt_voorbehoud_bij_de_ratio() -> None:
    zonder = basislijn(_jaar(ASML))
    met = basislijn(replace(_jaar(ASML), contract_melding=CONTRACT_NOTICE))

    assert "voorbehoud" not in cast(Document, zonder["werkkapitaalratio"])
    assert cast(Document, met["werkkapitaalratio"])["voorbehoud"] == CONTRACT_NOTICE
    assert met["opening.werkkapitaal"] == zonder["opening.werkkapitaal"]


@pytest.mark.parametrize("contract", [16006300000, None])
def test_kwartaalopening_volgt_de_jaarverhouding_op_de_openingsomzet(contract: int | None) -> None:
    basis = basislijn(_jaar(ASML, contract, kwartaal=True))
    opening = cast(Document, basis["opening.werkkapitaal"])
    ratio = cast(Document, basis["werkkapitaalratio"])["waarde"]

    assert opening["regel"] == "werkkapitaalratio * opening.omzet"
    assert str(EINDE) in str(opening["voorbehoud"])
    assert (ALLEEN_PER_BOEKJAAR in str(opening["voorbehoud"])) == (contract is not None)
    with localcontext() as context:
        context.prec = 34
        assert opening["waarde"] == cast(Decimal, ratio) * (D(32667300000) * D("1.1"))


def test_kwartaalopening_met_onbruikbare_ratio_houdt_de_stand() -> None:
    zonder_omzet = {**ASML, "netto_omzet": 0}
    opening = cast(Document, basislijn(_jaar(zonder_omzet, kwartaal=True))["opening.werkkapitaal"])
    jaareinde = cast(Document, basislijn(_jaar(zonder_omzet))["opening.werkkapitaal"])

    assert (opening["regel"], opening["waarde"]) == (WERKKAPITAALREGEL, jaareinde["waarde"])
    assert "onbruikbaar" in str(opening["voorbehoud"])


@pytest.mark.parametrize("kwartaal", [False, True])
def test_basis_j1_vraagt_minder_werkkapitaal_en_niets_bij_vlakke_omzet(kwartaal: bool) -> None:
    def j1(contract: int | None, groei: str) -> Decimal:
        data = aannames()
        opening = cast(Document, data["opening"])
        opening.pop("werkkapitaal")
        opening.pop("omzet")
        for scenario in cast(list[Document], data["scenarios"]):
            for jaar in cast(list[Document], scenario["jaren"]):
                jaar.pop("werkkapitaalratio")
                jaar["omzetgroei"] = groei
        invoer, opgelost = los_op(data, _jaar(ASML, contract, kwartaal=kwartaal), PROFIEL)
        if kwartaal:
            bron = cast(Document, cast(Document, opgelost["herkomst"])["opening.werkkapitaal"])
            assert bron["oorsprong"] == "afgeleid" and bron["bron"] == "basislijn"
            assert bron["regel"] == "werkkapitaalratio * opening.omzet"
            assert bron["boekjaar"] == "2025"
        return bereken(invoer).scenarios[0].jaren[0].delta_werkkapitaal

    # Basis J1 bij 10% groei: -41,1 mln met en +1.207,35 mln zonder contractverplichtingen.
    assert j1(16006300000, "0.1") < 0 < j1(None, "0.1")
    assert j1(16006300000, "0") == pytest.approx(0, abs=D("1e-6"))


def test_automatische_boekjaaropening_houdt_datum_en_vindplaatsen_met_contractpost() -> None:
    data = aannames()
    cast(Document, data["opening"]).pop("werkkapitaal")

    invoer, opgelost = los_op(data, _jaar(ASML, 16006300000), PROFIEL)

    assert invoer.opening.werkkapitaal == D(-411000000)
    posten = cast(list[str], cast(Document, opgelost["openingsdatum"])["posten"])
    assert "opening.werkkapitaal" in posten
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.werkkapitaal"])
    assert herkomst["verwijzing"] == {"regel": CONTRACTREGEL, "datum": EINDE.isoformat()}
    bronnen = cast(list[Document], herkomst["bronnen"])
    assert {(b["bron"], b["vindplaats"]) for b in bronnen} == {
        ("document", "; ".join(["Kasstroomoverzicht p. 10"] * 3)),
        ("esef", CONTRACTTAG),
    }
