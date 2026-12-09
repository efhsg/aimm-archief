# ruff: noqa: RUF001, RUF002, RUF003 — maalteken in de formule f × P0 × aandelen
"""Aannames voor een nieuwe analyse: de ouderrun op een ander snapshot (nieuwe-analyse).

P0 en openingsaandelen verwijzen naar het gekozen snapshot. Een verwijzing van kas, bruto schuld
of werkkapitaal wordt `OPENINGSVERWIJZING` (spec 33): `los_op` vult die post uit de
openingsdatum van het gekozen snapshot, net als een weggelaten post; zie `_herlaad_opening` voor
onberekenbaar werkkapitaal en de schuld bij operationele leases. Andere verwijzingen blijven
staan en lossen opnieuw op voor dezelfde datum of periode. Een gewijzigde snapshotwaarde krijgt
de reden `Nieuwe analyse op snapshot <peildatum>`. De beurswaarde volgt f × P0 ×
openingsaandelen met de macht van tien f die bij de ouder aansluit. Ongewijzigde normen,
ook een uitgeschakelde houdgrens, komen met hun herkomst uit de opgeloste invoer van de
ouder. Het actuele beslisprofiel speelt bij een variant geen rol.
Een weigering is een ValueError met begrip en reden.
"""

import copy
from collections.abc import Mapping
from datetime import date
from decimal import Context, Decimal, localcontext
from typing import cast

from aimm.analytics._run_input import EIGENAAR, NORMEN, OPENINGSVERWIJZING, is_verwijzing
from aimm.analytics.basislijn import openingsdatum
from aimm.analytics.decision import _beurswaarde as beurswaardetoets
from aimm.analytics.leesbehoefte import leest
from aimm.analytics.projection import controle
from aimm.analytics.returns import OUDE_REFERENTIE_REDEN
from aimm.analytics.run_contracts import Document, Json, Run, SnapshotGetal, SnapshotInvoer

# Vanaf deze rekenversie volgt de FCFE-referentie de terugkerende FCFE zonder SBC-terugtelling.
REFERENTIEVERSIE = 21
_HERLADEN = ("opening.cash", "opening.bruto_schuld", "opening.werkkapitaal")
# Machten van tien voor f: van stuks tegen biljoenen tot het omgekeerde.
_MACHTEN = range(-15, 16)


def _object(waarde: Json) -> Document:
    return waarde if isinstance(waarde, dict) else {}


def _getal(waarde: Json) -> Decimal | None:
    if isinstance(waarde, bool) or not isinstance(waarde, int | Decimal | str):
        return None
    try:
        getal = Decimal(waarde)
    except ArithmeticError:
        return None
    return getal if getal.is_finite() else None


def _kern(waarde: Json) -> Json:
    """De aanname zonder de omhulling met reden."""
    if isinstance(waarde, dict) and set(waarde) == {"waarde", "reden"}:
        return waarde["waarde"]
    return waarde


def _op_peildatum(snapshot: SnapshotInvoer, begrip: str) -> SnapshotGetal | None:
    leest(begrip, "peildatum")
    gevonden = [
        item
        for item in snapshot.waarden
        if item.begrip == begrip and item.datum == snapshot.peildatum and item.periode is None
    ]
    return gevonden[0] if len(gevonden) == 1 else None


def _vind(snapshot: SnapshotInvoer, verwijzing: Document) -> SnapshotGetal | None:
    begrip, datum = str(verwijzing.get("snapshot")), verwijzing.get("datum")
    if "periode" in verwijzing:
        gevonden = snapshot.zoek(begrip, periode=verwijzing["periode"])
    elif isinstance(datum, str):
        gevonden = snapshot.zoek(begrip, datum=datum)
    else:
        return None
    return gevonden[0] if len(gevonden) == 1 else None


def _ouderwaarde(ouder: Run, pad: str) -> Json:
    waarde: Json = ouder.opgeloste_invoer.get("waarden")
    for veld in pad.split("."):
        waarde = _object(waarde).get(veld)
    return waarde


def _ouderherkomst(ouder: Run, pad: str) -> Document:
    return _object(_object(ouder.opgeloste_invoer.get("herkomst")).get(pad))


def _zelfde_bron(ouder: Run, pad: str, item: SnapshotGetal) -> bool:
    herkomst = {
        sleutel: waarde
        for sleutel, waarde in _ouderherkomst(ouder, pad).items()
        if sleutel not in ("verwijzing", "reden")
    }
    oud = _getal(_ouderwaarde(ouder, pad))
    return oud is not None and oud == item.waarde and herkomst == item.herkomst


