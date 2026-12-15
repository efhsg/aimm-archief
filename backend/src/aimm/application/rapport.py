"""Een opgeslagen analyse met de gekozen adviesversie lezen en buiten de transactie tekenen."""

from typing import Literal
from uuid import UUID

from aimm.application.analysis_read import RAPPORT_REKENVERSIE, Rapportbron, dossier_run
from aimm.application.use_cases import OpenDossier
from aimm.report import ReportError, render, schema8

type Advieskeuze = UUID | Literal["geen"] | None


class RapportGeweigerdError(ValueError):
    """Geen rapport voor deze analyse; de melding noemt de oorzaak (HTTP 409)."""


def _lees(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, aanbeveling_id: Advieskeuze = None
) -> Rapportbron:
    with open_dossier() as dossier:
        run = dossier_run(dossier, run_id, effect_id)
        if run.calculation_version < RAPPORT_REKENVERSIE:
            raise RapportGeweigerdError(
                f"Rekenversie {run.calculation_version}: het rapport vereist rekenversie "
                f"{RAPPORT_REKENVERSIE}. Maak een nieuwe analyse."
            )
        advies = (
            None
            if aanbeveling_id == "geen"
            else dossier.equity_intelligence.adviesversie(run.id, aanbeveling_id)
        )
        if isinstance(aanbeveling_id, UUID) and advies is None:
            raise RapportGeweigerdError("Aanbeveling hoort niet bij deze analyse")
        return Rapportbron(run, advies)


def rapport_pdf(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, *, aanbeveling_id: Advieskeuze = None
) -> bytes:
    """De PDF van het rapport; RapportGeweigerdError met de oorzaak als er geen rapport kan
    zijn. Leest alleen en doet geen webrequest."""
    gelezen = _lees(open_dossier, effect_id, run_id, aanbeveling_id)
    try:
        data = schema8(gelezen.invoer())
    except ValueError as error:
        raise RapportGeweigerdError(f"Onvolledige of ongeldige invoer: {error}") from None
    except (KeyError, IndexError, TypeError, ArithmeticError) as error:
        # Een opgeslagen veld ontbreekt of heeft een andere vorm dan schema 8 vraagt.
        oorzaak = (
            f"veld {error} ontbreekt in de opgeslagen run"
            if isinstance(error, KeyError)
            else f"{type(error).__name__}: {error}"
        )
        raise RapportGeweigerdError(f"Onvolledige of ongeldige invoer: {oorzaak}") from None
    try:
        return render(data)
    except ReportError as error:
        raise RapportGeweigerdError(f"Het rapport past niet: {error}") from None
