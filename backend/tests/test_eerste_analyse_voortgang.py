"""Schatting van de eerste analyse uit de mediaan van gemeten duren."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from aimm.application.eerste_analyse_contracts import (
    Duursoort,
    EersteAnalyseStap,
    Stapsoort,
    Verwachting,
)
from aimm.application.eerste_analyse_voortgang import medianen, verwachting

T0 = datetime(2026, 12, 3, 22, 0, tzinfo=UTC)
M = timedelta(minutes=1)


def lopend(soort: Stapsoort, begin: datetime = T0) -> tuple[EersteAnalyseStap, ...]:
    opdracht, effect = uuid4(), uuid4()
    gedaan = EersteAnalyseStap(opdracht, 1, effect, "snapshot", 1, begin, begin, "klaar")
    return gedaan, EersteAnalyseStap(opdracht, 2, effect, soort, 1, begin)


def test_mediaan_per_soort_geeft_analyse_en_advies_tot_langer() -> None:
    mediaan = medianen(
        {
            "aannames": (4 * M, 10 * M, 6 * M),
            "controle": (M, 3 * M, 2 * M),
            "bijstellen": (5 * M, 3 * M, 4 * M),
            "advies": (8 * M, 7 * M, 9 * M),
        }
    )
    assert mediaan == {"aannames": 6 * M, "controle": 2 * M, "bijstellen": 4 * M, "advies": 8 * M}
    # Lopende AI-beurt: haar mediaan plus de controle die nog volgt; advies daarna.
    assert verwachting(lopend("aannames"), mediaan, T0 + M) == Verwachting(
        T0 + 8 * M, T0 + 16 * M, None
    )
    assert verwachting(lopend("bijstellen"), mediaan, T0) == Verwachting(
        T0 + 6 * M, T0 + 14 * M, None
    )
    assert verwachting(lopend("controle"), mediaan, T0) == Verwachting(
        T0 + 2 * M, T0 + 10 * M, None
    )
    # Verstreken analysetijd vóór de grens van 1,5 maal: alleen de analysetijd vervalt.
    assert verwachting(lopend("controle"), mediaan, T0 + 3 * M) == Verwachting(
        None, T0 + 10 * M, None
    )
    # Boven 1,5 maal de mediaan van de lopende stap vervallen beide tijden.
    assert verwachting(lopend("controle"), mediaan, T0 + 3 * M + timedelta(seconds=1)) == (
        Verwachting(None, None, "langer")
    )
    # Zonder meting van een benodigde soort: geen schatting.
    zonder: dict[Duursoort, timedelta] = {k: v for k, v in mediaan.items() if k != "advies"}
    assert verwachting(lopend("aannames"), zonder, T0) == Verwachting(None, None, "geen_meting")
    assert verwachting((), mediaan, T0) == Verwachting(None, None, "geen_meting")
    # Tijdens het snapshot is er geen eigen meting, ook als alle andere medianen bekend zijn.
    snapshot = (EersteAnalyseStap(uuid4(), 1, uuid4(), "snapshot", 1, T0),)
    assert verwachting(snapshot, mediaan, T0) == Verwachting(None, None, "geen_meting")
