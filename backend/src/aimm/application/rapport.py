"""Het vijfpagina-rapport van een opgeslagen analyse (R2): lezen, schema 8 en renderen.

Dit is de enige adapter naar schema 8 van de rapportmodule. De use-case leest run, effect,
snapshot (`snapshot_id` van de run), de gekozen aanbeveling, de laatste aanbevelingsopdracht
en de citaten met hun documenten in één korte leestransactie, en rendert daarna buiten elke
transactie. Er wordt niets nagerekend: elke financiële waarde komt uit de opgeslagen run
(rekenversie 5) of uit het snapshot; deze module rondt alleen af voor weergave, kiest teksten
en meldt lacunes.
"""

from decimal import Decimal
from typing import Literal
from uuid import UUID

from aimm.analytics.analyse import dagkoers, koersvenster, p0_waarde
from aimm.analytics.run_contracts import Run
from aimm.application.analysis_read import dossier_run
from aimm.application.rapport_schema import (
    Rapportinvoer,
    schema8,
    volgmoment,
)
from aimm.application.use_cases import (
    Dossier,
    OpenDossier,
)
from aimm.evidence.contracts import (
    CloseRange,
    CloseRangeSplitError,
    PriceObservation,
    Snapshot,
)
from aimm.report import ReportError, render
from aimm.securities.contracts import Security

RAPPORT_REKENVERSIE = 5

type Advieskeuze = UUID | Literal["geen"] | None


class RapportGeweigerdError(ValueError):
    """Geen rapport voor deze analyse; de melding noemt de oorzaak (HTTP 409)."""


def _lees(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, aanbeveling_id: Advieskeuze = None
) -> Rapportinvoer:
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
        opdracht = dossier.opdrachten.laatste(run.id) if dossier.opdrachten else None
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
        if opdracht and gekozen and opdracht.aanbeveling_id != gekozen.id:
            opdracht = None
        advies = gekozen if gekozen and gekozen.onderbouwing else None
        snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
        regels = () if advies is None else advies.onderbouwing
        ids = tuple(b.citaat_id for regel in regels for b in regel.bronnen)
        citaten = dossier.evidence.citations(ids)
        documenten = (
            snapshot.analysis.documents
            if snapshot.analysis and snapshot.analysis.security_id == effect_id
            else {}
        )
        kalender = snapshot.calendar or ()
        if run.presentatie is not None and (
            snapshot.analysis is not None
            or run.presentatie.bereik is not None
            or run.presentatie.bereik_reden is not None
        ):
            koersbereik, koersbereik_reden = run.presentatie.bereik, run.presentatie.bereik_reden
        elif any(
            v.concept == "slotkoers"
            and v.on_date == snapshot.reference_date
            and len(v.sources) == 1
            and v.sources[0].price_version is not None
            for v in snapshot.values
        ):
            koersbereik, koersbereik_reden = _koersbereik(dossier, security, run, snapshot)
        else:
            koersbereik, koersbereik_reden = None, None
    return Rapportinvoer(
        security,
        run,
        snapshot,
        advies,
        citaten,
        documenten,
        koersbereik,
        kalender,
        aanbeveling_aanwezig=bool(aanbevelingen),
        opdracht=opdracht,
        koersbereik_reden=koersbereik_reden,
    )


def _koersbereik(
    dossier: Dossier, security: Security, run: Run, snapshot: Snapshot
) -> tuple[CloseRange | None, str | None]:
    """Het koersbereik uit de levering en bronrevisie van de vastgelegde P0, alleen als die
    eenduidig herleidbaar zijn tot een notering van dit aandeel; anders None (een lacune).
    Daarnaast de reden bij een splitsing of een ontbrekende omrekening in het venster."""
    try:
        waarde = p0_waarde(run, snapshot)
        begin, eind = koersvenster(run)
    except ValueError:
        return None, None  # schema8 meldt de oorzaak
    if waarde is None or waarde.concept != "slotkoers":
        return None, None
    redenen: list[str] = []

    def omgerekend(prijs: PriceObservation) -> Decimal | None:
        return dagkoers(snapshot, prijs, redenen)

    try:
        bereik = dossier.evidence.close_range(waarde, begin, eind, omgerekend)
    except CloseRangeSplitError as error:
        return None, str(error)
    if redenen:
        return None, redenen[0]
    if bereik is None or bereik.listing_id not in {n.id for n in security.listings}:
        return None, None
    return bereik, None


def volgmoment_van(open_dossier: OpenDossier, effect_id: UUID, run_id: UUID) -> str | None:
    """Het volgmoment zoals het rapport het toont; None als de run het niet draagt (een
    oudere rekenversie of een ontbrekend veld). Leest alleen, zonder netwerk."""
    with open_dossier() as dossier:
        security = dossier.securities.get_security(effect_id)
        run = dossier_run(dossier, run_id, effect_id)
        if run.calculation_version < RAPPORT_REKENVERSIE:
            return None
        snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
        kalender = snapshot.calendar or ()
    try:
        return volgmoment(Rapportinvoer(security, run, snapshot, None, {}, {}, kalender=kalender))
    except ValueError, KeyError, TypeError, ArithmeticError:
        return None


def rapport_pdf(
    open_dossier: OpenDossier, effect_id: UUID, run_id: UUID, *, aanbeveling_id: Advieskeuze = None
) -> bytes:
    """De PDF van het rapport; RapportGeweigerdError met de oorzaak als er geen rapport kan
    zijn. Leest alleen en doet geen webrequest."""
    gelezen = _lees(open_dossier, effect_id, run_id, aanbeveling_id)
    try:
        data = schema8(gelezen)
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
