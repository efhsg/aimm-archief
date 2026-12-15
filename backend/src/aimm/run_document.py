"""Gedeelde leesfuncties voor het opgeslagen analyseformaat, zonder rekenkern."""

from datetime import date
from decimal import Decimal, InvalidOperation

type Json = bool | int | Decimal | str | list[Json] | dict[str, Json] | None
type Document = dict[str, Json]


def _object(waarde: Json, pad: str) -> Document:
    if not isinstance(waarde, dict):
        raise ValueError(f"{pad} ontbreekt in de run")
    return waarde


def _lijst(waarde: Json, pad: str) -> list[Json]:
    if not isinstance(waarde, list):
        raise ValueError(f"{pad} ontbreekt in de run")
    return waarde


def _decimaal(waarde: Json) -> Decimal | None:
    """Een opgeslagen getal op zijn opgeslagen precisie; None blijft None."""
    if waarde is None:
        return None
    if isinstance(waarde, bool) or not isinstance(waarde, int | Decimal | str):
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}")
    try:
        decimaal = Decimal(waarde)
    except InvalidOperation:
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}") from None
    if not decimaal.is_finite():
        raise ValueError(f"Ongeldig getal in de run: {waarde!r}")
    return decimaal


def _koersdatum(waarden: Document) -> date:
    dag = _object(waarden.get("peildatum"), "peildatum")
    delen = [dag.get(veld) for veld in ("jaar", "maand", "dag")]
    if any(deel is None for deel in delen):
        raise ValueError("peildatum (jaar, maand, dag) ontbreekt in de run")
    try:
        # Toets op de opgeslagen precisie dat elk deel een geheel getal is: een float rondt
        # 20.0000000000000001 af tot 20 en int() kapt een fractie af.
        getallen = [_decimaal(deel) for deel in delen]
        if not all(g is not None and g == g.to_integral_value() for g in getallen):
            raise ValueError
        return date(*(int(g) for g in getallen if g is not None))
    except ValueError:
        raise ValueError(f"peildatum in de run is geen geldige datum: {dag}") from None


def verkoopsoort(scenario: Document) -> str | None:
    aanname = scenario.get("verkoopaanname")
    if aanname is None:
        return None
    if not isinstance(aanname, dict):
        raise ValueError("Ongeldig object in bewaarde run")
    for veld, soort in (
        ("ev_ebitda", "EV/EBITDA"),
        ("p_fcfe", "P/FCFE"),
        ("bedrag_per_aandeel", "bedrag per aandeel"),
    ):
        if veld in aanname:
            return soort
    return "economisch"


def historische_verkoopband(historie: Json, soort: str | None) -> Document:
    # De opgeslagen historie bevat EV/EBITDA en K/W. Alleen EV/EBITDA is een verkoopmaat.
    band = historie.get("ev_band") if soort == "EV/EBITDA" and isinstance(historie, dict) else None
    if band is not None and not isinstance(band, dict):
        raise ValueError("Ongeldig object in bewaarde run")
    if band is not None and band.get("laag") is not None and band.get("hoog") is not None:
        return {**band, "status": "bruikbaar"}
    reden = band.get("reden") if band is not None else None
    return {
        "status": "onbeschikbaar" if soort in {"EV/EBITDA", "P/FCFE"} else "niet van toepassing",
        "redenen": [reden or "Geen historische band in de maat van de verkoopaanname."],
    }


def koersformule(omrekening: Document) -> str:
    """De factoren van de opgeslagen P0, ook voor runs van vóór de herkomstlabels."""
    regel = (
        f"{omrekening['oorspronkelijke_koers']} {omrekening['koersvaluta']} "
        f"* koerseenheid {omrekening['koerseenheid']}"
    )
    if omrekening.get("fx_datum"):
        regel += (
            f" * wisselkoers {omrekening['wisselkoers']} "
            f"({omrekening['valutapaar']}, {omrekening['fx_datum']})"
        )
    return regel
