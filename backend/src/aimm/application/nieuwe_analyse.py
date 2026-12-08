"""Nieuwe analyse vanuit Analyse: een variant van een ouderrun op een toegelaten snapshot.

Eén transactie leest aandeel, ouder en snapshot, toetst de slotkoers en laat Analytics de
variant via de bestaande variantroute bewaren (`Runs.nieuwe_analyse` → `Runs.maak`), samen
met haar automatische aanbevelingsopdracht. Een
weigering is een ValueError met begrip en reden en slaat niets op. Geen webrequest.
"""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, fields
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from aimm.analytics.run_contracts import RunMade
from aimm.application import analysis_read
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.aanbevelingsopdracht import start_in_dossier
from aimm.application.analysis_read import AnalyseSamenvatting, dossier_run
from aimm.application.use_cases import Dossier, OpenDossier, slotkoersweigering, snapshot_invoer
from aimm.evidence.contracts import InvalidSnapshotError
from aimm.securities.contracts import Security


class SnapshotNotFoundError(LookupError):
    """Het snapshot bestaat niet bij de onderneming van dit aandeel (HTTP 404)."""


@dataclass(frozen=True, slots=True)
class AnalyseSnapshot:
    """Een snapshot dat een nieuwe analyse van dit aandeel draagt."""

    id: UUID
    peildatum: date
    vastgelegd: datetime
    later_dan_nieuwste_analyse: bool


@dataclass(frozen=True, slots=True)
class NieuweAnalyse(AnalyseSamenvatting):
    """Antwoord op een nieuwe analyse: de samenvatting plus de toegelaten snapshots, opgebouwd
    binnen dezelfde transactie als de run en de opdracht."""

    snapshots: tuple[AnalyseSnapshot, ...]

    @classmethod
    def van(
        cls, samenvatting: AnalyseSamenvatting, snapshots: tuple[AnalyseSnapshot, ...]
    ) -> NieuweAnalyse:
        velden = {veld.name: getattr(samenvatting, veld.name) for veld in fields(samenvatting)}
        return cls(**velden, snapshots=snapshots)


@dataclass(frozen=True, slots=True)
class Uitgangspunten:
    """Spec 36: eigen scenariokansen (per rol) en normen van de belegger, met reden."""

    reden: str
    kansen: Mapping[str, Decimal] | None = None
    normen: Mapping[str, Decimal | None] | None = None


def nieuwe_analyse(  # noqa: PLR0913, PLR0917 — de aanvraag blijft expliciet
    open_dossier: OpenDossier,
    effect_id: UUID,
    ouder_id: UUID,
    snapshot_id: UUID,
    provider: str,
    eigen: Uitgangspunten | None = None,
) -> tuple[RunMade, NieuweAnalyse, Aanbevelingsopdracht | None]:
    """Maak (of vind) de variant van `ouder_id` op `snapshot_id`, met de toegelaten snapshots
    in dezelfde transactie gelezen: faalt die lezing, dan is ook niets opgeslagen.

    Onbekend aandeel geeft SecurityNotFoundError, een ouder van een ander aandeel
    AnalysisNotFoundError en een snapshot van een andere onderneming SnapshotNotFoundError;
    ook als een gelijktijdig wissen de run, haar ouder of haar snapshot weghaalt.
    """
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        ouder = dossier_run(dossier, ouder_id, effect_id)
        try:
            bron = dossier.evidence.snapshot(security.company_id, snapshot_id)
        except InvalidSnapshotError as error:
            raise SnapshotNotFoundError(str(error)) from None
        weigering = slotkoersweigering(dossier, security, bron)
        if weigering is not None:
            raise ValueError(weigering)
        made = dossier.analytics.nieuwe_analyse(
            security.id,
            snapshot_invoer(dossier, bron),
            ouder,
            **({} if eigen is None else asdict(eigen)),
        )
        opdracht = start_in_dossier(dossier, made.run.id, provider) if made.created else None
        try:
            # Een gelijktijdig gewist snapshot of ouder is ook hier niet-gevonden.
            samenvatting = analysis_read.analyse_in_dossier(
                dossier, made.run.id, effect_id=security.id
            ).samenvatting
        except InvalidSnapshotError as error:
            raise SnapshotNotFoundError(str(error)) from None
        antwoord = NieuweAnalyse.van(samenvatting, _snapshots(dossier, security))
        return made, antwoord, opdracht


def analyse_snapshots(open_dossier: OpenDossier, effect_id: UUID) -> tuple[AnalyseSnapshot, ...]:
    """De toegelaten snapshots van het aandeel, laatst vastgelegd eerst."""
    with open_dossier() as dossier:
        return _snapshots(dossier, dossier.securities.get_security(effect_id))


def _snapshots(dossier: Dossier, security: Security) -> tuple[AnalyseSnapshot, ...]:
    snapshots = dossier.evidence.snapshots(security.company_id)
    runs = dossier.analytics.voor_effect(security.id)
    vastgelegd = {snapshot.id: snapshot.recorded_at for snapshot in snapshots}
    grens = vastgelegd.get(runs[0].snapshot_id) if runs else None
    toegelaten = [
        snapshot
        for snapshot in snapshots
        if slotkoersweigering(dossier, security, snapshot) is None
    ]
    return tuple(
        AnalyseSnapshot(
            snapshot.id,
            snapshot.reference_date,
            snapshot.recorded_at,
            grens is not None and snapshot.recorded_at > grens,
        )
        for snapshot in sorted(toegelaten, key=lambda s: s.recorded_at, reverse=True)
    )
