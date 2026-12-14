"""Tekstbegrippen in het snapshot (documentketen 4a): guidance, kapitaalbeleid en hoofdrisico's
als letterlijke citaten met vindplaats.

Risico's: een citaat dat niet in zijn passage staat en toch telt, een ouder document dat het
nieuwere verdringt en een tekstbegrip dat zonder keuze
niet in het snapshot komt.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

from aimm.evidence.catalog import CATALOG
from aimm.evidence.completeness import confirm, document_value, snapshot_values
from aimm.evidence.contracts import ManualObservation
from aimm.evidence.figures import check_quote

PEILDATUM = date(2026, 12, 1)


def test_citaat_telt_alleen_als_het_letterlijk_in_zijn_passage_staat() -> None:
    passage = "Outlook\n\nWe expect 2026 sales between\u00a0EUR 43 billion  and EUR 45 billion."

    assert (
        check_quote("We expect 2026 sales between EUR 43 billion and EUR 45 billion.", passage)
        is None
    )
    assert check_quote("We expect 2026 sales of EUR 44 billion.", passage) is not None


def test_hoofdrisicos_zonder_samenvatting_komen_uit_de_koppen_van_de_risicofactoren() -> None:
    # Acceptatie ASML 2025: geen 'principal risks', wel een overzicht met de koppen van de
    # risicofactoren. De vraag noemt die koppen; een kop telt letterlijk, een parafrase niet.
    (definitie,) = [c.definition for c in CATALOG if c.key == "hoofdrisicos"]
    assert "koppen van de risicofactoren" in definitie
    overzicht = (
        "Overview of risk factors Risk type | Risk factor | We face intense competition | "
        "The semiconductor industry can be cyclical, and we may be adversely affected by any "
        "downturn | A high percentage of net sales is derived from a few customers"
    )
    kop = "The semiconductor industry can be cyclical, and we may be adversely affected by any"
    assert check_quote(kop + " downturn", overzicht) is None
    assert check_quote("Competition and cyclicality are our main risks.", overzicht) is not None


def _citaat(document: str, einde: date, kind: str = "boekjaar") -> ManualObservation:
    return ManualObservation(
        id=uuid4(),
        company_id=uuid4(),
        concept="guidance",
        period_kind="boekjaar" if kind == "boekjaar" else "kwartaal",
        period_label=str(einde),
        period_start=None,
        period_end=einde,
        value=Decimal(1),
        unit="tekst",
        currency=None,
        document_id=uuid4(),
        document_security_id=uuid4(),
        filename=document,
        media_type="text/plain",
        position=1,
        reason="Automatisch uit document",
        recorded_at=datetime(2026, 11, 1, tzinfo=UTC),
    )


def test_het_document_met_de_laatste_verslagperiode_telt_zonder_keuze() -> None:
    jaar = _citaat("jaarverslag.txt", date(2025, 12, 31))
    kwartaal = _citaat("q3.txt", date(2026, 9, 30), "kwartaal")
    later = _citaat("q4.txt", date(2026, 12, 31), "kwartaal")  # na de peildatum

    (item,) = confirm((), (), (jaar, kwartaal, later), reference_date=PEILDATUM).confirmations

    assert (item.concept, item.on_date, item.status) == ("guidance", PEILDATUM, "leidend")
    assert [v.origin for v in item.values] == [str(kwartaal.id), str(jaar.id)]
    (waarde,) = snapshot_values((item,))
    assert [s.origin for s in waarde.sources] == [str(kwartaal.id)]
    assert document_value(later).observation.provider_key > PEILDATUM