def _houder(aannames: Document, pad: str) -> tuple[Document, str] | None:
    """Het object dat het veld van `pad` bevat, door omhullingen met reden heen."""
    *paden, veld = pad.split(".")
    object_: Document = aannames
    for deel in paden:
        volgend = _kern(object_.get(deel))
        if not isinstance(volgend, dict):
            return None
        object_ = volgend
    return object_, veld


def _weiger(begrip: str, reden: str) -> ValueError:
    return ValueError(f"{begrip}: {reden}")


def _koersdatum(ouder: Run) -> date | None:
    dag = _object(_ouderwaarde(ouder, "peildatum"))
    delen = [_getal(dag.get(veld)) for veld in ("jaar", "maand", "dag")]
    if any(deel is None for deel in delen):
        return None
    jaar, maand, dagnummer = (int(deel) for deel in delen if deel is not None)
    try:
        return date(jaar, maand, dagnummer)
    except ValueError:
        return None


def _factor(ouder: Run) -> Decimal | str:
    """De macht van tien f met f × P0 × openingsaandelen gelijk aan de beurswaarde van de
    ouder binnen A.13, of de oorzaak waarom die er niet is."""
    uitkeringen = _object(_object(ouder.opgeloste_invoer.get("aanvullend")).get("uitkeringen"))
    koersdatum = _koersdatum(ouder)
    if koersdatum is None:
        return "Beurswaarde: de handelsdatum van ouder-P0 ontbreekt."
    # De bronregel van de rekenkern: positief bedrag, bron, handelsdatum en valuta van P0.
    grondslag = beurswaardetoets(
        uitkeringen.get("beurswaarde"), _ouderherkomst(ouder, "p0").get("valuta"), koersdatum
    )
    if grondslag["status"] != "bruikbaar":
        return str(cast(list[Json], grondslag["redenen"])[0])
    bedrag = cast(Decimal, grondslag["waarde"])
    p0 = _getal(_ouderwaarde(ouder, "p0"))
    aandelen = _getal(_ouderwaarde(ouder, "opening.aandelen"))
    if p0 is None or aandelen is None:
        return "Beurswaarde: P0 of openingsaandelen van de ouder ontbreekt."
    for macht in _MACHTEN:
        factor = Decimal(10) ** macht
        if controle("beurswaarde", bedrag, factor * p0 * aandelen, "bedrag").status == "geslaagd":
            return factor
    return (
        "Beurswaarde: geen macht van tien f waarbij f × P0 × openingsaandelen van de ouder "
        "aansluit op diens beurswaarde."
    )


def _beurswaarde(ouder: Run, koers: SnapshotGetal, aandelen: SnapshotGetal) -> Document:
    factor = _factor(ouder)
    if isinstance(factor, str):
        return {"status": "niet van toepassing", "oorzaak": factor}
    return {
        "bedrag": factor * koers.waarde * aandelen.waarde,
        "valuta": koers.herkomst.get("valuta"),
        "peildatum": None if koers.handelsdatum is None else koers.handelsdatum.isoformat(),
        "bron": ["f × P0 × openingsaandelen uit het snapshot"],
        "factor": factor,
        "herkomst": {"p0": koers.herkomst, "opening.aandelen": aandelen.herkomst},
    }


def _toets(
    ouder: Run, koers: SnapshotGetal | None, aandelen: SnapshotGetal | None
) -> tuple[SnapshotGetal, SnapshotGetal]:
    if koers is None or koers.waarde <= 0:
        raise _weiger("p0", "het snapshot heeft geen positieve slotkoers op de peildatum")
    if aandelen is None or aandelen.eenheid != "aantal" or aandelen.waarde <= 0:
        raise _weiger(
            "opening.aandelen", "het snapshot heeft geen positieve aandelenstand op de peildatum"
        )
    oud = _getal(_ouderwaarde(ouder, "opening.aandelen"))
    if oud is None or oud <= 0:
        raise _weiger("opening.aandelen", "de ouder heeft geen positieve aandelenstand")
    if not oud / 2 <= aandelen.waarde <= oud * 2:
        raise _weiger(
            "opening.aandelen",
            f"aandelenstand {aandelen.waarde} ligt buiten factor 2 van de ouder ({oud})",
        )
    rekenvaluta = _ouderherkomst(ouder, "p0").get("valuta")
    valuta = koers.herkomst.get("valuta")
    if not isinstance(rekenvaluta, str):
        raise _weiger("p0", "de rekenvaluta van de ouder is niet aantoonbaar")
    if not isinstance(valuta, str):
        raise _weiger(
            "p0", f"de valuta van de slotkoers is onbekend; de ouder rekent in {rekenvaluta}"
        )
    if valuta != rekenvaluta:
        raise _weiger("p0", f"de slotkoers luidt in {valuta}; de ouder rekent in {rekenvaluta}")
    return koers, aandelen


