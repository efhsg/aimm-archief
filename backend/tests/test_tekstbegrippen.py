"""Tekstbegrippen in het snapshot (documentketen 4a): guidance, kapitaalbeleid en hoofdrisico's
als letterlijke citaten met vindplaats.

Risico's: een citaat dat niet in zijn passage staat en toch telt, een ouder document dat het
nieuwere verdringt, hoofdrisico's uit een kwartaalbericht, en een tekstbegrip dat zonder keuze
niet in het snapshot komt.
"""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from test_documentcijfers_integration import ScriptedReader, reader, runtime
from test_evidence_integration import FakeEodhd, _import
from test_opening_peildatum import _ttm_levering
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _client, _documents, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.evidence.catalog import CATALOG
from aimm.evidence.completeness import confirm, document_value, snapshot_values
from aimm.evidence.contracts import (
    Document,
    FigureQuote,
    FigureReading,
    FiscalPeriod,
    ManualObservation,
    OverviewRow,
)
from aimm.evidence.figures import check_quote

__all__ = ("reader", "runtime")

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
    (waarde,) = snapshot_values((item,), {})
    assert [s.origin for s in waarde.sources] == [str(kwartaal.id)]
    assert document_value(later).observation.provider_key > PEILDATUM


_JAARVERSLAG = (
    b"Annual report for the year ended 31 December 2025, synthetisch.\n\n"
    b"Outlook. We target sales of EUR 44-60 billion in 2030.\n\n"
    b"For 2026 we expect sales of around EUR 40 billion.\n\n"
    b"Capital return. We intend to pay a growing dividend and run a buyback of EUR 12 billion.\n\n"
    b"Principal risks: geopolitics, supply chain and export controls.\n"
)
_KWARTAALBERICHT = (
    b"Quarterly report for the quarter ended September 30, 2026, synthetisch.\n\n"
    b"Outlook. We now expect 2026 sales between EUR 43 billion and EUR 45 billion.\n\n"
    b"Risks remain: export controls.\n"
)


def _citaten(*quotes: FigureQuote) -> FigureReading:
    return FigureReading("0.169.0", "testmodel", (), ("agent_message",), quotes=quotes)


