"""Geldigheid voor elke nieuwe aanbeveling, ook vanuit de CLI."""

from datetime import date
from decimal import Decimal, InvalidOperation

from aimm.analytics.run_contracts import Run
from aimm.application.analysis_read import koopstatus
from aimm.equity_intelligence.api import check_onderbouwing
from aimm.equity_intelligence.contracts import AanbevelingInput, AannameInput, Bronverwijzing
from aimm.evidence.contracts import DocumentActualiteit


def koersdatum(run: Run) -> date:
    waarden = run.opgeloste_invoer["waarden"]
    if not isinstance(waarden, dict):
        raise ValueError("Koersdatum ontbreekt")
    dag = waarden.get("peildatum")
    if not isinstance(dag, dict):
        raise ValueError("Koersdatum ontbreekt")
    return date(*(int(str(dag[k])) for k in ("jaar", "maand", "dag")))


def geldigheid(  # noqa: PLR0912 — elke contractweigering heeft haar eigen reden
    run: Run,
    advies: AanbevelingInput,
    actualiteit: DocumentActualiteit,
) -> tuple[Bronverwijzing, ...]:
    if actualiteit.status != "actueel":
        raise ValueError(
            "Documenten niet actueel: " + (actualiteit.reason or ", ".join(actualiteit.missing))
        )
    delen = {deel.veld: deel for deel in check_onderbouwing(advies.onderbouwing)}
    velden = ("kwaliteitsoordeel", "kans", "risico") + (
        ("volgmoment",) if "volgmoment" in delen else ()
    )
    for veld in velden:
        if veld not in delen:
            raise ValueError(f"{veld}: onderbouwing met bron vereist")
        tekst = delen[veld].tekst
        kop, scheiding, _ = tekst.partition(": ")
        if not scheiding or not kop.strip() or not 1 <= len(kop) <= 40:
            raise ValueError(f"{veld}: kop vóór ': ' van 1 tot 40 tekens vereist")
    if "volgmoment" in delen:
        volg = delen["volgmoment"]
        try:
            datum = date.fromisoformat(volg.datum or "")
        except ValueError, TypeError:
            raise ValueError("volgmoment.datum: geef een datum") from None
        if datum <= koersdatum(run):
            raise ValueError("Volgdatum moet na de koersdatum liggen")
        drempel = volg.drempel
        if not isinstance(drempel, dict) or set(drempel) != {"begrip", "periode", "waarde"}:
            raise ValueError("volgmoment.drempel: geef begrip, periode en omslaggetal (waarde)")
        if any(
            not isinstance(drempel[k], str) or not drempel[k].strip() for k in ("begrip", "periode")
        ):
            raise ValueError("volgmoment.drempel: begrip en periode vereist")
        try:
            if not Decimal(str(drempel["waarde"])).is_finite():
                raise InvalidOperation
        except InvalidOperation:
            raise ValueError("volgmoment.drempel.waarde: geef een eindig omslaggetal") from None
    bronnen = [bron for deel in delen.values() for bron in deel.bronnen]
    if not 1 <= len(advies.dragende_aannames) <= 3:
        raise ValueError("Geef één tot drie dragende aannames")
    for aanname in advies.dragende_aannames:
        if not isinstance(aanname, AannameInput):
            raise ValueError(
                "Dragende aanname vereist aanname, anker, bereik, tegenbewijs, "
                "omslagvoorwaarde en bronnen"
            )
        if not all(
            tekst.strip()
            for tekst in (
                aanname.aanname,
                aanname.anker,
                aanname.bereik,
                aanname.tegenbewijs,
                aanname.omslagvoorwaarde,
            )
        ):
            raise ValueError("Alle aannamevelden moeten gevuld zijn")
        if not aanname.bronnen or any(
            type(b.positie) is not int or b.positie < 1 for b in aanname.bronnen
        ):
            raise ValueError("Elke aanname vereist een bron met positie vanaf 1")
        bronnen.extend(aanname.bronnen)
    zone = run.uitvoer.get("modelzone")
    label = zone.get("waarde") if isinstance(zone, dict) else None
    if label != advies.uitkomst and "afwijking" not in delen:
        raise ValueError("Afwijking van de modelzone vereist afwijking met bron")
    if advies.uitkomst == "KOPEN" and koopstatus(run) != "q gehaald":
        raise ValueError("KOPEN vereist q gehaald")
    if not any(b.document_id == actualiteit.document_id for b in bronnen):
        raise ValueError("Een bron uit de nieuwste verwachte periode is vereist")
    return tuple(dict.fromkeys(bronnen))
