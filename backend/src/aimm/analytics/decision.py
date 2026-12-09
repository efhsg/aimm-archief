"""Rekenversie 5: normtoetsen en brongebonden rapportuitkomsten."""

import calendar
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Context, Decimal, localcontext
from math import prod
from typing import Literal, cast

from aimm.analytics.contracts import GewogenUitvoer, Maat, Scenariouitvoer
from aimm.analytics.projection import EEN, NUL, controle
from aimm.analytics.returns import _irr
from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.valuation import economische_pv


@dataclass(frozen=True, slots=True)
class Zone:
    waarde: Literal["KOPEN", "HOUDEN", "VERKOPEN"] | None
    status: str
    redenen: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Normtoets:
    status: str
    redenen: tuple[str, ...] = ()


def meets_return(waarde: Decimal, norm: Decimal) -> bool:
    """A.13 en aandeel 3.57.2 model_result.meets_return."""
    return (
        waarde >= norm or controle("rendementsnorm", norm, waarde, "fractie").status == "geslaagd"
    )


def koersdrempel(
    dividenden: tuple[Decimal, ...], verkoop: Decimal, norm: Decimal, decimalen: int
) -> Decimal:
    """Hoogste positieve koers op het koersraster die de A.10-norm haalt, of nul."""
    if verkoop == NUL and not any(dividenden):
        return NUL

    def koers(stappen: int) -> Decimal:
        return Decimal(f"{stappen}e-{decimalen}")

    def haalt(stappen: int) -> bool:
        return meets_return(_irr(koers(stappen), dividenden, verkoop), norm)

    with localcontext(Context(prec=34)):
        # De contante waarde is een zoekstart. De bestaande IRR-toets bepaalt de grens.
        laag = int(economische_pv(dividenden, verkoop, norm).scaleb(decimalen))
        hoog = laag + 1
        if laag and not haalt(laag):
            laag, hoog = 0, laag
        while haalt(hoog):
            laag, hoog = hoog, 2 * hoog
        while hoog - laag > 1:
            midden = (laag + hoog) // 2
            if haalt(midden):
                laag = midden
            else:
                hoog = midden
    return koers(laag)


def beslis(
    gewogen: GewogenUitvoer, q: Decimal, houdgrens: Decimal | None
) -> tuple[Normtoets, Maat, Zone]:
    grens, irr = gewogen.koopgrens, gewogen.irr
    if grens.status == "geblokkeerd":
        redenen = grens.redenen
        return (
            Normtoets("geblokkeerd", redenen),
            Maat(None, "geblokkeerd", redenen),
            Zone(None, "geblokkeerd", redenen),
        )

    if irr.status == "conditioneel":
        toets = Normtoets("conditioneel", irr.redenen)
    elif irr.waarde is None:
        toets = Normtoets("onbekend", irr.redenen or ("Gewogen IRR ontbreekt.",))
    else:
        toets = Normtoets(
            "q gehaald" if meets_return(irr.waarde, q) else "q niet gehaald", grens.redenen
        )

    if houdgrens is None:
        reden = ("Houdgrens uitgeschakeld.",)
        return (
            toets,
            Maat(None, "niet van toepassing", reden),
            Zone(None, "niet van toepassing", reden),
        )

    verkoop = gewogen.verkoop
    houdprijs = verkoop
    if houdgrens == q and grens.waarde is not None:
        houdprijs = grens
    elif verkoop.waarde is not None:
        houdprijs = Maat(
            economische_pv(gewogen.dividenden, verkoop.waarde, houdgrens),
            verkoop.status,
            tuple(dict.fromkeys((*verkoop.redenen, *grens.redenen))),
        )
    if irr.waarde is None or irr.status == "conditioneel":
        return toets, houdprijs, Zone(None, toets.status, toets.redenen)
    label: Literal["KOPEN", "HOUDEN", "VERKOPEN"] = (
        "KOPEN"
        if toets.status == "q gehaald"
        else ("HOUDEN" if meets_return(irr.waarde, houdgrens) else "VERKOPEN")
    )
    return toets, houdprijs, Zone(label, "bruikbaar", grens.redenen)


