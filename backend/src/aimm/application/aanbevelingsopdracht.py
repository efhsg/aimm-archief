"""Korte transacties rond zoeken, extractie en één headless adviesbeurt."""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
from time import monotonic, sleep
from uuid import UUID, uuid4

from pydantic import ValidationError

from aimm.analytics.run_contracts import Run
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht, AdviesSchrijver
from aimm.application.aanbeveling_invoer import lees_aanbeveling
from aimm.application.aanbeveling_prompt import SCHEMA, vraag
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.analysis_read import dossier_run
from aimm.application.use_cases import Dossier, OpenDossier, ZoekrunLooptError
from aimm.evidence.contracts import DocumentPassage

_EXTRACTIE_WACHTTIJD = 180.0
_POLL_INTERVAL = 1.0
# Een lopende zoekrun eindigt binnen de time-out van de zoekbeurt (900 s) plus het ophalen.
_ZOEKRUN_WACHTTIJD = 1200.0


def start(
    open_dossier: OpenDossier,
    effect_id: UUID,
    run_id: UUID,
    provider: str,
) -> Aanbevelingsopdracht:
    with open_dossier() as dossier:
        dossier.securities.get_security(effect_id)
        dossier_run(dossier, run_id, effect_id)
        return start_in_dossier(dossier, run_id, provider)


def start_in_dossier(dossier: Dossier, run_id: UUID, provider: str) -> Aanbevelingsopdracht:
    """Bewaar de opdracht binnen de transactie die ook haar nieuwe run bewaart."""
    if dossier.opdrachten is None:
        raise ValueError("Opdrachtopslag ontbreekt")
    opdracht = Aanbevelingsopdracht(run_id, uuid4(), datetime.now(UTC), "bezig", None, provider)
    dossier.opdrachten.start(opdracht)
    return opdracht


def uitvoer(
    open_dossier: OpenDossier,
    opdracht: Aanbevelingsopdracht,
    schrijver: AdviesSchrijver,
    actualiseren: Callable[[bool], None],
) -> None:
    versie, model = None, None
    try:
        with open_dossier() as dossier:
            if dossier.opdrachten is None:
                raise ValueError("Opdrachtopslag ontbreekt")
            if dossier.opdrachten.laatste(opdracht.run_id) != opdracht:
                return
            run = dossier_run(dossier, opdracht.run_id)
            peildatum = date.fromisoformat(str(run.opgeloste_invoer["snapshot_peildatum"]))
            actueel = dossier.evidence.document_actualiteit(run.effect_id, peildatum)
        if actueel.status != "actueel":
            actualiseren(False)
            with open_dossier() as dossier:
                actueel = dossier.evidence.document_actualiteit(run.effect_id, peildatum)
            if actueel.status == "verouderd":
                _extra_zoekbeurt(open_dossier, run, peildatum, actualiseren)
        passages = _wacht_op_passages(open_dossier, opdracht, run, peildatum)
        if passages is None:
            return
        beurt = schrijver.read_json(SCHEMA, vraag(run, passages))
        versie, model = beurt.cli_version, beurt.model
        if beurt.reason:
            raise ValueError(beurt.reason)
        try:
            advies = lees_aanbeveling(beurt.output)
        except ValidationError:
            raise ValueError("Ongeldige aanbevelingsuitvoer: verwacht AanbevelingInput") from None
        advies = replace(advies, auteur=f"AIMM · {opdracht.provider} {model} · {date.today()}")
        with open_dossier() as dossier:
            if dossier.opdrachten is None:
                raise ValueError("Opdrachtopslag ontbreekt")
            laatste = dossier.opdrachten.laatste(run.id, lock=True)
            if laatste is None or laatste.id != opdracht.id:
                return
            dossier.opdrachten.bewaar(replace(laatste, cli_versie=versie, model=model))
        aanbeveling_vastleggen(
            open_dossier,
            run.id,
            advies,
            opdracht_id=opdracht.id,
            passages={(p.document_id, p.position): (p, r) for p, r in passages},
        )
    except Exception as error:
        # Provideradapters geven alleen vaste foutredenen; geen stderr of ruwe uitvoer.
        reden = str(error) if isinstance(error, ValueError) else "Aanbevelingsopdracht afgebroken"
        with open_dossier() as dossier:
            if dossier.opdrachten is None:
                raise
            laatste = dossier.opdrachten.laatste(opdracht.run_id, lock=True)
            if laatste is not None and laatste.id == opdracht.id:
                dossier.opdrachten.bewaar(
                    replace(laatste, status="mislukt", reden=reden, cli_versie=versie, model=model)
                )


def _extra_zoekbeurt(
    open_dossier: OpenDossier,
    run: Run,
    peildatum: date,
    actualiseren: Callable[[bool], None],
) -> None:
    """Precies één extra zoekbeurt, alleen voor de perioden die dan nog ontbreken. Loopt een
    andere, nieuwere zoekrun, dan verwerkt die eerst haar kandidaten; daarna volgt de beurt
    alleen als het dossier nog verouderd is."""
    deadline = monotonic() + _ZOEKRUN_WACHTTIJD
    while True:
        try:
            actualiseren(True)
            return
        except ZoekrunLooptError:
            resterend = deadline - monotonic()
            if resterend <= 0:
                return
        sleep(min(_POLL_INTERVAL, resterend))
        with open_dossier() as dossier:
            if dossier.evidence.document_actualiteit(run.effect_id, peildatum).status != (
                "verouderd"
            ):
                return


def _wacht_op_passages(
    open_dossier: OpenDossier,
    opdracht: Aanbevelingsopdracht,
    run: Run,
    peildatum: date,
) -> tuple[tuple[DocumentPassage, UUID], ...] | None:
    """Dekking kan al opgeslagen zijn terwijl de bijbehorende extractie nog loopt."""
    deadline = monotonic() + _EXTRACTIE_WACHTTIJD
    hertoets_na_extractie = False
    while True:
        with open_dossier() as dossier:
            if dossier.opdrachten is None:
                raise ValueError("Opdrachtopslag ontbreekt")
            laatste = dossier.opdrachten.laatste(opdracht.run_id)
            if laatste is None or laatste.id != opdracht.id:
                return None
            actueel = dossier.evidence.document_actualiteit(run.effect_id, peildatum)
            if actueel.status != "actueel":
                raise ValueError(
                    "Documenten niet actueel: " + (actueel.reason or ", ".join(actueel.missing))
                )
            passages = dossier.evidence.aanbevelingspassages(run.effect_id, peildatum)
            if any(p.document_id == actueel.document_id for p, _ in passages):
                return passages
            if actueel.document_id is None:
                raise ValueError("Document van de nieuwste verwachte periode ontbreekt")
            document, _ = dossier.evidence.extraction_source(run.effect_id, actueel.document_id)
            if document.extraction is None or document.extraction.status != "bezig":
                if (
                    document.extraction is not None
                    and document.extraction.status == "gereed"
                    and not hertoets_na_extractie
                ):
                    # De extractie kan na de passagelezing zijn gecommit. Lees ook
                    # opdracht en actualiteit opnieuw, in een nieuwe transactie.
                    hertoets_na_extractie = True
                    continue
                raise ValueError("Geen passages uit de nieuwste verwachte periode")
        # Een andere opdracht kan het document al hebben toegevoegd; hergebruik haar extractie.
        resterend = deadline - monotonic()
        if resterend <= 0:
            raise ValueError("Wachttijd op extractie van de nieuwste verwachte periode verstreken")
        sleep(min(_POLL_INTERVAL, resterend))
