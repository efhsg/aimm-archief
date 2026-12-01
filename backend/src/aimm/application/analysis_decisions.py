"""Transacties voor advies en gebruikersbeslissingen bij opgeslagen analyses."""

from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, date, datetime
from uuid import UUID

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
    DocumentPassage,
    PassageNotFoundError,
)


def aanbeveling_vastleggen(
    open_dossier: OpenDossier,
    run_id: UUID,
    advies: AanbevelingInput,
    *,
    opdracht_id: UUID | None = None,
    passages: Mapping[tuple[UUID, int], tuple[DocumentPassage, UUID]] | None = None,
) -> Aanbeveling:
    """Leg de aanbeveling vast in één transactie met de citaten van haar onderbouwing.

    Elke bron moet een pagina of passage van een document van hetzelfde effect zijn
    (`Evidence.passage`); Evidence legt tekst, vindplaats en extractierevisie vast. Een
    ongeldige bron legt niets vast.
    """
    delen = check_onderbouwing(advies.onderbouwing)
    now = datetime.now(UTC)
    with open_dossier() as dossier:
        run = dossier_run(dossier, run_id)
        if opdracht_id is not None:
            if dossier.opdrachten is None:
                raise ValueError("Opdrachtopslag ontbreekt")
            opdracht = dossier.opdrachten.laatste(run_id, lock=True)
            if opdracht is None or opdracht.id != opdracht_id or opdracht.status != "bezig":
                raise ValueError("Opdracht is ingehaald")
        peildatum = date.fromisoformat(str(run.opgeloste_invoer["snapshot_peildatum"]))
        actualiteit = dossier.evidence.document_actualiteit(run.effect_id, peildatum)
        # Niet-actuele documenten zijn een melding bij de aanbeveling, geen weigering.
        melding = (
            None
            if actualiteit.status == "actueel"
            else (
                "Documenten niet actueel: " + (actualiteit.reason or ", ".join(actualiteit.missing))
            )
        )
        vereist = geldigheid(run, advies)
        gebruikt = passages
        if gebruikt is None:
            gebruikt = {
                (p.document_id, p.position): (p, revisie)
                for p, revisie in dossier.evidence.aanbevelingspassages(run.effect_id, peildatum)
            }
        citaten: dict[tuple[UUID, int], Citation] = {}
        for bron in vereist:
            key = (bron.document_id, bron.positie)
            if key not in gebruikt:
                raise InvalidOnderbouwingError("Bron komt niet uit de gebruikte passages")
            try:
                citaat = dossier.evidence.cite(run.effect_id, bron.document_id, bron.positie, now)
            except DocumentNotFoundError:
                raise InvalidOnderbouwingError("Bron hoort niet meer bij dit aandeel") from None
            except PassageNotFoundError:
                raise InvalidOnderbouwingError("De gebruikte bronpassage ontbreekt") from None
            passage, revisie = gebruikt[key]
            if citaat.extraction_run != revisie or citaat.text != passage.text:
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
        record = dossier.equity_intelligence.recommend(run.id, advies, now, tuple(regels), aannames)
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
