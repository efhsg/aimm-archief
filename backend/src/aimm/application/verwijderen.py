"""Een snapshot of analyse verwijderen, met precies haar afhankelijke analyses.

Eén transactie onder Application: Equity Intelligence wist adviezen en beslissingen (en geeft
de citaten), Analytics de runs (de aanbevelingsopdrachten gaan mee), Evidence de citaten en zo
nodig het snapshot, elk via een eigen databasefunctie (migratie 0031). Alleen als de te wissen
analyses gelijk zijn aan de bevestigde lijst; anders, of als intussen een variant, advies of
analyse op het snapshot bijkwam, blijft alles staan (AnalysesGewijzigdError met de actuele
lijst). Geen webrequest.
"""

from dataclasses import dataclass
from uuid import UUID

from aimm.analytics.run_contracts import Run, RunInGebruikError
from aimm.application.analysis_read import analysenummers, dossier_run
from aimm.application.nieuwe_analyse import SnapshotNotFoundError
from aimm.application.use_cases import Dossier, OpenDossier
from aimm.evidence.contracts import InvalidSnapshotError, SnapshotInUseError
from aimm.securities.contracts import Security


@dataclass(frozen=True, slots=True)
class TeWissenAnalyse:
    id: UUID
    nummer: int


class AnalysesGewijzigdError(Exception):
    """De te wissen analyses wijken af van de bevestigde; er is niets gewist (HTTP 409)."""

    def __init__(self, analyses: tuple[TeWissenAnalyse, ...]) -> None:
        super().__init__("De te verwijderen analyses zijn intussen gewijzigd; bevestig opnieuw")
        self.analyses = analyses


def snapshot_verwijderen(
    open_dossier: OpenDossier, effect_id: UUID, snapshot_id: UUID, bevestigd: frozenset[UUID]
) -> None:
    """Wis het snapshot met elke analyse erop en hun afstammelingen, ook op andere snapshots."""
    _verwijder(open_dossier, effect_id, bevestigd, snapshot_id=snapshot_id)


def analyse_verwijderen(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, bevestigd: frozenset[UUID]
) -> None:
    """Wis de analyse met al haar afstammelingen via `parent_id`; snapshots blijven."""
    _verwijder(open_dossier, effect_id, bevestigd, run_id=run_id)


def _verwijder(
    open_dossier: OpenDossier,
    effect_id: UUID,
    bevestigd: frozenset[UUID],
    *,
    snapshot_id: UUID | None = None,
    run_id: UUID | None = None,
) -> None:
    try:
        with open_dossier() as dossier:
            security, runs = _lees(dossier, effect_id, snapshot_id, run_id)
            lijst = _te_wissen(runs, snapshot_id, run_id)
            if {analyse.id for analyse in lijst} != bevestigd:
                raise AnalysesGewijzigdError(lijst)
            ids = tuple(sorted(analyse.id for analyse in lijst))
            # Eerst de opdrachtsloten, in vaste volgorde: een advies dat al schrijft, commit
            # eerst en gaat dan mee; een later advies vindt zijn opdracht niet meer.
            if dossier.opdrachten is not None:
                for id_ in ids:
                    dossier.opdrachten.laatste(id_, lock=True)
            citaten = dossier.equity_intelligence.delete_analyses(security.id, ids)
            dossier.analytics.delete_runs(security.id, ids)
            dossier.evidence.delete_analysis_sources(
                security.company_id, security.id, snapshot_id, citaten
            )
    except RunInGebruikError, SnapshotInUseError:
        # Een gelijktijdige variant of analyse op het snapshot; na de rollback opnieuw lezen.
        with open_dossier() as dossier:
            _, runs = _lees(dossier, effect_id, snapshot_id, run_id)
            raise AnalysesGewijzigdError(_te_wissen(runs, snapshot_id, run_id)) from None


def _lees(
    dossier: Dossier, effect_id: UUID, snapshot_id: UUID | None, run_id: UUID | None
) -> tuple[Security, tuple[Run, ...]]:
    security = dossier.securities.get_security(effect_id)
    if snapshot_id is not None:
        try:
            dossier.evidence.snapshot(security.company_id, snapshot_id)
        except InvalidSnapshotError as error:
            raise SnapshotNotFoundError(str(error)) from None
    if run_id is not None:
        dossier_run(dossier, run_id, security.id)
    return security, dossier.analytics.voor_effect(security.id)


def _te_wissen(
    runs: tuple[Run, ...], snapshot_id: UUID | None, run_id: UUID | None
) -> tuple[TeWissenAnalyse, ...]:
    """De gekozen analyse of de analyses op het snapshot, met alle afstammelingen; op nummer."""
    gekozen = {run.id for run in runs if run.id == run_id or run.snapshot_id == snapshot_id}
    while True:
        erbij = {run.id for run in runs if run.ouder_id in gekozen} - gekozen
        if not erbij:
            break
        gekozen |= erbij
    nummer = analysenummers(runs)
    return tuple(
        sorted((TeWissenAnalyse(id_, nummer[id_]) for id_ in gekozen), key=lambda a: a.nummer)
    )
