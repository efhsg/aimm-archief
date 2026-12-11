"""Werkkapitaalpost uit de jaarbalans: een werkkapitaalpost die per kwartaal nergens staat,
komt van het laatste boekjaareinde; kas en schuld blijven van het kwartaal.

Risico's: een opening die kas of schuld van een ander balansmoment neemt, een jaarwaarde die
een documentwaarde verdringt, en een analyse die zo'n opening niet als kwartaal herkent of de
herkomst van de jaarpost verzwijgt.
"""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import cast

from test_kwartaalopening_document import _documentstand
from test_marktinvoer import EINDE, PROFIEL, P, aannames
from test_opening_peildatum import (
    AHOLD_Q3,
    KWARTAAL,
    Y2025,
    _kwartaalrij,
    _zonder_opening,
    kwartaalsnapshot,
)

from aimm.analytics.basislijn import CONTRACTREGEL
from aimm.analytics.run_contracts import Document, SnapshotGetal
from aimm.analytics.runs import los_op
from aimm.evidence.completeness import opening_values
from aimm.evidence.contracts import SnapshotSource, SnapshotValue, SourceValue

D = Decimal
JAAR_LEVERANCIERS = D(9009000000)


def _jaarwaarde(concept: str, waarde: Decimal) -> SnapshotValue:
    """De snapshotwaarde die een opening op het boekjaareinde gebruikt (ESEF)."""
    bron = SnapshotSource("esef", "R1", f"ifrs-full:{concept}", waarde)
    return SnapshotValue(concept, None, EINDE, waarde, "bedrag", "EUR", "bevestigd", (bron,), False)


def _kwartaal_zonder(*ontbrekend: str) -> list[SourceValue]:
    return [_kwartaalrij(c, KWARTAAL, v) for c, v in AHOLD_Q3.items() if c not in ontbrekend]


JAAR = (
    _jaarwaarde("schulden_aan_leveranciers", JAAR_LEVERANCIERS),
    _jaarwaarde("liquide_middelen", D(3547000000)),
)


def test_ontbrekende_werkkapitaalpost_komt_uit_de_jaarbalans() -> None:
    rijen = _kwartaal_zonder("schulden_aan_leveranciers")
    waarden, uitspraken = opening_values((Y2025,), rijen, P, currency="EUR", year_values=JAAR)
    assert uitspraken == ()
    per_begrip = {v.concept: v for v in waarden}
    assert {c: v.value for c, v in per_begrip.items()} == {
        **AHOLD_Q3,
        "schulden_aan_leveranciers": JAAR_LEVERANCIERS,
    }
    assert {v.on_date for v in waarden} == {P}
    jaarpost = per_begrip.pop("schulden_aan_leveranciers")
    assert {s.on_date for s in jaarpost.sources} == {EINDE}
    # Kas en schuld (en de andere posten) blijven van het kwartaal.
    assert {s.on_date for v in per_begrip.values() for s in v.sources} == {KWARTAAL}

    # Een documentwaarde binnen 31 dagen gaat vóór de jaarwaarde.
    document = [_documentstand("schulden_aan_leveranciers", KWARTAAL, D(7))]
    waarden, _ = opening_values(
        (Y2025,), rijen, P, currency="EUR", manual=document, year_values=JAAR
    )
    leveranciers = next(v for v in waarden if v.concept == "schulden_aan_leveranciers")
    assert (leveranciers.value, leveranciers.sources[0].source) == (D(7), "document")


def test_zonder_kwartaalkas_of_jaarpost_opent_op_het_boekjaareinde() -> None:
    zonder_kas = _kwartaal_zonder("liquide_middelen", "schulden_aan_leveranciers")
    waarden, uitspraken = opening_values((Y2025,), zonder_kas, P, currency="EUR", year_values=JAAR)
    assert waarden == ()
    assert "liquide_middelen ontbreekt" in uitspraken[0].reason

    zonder_jaarpost = _kwartaal_zonder("schulden_aan_leveranciers")
    waarden, uitspraken = opening_values(
        (Y2025,), zonder_jaarpost, P, currency="EUR", year_values=JAAR[1:]
    )
    assert waarden == ()
    assert "schulden_aan_leveranciers ontbreekt" in uitspraken[0].reason


