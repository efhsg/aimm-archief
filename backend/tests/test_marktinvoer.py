"""Herlevering, bronselectie en de invariant voor expliciete marktinvoer."""

from collections.abc import Callable
from copy import deepcopy
from dataclasses import replace
from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path
from typing import cast
from unittest.mock import Mock
from uuid import uuid4

import pytest

from aimm.analytics._run_input import los_op
from aimm.analytics.api import herlever_beta
from aimm.analytics.marktinvoer import markt_uit_snapshot
from aimm.analytics.run_contracts import Beslisprofiel, Document, SnapshotGetal, SnapshotInvoer
from aimm.analytics.runs import Runs, RunStore, lees_document

D = Decimal
P = date(2026, 11, 28)
EINDE = date(2025, 12, 28)
PROFIEL = Beslisprofiel(D(".1"), None, D(".1"), D(".1"))


def getal(begrip: str, waarde: str, dag: date, valuta: str | None = None) -> SnapshotGetal:
    return SnapshotGetal(
        begrip, None, dag, D(waarde), "fractie",
        {"valuta": valuta, "bronnen": [{
            "bron": "document", "vindplaats": begrip + ".txt passage 1",
            "datum": dag.isoformat(), "waarde": D(waarde),
        }]},
    )  # fmt: skip


def snapshot() -> SnapshotInvoer:
    return SnapshotInvoer(
        uuid4(), P,
        (
            getal("risicovrije_rente", ".035", date(2026, 11, 19)),
            getal("ongeleverde_sectorbeta", ".70", date(2026, 1, 9)),
            getal("erp", ".0463", date(2026, 11, 1)),
            getal("impliciet_indexrendement", ".078", date(2026, 3, 10)),
            getal("wettelijk_belastingtarief", ".258", date(2025, 12, 17)),
            getal("bruto_schuld_totaal", "65", EINDE, "EUR"),
            replace(getal("slotkoers", "10", P, "EUR"), eenheid="bedrag_per_aandeel",
                    handelsdatum=date(2026, 11, 27)),
            replace(getal("aandelen_uitstaand", "10", P), eenheid="aantal",
                    handelsdatum=date(2026, 9, 27)),
        ), EINDE,
    )  # fmt: skip


def aannames() -> Document:
    return lees_document(
        (Path(__file__).parent / "fixtures/analytics-aannamebestand.json").read_text()
    )


def test_bma01_en_decimale_context() -> None:
    with localcontext() as context:
        context.prec = 3
        beta = herlever_beta(D(".70"), D(".258"), D(65), D(10), D(10))
    assert beta == D("1.03761")
    assert abs(beta / D("1.0367") - 1) <= D(".005")


def test_vier_bronwaarden_en_vijf_traceerbare_beta_invoeren() -> None:
    bron = snapshot()
    markt, herkomst = markt_uit_snapshot(bron)
    assert (markt.rf.waarde, markt.beta.waarde, markt.erp.waarde, markt.indexrendement.waarde) == (
        D(".035"),
        D("1.03761"),
        D(".0463"),
        D(".078"),
    )
    assert markt.beta.peildatum.jaar == 2026
    assert (markt.beta.peildatum.maand, markt.beta.peildatum.dag) == (11, 27)
    assert "1.03761" in markt.beta.bron
    for begrip in (
        "ongeleverde_sectorbeta",
        "wettelijk_belastingtarief",
        "bruto_schuld_totaal",
        "slotkoers",
        "aandelen_uitstaand",
    ):
        assert begrip + ".txt passage 1" in markt.beta.bron
    assert herkomst["markt.beta"] == {"reden": markt.beta.bron}
    for veld, begrip, dag in (
        (markt.rf, "risicovrije_rente", 19),
        (markt.erp, "erp", 1),
        (markt.indexrendement, "impliciet_indexrendement", 10),
    ):
        assert begrip + ".txt passage 1" in veld.bron
        assert veld.peildatum.dag == dag


