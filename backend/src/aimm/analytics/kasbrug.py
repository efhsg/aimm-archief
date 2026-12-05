"""Kasbrugtoets op één kasdefinitie; alleen de rekenkern leidt bedragen af."""

from collections.abc import Callable
from decimal import Decimal
from typing import cast

from aimm.analytics.contracts import Invoer
from aimm.analytics.leesbehoefte import leest
from aimm.analytics.run_contracts import Document, Json

DEFINITIE = "CFO - kascapex - rente en leases buiten CFO"
D = Decimal


def leaserente_in_leasebetalingen(
    leaseaflossingen: Decimal | None, leasebetalingen: Decimal | None, leaserente: Decimal | None
) -> Decimal:
    """Alleen de afleiding betalingen minus rente bevat een rentedeel."""
    return (
        leaserente
        if leaseaflossingen is None and leasebetalingen is not None and leaserente is not None
        else D(0)
    )


def getal(waarden: Document, sleutel: str) -> Decimal | None:
    waarde = waarden.get(sleutel)
    return D(waarde) if isinstance(waarde, int | Decimal) and not isinstance(waarde, bool) else None


def onbruikbaar(reden: str) -> Document:
    return {"waarde": None, "status": "niet van toepassing", "redenen": [reden]}


def gerealiseerd(
    waarden: Document, basis: Json, lees: Callable[[Document, str], Decimal | None] = getal
) -> Document:
    """`lees` haalt een post uit de jaarwaarden; de toets geeft haar declaratiecontrole mee."""
    if (
        not isinstance(basis, dict)
        or not isinstance(basis.get("vindplaats"), str)
        or not str(basis["vindplaats"]).strip()
    ):
        return onbruikbaar("Kasbasis van het boekjaar is onbewezen.")
    buiten = basis.get("leasebetalingen_buiten_cfo")
    if not isinstance(buiten, bool):
        return onbruikbaar("Plaats van leasebetalingen ten opzichte van CFO is onbewezen.")
    begrippen = ["operationele_kasstroom", "capex_totaal", "betaalde_rente_buiten_cfo"]
    begrippen += ["leasebetalingen"] if buiten else []
    posten = [lees(waarden, k) for k in begrippen]
    for begrip, waarde in zip(begrippen, posten, strict=True):
        if waarde is None:
            return onbruikbaar(f"{begrip} ontbreekt.")
        if begrip != "operationele_kasstroom" and waarde < 0:
            return onbruikbaar(f"{begrip} is negatief.")
    cfo, capex, rente, *leases = cast(list[Decimal], posten)
    return {
        "waarde": cfo - capex - rente - sum(leases, D(0)),
        "status": "bruikbaar",
        "redenen": [],
    }


def afwijking(verschil: Decimal, gerealiseerd: Decimal) -> Decimal:
    """Relatieve kasbrugafwijking: |basis J1 - gerealiseerd| / |gerealiseerd|."""
    return abs(verschil) / abs(gerealiseerd)


def _scenario_op_h(invoer: Invoer, scenarios: list[Document]) -> list[Json]:
    einden: list[Json] = []
    for scenario, berekend in zip(invoer.scenarios, scenarios, strict=True):
        eind = cast(list[Document], berekend["jaren"])[invoer.h - 1]
        einden.append({"rol": scenario.rol, "waarde": eind["cash_fcf"]})
    return einden


# Een oud snapshot (catalogus 13) noemt de gepubliceerde vrije kasstroom zo.
_OUDE_NAMEN = {"vrije_kasstroom_ahold": "vrije_kasstroom_onderneming"}


def _laatste_boekjaar(waarden: Document, begrip: str) -> Decimal | None:
    """Een post van het laatste boekjaar, alleen als de rekenkern die combinatie declareert."""
    leest(_OUDE_NAMEN.get(begrip, begrip), "laatste_boekjaar")
    return getal(waarden, begrip)


