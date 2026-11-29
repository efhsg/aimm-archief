"""Kasbrugtoets op één kasdefinitie; alleen de rekenkern leidt bedragen af."""

from decimal import Decimal
from typing import cast

from aimm.analytics.contracts import Invoer
from aimm.analytics.run_contracts import Document, Json

DEFINITIE = "CFO - kascapex - rente en leases buiten CFO"
D = Decimal


def getal(waarden: Document, sleutel: str) -> Decimal | None:
    waarde = waarden.get(sleutel)
    return D(waarde) if isinstance(waarde, int | Decimal) and not isinstance(waarde, bool) else None


def onbruikbaar(reden: str) -> Document:
    return {"waarde": None, "status": "niet van toepassing", "redenen": [reden]}


def gerealiseerd(waarden: Document, basis: Json) -> Document:
    if (
        not isinstance(basis, dict)
        or not isinstance(basis.get("vindplaats"), str)
        or not str(basis["vindplaats"]).strip()
    ):
        return onbruikbaar("Kasbasis van het boekjaar is onbewezen.")
    buiten = basis.get("leasebetalingen_buiten_cfo")
    if not isinstance(buiten, bool):
        return onbruikbaar("Plaats van leasebetalingen ten opzichte van CFO is onbewezen.")
    begrippen = (
        "operationele_kasstroom",
        "capex_totaal",
        "betaalde_rente_buiten_cfo",
        "leasebetalingen",
    )
    posten = [getal(waarden, k) for k in begrippen]
    for begrip, waarde in zip(begrippen, posten, strict=True):
        if waarde is None:
            return onbruikbaar(f"{begrip} ontbreekt.")
        if begrip != "operationele_kasstroom" and waarde < 0:
            return onbruikbaar(f"{begrip} is negatief.")
    cfo, capex, rente, leases = cast(list[Decimal], posten)
    return {
        "waarde": cfo - capex - rente - (leases if buiten else D(0)),
        "status": "bruikbaar",
        "redenen": [],
    }


def _scenario_op_h(invoer: Invoer, scenarios: list[Document]) -> list[Json]:
    einden: list[Json] = []
    for scenario, berekend in zip(invoer.scenarios, scenarios, strict=True):
        kas = scenario.jaren[invoer.h - 1].kasbasis
        if kas is not None and kas.gelijke_kasbasis and kas.vindplaats.strip():
            eind = cast(list[Document], berekend["jaren"])[invoer.h - 1]
            einden.append({"rol": scenario.rol, "waarde": eind["cash_fcf"]})
    return einden


def toets(  # noqa: PLR0911 — één toets met redenen bij onbruikbare invoer
    invoer: Invoer, uitvoer: Document, extra: Document, herkomst: Document
) -> Document:
    blok: Document = {"definitie": DEFINITIE, "rijen": [], "scenario_op_h": []}
    historie = cast(list[Document], extra.get("historie", []))
    grondslagen = extra.get("historische_kasbasis", {})
    grondslagen = grondslagen if isinstance(grondslagen, dict) else {}
    if not historie:
        return blok | onbruikbaar("Geen afgesloten boekjaar in het snapshot.")
    laatste = historie[-1]
    label = str(laatste["jaar"])
    waarden = cast(Document, laatste["waarden"])
    maat = gerealiseerd(waarden, grondslagen.get(label))
    blok.update(boekjaar=label, gerealiseerd=maat, herkomst=laatste.get("herkomst", {}))
    if maat["waarde"] is None:
        return blok | maat
    scenarios = cast(list[Document], uitvoer["scenarios"])
    blok["scenario_op_h"] = _scenario_op_h(invoer, scenarios)
    basisinvoer = next(s for s in invoer.scenarios if s.rol == "basis")
    kas = basisinvoer.jaren[0].kasbasis
    if kas is None or not kas.vindplaats.strip():
        return blok | onbruikbaar("Modelkasbasis is onbewezen.")
    if not kas.gelijke_kasbasis:
        return blok | onbruikbaar("Model en boekjaar hebben ongelijke kasbasis.")
    verplicht = (
        "nettowinst_gewone_aandeelhouders",
        "afschrijvingen_amortisatie",
        "mutatie_werkkapitaal",
    )
    for begrip in verplicht:
        if getal(waarden, begrip) is None:
            return blok | onbruikbaar(f"{begrip} ontbreekt.")
    basis = next(s for s in scenarios if s["rol"] == "basis")
    jaar = cast(list[Document], basis["jaren"])[0]
    ni, da, wc = (cast(Decimal, getal(waarden, k)) for k in verplicht)
    cfo = cast(Decimal, getal(waarden, "operationele_kasstroom"))
    historische_basis = cast(Document, grondslagen[label])
    rente = cast(Decimal, getal(waarden, "betaalde_rente_buiten_cfo"))
    lease = (
        cast(Decimal, getal(waarden, "leasebetalingen"))
        if historische_basis["leasebetalingen_buiten_cfo"]
        else D(0)
    )
    betalingen = kas.betaalde_rente_buiten_cfo + kas.leasebetalingen_buiten_cfo
    modelcfo = cast(Decimal, jaar["cfo"]) + betalingen
    modelni, modelda = cast(Decimal, jaar["nettowinst"]), cast(Decimal, jaar["afschrijvingen"])
    modelwc = -cast(Decimal, jaar["delta_werkkapitaal"])
    posten = (
        ("Nettowinst", ni, modelni),
        ("Afschrijvingen", da, modelda),
        ("Werkkapitaal", wc, modelwc),
        ("Overige niet-kasposten", cfo - ni - da - wc, modelcfo - modelni - modelda - modelwc),
        ("Capex", -cast(Decimal, waarden["capex_totaal"]), -kas.kascapex),
        ("Rente en leases", -rente - lease, -betalingen),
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
        modelvindplaats=kas.vindplaats,
        core_fcfe_referentie=invoer.core_fcfe_referentie,
    )
    gepubliceerd = getal(waarden, "vrije_kasstroom_onderneming")
    if gepubliceerd is None:
        gepubliceerd = getal(waarden, "vrije_kasstroom_ahold")
    if gepubliceerd is not None:
        blok.update(vrije_kasstroom_onderneming=gepubliceerd, definitieverschil=gepubliceerd - echt)
    if echt == 0:
        return blok | onbruikbaar("Gerealiseerde vrije kasstroom is nul; nulnoemer.")
    afwijkend = abs(verschil) / abs(echt) > D(".10")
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
