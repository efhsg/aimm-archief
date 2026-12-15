"""Afleidingen uit de historische invoer en rekenuitvoer."""

from decimal import Decimal
from typing import Protocol

from aimm.analytics.run_contracts import Document, Effect, Json, Run


class Rendement(Protocol):
    @property
    def rol(self) -> str: ...
    @property
    def gewicht(self) -> Decimal | None: ...
    @property
    def irr(self) -> Document: ...


def _object(waarde: Json) -> Document:
    if not isinstance(waarde, dict):
        raise ValueError("Ongeldig object in bewaarde run")
    return waarde


def _objecten(waarde: Json) -> tuple[Document, ...]:
    if not isinstance(waarde, list):
        raise ValueError("Ongeldige lijst in bewaarde run")
    return tuple(map(_object, waarde))


def _optioneel(waarde: Json) -> Document | None:
    return None if waarde is None else _object(waarde)


def _getal(waarde: Json) -> Decimal:
    if not isinstance(waarde, int | Decimal):
        raise ValueError("Ongeldig getal in bewaarde run")
    return Decimal(waarde)


def _koopgrens(maat: Json) -> Document:
    grens = _object(maat)
    if grens["status"] != "bruikbaar":
        return {"status": grens["status"], "redenen": grens["redenen"]}
    return grens


def _effect(maat: str, rol: str | None, oud: Document, nieuw: Document) -> Effect:
    uitkomst: Document = {"oud": oud, "nieuw": nieuw}
    a, b = oud.get("waarde"), nieuw.get("waarde")
    if isinstance(a, int | Decimal) and isinstance(b, int | Decimal):
        uitkomst["verschil"] = Decimal(b) - Decimal(a)
    return Effect(
        maat, rol, uitkomst, rol is not None and oud == nieuw and uitkomst.get("verschil") == 0
    )


def _kleinste_liquiditeitsruimte(scenario: Document) -> Document:
    moment = min(
        _objecten(scenario["liquiditeit"]),
        key=lambda punt: (
            _getal(punt["ruimte"]),
            punt["soort"] != "financieringstekort",
            _getal(punt["jaar"]),
        ),
    )
    jaar = int(_getal(moment["jaar"]))
    return {
        "waarde": moment["ruimte"],
        "eenheid": "bedrag",
        "toetsmoment": f"Jaar {jaar}" if jaar else "Opening",
        "soort": moment["soort"],
        "tekort": moment["tekort"],
    }


def variant_effect(ouder: Run, run: Run) -> tuple[Effect, ...]:
    if run.presentatie is not None and run.presentatie.effect is not None:
        return run.presentatie.effect
    oud = _object(ouder.uitvoer["gewogen"])
    nieuw = _object(run.uitvoer["gewogen"])
    effect = [
        _effect("IRR", None, _object(oud["irr"]), _object(nieuw["irr"])),
        _effect("K(q)", None, _koopgrens(oud["koopgrens"]), _koopgrens(nieuw["koopgrens"])),
    ]
    per_rol = {str(s["rol"]): s for s in _scenarios(ouder)}
    for scenario in _scenarios(run):
        rol = str(scenario["rol"])
        ouder_scenario = per_rol[rol]
        vorig = _object(ouder_scenario["waardering"])
        huidig = _object(scenario["waardering"])
        effect.extend(
            _effect(maat, rol, _object(vorig[veld]), _object(huidig[veld]))
            for veld, maat in (("v0", "V0"), ("p_h", "P[H]"))
        )
        effect.append(
            _effect(
                "Kleinste liquiditeitsruimte",
                rol,
                _kleinste_liquiditeitsruimte(ouder_scenario),
                _kleinste_liquiditeitsruimte(scenario),
            )
        )
    return tuple(effect)


def _scenarios(run: Run) -> tuple[Document, ...]:
    return _objecten(run.uitvoer["scenarios"])


def verkoopsoort(scenario: Document) -> str | None:
    aanname = _optioneel(scenario.get("verkoopaanname"))
    if aanname is None:
        return None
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
    band = (
        _optioneel(historie.get("ev_band"))
        if soort == "EV/EBITDA" and isinstance(historie, dict)
        else None
    )
    if band is not None and band.get("laag") is not None and band.get("hoog") is not None:
        return {**band, "status": "bruikbaar"}
    reden = band.get("reden") if band is not None else None
    return {
        "status": "onbeschikbaar" if soort in {"EV/EBITDA", "P/FCFE"} else "niet van toepassing",
        "redenen": [reden or "Geen historische band in de maat van de verkoopaanname."],
    }


def q_status(koopgrens: Document, p0: Decimal) -> str:
    status = str(koopgrens["status"])
    if status == "bruikbaar":
        return "q gehaald" if _getal(koopgrens["waarde"]) >= p0 else "q niet gehaald"
    return status


def koopstatus(run: Run) -> str:
    if run.calculation_version >= 4:
        return str(_object(run.uitvoer["q_toets"])["status"])
    waarden = _object(run.opgeloste_invoer["waarden"])
    grens = _object(run.uitvoer["gewogen"])["koopgrens"]
    return q_status(_koopgrens(grens), _getal(waarden["p0"]))


def kans_onder_eis(scenarios: tuple[Rendement, ...], q: Decimal) -> Document:
    """De kans onder de eis: de som van de opgeslagen gewichten van de scenario's waarvan het
    opgeslagen rendement onder q ligt. Ontbreekt een gewicht of rendement, dan geen kans."""
    redenen: list[Json] = [
        f"{wat} ontbreekt in scenario {s.rol}."
        for s in scenarios
        for wat, ontbreekt in (
            ("Gewicht", s.gewicht is None),
            ("Rendement", not isinstance(s.irr.get("waarde"), int | Decimal)),
        )
        if ontbreekt
    ]
    if not scenarios:
        redenen = ["Geen scenario's in deze analyse."]
    if redenen:
        return {"waarde": None, "status": "onbeschikbaar", "redenen": redenen}
    kans = sum(
        (s.gewicht or Decimal(0) for s in scenarios if _getal(s.irr["waarde"]) < q), Decimal(0)
    )
    return {"waarde": kans, "status": "bruikbaar", "redenen": []}