def grensafstand(grens: Maat, koers: Decimal) -> Maat:
    return Maat(
        grens.waarde / koers - EEN
        if grens.status == "bruikbaar" and grens.waarde is not None
        else None,
        grens.status,
        grens.redenen,
    )


def _getal(waarde: Json) -> Decimal | None:
    if type(waarde) is int or (isinstance(waarde, Decimal) and waarde.is_finite()):
        return Decimal(waarde)
    return None


def _tekst(waarde: Json) -> bool:
    return isinstance(waarde, str) and bool(waarde.strip())


def _bron(waarde: Json) -> bool:
    return _tekst(waarde) or (
        isinstance(waarde, list)
        and bool(waarde)
        and all(_tekst(item) or (type(item) is int and item > 0) for item in waarde)
    )


def _dag(waarde: Json) -> date | None:
    if isinstance(waarde, str):
        try:
            return date.fromisoformat(waarde)
        except ValueError:
            pass
    return None


def _status(reden: str) -> Document:
    return {"waarde": None, "status": "niet van toepassing", "redenen": [reden]}


def _looptijd_klopt(invoer: Document, vergelijking: Document, peildatum: date, h: int) -> bool:
    if (
        type(vergelijking.get("horizon_years")) is not int
        or vergelijking["horizon_years"] != h
        or invoer.get("holding_basis") != "to_maturity"
    ):
        return False
    jaar = peildatum.year + h
    dag = min(peildatum.day, calendar.monthrange(jaar, peildatum.month)[1])
    einde = _dag(invoer.get("maturity_date"))
    return einde is not None and (einde.year, einde.month, einde.day) == (
        jaar,
        peildatum.month,
        dag,
    )


_UITKERINGEN = {"dividend": "Dividend", "inkoop": "Bruto inkoop", "uitgifte": "Uitgifte"}


def _uitgiftebedrag(invoer: Document) -> Decimal | str:
    """Aantal maal prijs voor emissie en aandelenbeloning; een kasbeloning telt voor nul.

    Regels met dezelfde `id` zijn dezelfde gedocumenteerde transactie en tellen eenmaal;
    numerieke ID's vergelijken op getalswaarde (42 en 42.0 zijn dezelfde transactie), maar
    een getal en een tekst blijven verschillend (42.0 en "42" zijn twee transacties).
    """
    transacties = invoer["transacties"]
    if "bedrag" in invoer:
        return "Uitgifte: geef een bedrag of transacties, zodat elke transactie eenmaal telt."
    if not isinstance(transacties, list):
        return "Uitgifte: transacties vereisen een lijst."
    bedrag = NUL
    gezien: dict[Decimal | str, Json] = {}
    for transactie in transacties:
        sleutel = transactie.get("id") if isinstance(transactie, dict) else None
        getal = _getal(sleutel)
        id_ = getal if getal is not None else sleutel if _tekst(sleutel) else None
        if isinstance(id_, Decimal | str):
            if id_ in gezien:
                if gezien[id_] != transactie:
                    return f"Uitgifte: transactie {sleutel} staat er met verschillende gegevens."
                continue
            gezien[id_] = transactie
        soort = transactie.get("soort") if isinstance(transactie, dict) else None
        if soort == "kasbeloning":
            continue
        aantal = _getal(cast(Document, transactie).get("aantal")) if soort else None
        prijs = _getal(cast(Document, transactie).get("prijs")) if soort else None
        if soort not in ("emissie", "aandelenbeloning") or aantal is None or prijs is None:
            return "Uitgifte: elke transactie vereist soort, aantal en prijs."
        if aantal < NUL or prijs < NUL:
            return "Uitgifte: aantal en prijs mogen niet negatief zijn."
        bedrag += aantal * prijs
    return bedrag


