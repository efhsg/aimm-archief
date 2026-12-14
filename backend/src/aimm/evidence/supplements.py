"""Onderbouwing van een analyseaanvulling met de bestaande documentcijfercontrole."""

from decimal import Decimal
from uuid import UUID

from aimm.evidence.catalog import CATALOG
from aimm.evidence.contracts import FigureProposal, Snapshot, SnapshotPassage
from aimm.evidence.figures import check_figure


def check_snapshot_figure(
    snapshot: Snapshot,
    passages: tuple[SnapshotPassage, ...],
    document_id: UUID,
    proposal: FigureProposal,
) -> tuple[Decimal, str, UUID] | str:
    """Een getoonde waarde op een meegegeven snapshotpagina, uit hetzelfde snapshot.

    De agent kiest het inhoudelijke regellabel; de bestaande cijfercontrole bewijst
    cel, schaal en valuta, niet de economische betekenis van dat label.
    """
    concept = next((c for c in CATALOG if c.key == proposal.concept), None)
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
    checked = check_figure(proposal, passage.passage.text, concept)
    return checked if isinstance(checked, str) else (checked.value, checked.line, passage.revision)
