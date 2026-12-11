"""Aannames in beeld: de kernaannames van een opgeslagen run naast anker, historie en omslag.

Een leesprojectie zonder nieuw rekenwerk aan het oordeel: elke waarde komt uit de opgeslagen
run of het snapshot. Groei is omzet(t) / omzet(t-1) - 1 over gelijke perioden. De gewogen
verkoopmultiple middelt de multiples naar kans maal kasstroombasis per aandeel, met de selectie,
maat en afwijsreden van `gewogen_omslagmultiple` (`analytics/returns.py`); het stresspad houdt
zijn gekozen verkoop. De volgorde volgt de relatieve afstand tot KOPEN, zoals 'Dichtst bij
omslag' in de broncontrole.
"""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Context, Decimal, localcontext
from typing import Literal

from aimm.analytics.run_contracts import Document, Json, Run
from aimm.evidence.api import is_prior_ttm
from aimm.evidence.contracts import Snapshot

NOG_NIET = "omslag nog niet gerekend"
GEEN_IN_RASTER = "geen omslag binnen ±1 pp"
GEEN_TEKORT = "geen tekort tot je eis"
GEEN_DOOR_KANS = "geen omslag naar KOPEN door de kansen"
ECONOMISCH = "bij verkoop op economische waarde"
TTM_ONTBREEKT = "TTM-omzet een jaar eerder ontbreekt in het snapshot"
TTM_NU_ONTBREEKT = "geen TTM-omzet op de peildatum in het snapshot"
VOLGT_BASISLIJN = "volgt de basislijn"
KANS_ZONDER_BRON = "kansen zonder bron"
KE_BOVEN_CAPM = "kₑ in de eindwaarde boven CAPM in elk scenario"
GELIJKE_INVESTERINGEN = "gelijke investeringsratio bij verschillende groei"
GEEN_INKOOP = "geen aandeleninkoop in de scenario's bij bruto-inkoop in de boekjaren"
_GEMENGD = "Gemengde maten voor multipleverkoop."
_GEEN_MULTIPLE = "Geen gewogen scenario met multipleverkoop buiten het stresspad."

type Strooksleutel = Literal[
    "verkoopmultiple", "ebitmarge", "kans", "omzet", "investeringen", "k_e"
]
type Strookeenheid = Literal["procent", "multiple", "bedrag"]


@dataclass(frozen=True, slots=True)
class Aannamestip:
    rol: str
    waarde: Decimal | None
    # De modelreden uit de herkomst; None zonder reden.
    reden: str | None
    # Verkoopstrook: de omzetgroei in jaar H van dit scenario.
    onder: Decimal | None = None


@dataclass(frozen=True, slots=True)
class Bandbreedte:
    laag: Decimal
    hoog: Decimal
    # Het eerste en laatste boekjaar van de eigen historie; None zonder jaartallen.
    van: str | None
    tot: str | None


def _band(laag: Decimal | None, hoog: Decimal | None, jaren: Json) -> Bandbreedte | None:
    if laag is None or hoog is None:
        return None
    reeks = [str(j) for j in jaren] if isinstance(jaren, list) and jaren else [None]
    return Bandbreedte(laag, hoog, reeks[0], reeks[-1])


@dataclass(frozen=True, slots=True)
class Omslag:
    """De ruit voor KOPEN: waarde op de as, relatieve afstand en wat ze aanneemt."""

    waarde: Decimal | None
    afstand: Decimal | None
    label: str | None
    reden: str | None


@dataclass(frozen=True, slots=True)
class Aannamestrook:
    sleutel: Strooksleutel
    naam: str
    eenheid: Strookeenheid
    maat: str | None
    stippen: tuple[Aannamestip, ...]
    gewogen: Decimal | None
    gewogen_reden: str | None
    anker: Decimal | None
    anker_label: str | None
    anker_reden: str | None
    historie: Bandbreedte | None
    historie_reden: str | None
    omslag: Omslag
    waarschuwingen: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Groeireeks:
    rol: str
    # Omzet(t) / omzet(t-1) - 1 per modeljaar 1..H; None zonder omzet in het vorige jaar.
    groei: tuple[Decimal | None, ...]
    omzet_h: Decimal | None


@dataclass(frozen=True, slots=True)
class OverigeAanname:
    rol: str
    kasbuffer: Decimal | None
    uitkering: Decimal | None
    inkoop: Decimal | None