def _brongebonden(  # noqa: PLR0911 — elke onbruikbare component krijgt een eigen reden
    naam: str, invoer: Json, valuta: Json, koersdatum: date
) -> Document:
    """Bedrag van een uitkeringscomponent, of status met reden."""
    if not isinstance(invoer, dict):
        return _status(f"{naam}: brongebonden invoer ontbreekt.")
    if invoer.get("grondslag") not in ("gerealiseerd", "aangekondigd"):
        return _status(f"{naam}: grondslag ontbreekt of is onbruikbaar.")
    if not (_tekst(invoer.get("periode")) and _bron(invoer.get("bron"))):
        return _status(f"{naam}: periode of bron ontbreekt.")
    if not re.fullmatch(r"(FY)?\d{4}", cast(str, invoer["periode"]).strip()):
        return _status(f"{naam}: de periode moet een jaarperiode (jjjj of FYjjjj) zijn.")
    dag = _dag(invoer.get("peildatum"))
    if dag is None or dag > koersdatum:
        return _status(
            f"{naam}: het snapshot bewijst geen beschikbaarheid uiterlijk op de koersdatum van P0."
        )
    bedrag = _getal(invoer.get("bedrag"))
    if naam == _UITKERINGEN["uitgifte"] and "transacties" in invoer:
        afgeleid = _uitgiftebedrag(invoer)
        if isinstance(afgeleid, str):
            return _status(afgeleid)
        bedrag = afgeleid
    if bedrag is None or bedrag < NUL:
        return _status(f"{naam}: een niet-negatieve uitkering is vereist.")
    if not _tekst(valuta) or invoer.get("valuta") != valuta:
        return _status(f"{naam}: valuta komt niet overeen met de koers.")
    return {"waarde": bedrag, "status": "bruikbaar", "redenen": []}


def _beurswaarde(
    koers: Decimal, aandelen: Decimal | None, valuta: Json, koersdatum: date
) -> Document:
    """P0 maal de aandelen bij P0 uit het snapshot, op de koersdatum van P0."""
    gegevens: Document = {
        "valuta": valuta,
        "peildatum": koersdatum.isoformat(),
        "bron": ["P0 maal aandelen_uitstaand bij P0 uit het snapshot"],
    }
    if aandelen is None or koers * aandelen <= NUL:
        return {**gegevens, **_status("Beurswaarde: aandelen_uitstaand bij P0 ontbreekt.")}
    bedrag = koers * aandelen
    return {**gegevens, "bedrag": bedrag, "waarde": bedrag, "status": "bruikbaar", "redenen": []}


def _uitkomst(
    delen: tuple[Document, ...], reden: str | None, waarde: Callable[[], Decimal]
) -> Document:
    """Waarde bij bruikbare delen; anders status en reden van het eerste getroffen deel."""
    onbruikbaar = next((deel for deel in delen if deel["status"] != "bruikbaar"), None)
    if onbruikbaar is not None:
        return {veld: onbruikbaar[veld] for veld in ("waarde", "status", "redenen")}
    if reden is not None:
        return _status(reden)
    return {"waarde": waarde(), "status": "bruikbaar", "redenen": []}


def _dividend_in(dividend: Json, valuta: Json, omrekening: Json) -> Json:
    """Het dividend in de rekenvaluta: een dividend in de koersvaluta maal de wisselkoers van
    P0; anders ongewijzigd."""
    if not isinstance(dividend, dict) or not isinstance(omrekening, dict):
        return dividend
    koersvaluta = omrekening.get("koersvaluta")
    # Teruggelezen JSON geeft een gehele wisselkoers (1) als int.
    bedrag, wisselkoers = _getal(dividend.get("bedrag")), _getal(omrekening.get("wisselkoers"))
    if (
        dividend.get("valuta") != koersvaluta
        or koersvaluta == valuta
        or bedrag is None
        or wisselkoers is None
    ):
        return dividend
    return {**dividend, "bedrag": bedrag * wisselkoers, "valuta": valuta}


