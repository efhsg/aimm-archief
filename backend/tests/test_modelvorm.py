"""Banken en verzekeraars buiten de modelvorm (MVP, Eén financieel contract; GICS 2023).

Risico: een verplichting die geen document kan vullen, of een bank zonder beperking.
"""

import json
from datetime import UTC, date, datetime
from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from test_evidence_normalization import fundamentals_payload

from aimm.application.bootstrap import GELEZEN, VERPLICHTING
from aimm.application.evidence import Evidence
from aimm.evidence.contracts import SnapshotMade, SourceListings
from aimm.normalization.mapping import delivery_extract, model_scope_reason, normalize

_NOW = datetime(2026, 3, 31, tzinfo=UTC)
_END = date(2025, 12, 31)
_YEARS = [f"{year}-12-31" for year in range(2021, 2026)]


@pytest.mark.parametrize(
    ("fundamentals", "reason"),
    [
        (
            {"General": {"GicGroup": "Insurance"}},
            "Verzekeraar (GICS Insurance): het rekenmodel is gemaakt voor niet-financiële "
            "ondernemingen.",
        ),
        (
            {"General": {"GicGroup": "Banks"}},
            "Bank (GICS Banks): het rekenmodel is gemaakt voor niet-financiële ondernemingen.",
        ),
        ({"General": {"GicGroup": "Financial Services"}}, None),
        ({}, None),
    ],
)
def test_herkenning_volgt_de_gics_industriegroep(
    fundamentals: dict[str, Any], reason: str | None
) -> None:
    assert model_scope_reason(fundamentals) == reason


def _evidence(group: str | None) -> Evidence:
    """Alleen EODHD-fundamentals; `voorraden` ontbreekt op het laatste jaareinde."""
    payload = fundamentals_payload(_YEARS, [])
    if group is not None:
        payload["General"]["GicGroup"] = group
    financials = payload["Financials"]
    for key in _YEARS:
        financials["Balance_Sheet"]["yearly"][key]["totalAssets"] = "1000.00"
        financials["Income_Statement"]["yearly"][key]["netIncome"] = "1000.00"
    del financials["Balance_Sheet"]["yearly"][_END.isoformat()]["inventory"]
    delivery = uuid4()
    store = MagicMock()
    store.delivery_extract.return_value = delivery_extract(
        "fundamentals", json.dumps(payload), None
    )
    store.last_import.return_value = MagicMock(
        fetched_at=_NOW, outcome="published", delivery_id=delivery, normalization_version=None
    )
    store.financial_candidates.return_value = ((store.last_import.return_value, _NOW),)
    store.facts.return_value = normalize("fundamentals", json.dumps(payload), "EUR")
    store.manual_observations.return_value = []
    store.choices.return_value = []
    store.currency_observations.return_value = []
    store.close_candidates.return_value = ()
    store.share_candidates.return_value = ()
    store.add_snapshot.side_effect = lambda snapshot: SnapshotMade(snapshot, True)
    store.report_searches.return_value = []
    store.documents.return_value = []
    return Evidence(store, MagicMock(), obligations=VERPLICHTING, read=GELEZEN)


@pytest.mark.parametrize(
    ("group", "attention"), [(None, "geen bruikbare waarde"), ("Insurance", None)]
)
def test_buiten_de_modelvorm_is_een_ontbrekende_waarde_geen_open_punt(
    group: str | None, attention: str | None
) -> None:
    listing = uuid4()
    listings = SourceListings(None, listing, "EUR")
    evidence = _evidence(group)

    state = evidence.confirmation(uuid4(), listings, _NOW)

    (row,) = [r for r in state.overview.rows if (r.concept, r.on_date) == ("voorraden", _END)]
    assert row.attention == attention
    assert (state.overview.model_scope_reason is None) is (group is None)
    # Ook geen wachtmelding: die zet de regel in het filter Aandacht nodig.
    waits = evidence.row_waits(uuid4(), state.overview)
    assert (("voorraden", "2025") in waits) is (group is None)

    snapshot = evidence.prepare_selection(uuid4(), _NOW.date(), _NOW, listings).freeze()
    assert snapshot.model_scope_reason == state.overview.model_scope_reason
    tekort = {
        c.concept
        for c in snapshot.completeness.combinations
        if c.obligation == "V" and c.status != "beschikbaar"
    }
    assert ("voorraden" in tekort) is (group is None)