@pytest.mark.integration
def test_cijferrun_leest_tekstbegrippen_en_het_snapshot_neemt_het_nieuwste_document(
    runtime: Runtime, reader: ScriptedReader
) -> None:
    """Een jaarverslag levert guidance uit twee passages, kapitaalbeleid (een tweede citaat staat
    niet in zijn passage en wordt geweigerd) en hoofdrisico's. Een later kwartaalbericht levert
    nieuwere guidance; zijn hoofdrisico's worden geweigerd. Bevestiging toont beide documenten
    bij guidance, het snapshot alleen het kwartaalbericht, en de drie begrippen tellen."""
    effect = _security(runtime, AHOLD, ("eodhd", "AD.AS"))
    levering, _ = _ttm_levering("ttm")
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, levering.encode())
    _import(runtime, fake, effect, "fundamentals")
    client = _client(runtime)

    def upload(name: str, soort: str, tekst: bytes) -> UUID:
        response = client.post(
            _documents(effect),
            params={"filename": name, "source_type": soort},
            content=tekst,
            headers=_HEADERS | {"Content-Type": "text/plain"},
        )
        assert response.status_code in {200, 201}, response.text
        return UUID(response.json()["id"])

    reader.script.append(
        _citaten(
            FigureQuote("guidance", 2, "We target sales of EUR 44-60 billion in 2030."),
            FigureQuote("guidance", 3, "For 2026 we expect sales of around EUR 40 billion."),
            FigureQuote("kapitaalbeleid", 4, "We intend to pay a growing dividend"),
            FigureQuote("kapitaalbeleid", 4, "We will cut the dividend."),
            FigureQuote("hoofdrisicos", 5, "Principal risks: geopolitics, supply chain"),
        )
    )
    jaarverslag = upload("jaarverslag.txt", "jaarverslag", _JAARVERSLAG)
    jaar = next(
        d
        for d in use_cases.list_documents(runtime.securities, runtime.evidence, effect)
        if d.id == jaarverslag
    )
    assert jaar.figures is not None and jaar.figures.status == "gereed", jaar.figures
    assert {c for c, _ in reader.requests[0].texts} == {
        "guidance",
        "kapitaalbeleid",
        "hoofdrisicos",
    }
    (geweigerd,) = jaar.figures.rejections
    assert (geweigerd.concept, geweigerd.position) == ("kapitaalbeleid", 4)
    assert "niet letterlijk" in geweigerd.reason

    reader.script.append(
        _citaten(
            FigureQuote(
                "guidance", 2, "We now expect 2026 sales between EUR 43 billion and EUR 45 billion."
            ),
            FigureQuote("hoofdrisicos", 3, "Risks remain: export controls."),
        )
    )
    kwartaalbericht = upload("q3.txt", "kwartaalbericht", _KWARTAALBERICHT)
    q3 = next(
        d
        for d in use_cases.list_documents(runtime.securities, runtime.evidence, effect)
        if d.id == kwartaalbericht
    )
    assert {c for c, _ in reader.requests[1].texts} == {"guidance", "kapitaalbeleid"}
    assert q3.figures is not None and q3.figures.status == "gereed", q3.figures
    (risico,) = q3.figures.rejections
    assert risico.concept == "hoofdrisicos" and "alleen uit het jaarverslag" in risico.reason

    now = datetime.now(UTC)
    view = use_cases.confirmation(runtime.securities, runtime.evidence, effect, now)
    regels = {r.concept: r for r in view.overview.rows if r.unit == "tekst"}
    guidance = regels["guidance"]
    assert guidance.status == "leidend" and guidance.automatic and guidance.usable
    assert [v.observation.document_id for v in guidance.values if v.observation] == [
        kwartaalbericht,
        jaarverslag,
    ]
    ouder = guidance.values[1].observation
    assert ouder is not None and ouder.figure is not None
    assert [c.position for c in ouder.figure.cells] == [2, 3]

    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, now.date(), now
    ).snapshot
    waarden = {v.concept: v for v in snapshot.values if v.unit == "tekst"}
    assert set(waarden) == {"guidance", "kapitaalbeleid", "hoofdrisicos"}
    assert [(s.document_id, s.position, s.quote) for s in waarden["guidance"].sources] == [
        (kwartaalbericht, 2, "We now expect 2026 sales between EUR 43 billion and EUR 45 billion.")
    ]
    assert [s.quote for s in waarden["kapitaalbeleid"].sources] == [
        "We intend to pay a growing dividend"
    ]
    assert waarden["hoofdrisicos"].sources[0].document_id == jaarverslag
    beschikbaar = {
        c.concept for c in snapshot.completeness.combinations if c.status == "beschikbaar"
    }
    assert {"guidance", "kapitaalbeleid", "hoofdrisicos"} <= beschikbaar

    _periode_uit_de_tekst_van_het_document(runtime, effect, kwartaalbericht)
    _broncontrole_zonder_citaten(runtime, effect, jaarverslag, regels)
    _hoofdrisicos_na_brontypewijziging(runtime, effect, jaarverslag)


@pytest.mark.integration
def test_guidance_uit_een_ouder_bericht_naast_een_nieuwer_bericht_zonder_vooruitblik_telt_niet(
    runtime: Runtime, reader: ScriptedReader
) -> None:
    """Een kwartaalbericht zonder vooruitblik na het jaarverslag: guidance ontbreekt in het
    snapshot met de reden; kapitaalbeleid en hoofdrisico's blijven gelden (proef run 460)."""
    effect = _security(runtime, AHOLD, ("eodhd", "AD.AS"))
    levering, _ = _ttm_levering("ttm")
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, levering.encode())
    _import(runtime, fake, effect, "fundamentals")
    client = _client(runtime)
    reader.script.append(
        _citaten(
            FigureQuote("guidance", 3, "For 2026 we expect sales of around EUR 40 billion."),
            FigureQuote("kapitaalbeleid", 4, "We intend to pay a growing dividend"),
            FigureQuote("hoofdrisicos", 5, "Principal risks: geopolitics, supply chain"),
        )
    )
    reader.script.append(_citaten())
    for name, soort, tekst in (
        ("jaarverslag.txt", "jaarverslag", _JAARVERSLAG),
        (
            "q3.txt",
            "kwartaalbericht",
            b"Quarterly report for the quarter ended September 30, 2026.",
        ),
    ):
        response = client.post(
            _documents(effect),
            params={"filename": name, "source_type": soort},
            content=tekst,
            headers=_HEADERS | {"Content-Type": "text/plain"},
        )
        assert response.status_code in {200, 201}, response.text

    now = datetime.now(UTC)
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, now.date(), now
    ).snapshot
    assert {v.concept for v in snapshot.values if v.unit == "tekst"} == {
        "kapitaalbeleid",
        "hoofdrisicos",
    }
    (guidance,) = [c for c in snapshot.completeness.combinations if c.concept == "guidance"]
    assert guidance.status == "ontbrekend"
    assert guidance.reasons == (
        "laatste vooruitblik uit verslagperiode 2025-12-31; nieuwer bericht 2026-09-30 "
        "zonder vooruitblik",
    )


