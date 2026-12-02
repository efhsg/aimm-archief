"""A.11: volledige margerastervarianten en verschuiving van scenariogewichten."""

from dataclasses import replace
from decimal import Context, Decimal, localcontext

from aimm.analytics._run_input import document_van
from aimm.analytics.api import CALCULATION_VERSION, bereken
from aimm.analytics.contracts import EvEbitdaVerkoop, FcfeVerkoop, Invoer, Scenariouitvoer, Uitvoer
from aimm.analytics.decision import Zone, beslis
from aimm.analytics.projection import EEN, NUL
from aimm.analytics.returns import weeg_scenarios
from aimm.analytics.run_contracts import Document, Json

MARGES = tuple(Decimal(x) for x in ("-.01", "-.005", "0", ".005", ".01"))
FACTOREN = tuple(Decimal(x) for x in (".8", ".9", "1", "1.1", "1.2"))


def raster(
    invoer: Invoer, houdgrens: Decimal | None, *, rekenversie: int = CALCULATION_VERSION
) -> Document:
    """Elke cel doorloopt opnieuw alle jaren, poorten, waardering en rendementen."""
    if not all(
        isinstance(s.verkoopaanname, EvEbitdaVerkoop | FcfeVerkoop) for s in invoer.scenarios
    ):
        return {
            "status": "niet van toepassing",
            "redenen": ["Niet elk scenario heeft multipleverkoop."],
        }
    with localcontext(Context(prec=34)):
        cellen: list[Json] = []
        for marge in MARGES:
            for factor in FACTOREN:
                scenarios = tuple(
                    replace(
                        s,
                        jaren=tuple(replace(j, ebitmarge=j.ebitmarge + marge) for j in s.jaren),
                        verkoopaanname=replace(
                            s.verkoopaanname, ev_ebitda=s.verkoopaanname.ev_ebitda * factor
                        )
                        if isinstance(s.verkoopaanname, EvEbitdaVerkoop)
                        else s.verkoopaanname,
                    )
                    for s in invoer.scenarios
                )
                uitvoer = bereken(
                    replace(invoer, scenarios=scenarios),
                    verkoopmultiple_factor=factor,
                    rekenversie=rekenversie,
                )
                basis = next(s for s in uitvoer.scenarios if s.rol == "basis")
                zone = beslis(uitvoer.gewogen, invoer.q, houdgrens)[2]
                cellen.append(
                    {
                        "margeverschil": marge,
                        "multiplefactor": factor,
                        "irr": document_van(uitvoer.gewogen.irr),
                        "modelzone": document_van(zone),
                        "basis_fcfe_j1": basis.jaren[0].cash_fcfe,
                    }
                )
        return {"status": "bruikbaar", "redenen": [], "cellen": cellen}


def omslaggewicht(invoer: Invoer, uitvoer: Uitvoer, houdgrens: Decimal | None) -> Document:
    """Vind de eerste zonewisseling langs beide uiterste scenario's, inclusief A.10-poorten."""
    begin = beslis(uitvoer.gewogen, invoer.q, houdgrens)[2]
    if begin.waarde is None:
        return document_van(begin)
    with localcontext(Context(prec=34)):
        bruikbaar = [s for s in uitvoer.scenarios if s.horizonrendement.irr.waarde is not None]
        if len(bruikbaar) != len(uitvoer.scenarios):
            return {
                "waarde": None,
                "status": "onbeschikbaar",
                "redenen": ["Scenario-IRR ontbreekt."],
            }
        rendementen = [s.horizonrendement.irr.waarde or NUL for s in bruikbaar]
        uitersten = (min(rendementen), max(rendementen))
        doelen = [s for s in bruikbaar if s.horizonrendement.irr.waarde in uitersten]
        kandidaten: list[tuple[Decimal, str, Zone]] = []
        for doel in doelen:
            ruimte = EEN - doel.gewicht
            if ruimte == NUL:
                continue

            def zone(bij: Decimal, doel: Scenariouitvoer = doel, ruimte: Decimal = ruimte) -> Zone:
                scenarios = tuple(
                    replace(
                        s,
                        gewicht=doel.gewicht + bij
                        if s.rol == doel.rol
                        else s.gewicht * (EEN - bij / ruimte),
                    )
                    for s in uitvoer.scenarios
                )
                return beslis(
                    weeg_scenarios(
                        invoer, scenarios, lacunes_blokkeren=uitvoer.calculation_version == 9
                    ),
                    invoer.q,
                    houdgrens,
                )[2]

            eind = zone(ruimte)
            if eind.waarde == begin.waarde:
                continue
            # Positieve ontvangsten maken de normtoets langs deze gewichtsrichting monotoon.
            laag, hoog = NUL, ruimte
            for _ in range(60):
                midden = (laag + hoog) / 2
                if zone(midden).waarde == begin.waarde:
                    laag = midden
                else:
                    hoog = midden
            kandidaten.append((hoog, doel.rol, zone(hoog)))
        if not kandidaten:
            return {"waarde": None, "status": "geen omslag", "redenen": []}
        bij, rol, eindzone = min(kandidaten, key=lambda k: k[0])
        return {
            "waarde": bij * 100,
            "scenario": rol,
            "modelzone": document_van(eindzone),
            "status": eindzone.status,
            "redenen": list(eindzone.redenen),
        }