@dataclass(frozen=True, slots=True)
class AannamesInBeeld:
    irr: Decimal | None
    q: Decimal
    houdgrens: Decimal | None
    # Gewogen rendement min eis, in fractie; de weergave toont het in procentpunt.
    verschil_met_eis: Decimal | None
    stroken: tuple[Aannamestrook, ...]
    groei: tuple[Groeireeks, ...]
    omzet_nu: Decimal | None
    ttm_groei: Decimal | None
    ttm_reden: str | None
    boekjaargroei: Decimal | None
    boekjaar: str | None
    overige: tuple[OverigeAanname, ...]
    overige_waarschuwingen: tuple[str, ...]
    horizon: int


def _getal(waarde: Json) -> Decimal | None:
    if isinstance(waarde, bool) or not isinstance(waarde, int | Decimal):
        return None
    return Decimal(waarde)


def _doc(waarde: Json) -> Document:
    return waarde if isinstance(waarde, dict) else {}


def _lijst(waarde: Json) -> list[Document]:
    return [item for item in waarde if isinstance(item, dict)] if isinstance(waarde, list) else []


def _maat(waarde: Json) -> Decimal | None:
    return _getal(_doc(waarde).get("waarde"))


def _jaar(scenario: Document, nummer: int, veld: str) -> Decimal | None:
    jaren = _lijst(scenario.get("jaren"))
    return _getal(jaren[nummer - 1].get(veld)) if len(jaren) >= nummer else None


def groeireeks(scenario: Document, h: int) -> Groeireeks:
    """Groei per modeljaar uit de omzet aan begin en eind van elk opgeslagen jaar."""
    groei: list[Decimal | None] = []
    for jaar in _lijst(scenario.get("jaren"))[:h]:
        begin = _getal(_doc(jaar.get("begin")).get("omzet"))
        eind = _getal(_doc(jaar.get("eind")).get("omzet"))
        groei.append(eind / begin - 1 if begin and begin > 0 and eind is not None else None)
    jaren = _lijst(scenario.get("jaren"))
    omzet_h = _getal(_doc(jaren[h - 1].get("eind")).get("omzet")) if len(jaren) >= h else None
    return Groeireeks(str(scenario.get("rol")), tuple(groei), omzet_h)


def ttm_omzet(snapshot: Snapshot) -> tuple[Decimal | None, Decimal | None]:
    """De TTM-omzet op de peildatum en die een jaar eerder, uit dezelfde EODHD-kwartalen."""
    nu = next(
        (
            v.value
            for v in snapshot.values
            if v.concept == "netto_omzet"
            and v.period is None
            and v.on_date == snapshot.reference_date
            and v.sources
            and all(s.source == "eodhd" for s in v.sources)
        ),
        None,
    )
    eerder = next(
        (v.value for v in snapshot.values if is_prior_ttm(v, snapshot.reference_date)), None
    )
    return nu, eerder


def ttm_groei(nu: Decimal | None, eerder: Decimal | None) -> tuple[Decimal | None, str | None]:
    if nu is None:
        return None, TTM_NU_ONTBREEKT
    if eerder is None or eerder <= 0:
        return None, TTM_ONTBREEKT
    return nu / eerder - 1, None


def _kasstroombasis(scenario: Document, maat: str) -> Decimal | None:
    """Kasstroom per aandeel op H in de maat van de verkoop, zoals `multiplebasis`."""
    brug = _doc(scenario.get("horizonbrug"))
    aandelen = _getal(brug.get("aandelen"))
    if maat == "P/FCFE":
        kasstroom = _getal(brug.get("fcfe"))
    else:
        ebit, afschrijving = _getal(brug.get("ebit")), _getal(brug.get("afschrijvingen"))
        kasstroom = None if ebit is None or afschrijving is None else ebit + afschrijving
    if kasstroom is None or kasstroom <= 0 or not aandelen or aandelen <= 0:
        return None
    return kasstroom / aandelen


def verkoopmaat(scenario: Document) -> str | None:
    aanname = _doc(scenario.get("verkoopaanname"))
    if "ev_ebitda" in aanname:
        return "EV/EBITDA"
    if "p_fcfe" in aanname:
        return "P/FCFE"
    return None


