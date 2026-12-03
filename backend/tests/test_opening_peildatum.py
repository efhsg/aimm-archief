"""Opening op de peildatum (spec 33): pure functies, Ahold-bedragen uit de spec.

Risico's: een opening die kas, schuld en werkkapitaal van verschillende datums mengt, een
onvolledige of ongeldige laatste kwartaalbalans die toch (of een eerder kwartaal) telt, een
afgewezen levering om een onleesbare kwartaalschuld, een terugval zonder voorbehoud, een
agentwaarde die wordt overschreven, schuld bij operationele leases uit de balans, omzet van
een ouder boekjaar en een nieuwe analyse die op de oude openingsdatum blijft staan.
"""

import json
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Context, Decimal, localcontext
from typing import cast
from uuid import uuid4

import pytest
from test_basislijn import boekjaar
from test_evidence_normalization import fundamentals_payload
from test_marktinvoer import EINDE, PROFIEL, P, aannames

from aimm.analytics.run_contracts import Document, Json, Run, SnapshotGetal, SnapshotInvoer
from aimm.analytics.runs import los_op
from aimm.analytics.snapshotvariant import snapshotvariant
from aimm.evidence.completeness import (
    check_completeness,
    opening_values,
    snapshot_observations,
)
from aimm.evidence.contracts import (
    CompletenessInput,
    FinancialObservation,
    FiscalPeriod,
    SourceValue,
)
from aimm.evidence.normalization import normalize, quarter_balance_keys

D = Decimal
KWARTAAL = date(2026, 9, 30)
VORIG_KWARTAAL = date(2026, 6, 30)
# Balance_Sheet.quarterly.2026-09-30 van de Ahold-levering (spec 33, Beoordeelbare acceptatie).
AHOLD_Q3 = {
    "liquide_middelen": D(3559000000),
    "bruto_schuld_totaal": D(19747000000),
    "voorraden": D(4935000000),
    "handelsvorderingen": D(2659000000),
    "schulden_aan_leveranciers": D(8643000000),
}
Y2025 = FiscalPeriod("boekjaar", "2025", date(2024, 12, 30), EINDE, "ESEF")


def _kwartaalrij(concept: str, key: date, value: Decimal) -> SourceValue:
    return SourceValue(
        "eodhd",
        "L1",
        FinancialObservation(
            concept,
            "kwartaal",
            key,
            value,
            "bedrag",
            "EUR",
            f"Financials.Balance_Sheet.quarterly.{key}.{concept}",
        ),
    )


