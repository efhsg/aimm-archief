"""Een opgeslagen analyse met de gekozen adviesversie lezen en buiten de transactie tekenen."""

from typing import Literal
from uuid import UUID

from aimm.application.analysis_read import RAPPORT_REKENVERSIE, Rapportbron, dossier_run
from aimm.application.use_cases import OpenDossier, met_historische_koersen
from aimm.report import ReportError, render, schema8

type Advieskeuze = UUID | Literal["geen"] | None


class RapportGeweigerdError(ValueError):
    """Geen rapport voor deze analyse; de melding noemt de oorzaak (HTTP 409)."""


def _lees(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, aanbeveling_id: Advieskeuze = None
) -> Rapportbron:
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        run = dossier_run(dossier, run_id, effect_id)
        if run.calculation_version < RAPPORT_REKENVERSIE:
            raise RapportGeweigerdError(
                f"Rekenversie {run.calculation_version}: het rapport vereist rekenversie "
                f"{RAPPORT_REKENVERSIE}. Maak een nieuwe analyse."
            )
        # Eerst de opdracht: legt de adviesopdracht tussen beide lezingen aanbeveling en status
        # `gereed` vast, dan ziet de tweede lezing die aanbeveling al.
        opdracht = (
            dossier.opdrachten.laatste(run.id)
            if dossier.opdrachten and not isinstance(aanbeveling_id, UUID)
            else None
        )
        # Een scherm zonder advies blijft bij de modelzone, ook na een eerste advies.
        aanbevelingen = (
            () if aanbeveling_id == "geen" else dossier.equity_intelligence.recommendations(run.id)
        )
        # Een expliciete versie moet bij deze run horen. Dezelfde versie levert
        # oordeel, onderbouwing en citaatverwijzingen, ook na een latere adviesbeurt.
        gekozen = next(
            (a for a in aanbevelingen if aanbeveling_id is None or a.id == aanbeveling_id), None
        )
        if isinstance(aanbeveling_id, UUID) and gekozen is None:
            raise RapportGeweigerdError("Aanbeveling hoort niet bij deze analyse")
        # Ook 'geen' heeft een opdrachtstatus zolang er geen advies aan die opdracht hangt.
        if opdracht and opdracht.aanbeveling_id != (gekozen.id if gekozen else None):
            opdracht = None
        advies = gekozen if gekozen and gekozen.onderbouwing else None
        snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
        if run.presentatie is None:
            snapshot = met_historische_koersen(dossier, snapshot, effect_id)
        regels = () if advies is None else advies.onderbouwing
        ids = tuple(b.citaat_id for regel in regels for b in regel.bronnen)
        citaten = dossier.evidence.citations(ids) if ids else {}
        documenten = (
            snapshot.analysis.documents
            if snapshot.analysis and snapshot.analysis.security_id == effect_id
            else {}
        )
    return Rapportbron(
        security,
        run,
        snapshot,
        advies,
        citaten,
        documenten,
        aanbeveling_aanwezig=bool(aanbevelingen),
        opdracht=opdracht,
    )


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