def verkoopmultiple(scenario: Document, fcfe_nu: Decimal | None) -> Decimal | None:
    aanname = _doc(scenario.get("verkoopaanname"))
    if "ev_ebitda" in aanname:
        return _getal(aanname["ev_ebitda"])
    if "p_fcfe" in aanname:
        return _getal(aanname["p_fcfe"]) or fcfe_nu
    return None


def gewogen_verkoopmultiple(
    scenarios: list[Document], stresspad: Json, fcfe_nu: Decimal | None
) -> tuple[Decimal | None, str | None]:
    """Middel naar kans maal kasstroombasis per aandeel, buiten het stresspad."""
    passend = [s for s in scenarios if s.get("rol") != stresspad and verkoopmaat(s) is not None]
    if len({verkoopmaat(s) for s in passend}) > 1:
        return None, _GEMENGD
    passend = [s for s in passend if _getal(s.get("gewicht"))]
    if not passend:
        return None, _GEEN_MULTIPLE
    teller = noemer = Decimal(0)
    for scenario in passend:
        maat = verkoopmaat(scenario) or ""
        basis = _kasstroombasis(scenario, maat)
        multiple = verkoopmultiple(scenario, fcfe_nu)
        if basis is None:
            return None, f"Kasstroombasis op H in {maat} niet positief."
        if multiple is None:
            return None, f"{maat} van een scenario ontbreekt."
        gewicht = _getal(scenario.get("gewicht")) or Decimal(0)
        teller += gewicht * basis * multiple
        noemer += gewicht * basis
    return teller / noemer, None


def _groei_in_jaar(scenario: Document, h: int) -> Decimal | None:
    groei = groeireeks(scenario, h).groei
    return groei[h - 1] if len(groei) >= h else None


def _relatief(doel: Decimal | None, nu: Decimal | None) -> Decimal | None:
    return None if doel is None or not nu else doel / nu - 1


@dataclass(frozen=True, slots=True)
class _Bron:
    run: Run
    snapshot: Snapshot
    basislijnpaden: frozenset[str]

    @property
    def waarden(self) -> Document:
        return _doc(self.run.opgeloste_invoer.get("waarden"))

    @property
    def uitvoer(self) -> Document:
        return self.run.uitvoer

    @property
    def h(self) -> int:
        return int(_getal(self.waarden.get("h")) or 5)

    def invoer(self) -> list[Document]:
        return _lijst(self.waarden.get("scenarios"))

    def uit(self) -> list[Document]:
        return _lijst(self.uitvoer.get("scenarios"))

    def reden(self, rol: str, pad: str) -> str | None:
        """De reden van het meest specifieke pad, terug tot het scenario."""
        herkomst = _doc(self.run.opgeloste_invoer.get("herkomst"))
        volledig = f"scenarios[{rol}].{pad}"
        if volledig in self.basislijnpaden:
            return VOLGT_BASISLIJN
        delen = volledig.split(".")
        for einde in range(len(delen), 0, -1):
            reden = _doc(herkomst.get(".".join(delen[:einde]))).get("reden")
            if isinstance(reden, str):
                return reden
        return None

    def basislijn(self, veld: str) -> tuple[Decimal | None, str | None]:
        item = _doc(_doc(self.run.opgeloste_invoer.get("basislijn")).get(veld))
        reden = item.get("reden")
        return _getal(item.get("waarde")), reden if isinstance(reden, str) else None


def _tekort(bron: _Bron) -> bool:
    irr = _maat(_doc(bron.uitvoer.get("gewogen")).get("irr"))
    q = _getal(bron.waarden.get("q"))
    return irr is not None and q is not None and irr < q


def _rangorde(strook: Aannamestrook) -> tuple[int, Decimal]:
    afstand = strook.omslag.afstand
    if afstand is not None:
        return 0, abs(afstand)
    return (1 if strook.omslag.reden in (GEEN_IN_RASTER, GEEN_DOOR_KANS) else 2), Decimal(0)


def _stippen(
    bron: _Bron,
    pad: str,
    waarde: Callable[[Document, Document], Decimal | None],
    onder: Callable[[Document], Decimal | None] | None = None,
) -> tuple[Aannamestip, ...]:
    per_rol = {str(s.get("rol")): s for s in bron.uit()}
    stippen = []
    for invoer in bron.invoer():
        rol = str(invoer.get("rol"))
        uit = per_rol.get(rol, {})
        stippen.append(
            Aannamestip(
                rol, waarde(invoer, uit), bron.reden(rol, pad), onder(uit) if onder else None
            )
        )
    return tuple(stippen)