@pytest.mark.parametrize("geval", ["geldig", "leveranciersnul", "laatste_onvolledig"])
def test_bronregel_kwartaalbalans_of_terugval(geval: str) -> None:
    # Een compleet eerder kwartaal en de oudere Q4-sleutel van 31 december tellen niet.
    rijen = [_kwartaalrij(c, VORIG_KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    rijen.append(_kwartaalrij("liquide_middelen", date(2025, 12, 31), D(1)))
    if geval == "laatste_onvolledig":  # 30 september draagt alleen eigen vermogen
        rijen.append(_kwartaalrij("eigen_vermogen", KWARTAAL, D(15000000000)))
    else:
        rijen += [_kwartaalrij(c, KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    if geval == "leveranciersnul":
        rijen[-3] = _kwartaalrij("voorraden", KWARTAAL, D(0))

    waarden, uitspraken = opening_values((Y2025,), rijen, P)
    status = check_completeness(
        CompletenessInput(
            uuid4(), P, (Y2025.period,), snapshot_observations(waarden, {}), uitspraken
        )
    )
    op_peildatum = {
        c.concept: c for c in status.combinations if c.on_date == P and c.concept in AHOLD_Q3
    }

    if geval == "geldig":
        assert {v.concept: v.value for v in waarden} == AHOLD_Q3
        assert {v.on_date for v in waarden} == {P}
        assert all(v.origin == "bevestigd" and not v.document_confirmed for v in waarden)
        assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {("eodhd", KWARTAAL)}
        assert uitspraken == ()
        assert {(c.status, c.obligation) for c in op_peildatum.values()} == {("beschikbaar", "O")}
        return
    assert waarden == ()
    assert {u.concept for u in uitspraken} == set(AHOLD_Q3)
    assert {(c.status, c.obligation) for c in op_peildatum.values()} == {("ontbrekend", "O")}
    reden = op_peildatum["liquide_middelen"].reasons[0]
    assert "2026-09-30 is niet bruikbaar" in reden
    assert ("voorraden" if geval == "leveranciersnul" else "liquide_middelen ontbreekt") in reden

    # De analyse opent dan op het boekjaareinde, met één voorbehoud vooraan.
    snapshot = replace(boekjaar(), opening_reden=reden)
    invoer, opgelost = los_op(_zonder_opening(aannames()), snapshot, PROFIEL)
    assert (invoer.opening.cash, invoer.opening.bruto_schuld) == (D(3547000000), D(18403000000))
    assert invoer.opening.werkkapitaal == D(-1457000000)
    assert opgelost["openingsdatum"] == {
        "datum": EINDE.isoformat(),
        "soort": "boekjaareinde",
        "posten": ["opening.cash", "opening.bruto_schuld", "opening.werkkapitaal"],
    }
    eerste, *rest = invoer.beslissende_lacunes
    assert reden in eerste.tekst and f"per boekjaareinde {EINDE}" in eerste.tekst
    assert not any("kwartaalopening" in v.tekst for v in rest)

    # Ook met drie eigen agentwaarden één voorbehoud, zonder posten op het boekjaareinde.
    eigen = aannames()
    cast(Document, eigen["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": P.isoformat(),
    }
    invoer, opgelost = los_op(eigen, snapshot, PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["posten"] == []
    eerste, *rest = invoer.beslissende_lacunes
    assert reden in eerste.tekst and "eigen waarden" in eerste.tekst
    assert not any("kwartaalopening" in v.tekst for v in rest)

    # R2-F4: ook met de peildatum op het boekjaareinde precies één voorbehoud, met die reden.
    invoer, opgelost = los_op(eigen, replace(boekjaar(), peildatum=EINDE), PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["soort"] == "boekjaareinde"
    eerste, *rest = invoer.beslissende_lacunes
    assert "de peildatum is het boekjaareinde" in eerste.tekst
    assert not any("kwartaalopening" in v.tekst for v in rest)


def test_q4_sleutel_na_een_boekjaareinde_op_28_december_is_de_opening() -> None:
    """R3-F1: boekjaareinde 28 december 2025, peildatum 5 januari 2026, vijf geldige posten op
    de EODHD-sleutel 31 december 2025: die sleutel is de openingsdatum."""
    peildatum, q4 = date(2026, 1, 5), date(2025, 12, 31)
    rijen = [_kwartaalrij(c, q4, v) for c, v in AHOLD_Q3.items()]
    waarden, uitspraken = opening_values((Y2025,), rijen, peildatum)
    assert uitspraken == ()
    assert {v.concept: v.value for v in waarden} == AHOLD_Q3
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {("eodhd", q4)}
    # Een sleutel op het boekjaareinde zelf telt niet.
    eind = [_kwartaalrij(c, EINDE, v) for c, v in AHOLD_Q3.items()]
    assert opening_values((Y2025,), eind, peildatum)[0] == ()


@pytest.mark.parametrize("geval", ["alleen_totaal", "schuld_zonder_valuta", "schuld_na"])
def test_onbruikbare_laatste_kwartaalbalans_in_de_levering_valt_terug(geval: str) -> None:
    """R2-F1/F2: de nieuwste balanssleutel van de levering telt, ook zonder genormaliseerde post;
    een onbruikbare kwartaalschuld wijst de levering niet af. De jaarcijfers blijven."""
    payload = fundamentals_payload(["2025-12-31"], ["2026-06-30"])  # juni is compleet
    balans = payload["Financials"]["Balance_Sheet"]
    if geval == "alleen_totaal":
        balans["quarterly"]["2026-09-30"] = {"date": "2026-09-30", "totalAssets": "1000.00"}
    elif geval == "schuld_zonder_valuta":
        payload["Financials"]["Balance_Sheet"] = {
            "yearly": {},
            "quarterly": {"2026-09-30": {"date": "2026-09-30", "shortLongTermDebtTotal": 100}},
        }
    else:
        balans["quarterly"]["2026-09-30"] = dict(
            balans["quarterly"]["2026-06-30"], date="2026-09-30", shortLongTermDebtTotal="N/A"
        )
    tekst = json.dumps(payload)

    feiten = normalize("fundamentals", tekst, "EUR").financials
    assert ("netto_omzet", "boekjaar") in {(f.concept, f.period_kind) for f in feiten}
    assert not any(
        f.concept == "bruto_schuld_totaal" and f.provider_key == KWARTAAL for f in feiten
    )
    jaar = FiscalPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31), "ESEF")
    bron = [SourceValue("eodhd", "L1", f) for f in feiten]
    waarden, uitspraken = opening_values((jaar,), bron, P, quarter_balance_keys(tekst))
    assert waarden == ()
    assert {u.concept for u in uitspraken} == set(AHOLD_Q3)
    assert all("2026-09-30 is niet bruikbaar" in u.reason for u in uitspraken)


def _zonder_opening(data: Document) -> Document:
    opening = cast(Document, data["opening"])
    for veld in ("cash", "bruto_schuld", "werkkapitaal"):
        opening.pop(veld)
    opening["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": P.isoformat()}
    return data


def kwartaalsnapshot() -> SnapshotInvoer:
    """Het boekjaar 2025 plus de kwartaalbalans die Evidence op de peildatum zet."""
    bron = boekjaar()
    kwartaal = tuple(
        SnapshotGetal(
            begrip,
            None,
            P,
            waarde,
            "bedrag",
            {
                "eenheid": "bedrag",
                "valuta": "EUR",
                "oorsprong": "bevestigd",
                "bronnen": [
                    {
                        "bron": "eodhd",
                        "oorsprong": "L1",
                        "vindplaats": f"Financials.Balance_Sheet.quarterly.{KWARTAAL}.{begrip}",
                        "waarde": waarde,
                        "datum": KWARTAAL.isoformat(),
                    }
                ],
            },
            KWARTAAL,
        )
        for begrip, waarde in AHOLD_Q3.items()
    )
    return replace(bron, id=uuid4(), waarden=bron.waarden + kwartaal)


def test_opening_vult_weggelaten_posten_en_agentwaarde_wint() -> None:
    data = _zonder_opening(aannames())
    invoer, opgelost = los_op(data, kwartaalsnapshot(), PROFIEL)
    assert invoer.opening.cash == D(3559000000)
    assert invoer.opening.bruto_schuld == D(19747000000)
    assert invoer.opening.werkkapitaal == D(-1049000000)  # 4,935 + 2,659 - 8,643 mrd
    assert opgelost["openingsdatum"] == {
        "datum": KWARTAAL.isoformat(),
        "soort": "kwartaal",
        "posten": ["opening.cash", "opening.bruto_schuld", "opening.werkkapitaal"],
    }
    assert not any("kwartaalopening" in v.tekst for v in invoer.beslissende_lacunes)
    basis = cast(Document, opgelost["basislijn"])
    # Rentevoeten tegen de opening; de werkkapitaalratio blijft op het boekjaar.
    with localcontext(Context(prec=34)):
        assert cast(Document, basis["schuldrentevoet"])["waarde"] == D(815) / D(19747)
        assert cast(Document, basis["werkkapitaalratio"])["waarde"] == D(-1457) / D(92352)

    eigen = _zonder_opening(aannames())
    cast(Document, eigen["opening"])["cash"] = {"waarde": "7", "reden": "Eigen kas"}
    invoer, opgelost = los_op(eigen, kwartaalsnapshot(), PROFIEL)
    assert invoer.opening.cash == D(7)
    assert "opening.cash" not in cast(
        list[str], cast(Document, opgelost["openingsdatum"])["posten"]
    )

    cast(Document, eigen["methode"])["leases"] = "operationeel"
    with pytest.raises(ValueError, match=r"opening\.bruto_schuld vereist een aanname"):
        los_op(eigen, kwartaalsnapshot(), PROFIEL)


def test_opening_omzet_is_het_laatste_boekjaar() -> None:
    """R2-F5/F6: een verwijzing wordt eerst gevalideerd; daarna geldt de jaaromzet van het
    laatste boekjaar met haar herkomst, ook tegenover een ouder jaar of een agentgetal."""
    snapshot = kwartaalsnapshot()
    jaar_2024 = SnapshotGetal(
        "netto_omzet",
        {"kind": "boekjaar", "label": "2024", "start": "2024-01-01", "end": "2024-12-29"},
        None,
        D(89354000000),
        "bedrag",
        {"valuta": "EUR"},
    )
    snapshot = replace(snapshot, waarden=(*snapshot.waarden, jaar_2024))
    boekjaar_2025 = next(
        v.periode
        for v in snapshot.waarden
        if v.begrip == "netto_omzet"
        and v.periode
        and v.periode.get("kind") == "boekjaar"
        and v.periode.get("label") == "2025"
    )
    eerder: list[Document] = [
        {
            "waarde": {"snapshot": "netto_omzet", "periode": "2024"},
            "reden": "ESEF 2024, € 89,354 mrd",
        },
        # R4-F2: ander begrip in hetzelfde boekjaar; de reden van het bedrijfsresultaat vervalt.
        {
            "waarde": {"snapshot": "bedrijfsresultaat_ifrs", "periode": boekjaar_2025},
            "reden": "Bedrijfsresultaat 2025, € 3,542 mrd",
        },
        {"waarde": "89354000000", "reden": "Eigen omzet"},
    ]
    for omzet in eerder:
        data = _zonder_opening(aannames())
        cast(Document, data["opening"])["omzet"] = omzet
        invoer, opgelost = los_op(data, snapshot, PROFIEL)
        assert invoer.opening.omzet == D(92352000000)  # boekjaar 2025, niet 2024 of de agent
        herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.omzet"])
        verwijzing = cast(Document, herkomst["verwijzing"])
        assert cast(Document, verwijzing["periode"])["label"] == "2025"
        assert "reden" not in herkomst  # de bronreden van een andere waarneming vervalt

    # R4-F2: een verwijzing naar dezelfde netto-omzetwaarneming houdt haar reden.
    cast(Document, data["opening"])["omzet"] = {
        "waarde": {"snapshot": "netto_omzet", "periode": boekjaar_2025},
        "reden": "ESEF 2025, € 92,352 mrd",
    }
    invoer, opgelost = los_op(data, snapshot, PROFIEL)
    assert invoer.opening.omzet == D(92352000000)
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.omzet"])
    assert herkomst["reden"] == "ESEF 2025, € 92,352 mrd"

    # R3-F4: ongeldige invoer blijft een fout vóór opslag, ook met jaaromzet: een ontbrekende
    # periode (Ahold-ketenproef) en `null`, met of zonder reden.
    ongeldige: list[tuple[Json, str]] = [
        ({"snapshot": "netto_omzet", "periode": "2026"}, r"opening\.omzet: .*2026.* ontbreekt"),
        (None, r"opening\.omzet vereist een aanname met reden"),
        ({"waarde": None, "reden": "Leeg"}, r"opening\.omzet vereist een eindig getal"),
        # R4-F1: nul en negatief falen vóór de jaaromzet ze vervangt.
        ({"waarde": "0", "reden": "Nul"}, r"opening\.omzet moet positief zijn"),
        ({"waarde": "-5", "reden": "Negatief"}, r"opening\.omzet moet positief zijn"),
    ]
    for ongeldig, fout in ongeldige:
        cast(Document, data["opening"])["omzet"] = ongeldig
        with pytest.raises(ValueError, match=fout):
            los_op(data, snapshot, PROFIEL)

    # Zonder jaaromzet blijft het aannamespoor bruikbaar.
    zonder = replace(
        snapshot,
        waarden=tuple(
            v
            for v in snapshot.waarden
            if not (v.begrip == "netto_omzet" and v.periode and v.periode.get("label") == "2025")
        ),
    )
    cast(Document, data["opening"])["omzet"] = {"waarde": "89354000000", "reden": "Eigen omzet"}
    invoer, opgelost = los_op(data, zonder, PROFIEL)
    assert invoer.opening.omzet == D(89354000000)
    assert cast(Document, opgelost["herkomst"])["opening.omzet"] == {"reden": "Eigen omzet"}


def _ouder(leases: str) -> Run:
    """Een ouderrun op het boekjaareinde 2025 met verwijzingen voor kas, werkkapitaal en schuld."""
    oud = boekjaar()  # Zonder kwartaalbalans: de ouder opent op het boekjaareinde.
    aanname = _zonder_opening(aannames())
    cast(Document, aanname["methode"])["leases"] = leases
    opening = cast(Document, aanname["opening"])
    opening["cash"] = {"snapshot": "liquide_middelen", "datum": EINDE.isoformat()}
    opening["werkkapitaal"] = {"snapshot": "voorraden", "datum": EINDE.isoformat()}
    opening["bruto_schuld"] = {"snapshot": "bruto_schuld_totaal", "datum": EINDE.isoformat()}
    aanname["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    _, opgelost = los_op(aanname, oud, PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["datum"] == EINDE.isoformat()
    return Run(
        uuid4(), uuid4(), oud.id, None, aanname, opgelost, {}, 12, "3.0", "", datetime.now(UTC)
    )


@pytest.mark.parametrize("leases", ["financiering", "operationeel"])
def test_nieuwe_analyse_verwijst_naar_de_nieuwe_openingsdatum(leases: str) -> None:
    ouder = _ouder(leases)
    nieuw = kwartaalsnapshot()
    variant = snapshotvariant(ouder, nieuw)
    reden = f"Nieuwe analyse op snapshot {P}"
    naar_opening = {"waarde": {"snapshot": "openingsdatum"}, "reden": reden}
    opening = cast(Document, variant["opening"])
    assert opening["cash"] == opening["werkkapitaal"] == naar_opening
    invoer, opgelost = los_op(variant, nieuw, PROFIEL)
    assert (invoer.opening.cash, invoer.opening.werkkapitaal) == (D(3559000000), D(-1049000000))
    posten = ["opening.cash", "opening.bruto_schuld", "opening.werkkapitaal"]
    if leases == "operationeel":  # de schuld blijft de verwijzing van de ouder
        assert opening["bruto_schuld"] == {
            "snapshot": "bruto_schuld_totaal",
            "datum": EINDE.isoformat(),
        }
        assert invoer.opening.bruto_schuld == D(18403000000)
        posten.remove("opening.bruto_schuld")
    else:
        assert opening["bruto_schuld"] == naar_opening
        assert invoer.opening.bruto_schuld == D(19747000000)
    assert opgelost["openingsdatum"] == {
        "datum": KWARTAAL.isoformat(),
        "soort": "kwartaal",
        "posten": posten,
    }
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.cash"])
    assert herkomst["reden"] == reden


@pytest.mark.parametrize("leases", ["financiering", "operationeel"])
def test_nieuwe_analyse_bij_terugval_behoudt_geldige_werkkapitaalverwijzing(leases: str) -> None:
    ouder = _ouder(leases)
    # R3-F2/F3: het nieuwe snapshot valt terug op boekjaareinde 2026 zonder leveranciersschulden.
    # Het onberekenbare werkkapitaal behoudt de geldige voorradenverwijzing van 2025, met haar
    # herkomst en vermeld in het voorbehoud; bij operationele leases gaat de jaarschuld zonder
    # leases naar het nieuwe boekjaareinde.
    if leases == "operationeel":
        schuld: Document = {"snapshot": "bruto_schuld_zonder_leases", "datum": EINDE.isoformat()}
        aannames_ouder = deepcopy(ouder.aannames)
        cast(Document, aannames_ouder["opening"])["bruto_schuld"] = schuld
        ouder = replace(ouder, aannames=aannames_ouder)
    jaar = _boekjaar_2026()
    variant = snapshotvariant(ouder, jaar)
    reden = f"Nieuwe analyse op snapshot {P_2027}"
    opening = cast(Document, variant["opening"])
    voorraad = {"snapshot": "voorraden", "datum": EINDE.isoformat()}
    assert opening["werkkapitaal"] == voorraad
    invoer, opgelost = los_op(variant, jaar, PROFIEL)
    assert invoer.opening.werkkapitaal == D(4794000000)
    herkomst_wk = cast(Document, cast(Document, opgelost["herkomst"])["opening.werkkapitaal"])
    assert herkomst_wk["verwijzing"] == voorraad
    assert invoer.opening.cash == D(3600000000)
    eerste = invoer.beslissende_lacunes[0]
    assert "behoudt de verwijzing" in eerste.tekst and "voorraden" in eerste.tekst
    posten = ["opening.cash"]
    if leases == "operationeel":
        nieuw_schuld = {"snapshot": "bruto_schuld_zonder_leases", "datum": EINDE_2026.isoformat()}
        assert opening["bruto_schuld"] == {"waarde": nieuw_schuld, "reden": reden}
        assert invoer.opening.bruto_schuld == D(17000000000)
    else:
        assert opening["bruto_schuld"] == {"waarde": {"snapshot": "openingsdatum"}, "reden": reden}
        assert invoer.opening.bruto_schuld == D(19000000000)
        posten.append("opening.bruto_schuld")
    assert opgelost["openingsdatum"] == {
        "datum": EINDE_2026.isoformat(),
        "soort": "boekjaareinde",
        "posten": posten,
    }

    # Een ongeldige verwijzing houdt het bestaande foutpad.
    zonder = replace(
        jaar,
        waarden=tuple(
            v for v in jaar.waarden if not (v.begrip == "voorraden" and v.datum == EINDE)
        ),
    )
    with pytest.raises(ValueError, match=r"opening\.werkkapitaal: .*voorraden.* ontbreekt"):
        los_op(snapshotvariant(ouder, zonder), zonder, PROFIEL)


P_2027 = date(2027, 1, 15)
EINDE_2026 = date(2026, 12, 27)


def _boekjaar_2026() -> SnapshotInvoer:
    """Boekjaar 2025 plus boekjaareinde 2026 zonder leveranciersschulden en zonder
    kwartaalbalans; koers en aandelen op een peildatum in 2027."""
    bron = boekjaar()
    jaareinde = {
        "liquide_middelen": D(3600000000),
        "bruto_schuld_totaal": D(19000000000),
        "voorraden": D(5000000000),
        "handelsvorderingen": D(2700000000),
        "bruto_schuld_zonder_leases": D(17000000000),
    }
    nieuw = (
        *(
            SnapshotGetal(begrip, None, EINDE_2026, waarde, "bedrag", {"valuta": "EUR"})
            for begrip, waarde in jaareinde.items()
        ),
        SnapshotGetal(
            "bruto_schuld_zonder_leases", None, EINDE, D(16000000000), "bedrag", {"valuta": "EUR"}
        ),
    )
    verschoven = tuple(replace(v, datum=P_2027) if v.datum == P else v for v in bron.waarden)
    return replace(
        bron,
        id=uuid4(),
        peildatum=P_2027,
        laatste_boekjaareinde=EINDE_2026,
        waarden=verschoven + nieuw,
    )