def _herlaad_opening(
    opening: Document, snapshot: SnapshotInvoer, *, operationeel: bool, reden: str
) -> None:
    """Spec 33, resultaat 5: kas, schuld en werkkapitaal die naar het oude snapshot verwezen,
    lossen opnieuw op uit de openingsdatum van dit snapshot; getallen van de agent blijven.
    Is werkkapitaal daar onberekenbaar, dan blijft de bestaande verwijzing (`los_op` lost haar
    op met haar herkomst of meldt dat ze ongeldig is). Bij operationele leases gaat een
    schuldverwijzing op datum naar dezelfde post op het nieuwe boekjaareinde, als die er is;
    AIMM vult die schuld nooit uit de kwartaalschuld inclusief leases."""
    start = openingsdatum(snapshot)
    einde = snapshot.laatste_boekjaareinde
    for veld in ("cash", "bruto_schuld", "werkkapitaal"):
        verwijzing = _kern(opening.get(veld))
        if not is_verwijzing(verwijzing):
            continue
        if veld == "bruto_schuld" and operationeel:
            oud = _object(verwijzing)
            nieuw: Document = {"snapshot": oud.get("snapshot"), "datum": str(einde)}
            item = _vind(snapshot, nieuw) if einde and "datum" in oud else None
            if item is not None and item.eenheid == "bedrag" and nieuw != oud:
                opening[veld] = {"waarde": nieuw, "reden": reden}
        elif veld != "werkkapitaal" or start.werkkapitaal() is not None:
            opening[veld] = {"waarde": dict(OPENINGSVERWIJZING), "reden": reden}


def _behoud_omzet(ouder: Run, opening: Document) -> None:
    """Een expliciet gekozen snapshotcijfer behoudt de oorspronkelijke waarde en periode."""
    aanname = opening.get("omzet")
    waarde = aanname.get("waarde", aanname) if isinstance(aanname, dict) else aanname
    if not is_verwijzing(waarde):
        return
    herkomst = _ouderherkomst(ouder, "opening.omzet")
    verwijzing = _object(herkomst.get("verwijzing"))
    periode = herkomst.get("periode") or verwijzing.get("periode")
    if isinstance(periode, str):
        periode = {"kind": "boekjaar", "label": periode}
    vast: Document = {
        "waarde": _ouderwaarde(ouder, "opening.omzet"),
        "reden": herkomst.get("reden") or "Expliciet gekozen omzet uit het oudersnapshot",
    }
    if isinstance(periode, dict):
        vast["periode"] = periode
    if herkomst.get("bron") == EIGENAAR:
        vast["bron"] = EIGENAAR
    opening["omzet"] = vast


def snapshotvariant(ouder: Run, snapshot: SnapshotInvoer) -> Document:
    """Het aannamebestand van de nieuwe analyse; ValueError met begrip en reden bij weigering."""
    koers, aandelen = _toets(
        ouder,
        _op_peildatum(snapshot, "slotkoers"),
        _op_peildatum(snapshot, "aandelen_uitstaand"),
    )
    reden = f"Nieuwe analyse op snapshot {snapshot.peildatum.isoformat()}"
    aannames = copy.deepcopy(
        {pad: waarde for pad, waarde in ouder.aannames.items() if pad not in NORMEN}
    )
    opening = _kern(aannames.get("opening"))
    if not isinstance(opening, dict):
        raise _weiger("opening", "de ouder heeft geen openingswaarden")
    dag = snapshot.peildatum.isoformat()
    aannames["p0"] = {"waarde": {"snapshot": "slotkoers", "datum": dag}, "reden": reden}
    opening["aandelen"] = {
        "waarde": {"snapshot": "aandelen_uitstaand", "datum": dag},
        "reden": reden,
    }
    operationeel = _kern(_object(_kern(aannames.get("methode"))).get("leases")) == "operationeel"
    _herlaad_opening(opening, snapshot, operationeel=operationeel, reden=reden)
    if snapshot.id != ouder.snapshot_id:
        _behoud_omzet(ouder, opening)
    for pad in _HERLADEN:
        gevonden = _houder(aannames, pad)
        if gevonden is None:
            continue
        object_, veld = gevonden
        verwijzing = _kern(object_.get(veld))
        if not is_verwijzing(verwijzing):
            continue
        item = _vind(snapshot, _object(verwijzing))
        # Een onvindbare verwijzing weigert `los_op` met begrip en reden.
        if item is not None and not _zelfde_bron(ouder, pad, item):
            object_[veld] = {"waarde": verwijzing, "reden": reden}
    uitkeringen = aannames.get("uitkeringen")
    inhoud = _kern(uitkeringen)
    if not isinstance(inhoud, dict):
        inhoud = {}
        aannames["uitkeringen"] = inhoud
    inhoud["beurswaarde"] = {"waarde": _beurswaarde(ouder, koers, aandelen), "reden": reden}
    if ouder.calculation_version < REFERENTIEVERSIE:
        aannames["core_fcfe_referentie"] = {"waarde": None, "reden": OUDE_REFERENTIE_REDEN}
    return aannames