def _verkoopstrook(bron: _Bron, tekort: bool) -> Aannamestrook:
    uitvoer = bron.uitvoer
    fcfe_nu = _getal(_doc(uitvoer.get("p_fcfe_toets")).get("multiple"))
    invoer = bron.invoer()
    per_rol = {str(u.get("rol")): u for u in bron.uit()}
    gewogen, gewogen_reden = gewogen_verkoopmultiple(
        [
            {**s, "horizonbrug": per_rol.get(str(s.get("rol")), {}).get("horizonbrug")}
            for s in invoer
        ],
        bron.waarden.get("stresspad"),
        fcfe_nu,
    )
    maten = {verkoopmaat(s) for s in invoer} - {None}
    maat = next(iter(maten)) if len(maten) == 1 else None
    historie = _doc(uitvoer.get("historie"))
    anker = fcfe_nu if maat == "P/FCFE" else _maat(_doc(historie.get("bij_p0")).get("ev_ebitda"))
    band = _doc(historie.get("ev_band"))
    laag, hoog = _getal(band.get("laag")), _getal(band.get("hoog"))
    bandbreedte = _band(laag, hoog, band.get("jaren")) if maat == "EV/EBITDA" else None
    omslagdoc = _doc(uitvoer.get("gewogen_omslagmultiple"))
    omslagwaarde = _getal(omslagdoc.get("waarde"))
    redenen = omslagdoc.get("redenen")
    omslagreden = (
        str(redenen[0]) if isinstance(redenen, list) and redenen else str(omslagdoc.get("status"))
    )
    if not tekort:
        omslag = Omslag(None, None, None, GEEN_TEKORT)
    elif omslagwaarde is None:
        omslag = Omslag(None, None, None, omslagreden if omslagdoc else NOG_NIET)
    else:
        omslag = Omslag(omslagwaarde, _relatief(omslagwaarde, gewogen), None, None)
    h = bron.h
    return Aannamestrook(
        "verkoopmultiple",
        "Verkoopmultiple",
        "multiple",
        maat,
        _stippen(
            bron,
            "verkoopaanname",
            lambda s, _u: verkoopmultiple(s, fcfe_nu),
            lambda u: _groei_in_jaar(u, h),
        ),
        gewogen,
        gewogen_reden,
        anker,
        "nu",
        None if anker is not None else "geen multiple bij de koers",
        bandbreedte,
        None
        if bandbreedte
        else str(band.get("reden") or "geen eigen historie in de maat van de verkoop"),
        omslag,
        (),
    )


def _ebitstrook(bron: _Bron, tekort: bool) -> Aannamestrook:
    stippen = _stippen(bron, "jaren[1].ebitmarge", lambda s, _u: _jaar(s, 1, "ebitmarge"))
    anker, anker_reden = bron.basislijn("ebitmarge")
    cyclus = _doc(_doc(bron.uitvoer.get("historie")).get("cyclus"))
    marge = _doc(cyclus.get("ebitmarge"))
    laag, hoog = _getal(marge.get("laag")), _getal(marge.get("hoog"))
    redenen = cyclus.get("redenen")
    basis = next((s.waarde for s in stippen if s.rol == "basis"), None)
    raster = _doc(bron.uitvoer.get("gevoeligheidsraster"))
    if not tekort:
        omslag = Omslag(None, None, None, GEEN_TEKORT)
    elif raster.get("status") != "bruikbaar":
        omslag = Omslag(None, None, None, NOG_NIET)
    else:
        kopen = [
            verschil
            for cel in _lijst(raster.get("cellen"))
            if _getal(cel.get("multiplefactor")) == 1
            and _doc(cel.get("modelzone")).get("waarde") == "KOPEN"
            and (verschil := _getal(cel.get("margeverschil"))) is not None
        ]
        verschuiving = min(kopen, key=abs) if kopen else None
        omslag = (
            Omslag(None, None, None, GEEN_IN_RASTER)
            if verschuiving is None or basis is None
            else Omslag(
                basis + verschuiving,
                _relatief(basis + verschuiving, basis),
                "in elk scenario",
                None,
            )
        )
    return Aannamestrook(
        "ebitmarge",
        "EBIT-marge jaar 1",
        "procent",
        None,
        stippen,
        None,
        None,
        anker,
        "nu",
        anker_reden if anker is None else None,
        _band(laag, hoog, cyclus.get("jaren")),
        str(redenen[0]) if isinstance(redenen, list) and redenen else None,
        omslag,
        (),
    )