def _vergelijkbaar(invoer: dict[str, Document], namen: tuple[str, ...]) -> str | None:
    tekst = ", ".join(_UITKERINGEN[naam].lower() for naam in namen)
    if len({str(invoer[naam].get("periode")) for naam in namen}) > 1:
        return f"Ongelijke jaarperiode bij {tekst}."
    if len({str(invoer[naam].get("grondslag")) for naam in namen}) > 1:
        return f"Gemengde grondslagen bij {tekst}."
    return None


def uitkeringsrendement(  # noqa: PLR0913, PLR0917 — P0, valuta, datum en aandelen uit de run
    invoer: Json,
    koers: Decimal,
    valuta: Json,
    koersdatum: date,
    omrekening: Json = None,
    aandelen: Decimal | None = None,
) -> Document:
    """Netto uitkeringsrendement: dividend / P0 + (bruto inkoop - uitgifte) / beurswaarde.

    De beurswaarde is P0 maal `aandelen`, de aandelen bij P0 uit het snapshot.

    `omrekening` is de herkomst van een omgerekende P0 (koersvaluta en wisselkoers). Een
    dividend in de koersvaluta gaat met exact die wisselkoers naar de rekenvaluta `valuta`
    (besluit valuta, punt 3)."""
    gegevens = invoer if isinstance(invoer, dict) else {}
    gegevens = {**gegevens, "dividend": _dividend_in(gegevens.get("dividend"), valuta, omrekening)}
    markt = _beurswaarde(koers, aandelen, valuta, koersdatum)
    bron = {
        naam: rij if isinstance(rij := gegevens.get(naam), dict) else {} for naam in _UITKERINGEN
    }
    bedrag = {
        naam: _brongebonden(label, gegevens.get(naam), valuta, koersdatum)
        for naam, label in _UITKERINGEN.items()
    }

    def deel(teller: Document, deler: Decimal) -> Callable[[], Decimal]:
        return lambda: cast(Decimal, teller["waarde"]) / deler

    positieve_koers = _status("Dividend: een positieve deler is vereist.")
    dividend = (
        _uitkomst((bedrag["dividend"],), None, deel(bedrag["dividend"], koers))
        if koers > NUL
        else positieve_koers
    )
    beurswaarde = cast(Decimal, markt["waarde"])
    inkoop, uitgifte = (
        _uitkomst((bedrag[naam], markt), None, deel(bedrag[naam], beurswaarde))
        for naam in ("inkoop", "uitgifte")
    )
    netto = _uitkomst(
        (bedrag["inkoop"], bedrag["uitgifte"]),
        _vergelijkbaar(bron, ("inkoop", "uitgifte")),
        lambda: (
            cast(Decimal, bedrag["inkoop"]["waarde"]) - cast(Decimal, bedrag["uitgifte"]["waarde"])
        ),
    )
    netto_rendement = _uitkomst((netto, markt), None, deel(netto, beurswaarde))
    totaal = _uitkomst(
        (dividend, netto_rendement),
        _vergelijkbaar(bron, tuple(_UITKERINGEN)),
        lambda: cast(Decimal, dividend["waarde"]) + cast(Decimal, netto_rendement["waarde"]),
    )
    if totaal["status"] == "bruikbaar":
        totaal |= {veld: bron["dividend"][veld] for veld in ("periode", "grondslag")}
    uitgiftebedrag = (
        {"bedrag": bedrag["uitgifte"]["waarde"]}
        if bedrag["uitgifte"]["status"] == "bruikbaar"
        else {}
    )
    return {
        "dividend": {**bron["dividend"], **dividend},
        "inkoop": {**bron["inkoop"], **inkoop},
        "uitgifte": {**bron["uitgifte"], **uitgiftebedrag, **uitgifte},
        "beurswaarde": markt,
        "netto_inkoop": netto,
        "netto_inkooprendement": netto_rendement,
        "totaal": totaal,
    }


_MINIMUM_VENSTERS = 30