def test_analyse_opent_op_het_kwartaal_en_noemt_de_jaarpost() -> None:
    bron = kwartaalsnapshot()

    def naar_jaareinde(item: SnapshotGetal) -> SnapshotGetal:
        if item.begrip != "schulden_aan_leveranciers" or item.handelsdatum != KWARTAAL:
            return item
        return replace(item, waarde=JAAR_LEVERANCIERS, handelsdatum=EINDE)

    snapshot = replace(bron, waarden=tuple(naar_jaareinde(v) for v in bron.waarden))
    invoer, opgelost = los_op(_zonder_opening(aannames()), snapshot, PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["datum"] == KWARTAAL.isoformat()
    assert cast(Document, opgelost["openingsdatum"])["soort"] == "kwartaal"
    assert invoer.opening.cash == AHOLD_Q3["liquide_middelen"]
    assert invoer.opening.werkkapitaal == (
        AHOLD_Q3["voorraden"] + AHOLD_Q3["handelsvorderingen"] - JAAR_LEVERANCIERS
    )
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.werkkapitaal"])
    assert herkomst["voorbehoud"] == (
        f"schulden aan leveranciers per {EINDE:%d-%m-%Y} uit de jaarbalans; "
        "geen kwartaalwaarde bij EODHD of in het kwartaalbericht"
    )
    assert {b["datum"] for b in cast(list[Document], herkomst["bronnen"])} == {
        KWARTAAL.isoformat(),
        EINDE.isoformat(),
    }

    # Kas van een ander balansmoment: de analyse opent op het boekjaareinde.
    def kas_naar_jaareinde(item: SnapshotGetal) -> SnapshotGetal:
        if item.begrip == "liquide_middelen" and item.handelsdatum == KWARTAAL:
            return replace(item, handelsdatum=EINDE)
        return item

    gemengd = replace(snapshot, waarden=tuple(kas_naar_jaareinde(v) for v in snapshot.waarden))
    _, opgelost = los_op(_zonder_opening(aannames()), gemengd, PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["soort"] == "boekjaareinde"
    assert date.fromisoformat(str(cast(Document, opgelost["openingsdatum"])["datum"])) == EINDE


CONTRACTTAG = "ifrs-full:CurrentContractLiabilities"
CONTRACT = D(10000000000)  # boven de leveranciers van 9.009 mln op het boekjaareinde


def _contractpost() -> SnapshotGetal:
    bron: Document = {"bron": "esef", "oorsprong": "R1", "vindplaats": CONTRACTTAG}
    return SnapshotGetal(
        "contractverplichtingen", None, EINDE, CONTRACT, "bedrag", {"bronnen": [bron]}
    )


def test_contractaftrek_met_leveranciers_uit_de_jaarbalans() -> None:
    """Met leveranciers van het boekjaareinde telt de contractregel met de jaarposten; met
    leveranciers van het kwartaal volgt het werkkapitaal de basislijn zoals nu."""
    bron = kwartaalsnapshot()
    waarden = tuple(
        replace(v, waarde=JAAR_LEVERANCIERS, handelsdatum=EINDE)
        if v.begrip == "schulden_aan_leveranciers" and v.handelsdatum == KWARTAAL
        else v
        for v in bron.waarden
    )
    snapshot = replace(bron, waarden=(*waarden, _contractpost()))
    invoer, opgelost = los_op(_zonder_opening(aannames()), snapshot, PROFIEL)
    assert cast(Document, opgelost["openingsdatum"])["soort"] == "kwartaal"
    assert invoer.opening.werkkapitaal == (
        AHOLD_Q3["voorraden"] + AHOLD_Q3["handelsvorderingen"] - CONTRACT
    )
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.werkkapitaal"])
    assert cast(Document, herkomst["verwijzing"])["regel"] == CONTRACTREGEL
    assert herkomst["voorbehoud"] == (
        f"schulden aan leveranciers per {EINDE:%d-%m-%Y} uit de jaarbalans; "
        "geen kwartaalwaarde bij EODHD of in het kwartaalbericht"
    )
    datums = {(b["vindplaats"], b["datum"]) for b in cast(list[Document], herkomst["bronnen"])}
    assert (CONTRACTTAG, EINDE.isoformat()) in datums

    # Leveranciers van het kwartaal: de kwartaalopening volgt de basislijn, zonder voorbehoud.
    gewoon = replace(bron, waarden=(*bron.waarden, _contractpost()))
    invoer, opgelost = los_op(_zonder_opening(aannames()), gewoon, PROFIEL)
    basis = cast(Document, cast(Document, opgelost["basislijn"])["opening.werkkapitaal"])
    assert invoer.opening.werkkapitaal == basis["waarde"]
    herkomst = cast(Document, cast(Document, opgelost["herkomst"])["opening.werkkapitaal"])
    assert "voorbehoud" not in herkomst or "jaarbalans" not in str(herkomst["voorbehoud"])
