"""Opening op de peildatum (spec 33): pure functies, Ahold-bedragen uit de spec.

Risico's: een opening die kas, schuld en werkkapitaal van verschillende datums mengt, een
onvolledige of ongeldige laatste kwartaalbalans die toch (of een eerder kwartaal) telt, een
afgewezen levering om een onleesbare kwartaalschuld, een terugval zonder voorbehoud, een
agentwaarde die wordt overschreven, schuld bij operationele leases uit de balans, omzet van
een ouder boekjaar en een nieuwe analyse die op de oude openingsdatum blijft staan.
"""

import json
import sys
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Context, Decimal, localcontext
from types import FrameType
from typing import cast
from uuid import UUID, uuid4

import pytest
from alembic.script import ScriptDirectory
from pydantic import TypeAdapter
from sqlalchemy import text
from test_basislijn import boekjaar
from test_eerste_analyse import Omgeving
from test_eerste_analyse import bron as proefsnapshot
from test_evidence_integration import FakeEodhd, _import
from test_evidence_normalization import fundamentals_payload
from test_marktinvoer import EINDE, PROFIEL, P, aannames
from test_marktinvoer import snapshot as markt_snapshot
from test_security_identity import AHOLD
from test_waarneming_integration import (
    _client,
    _record,
    _security,
    _upload,
    runtime,
)

from aimm.analytics._aannames_beeld import ttm_groei, ttm_omzet
from aimm.analytics._analysebronnen import _feit
from aimm.analytics.basislijn import openingsdatum
from aimm.analytics.overzicht import jaarbasis, multiples_op_koers, ttm_grondslag
from aimm.analytics.rapportinvoer import kasbasis
from aimm.analytics.run_contracts import Document, Json, Run, SnapshotGetal, SnapshotInvoer
from aimm.analytics.run_output import bereken_run
from aimm.analytics.runs import ev_posten_ontbreken, lees_document, los_op
from aimm.analytics.snapshotvariant import snapshotvariant
from aimm.application import use_cases
from aimm.application.bootstrap import VERPLICHTING, Runtime
from aimm.application.eerste_analyse_prompt import vraag as analyse_prompt
from aimm.application.use_cases import snapshot_invoer
from aimm.evidence.contracts import (
    CompletenessInput,
    FinancialObservation,
    FiscalPeriod,
    OpeningPost,
    ReportingPeriod,
    Selection,
    SnapshotSource,
    SnapshotValue,
    SourceValue,
)
from aimm.normalization.api import CONCEPTS, MARKET_KEYS
from aimm.normalization.completeness import (
    check_completeness,
    opening_balance,
    opening_values,
    snapshot_observations,
    ttm_values,
)
from aimm.normalization.mapping import normalize, quarter_balance_keys
from aimm.normalization.supplements import with_meaning
from aimm.report.schema import Bronnen