def historical_distribution(  # noqa: PLR0911 — onderscheid vorm, periode, dekking en bron
    invoer: Json, h: int, peildatum: date
) -> Document:
    """aandeel 3.57.2 decision_evidence.historical_distribution; band vanaf 30 losse vensters."""
    if not isinstance(invoer, dict):
        return _status("Jaarlijkse totaalrendementen ontbreken.")
    periode = invoer.get("period")
    jaren = invoer.get("values")
    match = (
        re.fullmatch(r"(\d{4})\s*[\u2013-]\s*(\d{4})", periode)
        if isinstance(periode, str)
        else None
    )
    if (
        invoer.get("kind") != "historical_annual"
        or invoer.get("return_basis") != "total_return"
        or match is None
        or not isinstance(jaren, list)
    ):
        return _status("Een periode met jaarlijkse totaalrendementen is vereist.")
    begin, einde = map(int, match.groups())
    if begin < 1 or einde > peildatum.year or date(einde, 12, 31) > peildatum:
        return _status("De reeks vereist afgesloten jaren op de analysepeildatum.")
    if len(jaren) != einde - begin + 1 or len(jaren) < h:
        return _status("De jaarreeks moet aaneengesloten zijn en minstens H jaren omvatten.")
    if not _bron(invoer.get("source_refs")):
        return _status("Bron voor de historische rendementen ontbreekt.")
    rendementen = [_getal(jaar) for jaar in jaren]
    if any(r is None or r < -EEN for r in rendementen):
        return _status(
            "Ieder jaarrendement moet eindig zijn en minstens \N{MINUS SIGN}100% bedragen."
        )
    factoren = [EEN + r for r in rendementen if r is not None]
    windows = [prod(factoren[i : i + h]) ** (EEN / h) - EEN for i in range(len(jaren) - h + 1)]
    geordend = sorted(windows)
    aantal = len(windows)
    los = len(jaren) // h
    band = los >= _MINIMUM_VENSTERS

    def percentiel(fractie: Decimal) -> Decimal:
        positie = (aantal - 1) * fractie
        laag = int(positie)
        return geordend[laag] + (geordend[laag + 1] - geordend[laag]) * (positie - laag)

    return {
        "waarde": None,
        "status": "bruikbaar",
        "redenen": [],
        "period": periode,
        "horizon_years": h,
        "annual_count": len(jaren),
        "source_refs": invoer["source_refs"],
        "count": aantal,
        "overlapping": h > 1 and aantal > 1,
        "windows": list(windows),
        "min": geordend[0],
        "max": geordend[-1],
        "mean": sum(windows, NUL) / aantal,
        "loss_share": Decimal(sum(r < NUL for r in windows)) / aantal,
        "niet_overlappende_vensters": los,
        "p10": percentiel(Decimal(".1")) if band else None,
        "p90": percentiel(Decimal(".9")) if band else None,
        "limitation": None
        if band
        else f"{los} niet-overlappende vensters: te weinig voor percentielband.",
    }


def _historisch_alternatief(
    invoer: Document, h: int, peildatum: date, irr: Maat, valuta: Json
) -> Document:
    statistiek = historical_distribution(invoer.get("distribution"), h, peildatum)
    if statistiek["status"] != "bruikbaar":
        return statistiek
    beschrijving: Document
    if invoer["currency"] != valuta:
        beschrijving = {
            "status": "context",
            "redenen": ["Historie en aandeel hebben verschillende valuta."],
        }
    elif irr.status != "bruikbaar" or irr.waarde is None:
        beschrijving = _status("Gewogen IRR is onbruikbaar.")
    else:
        beschrijving = {
            "status": "beschrijvend",
            "model_irr": irr.waarde,
            "historisch_gemiddelde": statistiek["mean"],
        }
    return {
        **invoer,
        "status": "bruikbaar",
        "redenen": [],
        "waarde": statistiek["mean"],
        "statistics": statistiek,
        "modelvergelijking": beschrijving,
    }