def toets(invoer: Invoer, uitvoer: Document, extra: Document, herkomst: Document) -> Document:
    scenarios = cast(list[Document], uitvoer["scenarios"])
    blok: Document = {
        "definitie": DEFINITIE,
        "rijen": [],
        "scenario_op_h": _scenario_op_h(invoer, scenarios),
    }
    historie = cast(list[Document], extra.get("historie", []))
    grondslagen = extra.get("historische_kasbasis", {})
    grondslagen = grondslagen if isinstance(grondslagen, dict) else {}
    if not historie:
        return blok | onbruikbaar("Geen afgesloten boekjaar in het snapshot.")
    laatste = historie[-1]
    label = str(laatste["jaar"])
    waarden = cast(Document, laatste["waarden"])
    maat = gerealiseerd(waarden, grondslagen.get(label), _laatste_boekjaar)
    blok.update(boekjaar=label, gerealiseerd=maat, herkomst=laatste.get("herkomst", {}))
    if maat["waarde"] is None:
        return blok | maat
    verplicht = (
        "nettowinst_gewone_aandeelhouders",
        "afschrijvingen_amortisatie",
        "mutatie_werkkapitaal",
    )
    for begrip in verplicht:
        if _laatste_boekjaar(waarden, begrip) is None:
            return blok | onbruikbaar(f"{begrip} ontbreekt.")
    basis = next(s for s in scenarios if s["rol"] == "basis")
    jaar = cast(list[Document], basis["jaren"])[0]
    ni, da, wc = (cast(Decimal, _laatste_boekjaar(waarden, k)) for k in verplicht)
    cfo = cast(Decimal, _laatste_boekjaar(waarden, "operationele_kasstroom"))
    historische_basis = cast(Document, grondslagen[label])
    rente = cast(Decimal, _laatste_boekjaar(waarden, "betaalde_rente_buiten_cfo"))
    betalingen = (
        cast(Decimal, _laatste_boekjaar(waarden, "leasebetalingen"))
        if historische_basis["leasebetalingen_buiten_cfo"]
        else D(0)
    )
    rentedeel = (
        leaserente_in_leasebetalingen(
            _laatste_boekjaar(waarden, "leaseaflossingen"),
            _laatste_boekjaar(waarden, "leasebetalingen"),
            _laatste_boekjaar(waarden, "leaserente"),
        )
        if historische_basis["leasebetalingen_buiten_cfo"]
        else D(0)
    )
    lease = betalingen - rentedeel
    modelni, modelda = cast(Decimal, jaar["nettowinst"]), cast(Decimal, jaar["afschrijvingen"])
    modelwc = -cast(Decimal, jaar["delta_werkkapitaal"])
    posten = (
        ("Nettowinst", ni, modelni),
        ("Afschrijvingen", da, modelda),
        ("Werkkapitaal", wc, modelwc),
        (
            "Overige niet-kasposten",
            cfo - rente - rentedeel - ni - da - wc,
            cast(Decimal, jaar["overige_nietkas"])
            + cast(Decimal, jaar["sbc_addback"])
            + cast(Decimal, jaar["cashcorrectie"]),
        ),
        (
            "Capex",
            -cast(Decimal, _laatste_boekjaar(waarden, "capex_totaal")),
            -cast(Decimal, jaar["capex"]),
        ),
        ("Leaseaflossing", -lease, -cast(Decimal, jaar["leaseaflossing"])),
    )
    rijen: list[Json] = [
        {"naam": naam, "gerealiseerd": echt, "basis_j1": model, "verschil": model - echt}
        for naam, echt, model in posten
    ]
    echt = cast(Decimal, maat["waarde"])
    model = cast(Decimal, jaar["cash_fcf"])
    verschil = model - echt
    blok.update(
        rijen=rijen,
        basis_j1=model,
        verschil=verschil,
        core_fcfe_referentie=invoer.core_fcfe_referentie,
    )
    gepubliceerd = _laatste_boekjaar(waarden, "vrije_kasstroom_onderneming")
    if gepubliceerd is None:
        gepubliceerd = _laatste_boekjaar(waarden, "vrije_kasstroom_ahold")
    if gepubliceerd is not None:
        blok.update(vrije_kasstroom_onderneming=gepubliceerd, definitieverschil=gepubliceerd - echt)
    if echt == 0:
        return blok | onbruikbaar("Gerealiseerde vrije kasstroom is nul; nulnoemer.")
    afwijkend = afwijking(verschil, echt) > D(".10")
    verklaring = herkomst.get("kasbrugafwijking")
    reden = verklaring.get("reden") if isinstance(verklaring, dict) else None
    uitgelegd = isinstance(reden, str) and bool(reden.strip()) and "kasbrugafwijking" in extra
    blok.update(
        status="afwijkend" if afwijkend else "aansluitend",
        waarde=model,
        duiding=("verklaard" if uitgelegd else "onverklaard") if afwijkend else "aansluitend",
        redenen=[reden]
        if afwijkend and uitgelegd
        else ["Verschil groter dan 10%; geen kasbrugafwijking opgegeven."]
        if afwijkend
        else [],
    )
    return blok
