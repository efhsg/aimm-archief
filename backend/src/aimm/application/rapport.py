"""Het vijfpagina-rapport van een opgeslagen analyse (R2): lezen, schema 8 en renderen.

Dit is de enige adapter naar schema 8 van de rapportmodule. De use-case leest run, effect,
snapshot (`snapshot_id` van de run), de nieuwste aanbeveling, de laatste aanbevelingsopdracht
en de citaten met hun documenten in één korte leestransactie, en rendert daarna buiten elke
transactie. Er wordt niets nagerekend: elke financiële waarde komt uit de opgeslagen run
(rekenversie 5) of uit het snapshot; deze module rondt alleen af voor weergave, kiest teksten
en meldt lacunes.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from aimm.analytics.run_contracts import Run
from aimm.application.analysis_read import dossier_run
from aimm.application.rapport_schema import (
    Rapportinvoer,
    koersvenster,
    p0_waarde,
    schema8,
    volgmoment,
)
from aimm.application.use_cases import (
    WISSELKOERS_ONTBREEKT,
    Dossier,
    OpenDossier,
    _source_listings,
    koers_omgerekend,
)
from aimm.evidence.contracts import (
    CloseRange,
    CloseRangeSplitError,
    FiscalPeriod,
    PriceObservation,
    Snapshot,
)
from aimm.report import ReportError, render
from aimm.securities.contracts import Security

RAPPORT_REKENVERSIE = 5


class RapportGeweigerdError(ValueError):
    """Geen rapport voor deze analyse; de melding noemt de oorzaak (HTTP 409)."""


def _kalender(dossier: Dossier, security: Security, snapshot: Snapshot) -> tuple[FiscalPeriod, ...]:
    if snapshot.calendar is not None:
        return snapshot.calendar
    return dossier.evidence.fiscal_years(
        _source_listings(security, datetime.now(UTC), strict=False)
    )


def _lees(open_dossier: OpenDossier, effect_id: UUID, run_id: UUID) -> Rapportinvoer:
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
        aanbevelingen = dossier.equity_intelligence.recommendations(run.id)
        # Zonder aanbeveling, of als de nieuwste geen onderbouwing heeft, volgt het rapport
        # de modelzone (M); een oudere onderbouwde aanbeveling telt dan niet.
        nieuwste = aanbevelingen[0] if aanbevelingen and aanbevelingen[0].onderbouwing else None
        snapshot = dossier.evidence.snapshot(security.company_id, run.snapshot_id)
        regels = () if nieuwste is None else nieuwste.onderbouwing
        ids = tuple(b.citaat_id for regel in regels for b in regel.bronnen)
        citaten = dossier.evidence.citations(ids)
        documenten = {d.id: d for d in dossier.evidence.documents(effect_id)}
        kalender = _kalender(dossier, security, snapshot)
        koersbereik, koersbereik_reden = _koersbereik(dossier, security, run, snapshot)
    return Rapportinvoer(
        security,
        run,
        snapshot,
        nieuwste,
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
        # Elke dag in de rekenvaluta van het snapshot, vóór minimum en maximum.
        if prijs.close is None:
            return None
        gevonden = koers_omgerekend(snapshot, prijs.close, prijs.currency, prijs.trade_date)
        if gevonden is None:
            return prijs.close
        if gevonden[0].waarde is None:
            redenen.append(gevonden[0].reden or WISSELKOERS_ONTBREEKT)
        return gevonden[0].waarde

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
        kalender = _kalender(dossier, security, snapshot)
    try:
        return volgmoment(Rapportinvoer(security, run, snapshot, None, {}, {}, kalender=kalender))
    except ValueError, KeyError, TypeError, ArithmeticError:
        return None


def rapport_pdf(open_dossier: OpenDossier, effect_id: UUID, run_id: UUID) -> bytes:
    """De PDF van het rapport; RapportGeweigerdError met de oorzaak als er geen rapport kan
    zijn. Leest alleen en doet geen webrequest."""
    gelezen = _lees(open_dossier, effect_id, run_id)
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
