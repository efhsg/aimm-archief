"""Broncontrole-opdracht: laat de eerste bronpost met één bron nalezen in een extra document.

De knop start de bestaande cijferrun op de geschikte documenten, met de combinaties waaruit
het snapshot de post opbouwt als extra vraag (`Evidence.source_check_target`). De uitkomst
volgt de bestaande route naar Bevestiging; een nieuwe analyse neemt haar mee.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID

from aimm.analytics.run_contracts import Json, Run
from aimm.application.use_cases import Dossier, OpenDossier, _source_listings
from aimm.evidence.contracts import FigureProvider, FigureRun, SourceCheckTarget


@dataclass(frozen=True, slots=True)
class BroncontroleOpdracht:
    """De eerste bronpost binnen de opdracht: pad, periode (kalenderlabel of datum) en het
    aantal documenten dat haar kan nalezen; nul geeft de melding zonder knop."""

    post: str
    periode: str
    documenten: int


class BroncontroleNietMogelijkError(Exception):
    """De eerste bronpost van deze analyse is niet na te lezen; de tekst zegt waarom."""


def _eerste(run: Run) -> dict[str, Json] | None:
    """De eerste bronpost met afstand uit de opgeslagen broncontrole, als die bruikbaar is."""
    controle = run.uitvoer.get("broncontrole") if run.calculation_version >= 9 else None
    if not isinstance(controle, dict) or controle.get("status") != "bruikbaar":
        return None
    posten = controle.get("posten")
    return next(
        (
            p
            for p in (posten if isinstance(posten, list) else [])
            if isinstance(p, dict) and p.get("afstand") is not None
        ),
        None,
    )


def _verwijzing(run: Run) -> tuple[str, str, str | None, date | None] | None:
    """Pad, begrip, periodelabel en datum van de eerste bronpost als die binnen de opdracht
    valt: zekerheid "één bron" en een snapshotverwijzing; anders None."""
    eerste = _eerste(run)
    if eerste is None or eerste.get("zekerheid") != "één bron":
        return None
    pad = str(eerste.get("post"))
    alle = run.opgeloste_invoer.get("herkomst")
    herkomst = alle.get(pad) if isinstance(alle, dict) else None
    verwijzing = herkomst.get("verwijzing") if isinstance(herkomst, dict) else None
    if not isinstance(verwijzing, dict) or not isinstance(
        begrip := verwijzing.get("snapshot"), str
    ):
        return None
    periode = verwijzing.get("periode")
    label = periode.get("label") if isinstance(periode, dict) else periode
    if isinstance(label, str):
        return pad, begrip, label, None
    try:
        return pad, begrip, None, date.fromisoformat(str(verwijzing.get("datum")))
    except ValueError:
        return None


def _doel(dossier: Dossier, run: Run) -> tuple[BroncontroleOpdracht, SourceCheckTarget] | None:
    gevonden = _verwijzing(run)
    if gevonden is None:
        return None
    pad, begrip, label, datum = gevonden
    security = dossier.securities.get_security(run.effect_id)
    doel = dossier.evidence.source_check_target(
        security.company_id,
        run.effect_id,
        begrip,
        label,
        datum,
        _source_listings(security, datetime.now(UTC), strict=False),
    )
    if not doel.questions:
        return None
    periode = label if label is not None else str(datum)
    return BroncontroleOpdracht(pad, periode, len(doel.documents)), doel


def opdracht(dossier: Dossier, run: Run) -> BroncontroleOpdracht | None:
    """Resultaat 1, binnen de transactie van de aanroeper; alleen lokaal lezen."""
    gevonden = _doel(dossier, run)
    return None if gevonden is None else gevonden[0]


def start(
    open_dossier: OpenDossier,
    security_id: UUID,
    run_id: UUID,
    provider: FigureProvider,
    now: datetime,
) -> tuple[tuple[FigureRun, ...], tuple[tuple[str, str], ...]]:
    """Resultaat 2: zet in één korte transactie per geschikt document een cijferrun op `bezig`
    en geef de runs met de extra vraag; de aanroeper draait ze daarna buiten de transactie.
    ValueError bij een onbekende analyse of een ander aandeel; buiten de voorwaarden van
    Resultaat 1 BroncontroleNietMogelijkError, zonder run."""
    with open_dossier() as dossier:
        run = dossier.analytics.toon(run_id)
        if run.effect_id != security_id:
            raise ValueError(f"Run {run_id} bestaat niet bij dit effect")
        gevonden = _doel(dossier, run)
        if gevonden is None:
            raise BroncontroleNietMogelijkError(
                "De eerste bronpost van deze analyse heeft geen snapshotverwijzing met één bron."
            )
        bronpost, doel = gevonden
        if not doel.documents:
            raise BroncontroleNietMogelijkError(
                f"Geen extra jaarverslag of kwartaalbericht voor {bronpost.periode} in het dossier."
            )
        runs = tuple(
            dossier.evidence.start_figure_run(security_id, document_id, provider, now)
            for document_id in doel.documents
        )
    return runs, doel.questions
