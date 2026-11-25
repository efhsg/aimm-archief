"""Rekenversie 4: normtoetsen en brongebonden rapportuitkomsten."""

import calendar
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from math import prod
from typing import Literal, cast

from aimm.analytics.contracts import GewogenUitvoer, Maat, Scenariouitvoer
from aimm.analytics.projection import EEN, NUL, controle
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
        toets = Normtoets("q gehaald" if meets_return(irr.waarde, q) else "q niet gehaald")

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
            verkoop.redenen,
        )
    if irr.waarde is None or irr.status == "conditioneel":
        return toets, houdprijs, Zone(None, toets.status, toets.redenen)
    label: Literal["KOPEN", "HOUDEN", "VERKOPEN"] = (
        "KOPEN"
        if toets.status == "q gehaald"
        else ("HOUDEN" if meets_return(irr.waarde, houdgrens) else "VERKOPEN")
    )
    return toets, houdprijs, Zone(label, "bruikbaar", ())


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


def _component(  # noqa: PLR0911 — elke onbruikbare component krijgt een eigen reden
    naam: str, invoer: Json, deler: Decimal | None, valuta: Json, peildatum: date
) -> Document:
    if not isinstance(invoer, dict):
        return _status(f"{naam}: brongebonden invoer ontbreekt.")
    bedrag = _getal(invoer.get("bedrag"))
    dag = _dag(invoer.get("peildatum"))
    if invoer.get("grondslag") not in ("gerealiseerd", "aangekondigd"):
        return _status(f"{naam}: grondslag ontbreekt of is onbruikbaar.")
    if not (_tekst(invoer.get("periode")) and _bron(invoer.get("bron"))):
        return _status(f"{naam}: periode of bron ontbreekt.")
    if dag is None or dag > peildatum:
        return _status(
            f"{naam}: peildatum ontbreekt, is onbruikbaar of ligt na de analysepeildatum."
        )
    if bedrag is None or bedrag < NUL:
        return _status(f"{naam}: een niet-negatieve uitkering is vereist.")
    if deler is None or deler <= NUL:
        return _status(f"{naam}: een positieve deler is vereist.")
    if not _tekst(valuta) or invoer.get("valuta") != valuta:
        return _status(f"{naam}: valuta komt niet overeen met de deler.")
    return {"waarde": bedrag / deler, "status": "bruikbaar", "redenen": []}


def uitkeringsrendement(invoer: Json, koers: Decimal, valuta: Json, peildatum: date) -> Document:
    gegevens = invoer if isinstance(invoer, dict) else {}
    markt = gegevens.get("beurswaarde")
    markt = markt if isinstance(markt, dict) else {}
    dividendinvoer = gegevens.get("dividend")
    inkoopinvoer = gegevens.get("inkoop")
    dividend = _component("Dividend", dividendinvoer, koers, valuta, peildatum)
    inkoop = _component(
        "Bruto inkoop",
        inkoopinvoer,
        _getal(markt.get("bedrag")),
        markt.get("valuta") if markt.get("valuta") == valuta else None,
        peildatum,
    )
    onbruikbaar = next((deel for deel in (dividend, inkoop) if deel["status"] != "bruikbaar"), None)
    totaal: Document
    if onbruikbaar is None:
        totaal = {
            "waarde": cast(Decimal, dividend["waarde"]) + cast(Decimal, inkoop["waarde"]),
            "status": "bruikbaar",
            "redenen": [],
        }
    else:
        totaal = {veld: onbruikbaar[veld] for veld in ("waarde", "status", "redenen")}
    return {
        "dividend": {**(dividendinvoer if isinstance(dividendinvoer, dict) else {}), **dividend},
        "inkoop": {**(inkoopinvoer if isinstance(inkoopinvoer, dict) else {}), **inkoop},
        "beurswaarde": markt,
        "totaal": totaal,
    }


def historical_distribution(  # noqa: PLR0911 — onderscheid vorm, periode, dekking en bron
    invoer: Json, h: int, peildatum: date
) -> Document:
    """aandeel 3.57.2 decision_evidence.historical_distribution."""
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
        "p10": percentiel(Decimal(".1")) if aantal >= 30 else None,
        "p90": percentiel(Decimal(".9")) if aantal >= 30 else None,
        "limitation": f"{aantal} perioden: te weinig voor percentielband." if aantal < 30 else None,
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
        "mean": irr.waarde,
        "loss_share": verlies,
    }
