"""Tekstbegrippen in het snapshot (documentketen 4a): guidance, kapitaalbeleid en hoofdrisico's
als letterlijke citaten met vindplaats.

Risico's: een citaat dat niet in zijn passage staat en toch telt, een ouder document dat het
nieuwere verdringt en een tekstbegrip dat zonder keuze
niet in het snapshot komt.
"""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import Mock
from uuid import UUID, uuid4

from test_modelvorm import _evidence
from test_wachtende_begrippen import _document, _pages

from aimm.evidence.contracts import ManualObservation, SourceListings
from aimm.normalization.api import fiscal_observations
from aimm.normalization.catalog import CATALOG
from aimm.normalization.completeness import confirm, document_value, snapshot_values
from aimm.normalization.figures import check_quote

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


def test_bewaarde_citaten_begrenzen_broncontrole_niet_en_volgen_het_brontype() -> None:
    evidence = _evidence(None)
    store = evidence._store
    assert isinstance(store, Mock)
    jaar = _pages(_document(), 2)
    guidance = replace(
        _citaat(jaar.filename, date(2024, 12, 31)),
        document_id=jaar.id,
        document_security_id=jaar.security_id,
        quote="Outlook",
    )
    risico = replace(guidance, id=uuid4(), concept="hoofdrisicos", quote="Principal risks")
    store.manual_observations.return_value = [guidance, risico]
    store.manual_observation.side_effect = {o.id: o for o in (guidance, risico)}.get
    store.documents.return_value = [jaar]
    store.document.return_value = (jaar, None)
    listings = SourceListings(None, uuid4(), "EUR")

    def doel() -> tuple[UUID, ...]:
        return evidence.source_check_target(
            guidance.company_id, jaar.security_id, "netto_omzet", "2025", None, listings
        ).documents

    assert doel() == (jaar.id,)
    cijfer = replace(guidance, id=uuid4(), concept="voorraden", unit="bedrag", currency="EUR")
    store.manual_observations.return_value = [guidance, risico, cijfer]
    assert doel() == ()

    def citaten() -> set[str]:
        now = datetime(2026, 12, 1, tzinfo=UTC)
        view = evidence.confirmation(guidance.company_id, listings, now)
        zichtbaar = {r.concept for r in view.overview.rows if r.unit == "tekst" and r.usable}
        snapshot = evidence.prepare_selection(
            guidance.company_id, PEILDATUM, now, listings
        ).freeze()
        assert {v.concept for v in snapshot.values if v.unit == "tekst"} == zichtbaar
        return zichtbaar

    assert citaten() == {"guidance", "hoofdrisicos"}
    kwartaal = replace(jaar, source_type="kwartaalbericht")
    assert fiscal_observations([guidance, risico], {jaar.id: kwartaal}) == (guidance,)
    store.document.return_value = (kwartaal, None)
    assert citaten() == {"guidance"}
