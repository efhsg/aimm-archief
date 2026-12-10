"""Een snapshot, analyse of document verwijderen, met precies wat ervan afhangt.

Eén transactie onder Application: Equity Intelligence wist adviezen en beslissingen (en geeft
de citaten), Analytics de runs (de aanbevelingsopdrachten gaan mee), Evidence de citaten en zo
nodig het snapshot, elk via een eigen databasefunctie (migratie 0031). Alleen als de te wissen
analyses gelijk zijn aan de bevestigde lijst; anders, of als intussen een variant, advies of
analyse op het snapshot bijkwam, blijft alles staan (AnalysesGewijzigdError met de actuele
lijst). Geen webrequest.

Een document (`document_verwijderen`) verdwijnt met alles erop als niets blijvends het gebruikt;
anders trekt het in. De bevestigde uitkomst toetst Application, de aantallen de databasefunctie
onder de documentlock.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID

from aimm.analytics.run_contracts import Run, RunInGebruikError
from aimm.application.analysis_read import analysenummers, dossier_run
from aimm.application.nieuwe_analyse import SnapshotNotFoundError
from aimm.application.use_cases import (
    DocumentFileLock,
    Dossier,
    OpenDossier,
    OpenEvidence,
    _source_listings,
    remove_unused_file,
)
from aimm.evidence.api import DocumentStorage
from aimm.evidence.contracts import (
    Document,
    DocumentUse,
    InvalidSnapshotError,
    SnapshotInUseError,
)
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


# --- Een document --------------------------------------------------------------------------

type Uitkomst = Literal["verwijderen", "intrekken"]


@dataclass(frozen=True, slots=True)
class Tegenhouder:
    """Een keuze met `begrip` en `periode`, een snapshot met `peildatum`, een citaat met
    `analysenummer` (leeg als de run niet gevonden is) of een notitie die het document citeert;
    `id` is dat van de keuze, het snapshot, het citaat of de notitie. De frontend maakt er
    tekst van."""

    soort: Literal["keuze", "snapshot", "citaat", "notitie"]
    id: UUID
    begrip: str | None = None
    periode: str | None = None
    peildatum: date | None = None
    analysenummer: int | None = None


@dataclass(frozen=True, slots=True)
class Gevolgen:
    """Wat verwijderen nu doet: met tegenhouders intrekken, anders verwijderen met de
    waarnemingen (ook ingetrokken) en de ingetrokken keuzes erop."""

    waarnemingen: int
    ingetrokken_keuzes: int
    tegenhouders: tuple[Tegenhouder, ...]

    @property
    def uitkomst(self) -> Uitkomst:
        return "intrekken" if self.tegenhouders else "verwijderen"


@dataclass(frozen=True, slots=True)
class Bevestiging:
    """Wat Erwin bevestigde: de uitkomst en, bij verwijderen, de aantallen die meegaan."""

    uitkomst: Uitkomst
    waarnemingen: int = 0
    ingetrokken_keuzes: int = 0


@dataclass(frozen=True, slots=True)
class Ingetrokken:
    document: Document
    tegenhouders: tuple[Tegenhouder, ...]


class GevolgenGewijzigdError(Exception):
    """Verwijderen zou meer wissen dan bevestigd, of intrekken werd verwijderen; er is niets
    gewijzigd (HTTP 409 met de actuele gevolgen)."""

    def __init__(self, gevolgen: Gevolgen) -> None:
        super().__init__("De gevolgen van verwijderen zijn intussen gewijzigd; bevestig opnieuw")
        self.gevolgen = gevolgen


def document_verwijderen(  # noqa: PLR0913, PLR0917 — transacties en bestandsopslag blijven expliciet
    open_dossier: OpenDossier,
    open_evidence: OpenEvidence,
    storage: DocumentStorage,
    file_lock: DocumentFileLock,
    security_id: UUID,
    document_id: UUID,
    bevestiging: Bevestiging | None,
) -> Ingetrokken | None:
    """Verwijder het document met alles erop in één transactie, of trek het in.

    Onder de exclusieve documentlock: met een tegenhouder (keuze, snapshot of citaat) trekt
    het document in en blijft alles staan; herhalen wijzigt niets. Zonder tegenhouder alleen
    als Erwin verwijderen bevestigde met minstens de actuele aantallen; anders, of na een
    bevestiging om in te trekken, volgt GevolgenGewijzigdError zonder wijziging. Na de commit
    ruimt Application het bestand op als geen document het nog gebruikt; mislukt dat, dan blijft
    alleen het bestand achter. Een onbekend aandeel of document, of een van een ander aandeel,
    geeft niet-gevonden en wijzigt niets.
    """
    with open_dossier() as dossier:
        security = dossier.securities.get_security(security_id)
        now = datetime.now(UTC)
        owner = dossier.evidence.document_owner(
            security.id, document_id, _source_listings(security, now, strict=False)
        )
        use = dossier.evidence.document_use(owner, document_id)
        document, _ = dossier.evidence.extraction_source(owner, document_id)
        dossier.evidence.protect_currency_document(document)
        gevolgen = _gevolgen(dossier, security.id, use)
        if gevolgen.tegenhouders:
            document = dossier.evidence.withdraw_document(owner, document_id)
            return Ingetrokken(document, gevolgen.tegenhouders)
        if bevestiging is None or bevestiging.uitkomst != "verwijderen":
            raise GevolgenGewijzigdError(gevolgen)
        # Alleen de databasefunctie toetst de aantallen, onder het documentslot: meer verlies
        # dan bevestigd geeft 409 met de actuele gevolgen.
        removed = dossier.evidence.delete_document(
            owner, document_id, bevestiging.waarnemingen, bevestiging.ingetrokken_keuzes
        )
        if removed is None:
            raise GevolgenGewijzigdError(
                _gevolgen(
                    dossier,
                    security.id,
                    dossier.evidence.document_use(security.id, document_id, lock=False),
                )
            )
        sha256, storage_ref = removed
    # Hier is het verwijderen gecommit; niets hierna draait het terug.
    remove_unused_file(
        open_evidence, storage, file_lock, sha256, storage_ref, f"document {document_id}"
    )
    return None


def documenten(
    open_dossier: OpenDossier, security_id: UUID, snapshot_id: UUID | None = None
) -> tuple[tuple[Document, Gevolgen], ...]:
    """De documenten van dit aandeel, nieuwste eerst, elk met de gevolgen van verwijderen."""
    with open_dossier() as dossier:
        security = dossier.securities.get_security(security_id)
        documents = (
            dossier.evidence.snapshot_documents(security.company_id, snapshot_id)
            if snapshot_id is not None
            else dossier.evidence.scoped_documents(
                security.id, _source_listings(security, datetime.now(UTC), strict=False)
            )
        )
        return tuple(
            (
                document,
                _gevolgen(
                    dossier,
                    security.id,
                    dossier.evidence.document_use(security.id, document.id, lock=False),
                ),
            )
            for document in documents
        )


def _gevolgen(dossier: Dossier, security_id: UUID, use: DocumentUse) -> Gevolgen:
    """De tegenhouders; een citaat krijgt het nummer van zijn analyse."""
    tegenhouders = [
        Tegenhouder(b.kind, b.id, b.begrip, b.periode, b.peildatum) for b in use.blockers
    ]
    if use.citations:
        runs = dossier.equity_intelligence.citing_runs(use.citations)
        nummer = analysenummers(dossier.analytics.voor_effect(security_id))
        for citaat in use.citations:
            run = runs.get(citaat)
            tegenhouders.append(
                Tegenhouder("citaat", citaat, analysenummer=nummer.get(run) if run else None)
            )
    return Gevolgen(use.observations, use.withdrawn_choices, tuple(tegenhouders))
