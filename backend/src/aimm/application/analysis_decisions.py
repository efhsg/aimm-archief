"""Transacties voor advies en gebruikersbeslissingen bij opgeslagen analyses."""

from datetime import UTC, datetime
from uuid import UUID

from aimm.application.analysis_read import dossier_run, koopstatus
from aimm.application.use_cases import OpenDossier
from aimm.equity_intelligence.api import check_onderbouwing
from aimm.equity_intelligence.contracts import (
    Aanbeveling,
    AanbevelingInput,
    Beslissing,
    BeslissingInput,
    Bronvermelding,
    InvalidOnderbouwingError,
    Onderbouwingsregel,
)
from aimm.evidence.contracts import DocumentNotFoundError, PassageNotFoundError


def aanbeveling_vastleggen(
    open_dossier: OpenDossier, run_id: UUID, advies: AanbevelingInput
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
        if advies.uitkomst == "KOPEN" and koopstatus(run) != "q gehaald":
            raise ValueError("KOPEN vereist q gehaald")
        regels: list[Onderbouwingsregel] = []
        for deel in delen:
            bronnen: list[Bronvermelding] = []
            for bron in deel.bronnen:
                try:
                    dossier.evidence.passage(run.effect_id, bron.document_id, bron.positie)
                    citaat = dossier.evidence.cite(
                        run.effect_id, bron.document_id, bron.positie, now
                    )
                except DocumentNotFoundError:
                    raise InvalidOnderbouwingError(
                        f"{deel.veld}: document {bron.document_id} hoort niet bij dit effect"
                    ) from None
                except PassageNotFoundError:
                    raise InvalidOnderbouwingError(
                        f"{deel.veld}: positie {bron.positie} bestaat niet in document "
                        f"{bron.document_id}"
                    ) from None
                bronnen.append(Bronvermelding(bron.document_id, bron.positie, citaat.id))
            regels.append(Onderbouwingsregel(deel.veld, deel.tekst, tuple(bronnen)))
        return dossier.equity_intelligence.recommend(run.id, advies, now, tuple(regels))


def beslissing_vastleggen(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, keuze: BeslissingInput
) -> Beslissing:
    with open_dossier() as dossier:
        run = dossier_run(dossier, run_id, effect_id)
        return dossier.equity_intelligence.decide(run.id, keuze, datetime.now(UTC))