@pytest.mark.parametrize("snapshotverwijzingen", [False, True])
@pytest.mark.parametrize(
    "begrip",
    [
        "risicovrije_rente",
        "ongeleverde_sectorbeta",
        "erp",
        "impliciet_indexrendement",
        "wettelijk_belastingtarief",
        "bruto_schuld_totaal",
        "slotkoers",
        "aandelen_uitstaand",
    ],
)
def test_ontbrekend_begrip_noemt_begrip_en_boekjaar(
    begrip: str, snapshotverwijzingen: bool
) -> None:
    bron = snapshot()
    bron = replace(bron, waarden=tuple(v for v in bron.waarden if v.begrip != begrip))
    invoer = aannames()
    invoer.pop("markt")
    if snapshotverwijzingen:
        invoer["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
        cast(Document, invoer["opening"])["aandelen"] = {
            "snapshot": "aandelen_uitstaand",
            "datum": P.isoformat(),
        }
    opslag = Mock(spec=RunStore)
    opslag.profiel.return_value = PROFIEL
    with pytest.raises(ValueError, match="2025.*" + begrip):
        Runs(opslag).maak(uuid4(), bron, invoer, None)
    opslag.add.assert_not_called()


@pytest.mark.parametrize(
    ("begrip", "wijzig", "reden"),
    [
        ("bruto_schuld_totaal", lambda v: replace(v, waarde=D(-1)), "negatieve D/E"),
        ("slotkoers", lambda v: replace(v, waarde=D(0)), "geen positieve beurswaarde"),
        ("aandelen_uitstaand", lambda v: replace(v, waarde=D(-1)), "geen positieve beurswaarde"),
        ("slotkoers", lambda v: replace(v, datum=date(2026, 11, 27)), "slotkoers"),
        (
            "aandelen_uitstaand",
            lambda v: replace(v, datum=date(2026, 9, 27)),
            "aandelen_uitstaand",
        ),
        (
            "bruto_schuld_totaal",
            lambda v: replace(v, datum=date(2024, 12, 29)),
            "laatste afgesloten boekjaar",
        ),
    ],
)
def test_weigering_noemt_begrip_en_boekjaar(
    begrip: str,
    wijzig: Callable[[SnapshotGetal], SnapshotGetal],
    reden: str,
) -> None:
    bron = snapshot()
    bron = replace(
        bron,
        waarden=tuple(wijzig(v) if v.begrip == begrip else v for v in bron.waarden),
    )
    opslag = Mock(spec=RunStore)
    opslag.profiel.return_value = PROFIEL
    invoer = aannames()
    invoer.pop("markt")
    invoer["p0"] = {"snapshot": "slotkoers", "datum": P.isoformat()}
    cast(Document, invoer["opening"])["aandelen"] = {
        "snapshot": "aandelen_uitstaand",
        "datum": P.isoformat(),
    }
    with pytest.raises(ValueError, match="2025.*" + reden) as fout:
        Runs(opslag).maak(uuid4(), bron, invoer, None)
    assert begrip in str(fout.value)
    opslag.add.assert_not_called()


def test_schuld_met_boekjaarperiode_en_opmerkingen_in_de_beta_reden() -> None:
    bron = snapshot()
    schuld = next(v for v in bron.waarden if v.begrip == "bruto_schuld_totaal")
    periode: Document = {"kind": "boekjaar", "end": EINDE.isoformat()}
    bron = replace(
        bron,
        waarden=tuple(
            replace(v, datum=None, periode=periode) if v is schuld else v for v in bron.waarden
        ),
    )
    assert markt_uit_snapshot(bron)[0].beta.waarde == D("1.03761")
    oud = deepcopy(schuld.herkomst)
    cast(list[Document], oud["bronnen"])[0]["datum"] = "2024-12-29"
    bron = replace(
        bron,
        waarden=tuple(
            replace(v, herkomst=oud) if v.begrip == schuld.begrip else v for v in bron.waarden
        ),
    )
    bron = replace(
        bron,
        waarden=tuple(
            replace(v, herkomst={**v.herkomst, "valuta": "USD"}) if v.begrip == "slotkoers" else v
            for v in bron.waarden
        ),
    )
    reden = markt_uit_snapshot(bron)[0].beta.bron
    assert "vóór het laatste afgesloten boekjaar" in reden
    assert "verschillende valuta" in reden


def test_oplossen_vult_alleen_ontbrekende_markt_en_behoudt_aannames() -> None:
    invoer = aannames()
    voor = deepcopy(invoer)
    oud, _ = los_op(invoer, snapshot(), PROFIEL)
    # Expliciete markt heeft geen snapshotmarkt nodig en verandert niet van inhoud of hash.
    leeg = replace(snapshot(), waarden=(), laatste_boekjaareinde=None)
    gelijk, _ = los_op(invoer, leeg, PROFIEL)
    assert gelijk == oud
    assert invoer == voor
    invoer.pop("markt")
    zonder = deepcopy(invoer)
    nieuw, opgelost = los_op(invoer, snapshot(), PROFIEL)
    assert nieuw.markt.beta.waarde == D("1.03761")
    assert nieuw.markt != oud.markt
    assert "markt.beta" in cast(Document, opgelost["herkomst"])
    assert invoer == zonder