def _periode_uit_de_tekst_van_het_document(
    runtime: Runtime, effect: UUID, kwartaalbericht: UUID
) -> None:
    # R1-F1: zonder zoekrun en cijfer komt de verslagperiode uit de datums in het document,
    # niet uit de toevoegdatum. Q3 en Q4, beide toegevoegd na 31 december, krijgen elk hun
    # eigen kwartaal; een datum na de toevoegdatum of geen datum geeft geen periode.
    q3 = FiscalPeriod("kwartaal", "Q3 2026", date(2026, 7, 1), date(2026, 9, 30), "document")
    q4 = FiscalPeriod("kwartaal", "Q4 2026", date(2026, 10, 1), date(2026, 12, 31), "document")
    with runtime.securities() as securities:
        bedrijf = securities.get_security(effect).company_id
    with runtime.evidence() as evidence:
        (document,) = [d for d in evidence.documents(effect) if d.id == kwartaalbericht]
        later = replace(document, added_at=datetime(2027, 1, 20, tzinfo=UTC))

        def periode(tekst: str, toegevoegd: Document = later) -> FiscalPeriod | None:
            return evidence._report_period(bedrijf, toegevoegd, (q3, q4), (), lambda: (tekst,))

        assert periode("Quarter ended September 30, 2026.") == q3
        assert periode("Results for the quarter ended 31 December 2026.") == q4
        assert periode("Results for the quarter ended 31 December 2026.", document) is None
        assert periode("Outlook for the coming year.") is None


def _broncontrole_zonder_citaten(
    runtime: Runtime, effect: UUID, jaarverslag: UUID, regels: dict[str, OverviewRow]
) -> None:
    # R1-F3: een citaat geeft het jaarverslag geen periode-einde in de broncontrole; een
    # cijfer van hetzelfde document wel.
    with runtime.evidence() as evidence:
        actief = [o for r in regels.values() for v in r.values if (o := v.observation) is not None]
        assert jaarverslag not in evidence._document_ends(effect, actief)
        cijfer = replace(actief[-1], concept="netto_omzet", unit="bedrag", currency="EUR")
        assert evidence._document_ends(effect, [cijfer])[cijfer.document_id] == {cijfer.period_end}


def _hoofdrisicos_na_brontypewijziging(runtime: Runtime, effect: UUID, jaarverslag: UUID) -> None:
    # R1-F2: na 'Brontype wijzigen' naar kwartaalbericht telt het citaat voor hoofdrisico's
    # niet meer, in Bevestiging noch in een nieuw snapshot; guidance blijft tellen.
    use_cases.set_document_source(runtime.evidence, effect, jaarverslag, "kwartaalbericht", None)
    later = datetime.now(UTC)
    view = use_cases.confirmation(runtime.securities, runtime.evidence, effect, later)
    regels = {r.concept: r for r in view.overview.rows if r.unit == "tekst"}
    assert regels["hoofdrisicos"].values == () and not regels["hoofdrisicos"].usable
    assert regels["guidance"].usable
    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, later.date(), later
    ).snapshot
    assert "hoofdrisicos" not in {v.concept for v in snapshot.values}
