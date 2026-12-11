"""Kwartaalopening uit het kwartaalbericht: een deels geldige EODHD-kwartaalbalans vraagt de
ontbrekende posten aan het kwartaalbericht en een documentwaarde vult de opening aan.

Risico's: een opening die posten van verschillende kwartalen mengt, een volledige balans die
toch iets extra vraagt of anders uitkomt, een balans zonder geldige post die toch opent, en een
documentwaarde die de opening niet haalt, zodat de TTM-omzet ontbreekt.
"""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from test_documentcijfers_integration import ScriptedReader, _values, reader, runtime
from test_evidence_integration import FakeEodhd, _import
from test_marktinvoer import P
from test_opening_peildatum import (
    AHOLD_Q3,
    KWARTAAL,
    VORIG_KWARTAAL,
    Y2025,
    _kwartaalrij,
    _ttm_levering,
)
from test_security_identity import AHOLD
from test_waarneming_integration import _HEADERS, _client, _documents, _security

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.evidence.completeness import opening_gaps, opening_values
from aimm.evidence.contracts import FigureProposal, ManualObservation, SourceValue

__all__ = ("reader", "runtime")

D = Decimal
ONTBREKEND = ("liquide_middelen", "schulden_aan_leveranciers")


def _documentstand(concept: str, einde: date, waarde: Decimal) -> ManualObservation:
    return ManualObservation(
        id=uuid4(),
        company_id=uuid4(),
        concept=concept,
        period_kind="kwartaal",
        period_label="2026-Q3",
        period_start=None,
        period_end=einde,
        value=waarde,
        unit="bedrag",
        currency="EUR",
        document_id=uuid4(),
        document_security_id=uuid4(),
        filename="q3.txt",
        media_type="text/plain",
        position=2,
        reason="Automatisch uit document",
        recorded_at=datetime(2026, 11, 1, tzinfo=UTC),
    )


def _deels() -> list[SourceValue]:
    rijen = [_kwartaalrij(c, VORIG_KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    return rijen + [
        _kwartaalrij(c, KWARTAAL, v) for c, v in AHOLD_Q3.items() if c not in ONTBREKEND
    ]


def test_alleen_ontbrekende_posten_van_een_deels_geldige_balans_worden_gevraagd() -> None:
    assert opening_gaps((Y2025,), _deels(), P, currency="EUR") == (KWARTAAL, ONTBREKEND)
    volledig = [_kwartaalrij(c, KWARTAAL, v) for c, v in AHOLD_Q3.items()]
    assert opening_gaps((Y2025,), volledig, P, currency="EUR") is None
    zonder = [_kwartaalrij("eigen_vermogen", KWARTAAL, D(1))]
    assert opening_gaps((Y2025,), zonder, P, currency="EUR") is None


@pytest.mark.parametrize("einde", [date(2026, 9, 27), VORIG_KWARTAAL])
def test_documentwaarde_binnen_31_dagen_vult_de_opening_aan(einde: date) -> None:
    documenten = [_documentstand(c, einde, AHOLD_Q3[c]) for c in ONTBREKEND]
    waarden, uitspraken = opening_values((Y2025,), _deels(), P, currency="EUR", manual=documenten)
    if einde == VORIG_KWARTAAL:  # een ander kwartaal vult niet aan: de opening valt terug
        assert waarden == ()
        assert all("schulden_aan_leveranciers ontbreekt" in u.reason for u in uitspraken)
        return
    assert uitspraken == ()
    assert {v.concept: v.value for v in waarden} == AHOLD_Q3
    # Alle vijf posten delen de EODHD-balansdatum; de aangevulde rusten op het document.
    assert {s.on_date for v in waarden for s in v.sources} == {KWARTAAL}
    bronnen = {v.concept: v.sources[0].source for v in waarden}
    assert {c for c, s in bronnen.items() if s == "document"} == set(ONTBREKEND)
    assert all(v.document_confirmed == (v.concept in ONTBREKEND) for v in waarden)


@pytest.mark.integration
def test_cijferrun_vraagt_ontbrekende_posten_en_snapshot_opent_op_het_kwartaal(
    runtime: Runtime, reader: ScriptedReader
) -> None:
    """De EODHD-balans van 30 september mist kas en schulden aan leveranciers: de cijferrun op
    een kwartaalbericht vraagt beide per 2026-Q3; Bevestiging toont ze met citaat en een nieuw
    snapshot opent op 30 september met TTM-omzet uit EODHD."""
    aandeel = replace(AHOLD, listings=(replace(AHOLD.listings[0], currency="USD"),))
    effect = _security(runtime, aandeel, ("eodhd", "VRZN.AS"))
    levering, _ = _ttm_levering("ttm")
    payload = json.loads(levering)
    balans = payload["Financials"]["Balance_Sheet"]["quarterly"][str(KWARTAAL)]
    balans.pop("cash")
    balans.pop("accountsPayable")
    fake = FakeEodhd()
    fake.answers["fundamentals"] = (200, json.dumps(payload).encode())
    _import(runtime, fake, effect, "fundamentals")

    tekst = (
        b"Quarterly report Q3 2026, synthetisch.\n\n"
        b"US$ million            Sep 27, 2026\n"
        b"Cash and cash equivalents   56,334\nAccounts payable   2,500\n"
    )
    reader.script.append(
        _values(
            FigureProposal(
                "liquide_middelen", "2026-Q3", 2, "Cash and cash equivalents",
                "Sep 27, 2026", "56,334", 1_000_000, "USD",
            ),
            FigureProposal(
                "schulden_aan_leveranciers", "2026-Q3", 2, "Accounts payable",
                "Sep 27, 2026", "2,500", 1_000_000, "USD",
            ),
        )
    )  # fmt: skip
    client = _client(runtime)
    response = client.post(
        _documents(effect),
        params={"filename": "q3.txt", "source_type": "kwartaalbericht"},
        content=tekst,
        headers=_HEADERS | {"Content-Type": "text/plain"},
    )
    assert response.status_code in {200, 201}, response.text

    (vraag,) = reader.requests
    gevraagd = {(q.concept, q.period, q.start, q.end) for q in vraag.questions}
    assert {(c, "2026-Q3", None, KWARTAAL) for c in ONTBREKEND} <= gevraagd
    assert not any(q.period == "2026-Q3" and q.concept == "voorraden" for q in vraag.questions)

    now = datetime.now(UTC)
    view = use_cases.confirmation(runtime.securities, runtime.evidence, effect, now)
    regels = {r.concept: r for r in view.overview.rows if r.on_date == KWARTAAL}
    for concept in ONTBREKEND:
        (waarde,) = regels[concept].values
        assert waarde.observation is not None and waarde.observation.quote
        assert regels[concept].calendar_label == "2026-Q3"
    assert regels["schulden_aan_leveranciers"].values[0].value.observation.value == D(2500000000)

    snapshot = use_cases.make_snapshot(
        runtime.securities, runtime.evidence, effect, now.date(), now
    ).snapshot
    opening = {
        v.concept: v
        for v in snapshot.values
        if v.on_date == now.date() and v.period is None and v.sources[0].on_date == KWARTAAL
    }
    leveranciers = opening["schulden_aan_leveranciers"]
    assert leveranciers.value == D(2500000000) and leveranciers.sources[0].source == "document"
    assert leveranciers.sources[0].quote and "2,500" in leveranciers.sources[0].quote
    assert opening["liquide_middelen"].value == D(56334000000)
    assert opening["netto_omzet"].sources[0].source == "eodhd"
