"""Eerste broncontrole: per bronpost de kleinste relatieve wijziging die de modelzone wijzigt."""

from dataclasses import replace
from decimal import Context, Decimal, localcontext
from typing import cast

from aimm.analytics._run_input import document_van
from aimm.analytics.api import CALCULATION_VERSION, weeg
from aimm.analytics.contracts import EvPosten, Invoer
from aimm.analytics.decision import Zone, beslis
from aimm.analytics.run_contracts import Document, Json

# Volgorde uit Resultaat 1; ook de volgorde bij gelijke afstand en voor posten zonder afstand.
POSTEN = (
    "opening.cash",
    "opening.bruto_schuld",
    "opening.aandelen",
    "opening.werkkapitaal",
    "opening.omzet",
    "ev_posten.kortlopende_beleggingen",
    "ev_posten.minderheidsbelangen",
)
STAP = Decimal("0.0001")  # 0,01 procentpunt
STAPPEN = 5000  # tot ±50%
_BRONNAAM = {"esef": "ESEF", "eodhd": "EODHD", "document": "document"}


def _waarde(invoer: Invoer, pad: str) -> Decimal | None:
    groep, veld = pad.split(".")
    houder = invoer.opening if groep == "opening" else invoer.ev_posten
    return None if houder is None else getattr(houder, veld)


def _met(invoer: Invoer, pad: str, waarde: Decimal) -> Invoer:
    groep, veld = pad.split(".")
    if groep == "opening":
        return replace(invoer, opening=replace(invoer.opening, **{veld: waarde}))
    return replace(invoer, ev_posten=replace(cast(EvPosten, invoer.ev_posten), **{veld: waarde}))


def zekerheid(herkomst: Json) -> tuple[str, str]:
    """Resultaat 2: zekerheid en herkomsttekst uit de opgeslagen herkomst van één post."""
    if isinstance(herkomst, dict) and herkomst.get("bron") == "basislijn":
        return "afgeleid", f"Basislijn boekjaar {herkomst.get('boekjaar')}"
    if not isinstance(herkomst, dict) or "verwijzing" not in herkomst:
        reden = herkomst.get("reden") if isinstance(herkomst, dict) else None
        return "analistinvoer", str(reden or "")
    bronnen = herkomst.get("bronnen")
    namen = [
        _BRONNAAM.get(str(b.get("bron")), str(b.get("bron")))
        for b in (bronnen if isinstance(bronnen, list) else [])
        if isinstance(b, dict)
    ]
    oorsprong = herkomst.get("oorsprong")
    if oorsprong in ("keuze", "afgeleid"):
        soort = str(oorsprong)
    else:
        soort = "bevestigd" if len(namen) >= 2 else "één bron"
    return soort, ", ".join(namen)


def _rij(pad: str, waarde: Decimal, herkomst: Document) -> Document:
    soort, tekst = zekerheid(herkomst.get(pad))
    return {
        "post": pad,
        "waarde": waarde,
        "zekerheid": soort,
        "herkomst": tekst,
        "uitkomst": None,
        "afstand": None,
        "richting": None,
        "waarde_dan": None,
        "modelzone": None,
    }


def broncontrole(
    invoer: Invoer,
    begin: Zone,
    houdgrens: Decimal | None,
    herkomst: Document,
    *,
    rekenversie: int = CALCULATION_VERSION,
) -> Document:
    """Resultaat 1-3: zoek per post en richting met bisectie op stappen van 0,01 pp."""
    posten = [(pad, w) for pad in POSTEN if (w := _waarde(invoer, pad)) is not None]
    rijen = [_rij(pad, w, herkomst) for pad, w in posten]
    if begin.waarde is None:
        return {
            "status": begin.status,
            "redenen": list(begin.redenen),
            "posten": cast(list[Json], rijen),
        }
    with localcontext(Context(prec=34)):
        for rij, (pad, waarde) in zip(rijen, posten, strict=True):
            if not waarde:
                rij["uitkomst"] = "niet van toepassing"
                continue

            def zone(k: int, teken: int, pad: str = pad, waarde: Decimal = waarde) -> Zone | None:
                """A.10-zone van de proefstap; None bij een ongeldige stap, die nooit omslaat."""
                gewijzigd = _met(invoer, pad, waarde * (1 + teken * k * STAP))
                try:
                    z = beslis(weeg(gewijzigd, rekenversie=rekenversie), gewijzigd.q, houdgrens)[2]
                except ValueError:
                    return None
                return z if z.waarde is not None or z.status == "geblokkeerd" else None

            beste: tuple[int, int, Zone] | None = None
            for teken in (-1, 1):
                # Bisectie naar de eerste stap buiten de beginzone; is die stap ongeldig,
                # dan is er in deze richting geen omslag. Een geldige omslag vóór een
                # ongeldige grens blijft zo behouden.
                eind = zone(STAPPEN, teken)
                if eind is not None and eind.waarde == begin.waarde:
                    continue
                laag, hoog = 0, STAPPEN
                while hoog - laag > 1:
                    midden = (laag + hoog) // 2
                    z = zone(midden, teken)
                    if z is not None and z.waarde == begin.waarde:
                        laag = midden
                    else:
                        hoog, eind = midden, z
                if eind is not None and (beste is None or hoog < beste[0]):
                    beste = (hoog, teken, eind)
            if beste is None:
                rij["uitkomst"] = "geen omslag binnen 50%"
                continue
            k, teken, eind = beste
            dan = waarde * (1 + teken * k * STAP)
            rij.update(
                {
                    "uitkomst": "omslag",
                    "afstand": k * STAP,
                    "richting": "hoger" if dan > waarde else "lager",
                    "waarde_dan": dan,
                    "modelzone": document_van(eind),
                }
            )
    # Resultaat 3: stabiel sorteren houdt de volgorde uit 1 bij gelijke afstand en zonder afstand.
    rijen.sort(key=lambda r: (r["afstand"] is None, r["afstand"] or 0))
    return {"status": "bruikbaar", "redenen": [], "posten": cast(list[Json], rijen)}
