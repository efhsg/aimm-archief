"""Transacties voor advies en gebruikersbeslissingen bij opgeslagen analyses."""

from datetime import UTC, datetime
from uuid import UUID

from aimm.application.analysis_read import dossier_run, koopstatus
from aimm.application.use_cases import OpenDossier
from aimm.equity_intelligence.contracts import (
    Aanbeveling,
    AanbevelingInput,
    Beslissing,
    BeslissingInput,
)


def aanbeveling_vastleggen(
    open_dossier: OpenDossier, run_id: UUID, advies: AanbevelingInput
) -> Aanbeveling:
    with open_dossier() as dossier:
        run = dossier_run(dossier, run_id)
        if advies.uitkomst == "KOPEN" and koopstatus(run) != "q gehaald":
            raise ValueError("KOPEN vereist q gehaald")
        return dossier.equity_intelligence.recommend(run.id, advies, datetime.now(UTC))


def beslissing_vastleggen(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, keuze: BeslissingInput
) -> Beslissing:
    with open_dossier() as dossier:
        run = dossier_run(dossier, run_id, effect_id)
        return dossier.equity_intelligence.decide(run.id, keuze, datetime.now(UTC))
