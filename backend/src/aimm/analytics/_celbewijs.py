"""Onderbouwing van een analyseaanvulling met de bestaande documentcijfercontrole."""

import re
from datetime import date
from decimal import Decimal
from uuid import UUID

from aimm.evidence.contracts import (
    DocumentPassage,
    FigureProposal,
    MarketConversion,
    MarketProof,
    ReportingPeriod,
    Snapshot,
    SnapshotPassage,
)
from aimm.figure_proof import (
    check_figure,
    column_dates,
    in_column,
    market_source_value,
    normalize,
    supports_market_number,
)


def check_snapshot_figure(  # noqa: PLR0911, PLR0913 — elke broncontrole heeft haar eigen reden
    snapshot: Snapshot,
    passages: tuple[SnapshotPassage, ...],
    document_id: UUID,
    proposal: FigureProposal,
    target: ReportingPeriod | date,
    *,
    conversion: MarketConversion = "geen",
) -> tuple[Decimal, str, UUID] | str:
    """Een getoonde waarde op een meegegeven snapshotpagina, uit hetzelfde snapshot.

    De agent kiest het inhoudelijke regellabel; de bestaande cijfercontrole bewijst
    cel, schaal en valuta, niet de economische betekenis van dat label.
    """
    concept = snapshot.meaning.definitions.get(proposal.concept) if snapshot.meaning else None
    if concept is None:
        return "onbekend begrip"
    bronnen = [
        source
        for item in snapshot.values
        for source in item.sources
        if source.source == "document" and source.document_id == document_id
    ]
    if not bronnen:
        return "het document hoort niet bij het snapshot"
    passage = next(
        (
            p
            for p in passages
            if p.passage.document_id == document_id and p.passage.position == proposal.position
        ),
        None,
    )
    if passage is None:
        return "de pagina of passage is niet met het snapshot meegegeven"
    if not snapshot.passages or not any(passage in group for group in snapshot.passages.values()):
        return "de passageversie wijkt af van het snapshot"
    end = target.end if isinstance(target, ReportingPeriod) else target
    label = target.label if isinstance(target, ReportingPeriod) else target.isoformat()
    if proposal.column.strip() != label and end not in column_dates(proposal.column):
        return "de kolomkop hoort niet bij de gevraagde periode of datum"
    if concept.market and concept.unit in {"fractie", "verhouding"}:
        checked_market = _market_cell(passage.passage, proposal, conversion)
        if isinstance(checked_market, str):
            return checked_market
        return (*checked_market, passage.revision)
    if conversion != "geen":
        return "een marktomzetting hoort niet bij dit begrip"
    checked = check_figure(proposal, passage.passage.text, concept)
    return checked if isinstance(checked, str) else (checked.value, checked.line, passage.revision)


def _market_cell(
    passage: DocumentPassage,
    proposal: FigureProposal,
    conversion: MarketConversion,
) -> tuple[Decimal, str] | str:
    if not normalize(proposal.label):
        return "geen regellabel bij het brongetal"
    proof = MarketProof(proposal.shown, proposal.label, proposal.column, conversion)
    line = next(
        (
            raw
            for raw in passage.text.splitlines()
            if normalize(proposal.label) in normalize(raw) and supports_market_number(raw, proof)
        ),
        None,
    )
    if line is None or proposal.column not in passage.text:
        return "regellabel, brongetal of kolomkop ontbreekt in de snapshotpassage"
    if not in_column(passage.text, normalize(line), proposal):
        return "de cel hoort niet eenduidig bij de gevraagde kolom"
    if "%" not in proof.source_number and re.search(re.escape(proof.source_number) + r"\s*%", line):
        return "neem het procentteken letterlijk over in het brongetal"
    if proposal.scale != 1:
        return "gebruik de bestaande marktomzetting, niet een schaal voor marktgegevens"
    return market_source_value(proof), normalize(line)