def _heeft_bron(herkomst: Json) -> bool:
    item = _doc(herkomst)
    return any(veld in item for veld in ("verwijzing", "bronnen")) or item.get("bron") not in (
        None,
        "eigenaar",
    )


def _kansstrook(bron: _Bron, tekort: bool) -> Aannamestrook:
    totaal = sum((_getal(s.get("gewicht")) or Decimal(0) for s in bron.invoer()), Decimal(0))

    def kans(invoer: Document, _uit: Document) -> Decimal | None:
        gewicht = _getal(invoer.get("gewicht"))
        return None if gewicht is None or not totaal else gewicht / totaal

    stippen = _stippen(bron, "gewicht", kans)
    herkomst = _doc(bron.run.opgeloste_invoer.get("herkomst"))
    zonder = any(not _heeft_bron(herkomst.get(f"scenarios[{s.rol}].gewicht")) for s in stippen)
    omslaggewicht = _doc(bron.uitvoer.get("omslaggewicht"))
    punten = _getal(omslaggewicht.get("waarde"))
    doel = omslaggewicht.get("scenario")
    huidig = next((s.waarde for s in stippen if s.rol == doel), None)
    if not tekort:
        omslag = Omslag(None, None, None, GEEN_TEKORT)
    elif (
        punten is None
        or huidig is None
        or _doc(omslaggewicht.get("modelzone")).get("waarde") != "KOPEN"
    ):
        status = omslaggewicht.get("status")
        omslag = Omslag(
            None,
            None,
            None,
            GEEN_DOOR_KANS if status == "geen omslag" else NOG_NIET,
        )
    else:
        nieuw = huidig + punten / 100
        omslag = Omslag(nieuw, _relatief(nieuw, huidig), str(doel), None)
    return Aannamestrook(
        "kans",
        "Kans",
        "procent",
        None,
        stippen,
        None,
        None,
        None,
        None,
        "een kans heeft geen anker",
        None,
        "een kans heeft geen eigen historie",
        omslag,
        (KANS_ZONDER_BRON,) if zonder else (),
    )


def _omzetstrook(bron: _Bron, omzet_nu: Decimal | None) -> Aannamestrook:
    h = bron.h
    return Aannamestrook(
        "omzet",
        f"Omzet in jaar {h}",
        "bedrag",
        None,
        _stippen(bron, "jaren[1].omzetgroei", lambda _s, u: groeireeks(u, h).omzet_h),
        None,
        None,
        omzet_nu,
        "nu",
        None if omzet_nu is not None else "openingsomzet ontbreekt",
        None,
        "zie Groei per jaar",
        Omslag(None, None, None, NOG_NIET),
        (),
    )


def _investeringsstrook(bron: _Bron) -> Aannamestrook:
    anker, anker_reden = bron.basislijn("capexratio")
    ratios = {
        tuple(_getal(j.get("capexratio")) for j in _lijst(s.get("jaren"))) for s in bron.invoer()
    }
    groei = {
        tuple(_getal(j.get("omzetgroei")) for j in _lijst(s.get("jaren"))) for s in bron.invoer()
    }
    gelijk = len(bron.invoer()) > 1 and len(ratios) == 1 and len(groei) > 1
    return Aannamestrook(
        "investeringen",
        "Investeringen jaar 1",
        "procent",
        None,
        _stippen(bron, "jaren[1].capexratio", lambda s, _u: _jaar(s, 1, "capexratio")),
        None,
        None,
        anker,
        "nu",
        anker_reden if anker is None else None,
        None,
        "geen eigen historie in de analyse",
        Omslag(None, None, None, NOG_NIET),
        (GELIJKE_INVESTERINGEN,) if gelijk else (),
    )