def _ouderkansen(ouder: Run) -> tuple[dict[str, Decimal], dict[str, Decimal]]:
    """De ingevoerde gewichten van de ouder en haar genormaliseerde gewichten uit de uitvoer
    van de rekenkern (zoals de analyse-API ze toont), per rol."""

    def per_rol(scenarios: Json) -> dict[str, Decimal]:
        return {
            str(_kern(s.get("rol"))): gewicht
            for s in (scenarios if isinstance(scenarios, list) else [])
            if isinstance(s, dict) and (gewicht := _getal(s.get("gewicht"))) is not None
        }

    return per_rol(_ouderwaarde(ouder, "scenarios")), per_rol(ouder.uitvoer.get("scenarios"))


# Gelijke genormaliseerde kans: hooguit dit relatieve afrondingsverschil van de rekenprecisie.
_KANSTOLERANTIE = Decimal("1e-12")


def _gewijzigde_kansen(
    ouder: Run, kansen: Mapping[str, Decimal]
) -> tuple[dict[str, Decimal], set[str], Decimal]:
    """Spec 36: de gevraagde genormaliseerde kansen (kans / som, zoals de rekenkern), de rollen
    waarvan die afwijkt van de genormaliseerde kans van de ouder, en de som van de ingevoerde
    gewichten van de ouder. Een proportionele herschaling wijzigt dus niets."""
    invoer, genormaliseerd = _ouderkansen(ouder)
    with localcontext(Context(prec=34)):
        totaal = sum(kansen.values(), Decimal(0))
        nieuw = {rol: kans / totaal for rol, kans in kansen.items()}
    gewijzigd = {
        rol
        for rol, kans in nieuw.items()
        if rol not in genormaliseerd or not gelijke_kans(kans, genormaliseerd[rol])
    }
    return nieuw, gewijzigd, sum(invoer.values(), Decimal(0))


def gelijke_kans(nieuw: Decimal, oud: Decimal) -> bool:
    """Gelijk op afronding van de rekenprecisie na, relatief aan de grootste kans; een
    overgang tussen een positieve kans en exact nul is altijd een wijziging (R3-F1)."""
    if (nieuw == 0) != (oud == 0):
        return False
    return abs(nieuw - oud) <= _KANSTOLERANTIE * max(abs(nieuw), abs(oud))


def uitgangspunten(
    aannames: Document,
    ouder: Run,
    kansen: Mapping[str, Decimal] | None,
    normen: Mapping[str, Decimal | None],
    reden: str,
) -> None:
    """Spec 36: zet de kansen en normen van de belegger met reden en `bron: eigenaar` in de
    aannames. Per scenario beslist de genormaliseerde kans (zie `_gewijzigde_kansen`): een
    gelijke kans houdt haar gewicht en herkomst, een gewijzigde krijgt de bron eigenaar. Een
    norm gelijk aan die van de ouder blijft weg en behoudt haar waarde en herkomst via `los_op`."""
    if kansen is not None:
        # Bij een gewijzigde verdeling rekent de kern met alle gevraagde kansen, in de schaal
        # van de ouder. Een gewijzigde kans krijgt de bron eigenaar; een gelijke kans houdt
        # haar herkomst en reden (alleen haar waarde volgt de gevraagde verdeling exact).
        nieuw, gewijzigd, schaal = _gewijzigde_kansen(ouder, kansen)
        scenarios = aannames.get("scenarios")
        for item in scenarios if isinstance(scenarios, list) and gewijzigd else []:
            scenario = _kern(item)
            if not isinstance(scenario, dict):
                continue
            rol = _kern(scenario.get("rol"))
            if not isinstance(rol, str) or rol not in kansen:
                raise _weiger("scenarios", f"onbekend scenario {rol!r} in de ouder")
            with localcontext(Context(prec=34)):
                waarde = nieuw[rol] * schaal
            gewicht = scenario.get("gewicht")
            if rol in gewijzigd:
                scenario["gewicht"] = {"waarde": waarde, "reden": reden, "bron": EIGENAAR}
            elif isinstance(gewicht, dict) and "reden" in gewicht:
                scenario["gewicht"] = {**gewicht, "waarde": waarde}
            # Een gelijk gewicht zonder reden blijft staan: een andere waarde vraagt een reden.
    for pad, norm in normen.items():
        if _getal(_ouderwaarde(ouder, pad)) != norm:
            aannames[pad] = {"waarde": norm, "reden": reden, "bron": EIGENAAR}