def _alternatief(  # noqa: PLR0911, PLR0913 — bron- en vergelijkbaarheidstoetsen
    invoer: Json, h: int, peildatum: date, *, beleggersvaluta: Json, irr: Maat, valuta: Json
) -> Document:
    if not isinstance(invoer, dict):
        return _status("Brongebonden alternatievendata ontbreken.")
    dag = _dag(invoer.get("as_of"))
    vergelijking = invoer.get("comparison")
    if dag is None or dag > peildatum:
        return _status("Een peildatum uiterlijk op de analysepeildatum is vereist.")
    if not _bron(invoer.get("source_refs")) or not _tekst(invoer.get("currency")):
        return _status("Bron en valuta zijn vereist.")
    if not isinstance(vergelijking, dict) or (
        vergelijking.get("costs"),
        vergelijking.get("tax"),
    ) != ("before", "before"):
        return _status("Invoer vóór kosten en belasting is vereist.")
    if invoer.get("role") == "riskfree" and (
        not _tekst(beleggersvaluta)
        or invoer["currency"] != beleggersvaluta
        or invoer.get("return_kind") != "ytm"
        or not _looptijd_klopt(invoer, vergelijking, peildatum, h)
    ):
        return _status("Risicovrije rente vereist de beleggersvaluta en looptijd H.")
    if invoer.get("return_kind") == "historical":
        return _historisch_alternatief(invoer, h, peildatum, irr, valuta)
    if invoer.get("return_kind") not in (
        "capm_required",
        "ytm",
        "cashflow_expected",
        "scenario_irr",
    ):
        return _status("De alternatieve rendementsmaatstaf ontbreekt of is onbruikbaar.")
    waarde = _getal(invoer.get("annual_return"))
    if waarde is None or waarde <= -EEN:
        return _status("Een eindig alternatief rendement groter dan \N{MINUS SIGN}100% is vereist.")
    return {**invoer, "status": "bruikbaar", "redenen": [], "waarde": waarde}


def alternatieven(
    invoer: Json, h: int, peildatum: date, gewogen: GewogenUitvoer, valuta: Json
) -> Document:
    gegevens = invoer if isinstance(invoer, dict) else {}
    rijen = gegevens.get("rijen")
    if not isinstance(rijen, list) or not rijen:
        return _status("Alternatieven ontbreken.")
    resultaten: list[Document] = []
    for rij in rijen:
        uitkomst = _alternatief(
            rij,
            h,
            peildatum,
            beleggersvaluta=gegevens.get("beleggersvaluta"),
            irr=gewogen.irr,
            valuta=valuta,
        )
        resultaten.append({**(rij if isinstance(rij, dict) else {}), **uitkomst})
    status: Document = {"status": "bruikbaar", "redenen": []}
    if all(rij["status"] != "bruikbaar" for rij in resultaten):
        status = _status("Geen bruikbaar alternatief.")
    return {
        **status,
        "rijen": list(resultaten),
        "beleggersvaluta": gegevens.get("beleggersvaluta"),
    }


def stock_distribution(scenarios: tuple[Scenariouitvoer, ...], irr: Maat) -> Document:
    """Scenario-IRR's en modelverlieskans (audit_common.stock_distribution)."""
    punten: list[Json] = []
    rendementen: list[Decimal] = []
    kans = NUL
    ontbreekt = False
    for scenario in scenarios:
        maat = scenario.horizonrendement.irr
        punten.append(
            {
                "rol": scenario.rol,
                "gewicht": scenario.gewicht,
                "waarde": maat.waarde,
                "status": maat.status,
                "redenen": list(maat.redenen),
            }
        )
        if maat.waarde is None:
            ontbreekt |= scenario.gewicht > NUL
        else:
            rendementen.append(maat.waarde)
            if maat.waarde < NUL:
                kans += scenario.gewicht
    verlies: Document = (
        _status("IRR van een gewogen scenario ontbreekt.")
        if ontbreekt
        else {"waarde": kans, "status": irr.status, "redenen": list(irr.redenen)}
    )
    return {
        "points": punten,
        "min": min(rendementen) if len(rendementen) == len(scenarios) else None,
        "max": max(rendementen) if len(rendementen) == len(scenarios) else None,
        "gewogen_irr": irr.waarde,
        "loss_share": verlies,
    }