def _kestrook(bron: _Bron, tekort: bool) -> Aannamestrook:
    capm = _getal(bron.uitvoer.get("eigenvermogenskosten"))
    stippen = _stippen(
        bron,
        "terminaal.eigenvermogenskosten",
        lambda s, _u: _getal(_doc(s.get("terminaal")).get("eigenvermogenskosten")),
    )
    boven = (
        capm is not None
        and bool(stippen)
        and all(s.waarde is not None and s.waarde > capm for s in stippen)
    )
    omslagdoc = _doc(bron.uitvoer.get("omslag_k_e"))
    waarde = _getal(omslagdoc.get("waarde"))
    basis = next((s.waarde for s in stippen if s.rol == "basis"), None)
    if not tekort:
        omslag = Omslag(None, None, None, GEEN_TEKORT)
    elif waarde is None:
        omslag = Omslag(None, None, None, NOG_NIET)
    else:
        omslag = Omslag(waarde, _relatief(waarde, basis), ECONOMISCH, None)
    return Aannamestrook(
        "k_e",
        "kₑ in de eindwaarde",
        "procent",
        None,
        stippen,
        None,
        None,
        capm,
        "CAPM",
        None if capm is not None else "kₑ ontbreekt",
        None,
        "geen eigen historie",
        omslag,
        (KE_BOVEN_CAPM,) if boven else (),
    )


def _overige(bron: _Bron) -> tuple[tuple[OverigeAanname, ...], tuple[str, ...]]:
    per_rol = {str(s.get("rol")): s for s in bron.uit()}
    rijen = []
    inkoop_in_model = False
    for invoer in bron.invoer():
        rol = str(invoer.get("rol"))
        jaren = _lijst(per_rol.get(rol, {}).get("jaren"))[: bron.h]
        inkoop = sum((_getal(j.get("inkoopcash")) or Decimal(0) for j in jaren), Decimal(0))
        inkoop_in_model = inkoop_in_model or inkoop > 0
        buffer = invoer.get("bufferpad")
        rijen.append(
            OverigeAanname(
                rol,
                _getal(buffer[1]) if isinstance(buffer, list) and len(buffer) > 1 else None,
                _jaar(invoer, 1, "payout"),
                inkoop if jaren else None,
            )
        )
    inkoop_in_boekjaren = any(
        v.concept == "inkoop_eigen_aandelen"
        and v.period is not None
        and v.period.kind == "boekjaar"
        and v.value > 0
        for v in bron.snapshot.values
    )
    waarschuwing = (GEEN_INKOOP,) if inkoop_in_boekjaren and not inkoop_in_model else ()
    return tuple(rijen), waarschuwing


def aannames_in_beeld(run: Run, snapshot: Snapshot, basislijnpaden: set[str]) -> AannamesInBeeld:
    bron = _Bron(run, snapshot, frozenset(basislijnpaden))
    with localcontext(Context(prec=34)):
        tekort = _tekort(bron)
        omzet_nu = _getal(_doc(bron.waarden.get("opening")).get("omzet"))
        stroken = sorted(
            (
                _verkoopstrook(bron, tekort),
                _ebitstrook(bron, tekort),
                _kansstrook(bron, tekort),
                _omzetstrook(bron, omzet_nu),
                _investeringsstrook(bron),
                _kestrook(bron, tekort),
            ),
            key=_rangorde,
        )
        groei, reden = ttm_groei(*ttm_omzet(snapshot))
        boekjaren = _lijst(_doc(bron.uitvoer.get("historie")).get("boekjaren"))
        laatste = boekjaren[-1] if boekjaren else {}
        irr = _maat(_doc(bron.uitvoer.get("gewogen")).get("irr"))
        q = _getal(bron.waarden.get("q")) or Decimal(0)
        overige, waarschuwingen = _overige(bron)
        return AannamesInBeeld(
            irr=irr,
            q=q,
            houdgrens=_maat(bron.uitvoer.get("houdgrens")),
            verschil_met_eis=None if irr is None else irr - q,
            stroken=tuple(stroken),
            groei=tuple(groeireeks(s, bron.h) for s in bron.uit()),
            omzet_nu=omzet_nu,
            ttm_groei=groei,
            ttm_reden=reden,
            boekjaargroei=_maat(_doc(laatste.get("maatstaven")).get("omzetgroei")),
            boekjaar=str(laatste["jaar"]) if "jaar" in laatste else None,
            overige=overige,
            overige_waarschuwingen=waarschuwingen,
            horizon=bron.h,
        )
