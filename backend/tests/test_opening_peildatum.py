"""Opening op de peildatum (spec 33): pure functies, Ahold-bedragen uit de spec.

Risico's: een opening die kas, schuld en werkkapitaal van verschillende datums mengt, een
onvolledige of ongeldige laatste kwartaalbalans die toch (of een eerder kwartaal) telt, een
afgewezen levering om een onleesbare kwartaalschuld, een terugval zonder voorbehoud, een
agentwaarde die wordt overschreven, schuld bij operationele leases uit de balans, omzet van
een ouder boekjaar en een nieuwe analyse die op de oude openingsdatum blijft staan.
"""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Context, Decimal, localcontext
from typing import cast
from uuid import uuid4

import pytest
from test_basislijn import boekjaar
from test_evidence_normalization import fundamentals_payload
from test_marktinvoer import EINDE, PROFIEL, P, aannames

from aimm.analytics.run_contracts import Document, Run, SnapshotGetal, SnapshotInvoer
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
from aimm.evidence.normalization import normalize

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
    # Een compleet eerder kwartaal en de Q4-sleutel van het boekjaareinde tellen nooit.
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


def test_onleesbare_kwartaalschuld_laat_de_levering_geldig() -> None:
    payload = fundamentals_payload(["2025-12-31"], ["2026-09-30"])
    payload["Financials"]["Balance_Sheet"]["quarterly"]["2026-09-30"]["shortLongTermDebtTotal"] = (
        "N/A"
    )
    schuld = [
        f
        for f in normalize("fundamentals", json.dumps(payload), "EUR").financials
        if f.concept == "bruto_schuld_totaal"
    ]
    assert [f.period_kind for f in schuld] == ["boekjaar"]  # de jaarsectie blijft bruikbaar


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
    data = _zonder_opening(aannames())
    cast(Document, data["opening"])["omzet"] = {"snapshot": "netto_omzet", "periode": "2024"}
    invoer, _ = los_op(data, snapshot, PROFIEL)
    assert invoer.opening.omzet == D(92352000000)  # boekjaar 2025, niet 2024


@pytest.mark.parametrize("leases", ["financiering", "operationeel"])
def test_nieuwe_analyse_verwijst_naar_de_nieuwe_openingsdatum(leases: str) -> None:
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
    ouder = Run(
        uuid4(), uuid4(), oud.id, None, aanname, opgelost, {}, 12, "3.0", "", datetime.now(UTC)
    )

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
