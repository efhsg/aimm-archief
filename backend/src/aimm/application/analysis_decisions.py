"""Transacties voor advies en gebruikersbeslissingen bij opgeslagen analyses."""

from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

from aimm.analysebronnen import Adviescitaat
from aimm.application.aanbeveling_validatie import geldigheid
from aimm.application.analysis_read import dossier_run
from aimm.application.use_cases import OpenDossier
from aimm.equity_intelligence.api import check_onderbouwing
from aimm.equity_intelligence.contracts import (
    Aanbeveling,
    AanbevelingInput,
    AannameInput,
    Beslissing,
    BeslissingInput,
    Bronvermelding,
    DragendeAanname,
    InvalidOnderbouwingError,
    Onderbouwingsregel,
)
from aimm.evidence.contracts import (
    Citation,
    DocumentNotFoundError,
    PassageNotFoundError,
    Snapshot,
    SnapshotDocument,
    SnapshotPassage,
)


def adviescitaat(citaat: Citation, document: SnapshotDocument | None) -> Adviescitaat:
    herkomst = document.origins[0] if document and document.origins else None
    return Adviescitaat(
        citaat.document_id,
        citaat.position,
        citaat.extraction_run,
        citaat.location,
        citaat.text,
        document.filename if document else f"{citaat.document_id} (documentnaam niet vastgelegd)",
        herkomst.final_url if herkomst else None,
        herkomst.published_on if herkomst else None,
    )


def adviescitaten(
    effect_id: UUID, snapshot: Snapshot, citaten: Iterable[Citation]
) -> dict[UUID, Adviescitaat]:
    context = snapshot.analysis
    documenten = context.documents if context and context.security_id == effect_id else {}
    return {c.id: adviescitaat(c, documenten.get(c.document_id)) for c in citaten}


def documentmelding(snapshot: Snapshot, effect_id: UUID) -> str | None:
    context = snapshot.analysis
    melding: str | None = "Documenten niet actueel: onbekend (geen vastgelegde dekking)"
    if context and context.security_id == effect_id:
        actualiteit = context.freshness
        if actualiteit.status == "actueel":
            melding = None
        else:
            reden = actualiteit.reason or ", ".join(actualiteit.missing)
            melding = (
                "Documenten niet actueel: "
                + ("onbekend · " if actualiteit.status == "onbekend" else "")
                + reden
            )
    return melding


def aanbeveling_vastleggen(
    open_dossier: OpenDossier,
    run_id: UUID,
    advies: AanbevelingInput,
    *,
    opdracht_id: UUID | None = None,
    passages: Mapping[tuple[UUID, int], SnapshotPassage] | None = None,
) -> Aanbeveling:
    """Leg de aanbeveling vast in één transactie met de citaten van haar onderbouwing.

    Elke bron moet een snapshotpassage van de run zijn (`Evidence.snapshot_passages`), ook
    met meegegeven `passages`, en dezelfde tekst en uitleesrevisie hebben als de adviesbeurt
    las; Evidence legt tekst, vindplaats en extractierevisie vast. Een ongeldige bron legt
    niets vast.
    """
    delen = check_onderbouwing(advies.onderbouwing)
    now = datetime.now(UTC)
    with open_dossier() as dossier:
        run = dossier_run(dossier, run_id)
        if run.geen_oordeel:
            raise ValueError(run.geen_oordeel)
        if opdracht_id is not None:
            if dossier.opdrachten is None:
                raise ValueError("Opdrachtopslag ontbreekt")
            opdracht = dossier.opdrachten.laatste(run_id, lock=True)
            if opdracht is None or opdracht.id != opdracht_id or opdracht.status != "bezig":
                raise ValueError("Opdracht is ingehaald")
        security = dossier.securities.get_security(run.effect_id)
        snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
        melding = documentmelding(snapshot, run.effect_id)
        vereist = geldigheid(run, advies)
        # De bronregel geldt altijd tegen het snapshot van de run; meegegeven passages (wat de
        # adviesbeurt las) kunnen die alleen verder beperken, nooit verruimen.
        van_run = {
            (p.passage.document_id, p.passage.position): p
            for p in dossier.evidence.snapshot_passages(run.effect_id, snapshot)
        }
        gebruikt = van_run if passages is None else passages
        citaten: dict[tuple[UUID, int], Citation] = {}
        for bron in vereist:
            key = (bron.document_id, bron.positie)
            if key not in van_run or key not in gebruikt:
                raise InvalidOnderbouwingError("Bron komt niet uit de snapshotpassages van de run")
            try:
                citaat = dossier.evidence.cite(
                    run.effect_id, bron.document_id, bron.positie, now, snapshot=snapshot
                )
            except DocumentNotFoundError:
                raise InvalidOnderbouwingError("Bron hoort niet meer bij dit aandeel") from None
            except PassageNotFoundError:
                raise InvalidOnderbouwingError("De gebruikte bronpassage ontbreekt") from None
            gelezen = gebruikt[key]
            if citaat.extraction_run != gelezen.revision or citaat.text != gelezen.passage.text:
                raise InvalidOnderbouwingError("Extractierevisie gewijzigd; stel opnieuw op")
            citaten[key] = citaat
        regels: list[Onderbouwingsregel] = []
        for deel in delen:
            bronnen: list[Bronvermelding] = []
            for bron in deel.bronnen:
                citaat = citaten[bron.document_id, bron.positie]
                bronnen.append(Bronvermelding(bron.document_id, bron.positie, citaat.id))
            regels.append(
                Onderbouwingsregel(deel.veld, deel.tekst, tuple(bronnen), deel.datum, deel.drempel)
            )
        aannames = tuple(
            DragendeAanname(
                a.aanname,
                a.anker,
                a.bereik,
                a.tegenbewijs,
                a.omslagvoorwaarde,
                tuple(
                    Bronvermelding(b.document_id, b.positie, citaten[b.document_id, b.positie].id)
                    for b in a.bronnen
                ),
            )
            for a in advies.dragende_aannames
            if isinstance(a, AannameInput)
        )
        record = dossier.equity_intelligence.recommend(
            run.id,
            advies,
            now,
            tuple(regels),
            aannames,
            documentmelding=melding,
            citaten=adviescitaten(run.effect_id, snapshot, citaten.values()),
        )
        if opdracht_id is not None and dossier.opdrachten is not None and opdracht is not None:
            dossier.opdrachten.bewaar(
                replace(opdracht, status="gereed", reden=melding, aanbeveling_id=record.id)
            )
        return record


def beslissing_vastleggen(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, keuze: BeslissingInput
) -> Beslissing:
    with open_dossier() as dossier:
        run = dossier_run(dossier, run_id, effect_id)
        return dossier.equity_intelligence.decide(run.id, keuze, datetime.now(UTC))