__all__ = ("runtime",)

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
    # De oudere Q4-sleutel van 31 december telt niet; een complete eerdere balans wel, met
    # melding, als de nieuwste onbruikbaar is (opening-op-nieuwste-bruikbare-kwartaalbalans).
    rijen = [_kwartaalrij("liquide_middelen", date(2025, 12, 31), D(1))]
    if geval != "laatste_onvolledig":
        rijen += [_kwartaalrij(c, VORIG_KWARTAAL, v * 2) for c, v in AHOLD_Q3.items()]
    if geval == "laatste_onvolledig":  # 30 september draagt alleen eigen vermogen
        rijen.append(_kwartaalrij("eigen_vermogen", KWARTAAL, D(15000000000)))
    else:
        rijen += [_kwartaalrij(c, KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    if geval == "leveranciersnul":
        rijen[-3] = _kwartaalrij("voorraden", KWARTAAL, D(0))

    waarden, uitspraken = opening_values((Y2025,), rijen, P, currency="EUR")
    status = check_completeness(
        CompletenessInput(
            uuid4(),
            P,
            (Y2025.period,),
            snapshot_observations(waarden),
            uitspraken,
            currency="EUR",
        ),
        VERPLICHTING,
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
        assert {v.notice for v in waarden} == {None}
        assert {(c.status, c.obligation) for c in op_peildatum.values()} == {("beschikbaar", "O")}
        return
    if geval == "leveranciersnul":  # de geweigerde nul slaat 30 september over
        assert {(v.concept, v.value, v.sources[0].on_date) for v in waarden} == {
            (c, v * 2, VORIG_KWARTAAL) for c, v in AHOLD_Q3.items()
        }
        assert {v.notice for v in waarden} == {
            "kwartaalbalans 2026-09-30 niet bruikbaar (voorraden: leveranciersnul zonder "
            "bevestiging); opening op 2026-06-30"
        }
        assert uitspraken == ()
        assert {c.status for c in op_peildatum.values()} == {"beschikbaar"}
        return
    assert waarden == ()
    assert {u.concept for u in uitspraken} == set(AHOLD_Q3)
    assert {(c.status, c.obligation) for c in op_peildatum.values()} == {("ontbrekend", "O")}
    reden = op_peildatum["liquide_middelen"].reasons[0]
    assert "2026-09-30 is niet bruikbaar" in reden and "liquide_middelen ontbreekt" in reden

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


def test_q4_sleutel_na_een_boekjaareinde_op_28_december_is_geen_kwartaalopening() -> None:
    """Boekjaareinde 28 december 2025 met de EODHD-sleutel 31 december 2025: die sleutel
    beschrijft het boekjaareinde, bij het maken en bij het lezen van een snapshot; een sleutel
    van 31 maart 2026 blijft de kwartaalopening."""
    q4, q1 = date(2025, 12, 31), date(2026, 3, 31)
    rijen = [_kwartaalrij(c, q4, v) for c, v in AHOLD_Q3.items()]
    waarden, uitspraken = opening_values((Y2025,), rijen, date(2026, 1, 5), currency="EUR")
    assert waarden == () and {u.concept for u in uitspraken} == set(AHOLD_Q3)
    rijen += [_kwartaalrij(c, q1, v) for c, v in AHOLD_Q3.items()]
    waarden, uitspraken = opening_values((Y2025,), rijen, P, currency="EUR")
    assert uitspraken == ()
    assert {(s.source, s.on_date) for v in waarden for s in v.sources} == {("eodhd", q1)}

    # Een bestaand snapshot met de Q4-sleutel op de peildatum valt terug op het boekjaareinde.
    def met_sleutel(sleutel: date) -> SnapshotInvoer:
        snapshot = kwartaalsnapshot()
        return replace(
            snapshot,
            waarden=tuple(
                replace(v, handelsdatum=sleutel) if v.handelsdatum == KWARTAAL else v
                for v in snapshot.waarden
            ),
        )

    invoer, opgelost = los_op(_zonder_opening(aannames()), met_sleutel(q4), PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["datum"] == EINDE.isoformat()
    assert cast(Document, opgelost["openingsdatum"])["soort"] == "boekjaareinde"
    assert (invoer.opening.cash, invoer.opening.bruto_schuld) == (D(3547000000), D(18403000000))
    assert str(q4) in invoer.beslissende_lacunes[0].tekst
    _, opgelost = los_op(_zonder_opening(aannames()), met_sleutel(q1), PROFIEL)
    assert opgelost["openingsdatum"] == {
        "datum": q1.isoformat(),
        "soort": "kwartaal",
        "posten": ["opening.cash", "opening.bruto_schuld"],
    }


@pytest.mark.parametrize("geval", ["alleen_totaal", "schuld_zonder_valuta", "schuld_na"])
def test_onbruikbare_laatste_kwartaalbalans_in_de_levering_slaat_over(geval: str) -> None:
    """R2-F1/F2: de nieuwste balanssleutel van de levering telt, ook zonder genormaliseerde post;
    een onbruikbare kwartaalschuld wijst de levering niet af. De jaarcijfers blijven. De
    opening valt dan op de complete balans van juni, of zonder die op het boekjaareinde."""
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
    waarden, uitspraken = opening_values((jaar,), bron, P, quarter_balance_keys(tekst), "EUR")
    if geval == "schuld_zonder_valuta":  # geen bruikbare kwartaalbalans: het boekjaareinde
        assert waarden == ()
        assert {u.concept for u in uitspraken} == set(AHOLD_Q3)
        assert all("2026-09-30 is niet bruikbaar" in u.reason for u in uitspraken)
        return
    assert uitspraken == () and {v.concept for v in waarden} >= set(AHOLD_Q3)
    assert {s.on_date for v in waarden for s in v.sources} == {VORIG_KWARTAAL}
    assert all(
        v.notice is not None
        and v.notice.startswith("kwartaalbalans 2026-09-30 niet bruikbaar")
        and v.notice.endswith("opening op 2026-06-30")
        for v in waarden
    )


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
    # Het werkkapitaal volgt de jaarratio op de openingsomzet, niet de kwartaalstand.
    with localcontext(Context(prec=34)):
        assert invoer.opening.werkkapitaal == D(-1457) / D(92352) * invoer.opening.omzet
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.werkkapitaal"])
    assert herkomst["regel"] == "werkkapitaalratio * opening.omzet"
    assert herkomst["oorsprong"] == "afgeleid" and herkomst["bron"] == "basislijn"
    assert opgelost["openingsdatum"] == {
        "datum": KWARTAAL.isoformat(),
        "soort": "kwartaal",
        "posten": ["opening.cash", "opening.bruto_schuld"],
    }
    assert not any("kwartaalopening" in v.tekst for v in invoer.beslissende_lacunes)
    basis = cast(Document, opgelost["basislijn"])
    # AF-08: rentevoeten en werkkapitaalratio blijven op het boekjaar, niet op de kwartaalschuld.
    with localcontext(Context(prec=34)):
        assert cast(Document, basis["schuldrentevoet"])["waarde"] == D(815) / D(18403)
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
    """Een weggelaten omzet is de jaaromzet met haar herkomst; een agentgetal of geldige
    verwijzing blijft staan; `null`, nul, negatief of een ontbrekende verwijzing is een fout."""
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
    cast(Document, data["opening"]).pop("omzet")
    invoer, opgelost = los_op(data, snapshot, PROFIEL)
    assert invoer.opening.omzet == D(92352000000)  # netto_omzet boekjaar 2025
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.omzet"])
    assert cast(Document, cast(Document, herkomst["verwijzing"])["periode"])["label"] == "2025"

    cast(Document, data["opening"])["omzet"] = {"waarde": "89354000000", "reden": "Eigen omzet"}
    invoer, opgelost = los_op(data, snapshot, PROFIEL)
    assert invoer.opening.omzet == D(89354000000)
    assert cast(Document, opgelost["herkomst"])["opening.omzet"] == {"reden": "Eigen omzet"}
    assert "opening.omzet mist een bron" in str(opgelost["geen_oordeel"])

    verwijzing: Json = {"snapshot": "netto_omzet", "periode": "2024"}
    cast(Document, data["opening"])["omzet"] = {"waarde": verwijzing, "reden": "ESEF 2024"}
    invoer, opgelost = los_op(data, snapshot, PROFIEL)
    assert invoer.opening.omzet == D(89354000000)
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.omzet"])
    assert (herkomst["verwijzing"], herkomst["reden"]) == (verwijzing, "ESEF 2024")

    ongeldige: list[tuple[Json, str]] = [
        ({"snapshot": "netto_omzet", "periode": "2026"}, r"opening\.omzet: .*2026.* ontbreekt"),
        ({"waarde": None, "reden": "Leeg"}, r"opening\.omzet vereist een eindig getal"),
        ({"waarde": "0", "reden": "Nul"}, r"opening\.omzet moet positief zijn"),
        ({"waarde": "-5", "reden": "Negatief"}, r"opening\.omzet moet positief zijn"),
    ]
    for ongeldig, fout in ongeldige:
        cast(Document, data["opening"])["omzet"] = ongeldig
        with pytest.raises(ValueError, match=fout):
            los_op(data, snapshot, PROFIEL)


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
    invoer, opgelost = los_op(variant, nieuw, ouder)
    assert invoer.opening.cash == D(3559000000)
    posten = ["opening.cash", "opening.bruto_schuld"]
    if leases == "operationeel":  # zonder basislijn blijft de kwartaalstand
        assert invoer.opening.werkkapitaal == D(-1049000000)
        posten.append("opening.werkkapitaal")
    else:
        basis = cast(Document, cast(Document, opgelost["basislijn"])["opening.werkkapitaal"])
        assert invoer.opening.werkkapitaal == basis["waarde"]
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
    invoer, opgelost = los_op(variant, jaar, ouder)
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


_STROMEN = {
    "netto_omzet": ("Income_Statement", "totalRevenue", D(471098000000)),
    "bedrijfsresultaat_ifrs": ("Income_Statement", "operatingIncome", D(156976000000)),
    "afschrijvingen_amortisatie": (
        "Income_Statement",
        "depreciationAndAmortization",
        D(27995000000),
    ),
    "capex_totaal": ("Cash_Flow", "capitalExpenditures", D(40000000000)),
    "aandelengebaseerde_beloning": ("Cash_Flow", "stockBasedCompensation", D(25000000000)),
}


def _ttm_levering(geval: str) -> tuple[str, FiscalPeriod]:
    dagen = [
        "2025-03-31",
        "2025-06-30",
        "2025-09-30",
        "2025-12-31",
        "2026-03-31",
        "2026-06-30",
        "2026-09-30",
    ]
    boekjaar = FiscalPeriod("boekjaar", "2025", date(2025, 1, 1), date(2025, 12, 31), "EODHD:proef")
    if geval == "52-weken":
        dagen.insert(0, "2024-12-31")
        boekjaar = FiscalPeriod("boekjaar", "2025", date(2024, 12, 30), date(2025, 12, 28), "ESEF")
    jaarsleutel = "2025-12-31"
    balans = {
        "cash": 56334000000,
        "shortLongTermDebtTotal": 141917000000,
        "inventory": 10,
        "netReceivables": 20,
        "accountsPayable": 30,
        "shortTermInvestments": "N/A" if geval == "beleggingen" else 208764000000,
    }
    payload = fundamentals_payload([jaarsleutel], dagen)
    financials = payload["Financials"]
    for velden in financials.values():
        for soort in ["quarterly", "yearly"]:
            for rij in velden[soort].values():
                rij["currency_symbol"] = "USD"
    financials["Balance_Sheet"]["quarterly"][str(KWARTAAL)].update(balans)
    begin = date(2025, 1, 1)
    for dag in dagen:
        periode = (
            {}
            if geval in ("ttm", "52-weken", "afwijking")
            else {"periodStart": str(begin), "periodEnd": dag}
        )
        for sectie, veld, ttm in _STROMEN.values():
            rij = financials[sectie]["quarterly"][dag]
            rij.update(periode)
            rij[veld] = str(ttm * (D(".4") if dag == str(KWARTAAL) else D(".2")))
        begin = date.fromisoformat(dag) + timedelta(days=1)
    for sectie, veld, ttm in _STROMEN.values():
        financials[sectie]["yearly"][jaarsleutel][veld] = str(ttm * D(".8"))
    inkomen = financials["Income_Statement"]
    if geval == "overlap":
        inkomen["quarterly"]["2026-09-30"]["periodStart"] = "2026-01-01"
    elif geval == "rij":
        inkomen["quarterly"]["2026-07-26"] = inkomen["quarterly"].pop("2026-06-30")
    elif geval == "afwijking":
        inkomen["yearly"][jaarsleutel]["totalRevenue"] = "400000000000"
    elif geval == "afschrijvingen":
        inkomen["quarterly"]["2026-09-30"].pop("depreciationAndAmortization")

    jaarbalans = financials["Balance_Sheet"]["yearly"][jaarsleutel]
    jaarbalans.update(
        totalAssets="1200000000000",
        cash="80000000000",
        shortLongTermDebtTotal="100000000000",
        shortTermInvestments="170000000000",
    )
    inkomen["yearly"][jaarsleutel]["netIncome"] = "80000000000"
    payload["outstandingShares"]["annual"]["0"]["shares"] = 12000000000
    payload["outstandingShares"]["quarterly"][str(len(dagen) - 1)]["shares"] = 12368000000
    return json.dumps(payload), boekjaar


def test_herschaalde_ebit_en_afschrijvingen_in_de_bronnoten() -> None:
    levering, jaar = _ttm_levering("ttm")
    feiten = normalize("fundamentals", levering, "USD").financials
    bronnen = tuple(SourceValue("eodhd", "L1", f) for f in feiten)
    opening, _ = opening_values((jaar,), bronnen, P, quarter_balance_keys(levering), "USD")
    begrippen = ("bedrijfsresultaat_ifrs", "afschrijvingen_amortisatie")
    jaarwaarden = tuple(
        replace(_jaaromzet(jaar, str(_STROMEN[k][2] * D(".88"))), concept=k) for k in begrippen
    )
    waarden, _ = ttm_values((jaar,), bronnen, P, opening, "USD", year_values=jaarwaarden)
    noten = Bronnen()
    for begrip in begrippen:
        waarde = next(w for w in waarden if w.concept == begrip and w.on_date == P)
        assert waarde.value == _STROMEN[begrip][2] * D("1.1")
        assert waarde.origin == "afgeleid" and len(waarde.sources) == 6
        (nummer,) = noten.feit(_feit(waarde))
        noot = noten.rijen[nummer - 1]
        assert noot["soort"] == "berekening"
        assert all(t in noot["title"] for t in ("factor 1.1", "ESEF", "EODHD", str(waarde.value)))


def _ttm_snapshot(env: Omgeving, geval: str) -> SnapshotInvoer:
    levering, boekjaar = _ttm_levering(geval)
    feiten = normalize("fundamentals", levering, "USD").financials
    bronnen = tuple(SourceValue("eodhd", "L1", f) for f in feiten)
    opening, _ = opening_values((boekjaar,), bronnen, P, quarter_balance_keys(levering), "USD")
    ttm, missing = ttm_values((boekjaar,), bronnen, P, opening, "USD")

    jaarstanden = {
        "bruto_schuld_totaal": 100000000000,
        "liquide_middelen": 80000000000,
        "kortlopende_beleggingen": 170000000000,
        "minderheidsbelangen": 3400000000,
        "aandelen_uitstaand": 12000000000,
        "nettowinst_gewone_aandeelhouders": 80000000000,
    }
    jaarstromen = {begrip: bedrag * D(".8") for begrip, (_, _, bedrag) in _STROMEN.items()}
    snapshot = env.snapshot
    jaarwaarden = tuple(
        SnapshotValue(
            begrip,
            boekjaar.period
            if begrip in jaarstromen or begrip == "nettowinst_gewone_aandeelhouders"
            else None,
            None
            if begrip in jaarstromen or begrip == "nettowinst_gewone_aandeelhouders"
            else boekjaar.end,
            D(bedrag),
            "aantal" if begrip == "aandelen_uitstaand" else "bedrag",
            None if begrip == "aandelen_uitstaand" else "USD",
            "bevestigd",
            (SnapshotSource("document", "J1", "Jaarverslag 2025, p. 10", D(bedrag)),),
            True,
        )
        for begrip, bedrag in (jaarstanden | jaarstromen).items()
    )
    markt = tuple(
        replace(v, value=D("284.55"), currency="USD")
        if v.concept == "slotkoers"
        else replace(v, value=D(12368000000))
        if v.concept == "aandelen_uitstaand"
        else v
        for v in proefsnapshot().values
        if v.concept not in ("netto_omzet", "bruto_schuld_totaal")
    )
    waarden = (*jaarwaarden, *opening, *ttm, *markt)
    volledigheid = check_completeness(
        CompletenessInput(
            snapshot.company_id,
            P,
            (boekjaar.period,),
            snapshot_observations(waarden),
            missing,
            "USD",
        ),
        VERPLICHTING,
        extra_on_date=(*_STROMEN, "kortlopende_beleggingen"),
    )
    env.snapshot = replace(snapshot, values=waarden, completeness=volledigheid)
    env.dossier.evidence.snapshot.return_value = env.snapshot
    env.dossier.evidence.snapshots.return_value = (env.snapshot,)
    return snapshot_invoer(env.dossier, env.snapshot)


def _toets_ev_posten(env: Omgeving, run: Run, *, beleggingen_op_kwartaal: bool) -> None:
    """AF-04: kortlopende beleggingen op de kwartaalopening, anders het boekjaareinde met
    voorbehoud; minderheidsbelangen op het boekjaareinde."""
    assert env.dossier.analytics.herhaal(run.id) == ()
    waarden = cast(Document, run.opgeloste_invoer["waarden"])
    bron = cast(Document, run.opgeloste_invoer["herkomst"])["ev_posten.kortlopende_beleggingen"]
    assert waarden["ev_posten"] == {
        "kortlopende_beleggingen": D(208764000000 if beleggingen_op_kwartaal else 170000000000),
        "minderheidsbelangen": D(3400000000),
    }
    assert ("voorbehoud" in cast(Document, bron)) != beleggingen_op_kwartaal


@pytest.mark.parametrize(
    "geval",
    [
        "ttm",
        "52-weken",
        "overlap",
        "rij",
        "afwijking",
        "afschrijvingen",
        "beleggingen",
    ],
)
def test_ttm_van_levering_tot_opgeslagen_analyse(geval: str) -> None:  # noqa: PLR0915
    env = Omgeving()
    bron = _ttm_snapshot(env, geval)
    # AF-04: zonder ev_posten (geval ttm) of met een agentverwijzing naar het boekjaareinde
    # vult AIMM dezelfde EV-posten.
    data = {
        **aannames(),
        "p0": {"snapshot": "slotkoers", "datum": str(P)},
        **({} if geval == "ttm" else {"ev_posten": {
            begrip: {"snapshot": begrip, "datum": "2025-12-31"}
            for begrip in ("kortlopende_beleggingen", "minderheidsbelangen")
        }}),
    }  # fmt: skip
    opening = cast(Document, data["opening"])
    opening.pop("omzet")
    opening["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": str(P)}
    scenario = cast(list[Document], data["scenarios"])[0]
    if geval == "ttm":
        cast(list[Document], scenario["jaren"])[0].pop("sbc_ratio")
    run = env.dossier.analytics.maak(env.effect, bron, data, None).run
    _toets_ev_posten(env, run, beleggingen_op_kwartaal=geval != "beleggingen")
    opgelost = cast(Document, run.opgeloste_invoer["waarden"])
    herkomst = cast(Document, cast(Document, run.opgeloste_invoer["herkomst"])["opening.omzet"])
    basis = cast(Document, run.opgeloste_invoer["basislijn"])
    multiples = cast(Document, cast(Document, run.uitvoer["historie"])["bij_p0"])
    ev = cast(Document, multiples["ev_ebitda"])
    # AF-12: K/W op boekjaarwinst met peildatumaandelen, en dat noemt de grondslag.
    kw = cast(Document, multiples["kw"])
    assert (kw["waarde"], kw["periode"], kw["aandelen_datum"]) == (
        D("284.55") * D("12.368") / D(80), {"kind": "boekjaar", "label": "2025"}, str(P)
    )  # fmt: skip
    assert cast(Document, run.opgeloste_invoer["openingsdatum"])["datum"] == str(KWARTAAL)

    ttm_omzet = geval in ("ttm", "52-weken", "afschrijvingen", "beleggingen")
    assert cast(Document, opgelost["opening"])["omzet"] == (
        D(471098000000) if ttm_omzet else D(376878400000)
    )
    periode = cast(Document, herkomst["periode"])
    if ttm_omzet:
        assert periode == {"kind": "ttm", "end": str(KWARTAAL)}
        bronnen = cast(list[Document], herkomst["bronnen"])
        assert herkomst["oorsprong"] == "afgeleid" and "TTM" in str(herkomst["regel"])
        assert len({b["vindplaats"] for b in bronnen}) == 4
        assert [b["bron"] for b in bronnen] == ["eodhd"] * 4
    else:
        assert periode["label"] == "2025"
        reden = {
            "overlap": "begindatums",
            "rij": "ontbreken",
            "afwijking": "0,5%",
        }[geval]
        assert reden in str(herkomst["voorbehoud"])

    beleggingen = bron.zoek("kortlopende_beleggingen", datum=str(P))
    if geval == "beleggingen":
        assert beleggingen == []
    else:
        assert len(beleggingen) == 1 and beleggingen[0].waarde == D(208764000000)
        assert beleggingen[0].handelsdatum == KWARTAAL
    if geval in ("ttm", "52-weken", "afwijking"):
        assert ev["waarde"] == pytest.approx(D("18.379"), abs=D(".001"))
        assert (ev["periode"], ev["aandelen_datum"]) == (
            {"kind": "ttm", "end": str(KWARTAAL)},
            str(P),
        )
    else:
        # TTM-terugval: boekjaaraandelen, boekjaarbalans en boekjaar-EBITDA.
        assert (ev["periode"], ev["aandelen_datum"]) == (
            {"kind": "boekjaar", "label": "2025"}, "2025-12-31"
        )  # fmt: skip
        assert ev["waarde"] == pytest.approx(
            (D("284.55") * D(12) + 100 - 80 - 170 + D("3.4")) / (D("184.971") * D(".8"))
        )

    if geval == "ttm":
        pad = f"scenarios[{scenario['rol']}].jaren[1].sbc_ratio"
        sbc = cast(Document, cast(Document, run.opgeloste_invoer["herkomst"])[pad])
        assert sbc["reden"] == (
            f"volgt de basislijn: aandelengebaseerde_beloning / netto_omzet, TTM tot {KWARTAAL}"
        )
        vraag = analyse_prompt(env.snapshot, PROFIEL, (), {}, bron)
        context = lees_document(vraag.rsplit("\n", 1)[1])
        kolom = cast(Document, context[f"twaalf maanden t/m {KWARTAAL}"])
        assert D(str(cast(Document, kolom["netto_omzet"])["waarde"])) == D(471098000000)
        assert (
            D(str(cast(Document, kolom["capex_totaal"])["omzetratio"]))
            == (cast(Document, basis["capexratio"])["waarde"])
        )
        assert (
            D(str(cast(Document, kolom["aandelengebaseerde_beloning"])["omzetratio"]))
            == (cast(Document, basis["sbc_ratio"])["waarde"])
        )
        assert len(cast(list[Json], context["boekjaarhistorie"])) == 1
    elif geval == "afschrijvingen":
        assert cast(Document, basis["afschrijvingsratio"])["waarde"] == pytest.approx(
            D(27995) / D(471098)
        )
        assert "periode" not in cast(Document, basis["afschrijvingsratio"])


@pytest.mark.parametrize(
    ("afwijking", "invoerperiode", "periode"),
    [
        (None, None, {"kind": "ttm", "end": str(KWARTAAL)}),
        ("Omzet uit jaarverslag boekjaar 2024", None, {"kind": "boekjaar", "label": "2024"}),
        ("Omzet twaalf maanden t/m 2026-06-30", None, {"kind": "ttm", "end": "2026-06-30"}),
        ("Vergelijking boekjaar 2023 en boekjaar 2024", None, None),
        (
            "Historie boekjaar 2023 en 2024",
            {"kind": "boekjaar", "label": "2024"},
            {"kind": "boekjaar", "label": "2024"},
        ),
    ],
)
def test_nieuwe_analyse_herkiest_automatische_omzet_en_behoudt_expliciete_omzet(
    afwijking: str | None,
    invoerperiode: Document | None,
    periode: Document | None,
) -> None:
    env = Omgeving()
    oud = _ttm_snapshot(env, "afwijking")
    data = aannames()
    opening = cast(Document, data["opening"])
    if afwijking is not None:
        aanname: Document = {"waarde": 90000000000, "reden": afwijking}
        if invoerperiode is not None:
            aanname["periode"] = invoerperiode
        opening["omzet"] = aanname
    else:
        opening.pop("omzet")
    opening["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": str(P)}
    data["p0"] = {"snapshot": "slotkoers", "datum": str(P)}
    ouder = env.dossier.analytics.maak(env.effect, oud, data, None).run
    nieuw = replace(_ttm_snapshot(env, "ttm"), id=uuid4())
    variant = env.dossier.analytics.nieuwe_analyse(env.effect, nieuw, ouder).run
    assert (
        env.dossier.analytics.herhaal(ouder.id) == env.dossier.analytics.herhaal(variant.id) == ()
    )
    bron = cast(Document, cast(Document, variant.opgeloste_invoer["herkomst"])["opening.omzet"])
    waarden = cast(Document, variant.opgeloste_invoer["waarden"])
    assert cast(Document, waarden["opening"])["omzet"] == (
        D(90000000000) if afwijking else D(471098000000)
    )
    assert bron.get("periode") == periode
    if afwijking is not None:
        ouderbron = cast(
            Document, cast(Document, ouder.opgeloste_invoer["herkomst"])["opening.omzet"]
        )
        assert ouderbron.get("periode") == periode


@pytest.mark.integration
@pytest.mark.parametrize("zonder_kas", [False, True])
def test_ttm_van_eodhd_tot_bewaard_snapshot_en_run(  # noqa: PLR0915 — één keten met nulmeting
    runtime: Runtime,
    capsys: pytest.CaptureFixture[str],
    zonder_kas: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    aandeel = replace(AHOLD, listings=(replace(AHOLD.listings[0], currency="USD"),))
    effect = _security(runtime, aandeel, ("eodhd", "VRZN.AS"))
    levering, _ = _ttm_levering("ttm")
    if zonder_kas:
        payload = json.loads(levering)
        del payload["Financials"]["Balance_Sheet"]["quarterly"][str(KWARTAAL)]["cash"]
        levering = json.dumps(payload)
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, levering.encode())
    fake.answers["eod"] = (200, b'[{"date":"2026-11-02","close":"284.55"}]')
    _import(runtime, fake, effect, "fundamentals")
    _import(runtime, fake, effect, "eod")
    client = _client(runtime)
    doc = _upload(client, effect, b"Balans 2025: minderheidsbelangen USD 3400000000.")
    exitstatus, _, fout = _record(
        runtime,
        capsys,
        effect,
        doc,
        "--valuta",
        "USD",
        concept="minderheidsbelangen",
        period="2025",
        value="3400000000",
    )
    assert exitstatus == 0, fout
    peil = date(2026, 11, 2)
    nu = datetime(2026, 11, 3, 12, tzinfo=UTC)
    overzicht = use_cases.confirmation(
        runtime.securities, runtime.evidence, effect, nu.replace(day=peil.day)
    ).overview
    selectie = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, peil, nu
    )
    with runtime.dossier() as dossier:
        security = dossier.securities.get_security(effect)
        basis = snapshot_invoer(dossier, selectie.freeze(), security)
        profiel = dossier.analytics.profiel()
    verzoeken = fake.urls.copy()
    data = aannames()
    data["p0"] = {"snapshot": "slotkoers", "datum": str(peil)}
    opening = cast(Document, data["opening"])
    opening.pop("omzet")
    opening["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": str(peil)}
    nul = Omgeving().dossier.analytics.maak(effect, basis, data, None, profiel=profiel).run
    _andere_marge(runtime, effect, nu, basis, monkeypatch)
    monkeypatch.setattr("aimm.normalization.api.CONCEPTS", {})
    monkeypatch.setattr("aimm.normalization.api.MARKET_KEYS", frozenset())
    monkeypatch.setattr("aimm.normalization.api.with_meaning", None)
    bron = use_cases.freeze_selection(runtime.evidence, selectie.company_id, selectie.id).snapshot
    if zonder_kas:
        _oud_snapshot_aanvullen(runtime, bron.id)
        assert (
            use_cases.freeze_selection(runtime.evidence, selectie.company_id, selectie.id).snapshot
            == bron
        )
    assert bron.analysis
    for listing in (None, uuid4()):
        vreemd = replace(bron, analysis=replace(bron.analysis, listing_id=listing))
        with runtime.dossier() as dossier, pytest.raises(ValueError, match="slotkoers"):
            use_cases.maak_run(dossier, security, vreemd, None, data)
    vorig = sys.getprofile()
    try:
        sys.setprofile(_alleen_snapshot)
        run = use_cases.analyse_run(
            runtime.dossier, data, effect_id=effect, snapshot_id=bron.id
        ).run
        with runtime.dossier() as dossier:
            gelezen = dossier.evidence.snapshot(bron.company_id, bron.id)
            assert snapshot_invoer(dossier, gelezen, security) == basis
    finally:
        sys.setprofile(vorig)
    assert bron.meaning == selectie.meaning
    assert run.opgeloste_invoer == nul.opgeloste_invoer
    assert run.uitvoer == nul.uitvoer
    assert run.geen_oordeel == nul.geen_oordeel
    assert fake.urls == verzoeken
    with runtime.dossier() as dossier:
        bewaard = dossier.analytics.toon(run.id)
        assert dossier.analytics.herhaal(run.id) == ()
        assert dossier.evidence.snapshot(bron.company_id, bron.id) == bron
        assert snapshot_invoer(dossier, bron, security) == basis
    assert bron.completeness.latest_quarter == overzicht.latest_quarter == KWARTAAL
    assert bron.meaning and overzicht.stale == bron.meaning.stale
    assert bool(overzicht.stale) == zonder_kas
    _controleer_ttm(bewaard, zonder_kas)


def _alleen_snapshot(frame: FrameType, event: str, arg: object) -> None:
    if event != "call":
        return
    module = frame.f_globals.get("__name__", "")
    naam = frame.f_code.co_qualname
    if (
        module.startswith(
            (
                "aimm.normalization",
                "aimm.ai.",
                "aimm.sources.adapters",
                "aimm.evidence.adapters.files",
                "httpx.",
                "subprocess",
            )
        )
        or (module == "socket" and naam == "create_connection")
        or (
            naam.startswith(("PostgresDeliveryPayloads.", "PostgresEvidenceStore."))
            and naam not in {"PostgresEvidenceStore.snapshot", "PostgresEvidenceStore.__init__"}
        )
    ):
        pytest.fail(f"Analyse buiten snapshot: {module}.{naam}")


def _oud_snapshot_aanvullen(runtime: Runtime, key: UUID) -> None:
    revision = ScriptDirectory("migrations").get_revision("0057")
    assert revision
    with runtime._sessions.begin() as session:
        session.execute(
            text("""
            UPDATE evidence.snapshots SET completeness=(completeness
            #- '{analysis,listing_id}' #- '{analysis,prices}') - 'year_end_closes'
            WHERE id=:id
        """),
            {"id": key},
        )
        session.execute(
            text("""
            UPDATE evidence.selections SET content=(content
            #- '{analysis,listing_id}' #- '{analysis,prices}') - 'year_end_closes'
            WHERE id=:id
        """),
            {"id": key},
        )
        revision.module.backfill(session)


def _andere_marge(
    runtime: Runtime,
    effect: UUID,
    nu: datetime,
    basis: SnapshotInvoer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("aimm.normalization.completeness.Q4_MARGE", timedelta(days=300))
    gewijzigd = use_cases.prepare_selection(
        runtime.securities, runtime.normalization, effect, basis.peildatum, nu
    )
    with runtime.dossier() as dossier:
        invoer = snapshot_invoer(
            dossier, gewijzigd.freeze(), dossier.securities.get_security(effect)
        )
    assert openingsdatum(invoer).soort == "boekjaareinde"
    assert openingsdatum(invoer).datum == basis.laatste_boekjaareinde
    assert ttm_grondslag(invoer) is None


def _controleer_ttm(bewaard: Run, zonder_kas: bool) -> None:
    herkomst = cast(Document, bewaard.opgeloste_invoer["herkomst"])
    assert "TTM =" in str(cast(Document, herkomst["opening.omzet"])["regel"])
    values = cast(Document, bewaard.opgeloste_invoer["waarden"])
    if zonder_kas:
        assert cast(Document, values["opening"])["omzet"] == D(471098000000) * D(".8")
        assert bewaard.geen_oordeel and "opening 2026-06-30 verouderd" in bewaard.geen_oordeel
        assert str(KWARTAAL) in bewaard.geen_oordeel
        return
    assert "verouderd" not in (bewaard.geen_oordeel or "")
    assert cast(Document, values["opening"])["omzet"] == D(471098000000)
    historie = cast(Document, bewaard.uitvoer["historie"])
    ev = cast(Document, cast(Document, historie["bij_p0"])["ev_ebitda"])
    assert ev["waarde"] == pytest.approx(D("18.379"), abs=D(".001"))
    assert ev["met_aanname"] is False
    assert ev["periode"] == {"kind": "ttm", "end": str(KWARTAAL)}


def test_ev_ebitda_verkoop_zonder_ev_post_noemt_de_ontbrekende_post() -> None:
    # AF-04: AIMM vult de EV-posten zelf; mist het snapshot er één, dan weigert de verkoop.
    bron = boekjaar()
    snapshot = replace(
        bron,
        waarden=(
            *bron.waarden,
            SnapshotGetal("kortlopende_beleggingen", None, EINDE, D(1), "bedrag", {}),
        ),
    )
    data = aannames()
    for scenario in cast(list[Document], data["scenarios"]):
        scenario["verkoopaanname"] = {"naam": "EV/EBITDA", "ev_ebitda": D(6)}
    with pytest.raises(ValueError, match=r"het snapshot mist minderheidsbelangen$"):
        los_op(data, snapshot, PROFIEL)


_DIVIDENDJAAR = ReportingPeriod("boekjaar", "2025", date(2024, 12, 30), EINDE)


_BRUTO = (
    "R1 ifrs-full:PaymentsToAcquireOrRedeemEntitysShares 2025"
    " - ifrs-full:ProceedsFromIssuingShares 2025"
)
_NETTO = "Financials.Cash_Flow.yearly.2025-12-28.salePurchaseOfStock"


@pytest.mark.parametrize(
    ("beschikbaar", "periode", "inkooppad", "bewijs", "reden"),
    [
        (date(2026, 11, 27), "FY2025", _BRUTO, True, None),
        (date(2026, 11, 27), "FY2025", "Herbenoemde kaspost", True, None),
        (date(2026, 11, 27), "FY2025", _NETTO, False, None),
        (P, "FY2025", _BRUTO, True, "uiterlijk op de koersdatum"),
        (None, "FY2025", _BRUTO, True, "uiterlijk op de koersdatum"),
        (date(2026, 3, 1), "TTM", _BRUTO, True, "jaarperiode"),
    ],
)
def test_jaaruitkering_krijgt_de_bewezen_beschikbaarheid_uit_het_snapshot(
    beschikbaar: date | None, periode: str, inkooppad: str, bewijs: bool, reden: str | None
) -> None:
    """AF-11: snapshot op T, P0 op T-1. De bewezen beschikbaarheid van betaald dividend
    vervangt agentdatum T, ook naast een ongedateerde jaarultimostand. Bruto inkoop krijgt
    die datum alleen van een bron die de bruto aankoop afzonderlijk tagt, nooit van een
    netto post; uitgifte nooit van die bron. De beurswaarde is P0 maal de aandelen bij P0
    (10 x 10), niet de jaarultimostand (9)."""

    def jaarwaarde(
        begrip: str, bedrag: str, dag: date | None, pad: str = "", **plaats: object
    ) -> SnapshotGetal:
        return use_cases._analysewaarde(
            SnapshotValue(
                begrip,
                cast(ReportingPeriod | None, plaats.get("periode")),
                cast(date | None, plaats.get("einde")),
                D(bedrag),
                "aantal" if begrip == "aandelen_uitstaand" else "bedrag",
                None if begrip == "aandelen_uitstaand" else "EUR",
                "bevestigd",
                (
                    SnapshotSource(
                        "esef",
                        "R1",
                        pad or begrip,
                        D(bedrag),
                        available_on=dag,
                        gross_buyback=D(60)
                        if bewijs and begrip == "inkoop_eigen_aandelen"
                        else None,
                    ),
                ),
                False,
            )
        )

    bron = markt_snapshot()
    bron = replace(
        bron,
        waarden=(
            *bron.waarden,
            jaarwaarde("betaald_dividend", "900", beschikbaar, periode=_DIVIDENDJAAR),
            jaarwaarde("aandelen_uitstaand", "9", None, einde=EINDE),
            jaarwaarde(
                "inkoop_eigen_aandelen", "50", beschikbaar, inkooppad, periode=_DIVIDENDJAAR
            ),
        ),
    )
    invoer = aannames()
    invoer.pop("markt")
    invoer["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    dividend: Document = {
        "bedrag": 100,
        "valuta": "EUR",
        "periode": periode,
        "grondslag": "gerealiseerd",
        "bron": "Jaarverslag 2025, p. 10",
        "peildatum": P.isoformat(),
    }
    inkoop = {**dividend, "bedrag": 60}
    uitgifte = {**dividend, "bedrag": 10}
    invoer["uitkeringen"] = {
        "waarde": {"dividend": dividend, "inkoop": inkoop, "uitgifte": uitgifte},
        "reden": "Proef",
    }
    rekeninvoer, opgelost = los_op(invoer, bron, PROFIEL)
    uitkering = cast(Document, bereken_run(rekeninvoer, opgelost)["uitkeringsrendement"])
    uitkomst = cast(Document, uitkering["dividend"])
    assert cast(Document, uitkering["beurswaarde"])["waarde"] == D(100)
    # Uitgifte krijgt nooit de datum van de bruto-inkoopbron.
    geleverd = cast(Document, uitkering["uitgifte"])
    assert geleverd["status"] == "niet van toepassing" and "peildatum" not in geleverd
    bruto = cast(Document, uitkering["inkoop"])
    if reden is None and bewijs:
        assert (bruto["status"], bruto["peildatum"]) == ("bruikbaar", "2026-11-27")
        assert bruto["waarde"] == D(".6")
        for veld, ander in (("bedrag", 61), ("valuta", "USD"), ("periode", "2024")):
            gewijzigd = deepcopy(invoer)
            posten = cast(Document, cast(Document, gewijzigd["uitkeringen"])["waarde"])
            cast(Document, posten["inkoop"])[veld] = ander
            resultaat = cast(
                Document, bereken_run(*los_op(gewijzigd, bron, PROFIEL))["uitkeringsrendement"]
            )
            onbewezen = cast(Document, resultaat["inkoop"])
            assert onbewezen["status"] == "niet van toepassing" and "peildatum" not in onbewezen
    else:
        assert bruto["status"] == "niet van toepassing"
        assert ("peildatum" in bruto) is (bewijs and beschikbaar == P)
    if reden is None:
        assert uitkomst["status"] == "bruikbaar" and uitkomst["waarde"] == D(10)
        assert uitkomst["peildatum"] == "2026-11-27"
    else:
        assert uitkomst["status"] == "niet van toepassing"
        assert reden in str(uitkomst["redenen"])


def _vorige_ttm_levering(
    jaar_2024: str,
) -> tuple[tuple[FiscalPeriod, ...], tuple[SourceValue, ...]]:
    """Elf EODHD-kwartalen t/m het openingskwartaal: 100 per kwartaal in 2024, 110 in 2025 en
    125 in 2026; boekjaar 2025 is 440, boekjaar 2024 `jaar_2024`."""
    kwartalen = [
        f"{j}-{md}" for j in (2024, 2025, 2026) for md in ("03-31", "06-30", "09-30", "12-31")
    ]
    payload = fundamentals_payload(["2024-12-31", "2025-12-31"], kwartalen[:-1])
    for velden in payload["Financials"].values():
        for soort in ("quarterly", "yearly"):
            for rij in velden[soort].values():
                rij["currency_symbol"] = "USD"
    omzet = payload["Financials"]["Income_Statement"]
    for dag in kwartalen[:-1]:
        omzet["quarterly"][dag]["totalRevenue"] = {"2024": "100", "2025": "110", "2026": "125"}[
            dag[:4]
        ]
    omzet["yearly"]["2024-12-31"]["totalRevenue"] = jaar_2024
    omzet["yearly"]["2025-12-31"]["totalRevenue"] = "440"
    feiten = normalize("fundamentals", json.dumps(payload), "USD").financials
    jaren = tuple(
        FiscalPeriod("boekjaar", str(j), date(j, 1, 1), date(j, 12, 31), "EODHD:proef")
        for j in (2024, 2025)
    )
    return jaren, tuple(SourceValue("eodhd", "L1", f) for f in feiten)


_KWARTAALKAS = SnapshotValue(
    "liquide_middelen", None, P, D(1), "bedrag", "USD", "bevestigd",
    (SnapshotSource("eodhd", "L1", "cash", D(1), KWARTAAL),), False,
)  # fmt: skip


@pytest.mark.parametrize(("jaar_2024", "vorige"), [("400", D(430)), ("500", None)])
def test_ttm_omzet_een_jaar_eerder_uit_dezelfde_kwartalen(
    jaar_2024: str, vorige: Decimal | None
) -> None:
    """Aannames in beeld: de vier kwartalen tot 2025-09-30 (100 + 3 x 110) naast de TTM op de
    peildatum (110 + 3 x 125); zonder sluitende jaarsom over 2024 geen eerdere TTM."""
    jaren, bronnen = _vorige_ttm_levering(jaar_2024)
    ttm, ontbrekend = ttm_values(jaren, bronnen, P, (_KWARTAALKAS,), "USD")
    omzet = {v.on_date: v.value for v in ttm if v.concept == "netto_omzet"}
    verwacht = {P: D(485)} | ({date(2025, 9, 30): vorige} if vorige is not None else {})
    assert omzet == verwacht
    assert "netto_omzet" not in {r.concept for r in ontbrekend}


def test_ttm_omzet_een_jaar_eerder_telt_niet_in_de_analyse() -> None:
    """Beschermde invariant: met de eerdere TTM-omzet leest de analyse hetzelfde snapshot."""
    env = Omgeving()
    zonder = _ttm_snapshot(env, "ttm")
    huidig = next(v for v in env.snapshot.values if v.concept == "netto_omzet" and v.on_date == P)
    vorig = replace(huidig, on_date=date(2025, 9, 30), value=D(400000000000))
    env.snapshot = replace(env.snapshot, values=(*env.snapshot.values, vorig))
    met = snapshot_invoer(env.dossier, env.snapshot)
    assert zonder.bron and met.bron
    context = replace(vorig, use="groeivergelijking")
    assert met == replace(zonder, bron=replace(zonder.bron, values=(*zonder.bron.values, context)))


def _jaaromzet(jaar: FiscalPeriod, bedrag: str, valuta: str = "USD") -> SnapshotValue:
    return SnapshotValue(
        "netto_omzet", jaar.period, None, D(bedrag), "bedrag", valuta, "bevestigd",
        (SnapshotSource("esef", "F1", "ifrs-full:Revenue", D(bedrag)),), False,
    )  # fmt: skip


@pytest.mark.parametrize(
    ("telt", "ttm", "vorige"),
    [
        ("484", D("533.5"), D(473)),  # 10% boven EODHD (440): factor 1,1 op beide TTM's
        ("441", D(485), D(430)),  # binnen 0,5%: de som van de kwartalen, zonder melding
        ("0", None, None),  # jaarwaarde nul
        ("-440", None, None),  # verschillende tekens van de jaarwaarden
    ],
)
def test_ttm_op_de_grondslag_van_het_boekjaar(
    telt: str, ttm: Decimal | None, vorige: Decimal | None
) -> None:
    """ttm-op-grondslag-boekjaar: de TTM-omzet (110 + 3 x 125) en die een jaar eerder volgen
    de ESEF-jaarwaarde 2025 naast de EODHD-jaarwaarde 440; zonder grond ontbreekt de TTM."""
    jaren, bronnen = _vorige_ttm_levering("400")
    gevonden, ontbrekend = ttm_values(
        jaren, bronnen, P, (_KWARTAALKAS,), "USD", year_values=(_jaaromzet(jaren[1], telt),)
    )
    omzet = {v.on_date: v for v in gevonden if v.concept == "netto_omzet"}
    if ttm is None:
        assert omzet == {}
        reden = next(r.reason for r in ontbrekend if r.concept == "netto_omzet")
        assert "zijn nul of verschillen in teken" in reden
        return
    assert {d: v.value for d, v in omzet.items()} == {P: ttm, date(2025, 9, 30): vorige}
    assert all(v.origin == "afgeleid" and v.formula for v in omzet.values())
    assert sum(s.value for s in omzet[P].sources[:4]) == D(485)
    assert ("factor" in str(omzet[P].formula)) == (telt == "484")
    if telt == "484":
        assert [s.value for s in omzet[P].sources[4:]] == [D(484), D(440)]
    melding = omzet[P].notice
    if telt == "441":
        assert melding is None
    else:
        assert melding is not None and all(t in melding for t in ("ESEF", "484", "440", "1.1000"))


def test_ttm_zonder_grond_bij_een_kwartaalsom_tegen_beide_jaarwaarden() -> None:
    """Een te herschalen TTM-kwartaalsom met een teken tegengesteld aan beide jaarwaarden:
    bedrijfsresultaat -110 per kwartaal in 2025 (jaar -440), 125 in 2026, dus TTM 265."""
    jaren, bronnen = _vorige_ttm_levering("400")
    ebit = tuple(
        replace(
            b,
            observation=replace(
                b.observation,
                concept="bedrijfsresultaat_ifrs",
                value=-b.observation.value
                if b.observation.provider_key.year == 2025
                else b.observation.value,
            ),
        )
        for b in bronnen
        if b.observation.concept == "netto_omzet"
    )
    jaar = replace(_jaaromzet(jaren[1], "-484"), concept="bedrijfsresultaat_ifrs")
    gevonden, ontbrekend = ttm_values(jaren, ebit, P, (_KWARTAALKAS,), "USD", year_values=(jaar,))
    assert "bedrijfsresultaat_ifrs" not in {v.concept for v in gevonden}
    reden = next(r.reason for r in ontbrekend if r.concept == "bedrijfsresultaat_ifrs")
    assert "kwartaalsom heeft een ander teken" in reden


@pytest.mark.parametrize("nieuwste", ["volledig", "zonder_kas"])
def test_ttm_volgt_de_nieuwste_bruikbare_kwartaalbalans(nieuwste: str) -> None:
    """Opening-op-nieuwste-bruikbare-kwartaalbalans: zonder kas op 30 september openen balans en
    TTM op 30 juni (vier kwartalen van 0,2), met melding; anders op 30 september zonder."""
    levering, boekjaar = _ttm_levering("ttm")
    if nieuwste == "zonder_kas":
        payload = json.loads(levering)
        del payload["Financials"]["Balance_Sheet"]["quarterly"][str(KWARTAAL)]["cash"]
        levering = json.dumps(payload)
    feiten = normalize("fundamentals", levering, "USD").financials
    bronnen = tuple(SourceValue("eodhd", "L1", f) for f in feiten)
    opening, _ = opening_values((boekjaar,), bronnen, P, quarter_balance_keys(levering), "USD")
    ttm, _ = ttm_values((boekjaar,), bronnen, P, opening, "USD")

    sleutel = VORIG_KWARTAAL if nieuwste == "zonder_kas" else KWARTAAL
    assert {s.on_date for v in opening for s in v.sources if s.source == "eodhd"} == {sleutel}
    meldingen = {v.notice for v in opening}
    if nieuwste == "volledig":
        assert meldingen == {None}
    else:
        assert meldingen == {
            "kwartaalbalans 2026-09-30 niet bruikbaar (liquide_middelen ontbreekt); "
            "opening op 2026-06-30"
        }
    omzet = next(v for v in ttm if v.concept == "netto_omzet" and v.on_date == P)
    assert omzet.sources[0].on_date == sleutel
    factor = D("0.8") if nieuwste == "zonder_kas" else D(1)
    assert omzet.value == _STROMEN["netto_omzet"][2] * factor


@pytest.mark.parametrize("geval", ["ttm", "afschrijvingen"])
def test_overzicht_waardeert_op_dezelfde_ttm_grondslag_als_de_run(geval: str) -> None:
    """Overzicht (spec 05): EV/EBIT en EV/EBITDA bij de slotkoers volgen de TTM-grondslag van
    de multiples bij P0 zodra de kwartalen aansluiten; anders het laatste boekjaar."""
    bron = _ttm_snapshot(Omgeving(), geval)
    grond = ttm_grondslag(bron)
    actueel = jaarbasis(bron.historie[-1], kasbasis(bron))
    waarden = {**actueel.waarden, **(grond[0] if grond else {})}
    if geval == "afschrijvingen":
        assert grond is None
        return
    assert grond is not None and grond[1] == {"kind": "ttm", "end": str(KWARTAAL)}
    waarden["aandelen_uitstaand"] = D(12368000000)
    maten = multiples_op_koers(D("284.55"), replace(actueel, waarden=waarden))
    # Dezelfde 18,379 als de run (test_ttm_van_levering_tot_opgeslagen_analyse).
    assert maten["ev_ebitda"].waarde == pytest.approx(D("18.379"), abs=D(".001"))
    assert maten["ev_ebit"].waarde == pytest.approx(
        maten["ev_ebitda"].waarde * (D(156976) + D(27995)) / D(156976)
    )


def _selectie(
    env: Omgeving, waarden: tuple[SnapshotValue, ...], posten: dict[str, OpeningPost]
) -> Selection:
    s = env.snapshot
    return with_meaning(
        Selection(s.id, s.company_id, P, s.catalog_version, s.recorded_at, waarden, s.completeness),
        CONCEPTS,
        MARKET_KEYS,
        opening_posts=posten,
    )


@pytest.mark.parametrize("geval", ["52-weken", "afschrijvingen", "afwijking", "beleggingen"])
def test_openingskeuze_bewaart_de_nulmeting(geval: str) -> None:
    env = Omgeving()
    _ttm_snapshot(env, geval)
    levering, jaar = _ttm_levering(geval)
    feiten = normalize("fundamentals", levering, "USD").financials
    post = "schulden_aan_leveranciers"
    bronnen = tuple(SourceValue("eodhd", "L1", f) for f in feiten if f.concept != post)
    jaarpost = replace(_jaaromzet(jaar, "30"), concept=post, period=None, on_date=jaar.end)
    opening, _, posten = opening_balance(
        (jaar,), bronnen, P, currency="USD", year_values=(jaarpost,)
    )
    waarden = tuple(v for v in env.snapshot.values if not (v.concept == post and v.on_date == P))
    waarden += (jaarpost, next(v for v in opening if v.concept == post))
    selectie = _selectie(env, waarden, posten)
    # Formaat 60 behield dezelfde catalogus en bewijsdoelen, zonder openingskeuze.
    assert selectie.meaning
    oud = snapshot_invoer(
        env.dossier, replace(selectie.freeze(), meaning=replace(selectie.meaning, opening=None))
    )
    adapter = TypeAdapter(Selection)
    vast = adapter.validate_json(adapter.dump_json(selectie)).freeze()
    nieuw = snapshot_invoer(env.dossier, vast)
    keuze = nieuw.openingskeuze
    assert keuze and keuze.end == KWARTAAL
    assert keuze.posts[post].source_date == jaar.end and keuze.posts[post].reason
    assert keuze.posts["liquide_middelen"].source_date == KWARTAAL
    assert keuze.posts["bruto_schuld_totaal"].source_date == KWARTAAL
    if geval == "afschrijvingen":
        stroom = keuze.flows["afschrijvingen_amortisatie"]
        assert stroom.ttm_on is None and stroom.annual == jaar.period and stroom.reason
    if geval == "beleggingen":
        beleggingen = keuze.posts["kortlopende_beleggingen"]
        assert beleggingen.on_date == beleggingen.source_date == jaar.end
        assert beleggingen.reason and ttm_grondslag(nieuw) is None
        # Ook met de jaarwaarde in het snapshot mag analyse die niet zelf kiezen.
        zonder = replace(
            keuze,
            posts={**keuze.posts, "kortlopende_beleggingen": OpeningPost(None, None, "ontbreekt")},
        )
        assert "kortlopende_beleggingen" in ev_posten_ontbreken(
            replace(nieuw, openingskeuze=zonder)
        )
    assert nieuw.waarden == oud.waarden
    assert nieuw.tekorten == oud.tekorten
    assert openingsdatum(nieuw).posten == openingsdatum(oud).posten
    data = _zonder_opening(aannames())
    data["p0"] = {"snapshot": "slotkoers", "datum": str(P)}
    cast(Document, data["opening"]).pop("omzet")
    nul, herhaald = (
        env.dossier.analytics.maak(env.effect, b, data, None).run for b in (oud, nieuw)
    )
    assert herhaald.opgeloste_invoer == nul.opgeloste_invoer
    assert herhaald.uitvoer == nul.uitvoer
    assert herhaald.geen_oordeel == nul.geen_oordeel


def test_groei_volgt_het_herijkte_omzetpaar() -> None:
    jaren, bronnen = _vorige_ttm_levering("400")
    jaar = _jaaromzet(jaren[-1], "484")
    ttm, _ = ttm_values(jaren, bronnen, P, (_KWARTAALKAS,), "USD", year_values=(jaar,))
    env = Omgeving()
    _ttm_snapshot(env, "ttm")
    waarden = tuple(v for v in env.snapshot.values if v.concept != "netto_omzet")
    _, _, posten = opening_balance(jaren, bronnen, P, currency="USD")
    vast = _selectie(env, (*waarden, jaar, *ttm), posten).freeze()
    assert vast.meaning and vast.meaning.opening
    assert vast.meaning.opening.revenue_pair == (P, date(2025, 9, 30))
    assert ttm_omzet(vast) == (D("533.5"), D(473))
    assert ttm_groei(*ttm_omzet(vast)) == (D("533.5") / D(473) - 1, None)
    invoer = snapshot_invoer(env.dossier, vast)
    assert [v.waarde for v in invoer.zoek("netto_omzet") if not v.periode] == [D("533.5")]


def test_kleinere_marge_opent_binnen_de_oude_q4_grens(monkeypatch: pytest.MonkeyPatch) -> None:
    env = Omgeving()
    sleutel = date(2025, 12, 31)
    rijen = [_kwartaalrij(c, sleutel, v) for c, v in AHOLD_Q3.items()]

    def invoer() -> SnapshotInvoer:
        opening, _, posten = opening_balance((Y2025,), rijen, P, currency="EUR")
        selectie = _selectie(env, (*env.snapshot.values, *opening), posten)
        return snapshot_invoer(env.dossier, selectie.freeze())

    assert openingsdatum(invoer()).datum == EINDE
    monkeypatch.setattr("aimm.normalization.completeness.Q4_MARGE", timedelta(days=2))
    start = openingsdatum(invoer())
    assert (start.soort, start.datum) == ("kwartaal", sleutel)
    assert {k: v.waarde for k, v in start.posten.items()} == AHOLD_Q3
