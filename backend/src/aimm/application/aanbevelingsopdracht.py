"""Korte transacties rond zoeken, extractie en één headless adviesbeurt."""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from pydantic import ValidationError

from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht, AdviesSchrijver
from aimm.application.aanbeveling_invoer import lees_aanbeveling
from aimm.application.aanbeveling_prompt import SCHEMA, vraag
from aimm.application.analysis_decisions import aanbeveling_vastleggen
from aimm.application.analysis_read import dossier_run
from aimm.application.use_cases import Dossier, OpenDossier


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
    actualiseren: Callable[[], None],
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
            actualiseren()
        with open_dossier() as dossier:
            actueel = dossier.evidence.document_actualiteit(run.effect_id, peildatum)
            if actueel.status != "actueel":
                raise ValueError(
                    "Documenten niet actueel: " + (actueel.reason or ", ".join(actueel.missing))
                )
            passages = dossier.evidence.aanbevelingspassages(run.effect_id, peildatum)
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
