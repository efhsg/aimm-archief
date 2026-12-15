"""Vertaal het aannamebestand naar het getypeerde rekencontract."""

import json
import re
from dataclasses import MISSING, asdict, fields, is_dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from types import UnionType
from typing import Literal, TypeAliasType, cast, get_args, get_origin

from aimm.analytics.basislijn import (
    ALLEEN_PER_BOEKJAAR,
    CONTRACTREGEL,
    JAARVELDEN,
    OPENINGSPOSTEN,
    RATIO_ONBRUIKBAAR,
    WERKKAPITAALREGEL,
    Openingsdatum,
    basislijn,
    contractpost,
    extra_aftrek,
    jaarstroom,
    op_kwartaalopening,
    openingsdatum,
    ttm_periode,
)
from aimm.analytics.contracts import Datum, EvEbitdaVerkoop, Invoer
from aimm.analytics.leesbehoefte import leest
from aimm.analytics.marktinvoer import OntbrekendeMarktinvoerError, markt_uit_snapshot
from aimm.analytics.rapportinvoer import valutaverschil
from aimm.analytics.run_contracts import (
    EIGENAAR,
    Beslisprofiel,
    Document,
    Json,
    Run,
    SnapshotGetal,
    SnapshotInvoer,
    omhulling,
    opzoeking,
)

_EENHEDEN = {
    "opening.omzet": "bedrag",
    "opening.cash": "bedrag",
    "opening.bruto_schuld": "bedrag",
    "opening.aandelen": "aantal",
    "opening.werkkapitaal": "bedrag",
    "p0": "bedrag_per_aandeel",
}


_EV_POSTEN = ("kortlopende_beleggingen", "minderheidsbelangen")


def lees_document(tekst: str) -> Document:
    document = json.loads(tekst, parse_float=Decimal, parse_constant=Decimal)
    if not isinstance(document, dict):
        raise ValueError("Een aannamebestand moet één JSON-object zijn")
    return cast(Document, document)


def json_tekst(waarde: Json, *, behoud_schaal: bool = False) -> str:
    """JSON zonder floatafronding, standaard canoniek voor de invoerhash."""
    if isinstance(waarde, Decimal):
        if not waarde.is_finite():
            raise ValueError("JSON vereist eindige getallen")
        if behoud_schaal:
            return format(waarde, "f")
        with localcontext() as context:
            context.prec = len(waarde.as_tuple().digits)
            return format(waarde.normalize(), "f") if waarde else "0"
    if isinstance(waarde, dict):
        return (
            "{"
            + ",".join(
                f"{json.dumps(sleutel)}:{json_tekst(waarde[sleutel], behoud_schaal=behoud_schaal)}"
                for sleutel in sorted(waarde)
            )
            + "}"
        )
    if isinstance(waarde, list):
        return (
            "[" + ",".join(json_tekst(item, behoud_schaal=behoud_schaal) for item in waarde) + "]"
        )
    return json.dumps(waarde)


def json_waarde(waarde: object) -> Json:
    """Maak de dataclasses en tuples van de rekenkern geschikt voor een JSON-document."""
    if is_dataclass(waarde) and not isinstance(waarde, type):
        return json_waarde(asdict(waarde))
    if isinstance(waarde, dict):
        return {str(sleutel): json_waarde(item) for sleutel, item in waarde.items()}
    if isinstance(waarde, tuple | list):
        return [json_waarde(item) for item in waarde]
    return cast(Json, waarde)


def document_van(waarde: object) -> Document:
    return cast(Document, json_waarde(waarde))


def veldpad(pad: str, veld: str) -> str:
    return f"{pad}.{veld}" if pad else veld


def lijstpad(pad: str, index: int, item: Json) -> str:
    if pad == "scenarios" and isinstance(item, dict):
        scenario = item.get("waarde") if "reden" in item else item
        rol = scenario.get("rol") if isinstance(scenario, dict) else None
        if isinstance(rol, dict):
            rol = rol.get("waarde")
        if isinstance(rol, str):
            return f"{pad}[{rol}]"
    nummer = index + 1 if pad.endswith(".jaren") else index
    return f"{pad}[{nummer}]"


def _decimaal(waarde: Json, pad: str) -> Decimal:
    if not isinstance(waarde, bool) and isinstance(waarde, str | int | Decimal):
        try:
            getal = Decimal(waarde)
            if getal.is_finite():
                # JSONB bewaart cijfers achter de komma, in decimale notatie zonder teken op nul.
                return Decimal(format(getal if getal else getal.copy_abs(), "f"))
        except InvalidOperation:
            pass
    raise ValueError(f"{pad} vereist een eindig getal")


def _object(soort: type, waarde: Json, pad: str, eerdere_fouten: tuple[str, ...] = ()) -> object:
    if soort is Datum and isinstance(waarde, str):
        try:
            dag = date.fromisoformat(waarde)
        except ValueError:
            raise ValueError(f"{pad} vereist een kalenderdatum") from None
        return Datum(jaar=dag.year, maand=dag.month, dag=dag.day)
    if not isinstance(waarde, dict):
        raise ValueError(f"{pad or 'aannamebestand'} vereist een object")
    # Spec eerste-analyse-alle-weigeringen: alle vormfouten samen, in de volgorde van het bestand.
    velden = {veld.name: veld for veld in fields(soort)}
    fouten = list(eerdere_fouten)
    argumenten = {}
    for naam, item in waarde.items():
        sleutel = veldpad(pad, naam)
        if naam not in velden:
            fouten.append(f"{sleutel} is geen invoerveld")
            continue
        try:
            argumenten[naam] = _lees(velden[naam].type, item, sleutel)
        except ValueError as error:
            fouten.extend(str(error).splitlines())
    fouten.extend(
        f"{veldpad(pad, naam)} ontbreekt"
        for naam, veld in velden.items()
        if naam not in waarde and veld.default is MISSING
    )
    if fouten:
        raise ValueError("\n".join(fouten))
    if soort is Datum:
        try:
            date(
                **cast(
                    dict[str, int],
                    {
                        "year": argumenten["jaar"],
                        "month": argumenten["maand"],
                        "day": argumenten["dag"],
                    },
                )
            )
        except ValueError:
            raise ValueError(f"{pad} vereist een kalenderdatum") from None
    return soort(**argumenten)


def _alternatief(soorten: tuple[object, ...], waarde: Json, pad: str) -> object:
    if waarde is None and type(None) in soorten:
        return None
    opties = [soort for soort in soorten if soort is not type(None)]
    if len(opties) == 1:
        return _lees(opties[0], waarde, pad)
    if isinstance(waarde, dict):
        for soort in opties:
            if is_dataclass(soort) and waarde.keys() == {veld.name for veld in fields(soort)}:
                return _lees(soort, waarde, pad)
    raise ValueError(f"{pad} vereist één volledige vorm uit het rekencontract")


def _lees(soort: object, waarde: Json, pad: str) -> object:  # noqa: PLR0911
    if soort is Decimal:
        return _decimaal(waarde, pad)
    if isinstance(soort, TypeAliasType):
        return _lees(soort.__value__, waarde, pad)
    if get_origin(soort) is UnionType:
        return _alternatief(get_args(soort), waarde, pad)
    if get_origin(soort) is tuple and isinstance(waarde, list):
        item_type = get_args(soort)[0]
        items, fouten = [], []
        for i, item in enumerate(waarde):
            try:
                items.append(_lees(item_type, item, lijstpad(pad, i, item)))
            except ValueError as error:
                fouten.extend(str(error).splitlines())
        if fouten:
            raise ValueError("\n".join(fouten))
        return tuple(items)
    if get_origin(soort) is Literal and waarde in get_args(soort):
        return waarde
    if soort in (bool, int, str) and type(waarde) is soort:
        return waarde
    if isinstance(soort, type) and is_dataclass(soort):
        return _object(soort, waarde, pad)
    raise ValueError(f"{pad} heeft een ongeldige waarde: {waarde!r}")


def rekeninvoer(waarden: Document, fouten: tuple[str, ...] = ()) -> Invoer:
    lacunes = waarden.get("beslissende_lacunes")
    if isinstance(lacunes, list):
        # Oude tekstvoorbehouden lezen als items zonder bron.
        waarden = {
            **waarden,
            "beslissende_lacunes": [
                {"tekst": item} if isinstance(item, str) else item for item in lacunes
            ],
        }
    methode = waarden.get("methode")
    scenarios = waarden.get("scenarios")
    if (
        isinstance(methode, dict)
        and methode.get("leases") == "operationeel"
        and isinstance(scenarios, list)
    ):
        waarden = {
            **waarden,
            "scenarios": [
                {
                    **s,
                    "jaren": [
                        {**j, "leaseaflossingsratio": 0} if isinstance(j, dict) else j
                        for j in cast(list[Json], s["jaren"])
                    ],
                }
                if isinstance(s, dict) and isinstance(s.get("jaren"), list)
                else s
                for s in scenarios
            ],
        }
    return cast(Invoer, _object(Invoer, zonder_terminale_k_e(waarden), "", fouten))


def zonder_terminale_k_e(waarden: Document) -> Document:
    """Rekenversie 24: de eindwaarde rekent met de k_e van de run; een oude terminale k_e
    telt niet mee, in de berekening noch als variantwijziging."""
    scenarios = waarden.get("scenarios")
    if not isinstance(scenarios, list):
        return waarden
    return {
        **waarden,
        "scenarios": [
            {
                **s,
                "terminaal": {
                    naam: item
                    for naam, item in cast(Document, s["terminaal"]).items()
                    if naam != "eigenvermogenskosten"
                },
            }
            if isinstance(s, dict) and isinstance(s.get("terminaal"), dict)
            else s
            for s in scenarios
        ],
    }


def is_verwijzing(waarde: Json) -> bool:
    return isinstance(waarde, dict) and "snapshot" in waarde


# Spec 36: een waarde die de belegger zelf gaf, draagt naast haar reden `"bron": "eigenaar"`.
# Vanaf deze rekenversie volgt de FCFE-referentie de terugkerende FCFE zonder SBC-terugtelling.
REFERENTIEVERSIE = 21


def _oude_referentie(bron: Beslisprofiel | Run) -> bool:
    """Alleen een variant van een ouder van vóór REFERENTIEVERSIE, of van een ouder die haar
    referentie daardoor al leeg droeg, mag zonder FCFE-referentie rekenen."""
    return isinstance(bron, Run) and (
        bron.calculation_version < REFERENTIEVERSIE
        or cast(Document, bron.opgeloste_invoer["waarden"]).get("core_fcfe_referentie") is None
    )


def _aanname(
    waarde: Json, pad: str, redenen: dict[str, str], eigenaar: set[str], fouten: list[str]
) -> Json:
    if isinstance(waarde, dict) and ("reden" in waarde or set(waarde) == {"waarde"}):
        reden = waarde.get("reden")
        velden = set(waarde)
        if pad == "opening.omzet" and "periode" in velden:
            _omzetperiode(waarde["periode"])
            velden.remove("periode")
        bron = waarde.get("bron")
        if (
            pad in _EENHEDEN
            and pad != "p0"
            and isinstance(bron, str)
            and not isinstance(waarde.get("waarde"), dict)
        ):
            velden.remove("bron")
        vorm = omhulling(waarde, velden)
        if not vorm or not isinstance(reden, str) or not reden.strip():
            melding = f"{pad} vereist een waarde met een reden"
            if not pad.startswith("scenarios["):
                raise ValueError(melding)
            fouten.append(melding)
            return waarde.get("waarde")
        redenen[pad] = reden
        if bron == EIGENAAR:
            eigenaar.add(pad)
        return waarde["waarde"]
    return waarde


def _ontvouw(
    waarde: Json, pad: str, redenen: dict[str, str], eigenaar: set[str], fouten: list[str]
) -> Json:
    if pad == "ontbrekende_invoer" and isinstance(waarde, dict):
        for begrip, item in waarde.items():
            if (
                isinstance(item, dict)
                and isinstance(reden := item.get("reden"), str)
                and reden.strip()
            ):
                redenen[veldpad(pad, begrip)] = reden
        return waarde
    # Oude modelkasbasis vervalt vóór ontvouwen, ongeacht de vorm van subvelden.
    if pad.endswith(".kasbasis") and ".jaren[" in pad:
        return None
    if pad:
        waarde = _aanname(waarde, pad, redenen, eigenaar, fouten)
    if is_verwijzing(waarde):
        return waarde
    if isinstance(waarde, dict):
        return {
            naam: _ontvouw(item, veldpad(pad, naam), redenen, eigenaar, fouten)
            for naam, item in waarde.items()
        }
    if isinstance(waarde, list):
        return [
            _ontvouw(item, lijstpad(pad, i, item), redenen, eigenaar, fouten)
            for i, item in enumerate(waarde)
        ]
    return waarde


def ontvouw(
    document: Document, eigenaar: set[str] | None = None, fouten: list[str] | None = None
) -> tuple[Document, dict[str, str]]:
    """Waarden en redenen per pad; `eigenaar` verzamelt de paden die de belegger gaf."""
    redenen: dict[str, str] = {}
    meldingen = [] if fouten is None else fouten
    waarden = _ontvouw(document, "", redenen, set() if eigenaar is None else eigenaar, meldingen)
    if fouten is None and meldingen:
        raise ValueError("\n".join(meldingen))
    if not isinstance(waarden, dict):
        raise ValueError("Een aannamebestand moet één JSON-object zijn")
    return waarden, redenen


def reden_bij(pad: str, redenen: dict[str, str]) -> str | None:
    sleutel = max(
        (
            sleutel
            for sleutel in redenen
            if not sleutel or pad == sleutel or pad.startswith((sleutel + ".", sleutel + "["))
        ),
        key=len,
        default="",
    )
    return redenen.get(sleutel)


def _vind(
    waarde: Document, snapshot: SnapshotInvoer, pad: str, fouten: list[str]
) -> SnapshotGetal | None:
    begrip = str(waarde["snapshot"])
    if set(waarde) == {"snapshot", "periode"}:
        item, aantal = opzoeking(snapshot, begrip, periode=waarde["periode"])
    elif set(waarde) == {"snapshot", "datum"} and isinstance(waarde["datum"], str):
        item, aantal = opzoeking(snapshot, begrip, datum=waarde["datum"])
    else:
        fouten.append(f"{pad} vereist een snapshotverwijzing met periode of datum")
        return None
    if item is None or aantal != 1:
        fout = "ontbreekt" if not aantal else "is dubbelzinnig"
        fouten.append(f"{pad}: {json_tekst(waarde)} {fout} in het snapshot")
        return None
    eenheid = _EENHEDEN.get(pad, "bedrag")
    if item.eenheid != eenheid:
        fouten.append(f"{pad}: vereist {eenheid}, snapshot bevat {item.eenheid}")
        return None
    return item


def _operationeel(waarden: Document) -> bool:
    methode = waarden.get("methode")
    return isinstance(methode, dict) and methode.get("leases") == "operationeel"


# Spec 33: in een aannamebestand "vul deze post uit de openingsdatum van het snapshot"; een
# nieuwe analyse zet een oude verwijzing van kas, schuld of werkkapitaal hierop om.
OPENINGSVERWIJZING: Document = {"snapshot": "openingsdatum"}
_POSTNAMEN = {
    "opening.cash": "kas",
    "opening.bruto_schuld": "bruto schuld",
    "opening.werkkapitaal": "werkkapitaal",
}


def _omzetperiode(periode: Json) -> Document:
    if isinstance(periode, dict):
        soort = periode.get("kind")
        if soort == "boekjaar" and isinstance(periode.get("label"), str) and periode["label"]:
            return periode
        if soort in ("ttm", "kwartaal", "reeks"):
            try:
                einde = date.fromisoformat(str(periode["end"]))
                if soort == "ttm" or date.fromisoformat(str(periode["start"])) <= einde:
                    return periode
            except KeyError, ValueError:
                pass
    raise ValueError("opening.omzet.periode vereist een boekjaarlabel of geldige datums")


def _periode_van_omzet(item: SnapshotGetal, start: Openingsdatum) -> Document | None:
    if item.periode is not None:
        return item.periode
    if (
        item.begrip == "netto_omzet"
        and item is start.kwartaal.get("netto_omzet")
        and start.soort == "kwartaal"
    ):
        return ttm_periode(start)
    return None


def _vul_omzet_in(
    opening: Document, snapshot: SnapshotInvoer, start: Openingsdatum, herkomst: Document
) -> list[str]:
    """Een weggelaten omzet volgt de TTM-snapshotwaarde of het laatste boekjaar."""
    if "omzet" in opening:
        return []
    ttm = op_kwartaalopening(start, "netto_omzet")
    item = ttm or jaarstroom(snapshot, "netto_omzet")
    if item is None:
        return []
    opening["omzet"] = item.waarde
    verwijzing: Document = {"snapshot": "netto_omzet"}
    verwijzing.update({"datum": str(item.datum)} if ttm else {"periode": item.periode})
    gegevens: Document = {
        "verwijzing": verwijzing,
        **item.herkomst,
        "periode": _periode_van_omzet(item, start),
    }
    if not ttm and (reden := snapshot.ttm_redenen.get("netto_omzet")):
        gegevens["voorbehoud"] = reden
    herkomst["opening.omzet"] = gegevens
    return ["opening.omzet"]


def _ev_bij_p0(snapshot: SnapshotInvoer, start: Openingsdatum) -> Document:
    """Leg de peildatumaandelen en de kwartaalgrondslag voor de multiples bij P0 vast."""
    leest("aandelen_uitstaand", "peildatum")
    aandelen = [
        v
        for v in snapshot.zoek("aandelen_uitstaand", datum=str(snapshot.peildatum))
        if v.periode is None and v.eenheid == "aantal" and v.waarde > 0
    ]
    uitkomst: Document = {
        "aandelen": aandelen[0].waarde if len(aandelen) == 1 else None,
        "aandelen_reden": None if len(aandelen) == 1 else snapshot.peildatum_aandelen_reden,
        "peildatum": str(snapshot.peildatum),
        "jaareinde": None
        if snapshot.laatste_boekjaareinde is None
        else str(snapshot.laatste_boekjaareinde),
    }
    if start.soort != "kwartaal":
        return uitkomst
    kwartaal = {
        begrip: op_kwartaalopening(start, begrip)
        for begrip in (
            "kortlopende_beleggingen",
            "bedrijfsresultaat_ifrs",
            "afschrijvingen_amortisatie",
        )
    }
    if all(v is not None for v in kwartaal.values()):
        uitkomst["periode"] = ttm_periode(start)
        uitkomst["waarden"] = {
            begrip: item.waarde
            for begrip, item in (*kwartaal.items(), *start.posten.items())
            if item is not None
            and begrip
            in (
                "kortlopende_beleggingen",
                "bedrijfsresultaat_ifrs",
                "afschrijvingen_amortisatie",
                "bruto_schuld_totaal",
                "liquide_middelen",
            )
        }
    return uitkomst


def _standvoorbehoud(jaarposten: dict[str, date], *, terugval: bool, regel: str) -> str:
    """Het voorbehoud bij een stand uit de posten: de terugval van een kwartaalopening, de
    posten uit de jaarbalans en de contractpost die alleen per boekjaar bestaat."""
    delen = [RATIO_ONBRUIKBAAR] if terugval else []
    delen += [
        f"{begrip.replace('_', ' ')} per {moment:%d-%m-%Y} uit de jaarbalans"
        for begrip, moment in jaarposten.items()
    ]
    delen += ["geen kwartaalwaarde bij EODHD of in het kwartaalbericht"] if jaarposten else []
    delen += [ALLEEN_PER_BOEKJAAR] if terugval and regel == CONTRACTREGEL else []
    return "; ".join(delen)


def _vul_opening_in(
    waarden: Document,
    opening: Document,
    start: Openingsdatum,
    herkomst: Document,
    snapshot: SnapshotInvoer,
) -> Document:
    """Spec 33: vul weggelaten kas, bruto schuld en werkkapitaal (of een
    `OPENINGSVERWIJZING`) uit de openingsdatum; een eigen waarde van de agent wint, en bij
    operationele leases blijft de schuld open. Geeft het openingsveld van de run (datum,
    soort en de posten die AIMM vulde). Met extra aftrek voor de contractpost op het
    boekjaareinde telt die post mee. Een kwartaalopening laat het werkkapitaal aan de
    basislijn (werkkapitaalratio * opening.omzet); alleen bij een onbruikbare ratio vult
    zij de stand, met balansdatums, vindplaatsen en de reden."""
    dag = None if start.datum is None else start.datum.isoformat()
    gevuld: list[Json] = []
    contract = contractpost(snapshot)
    extra = Decimal(0) if _operationeel(waarden) else extra_aftrek(snapshot)

    def leeg(veld: str) -> bool:
        return veld not in opening or opening[veld] == OPENINGSVERWIJZING

    def bewaar(veld: str, waarde: Decimal, gegevens: Document) -> None:
        opening[veld] = waarde
        eerder = herkomst.get(f"opening.{veld}")
        herkomst[f"opening.{veld}"] = {**(eerder if isinstance(eerder, dict) else {}), **gegevens}
        gevuld.append(f"opening.{veld}")

    for veld, begrip in (("cash", "liquide_middelen"), ("bruto_schuld", "bruto_schuld_totaal")):
        item = start.posten.get(begrip)
        if not leeg(veld) or item is None or (veld == "bruto_schuld" and _operationeel(waarden)):
            continue
        verwijzing: Document = {"snapshot": begrip, "datum": str(item.datum)}
        bewaar(veld, item.waarde, {"verwijzing": verwijzing, **item.herkomst})
    werkkapitaal = start.werkkapitaal()
    posten = [start.posten.get(b) for b in OPENINGSPOSTEN[2:]]
    regel = WERKKAPITAALREGEL
    jaarposten = start.jaarposten
    terugval = start.soort == "kwartaal" and not _operationeel(waarden)
    if terugval and "waarde" in cast(Document, basislijn(snapshot)["werkkapitaalratio"]):
        # Een kwartaalopening volgt de werkkapitaalratio; de basislijn vult haar.
        werkkapitaal = None
    elif extra and werkkapitaal is not None:
        werkkapitaal -= extra
        posten.append(contract)
        regel = CONTRACTREGEL
    if leeg("werkkapitaal") and werkkapitaal is not None:
        # Eén afgeleide waarde; per bron (soort en levering of filing) de vindplaatsen.
        # Per bron en balansmoment: een post uit de jaarbalans houdt haar eigen datum.
        bronnen: dict[tuple[Json, Json, str | None], list[str]] = {}
        for post in posten:
            moment = dag
            if post is not None and post.handelsdatum not in (None, start.datum):
                moment = str(post.handelsdatum)
            elif post is not None and post is contract and start.soort == "kwartaal":
                moment = str(post.datum)  # de contractpost staat op het boekjaareinde
            for bron in cast(list[Document], post.herkomst.get("bronnen") or [] if post else []):
                sleutel = (bron.get("bron"), bron.get("oorsprong"), moment)
                bronnen.setdefault(sleutel, []).append(str(bron.get("vindplaats")))
        afgeleid: Document = {
            "verwijzing": {"regel": regel, "datum": dag},
            "regel": regel,
            "eenheid": "bedrag",
            "valuta": start.posten["voorraden"].herkomst.get("valuta"),
            "oorsprong": "afgeleid",
            "bronnen": [
                {
                    "bron": b,
                    "oorsprong": o,
                    "vindplaats": "; ".join(v),
                    "waarde": werkkapitaal,
                    "datum": d,
                }
                for (b, o, d), v in bronnen.items()
            ],
        }
        if voorbehoud := _standvoorbehoud(jaarposten, terugval=terugval, regel=regel):
            afgeleid["voorbehoud"] = voorbehoud
        bewaar("werkkapitaal", werkkapitaal, afgeleid)
    elif opening.get("werkkapitaal") == OPENINGSVERWIJZING:
        # Zonder volledig werkkapitaal op de openingsdatum ontbreekt de post, zoals een
        # weggelaten werkkapitaal.
        opening.pop("werkkapitaal")
    return {"datum": dag, "soort": start.soort, "posten": gevuld}


def _voeg_voorbehoud_toe(waarden: Document, voorbehoud: Document) -> None:
    lacunes = waarden.get("beslissende_lacunes")
    lijst = lacunes if isinstance(lacunes, list) else []
    if voorbehoud not in lijst:
        waarden["beslissende_lacunes"] = [voorbehoud, *lijst]


def _indexvoorbehoud(waarden: Document, aanvullend: Document, snapshot: SnapshotInvoer) -> None:
    """Spec 34: een open indexrij door een valutaverschil krijgt haar oorzaak als voorbehoud."""
    if "alternatieven" not in aanvullend and (reden := valutaverschil(snapshot)):
        _voeg_voorbehoud_toe(waarden, {"tekst": reden, "bron": "Snapshot, slotkoers"})


def _terugvalvoorbehoud(
    waarden: Document, start: Openingsdatum, gevuld: list[Json], herkomst: Document
) -> None:
    """Spec 33: bij een terugval op het boekjaareinde één voorbehoud vooraan de lijst, met de
    reden; het noemt alleen de posten die AIMM daaruit vulde, en een behouden
    werkkapitaalverwijzing als het werkkapitaal daar onberekenbaar is (resultaat 5)."""
    if start.reden is None or start.datum is None:
        return
    posten = [_POSTNAMEN[str(p)] for p in gevuld]
    vervolg = (
        f"{', '.join(posten)} per boekjaareinde {start.datum}"
        if posten
        else "de opening volgt de eigen waarden"
    )
    werkkapitaal = herkomst.get("opening.werkkapitaal")
    if (
        start.werkkapitaal() is None
        and isinstance(werkkapitaal, dict)
        and "verwijzing" in werkkapitaal
    ):
        verwijzing = json_tekst(werkkapitaal["verwijzing"])
        vervolg += f"; werkkapitaal is daar onberekenbaar en behoudt de verwijzing {verwijzing}"
    _voeg_voorbehoud_toe(
        waarden,
        {
            "tekst": f"Geen kwartaalopening ({start.reden}); {vervolg}.",
            "bron": "Snapshot, laatste boekjaareinde",
        },
    )


def _ontbrekende_aandelen(
    snapshot: SnapshotInvoer, opening: Document, herkomst: Document
) -> list[str]:
    if snapshot.gereedheid.get("aandelen_uitstaand") != "ontbrekend":
        return []
    peil: Document = {"snapshot": "aandelen_uitstaand", "datum": str(snapshot.peildatum)}
    waarde = opening.get("aandelen")
    if not isinstance(waarde, dict) or not is_verwijzing(waarde):
        return []
    if waarde != peil:
        raise ValueError("opening.aandelen vereist de aandelenstand op de peildatum")
    if snapshot.zoek("aandelen_uitstaand", datum=str(snapshot.peildatum)):
        return []
    opening["aandelen"] = None
    herkomst["opening.aandelen"] = {
        "verwijzing": peil,
        "ontbrekend": snapshot.peildatum_aandelen_reden or "aandelen_uitstaand ontbreekt",
    }
    return ["opening.aandelen"]


def _vul_in(
    waarden: Document, snapshot: SnapshotInvoer, redenen: dict[str, str]
) -> tuple[Document, Document]:
    opening = waarden.get("opening")
    if not isinstance(opening, dict):
        raise ValueError("opening vereist een object")
    fouten: list[str] = []
    herkomst: Document = {
        pad: {"reden": reden}
        if pad.startswith("opening.")
        else {"reden": reden, "bron": "aannamebestand"}
        for pad, reden in redenen.items()
    }
    start = openingsdatum(snapshot)
    openingsveld = _vul_opening_in(waarden, opening, start, herkomst, snapshot)
    gevuld = cast(list[Json], openingsveld["posten"])
    klaar = [*gevuld, *_vul_omzet_in(opening, snapshot, start, herkomst)]
    klaar.extend(_ontbrekende_aandelen(snapshot, opening, herkomst))
    for pad in [p for p in _EENHEDEN if p not in klaar]:
        object_, veld = (waarden, pad) if pad == "p0" else (opening, pad.removeprefix("opening."))
        waarde = object_.get(veld)
        reden = redenen.get(pad)
        if not isinstance(waarde, dict) or not is_verwijzing(waarde):
            if pad == "opening.werkkapitaal" and veld not in object_:
                continue  # De basislijn vult de waarde en haar formule samen.
            if veld not in object_ or reden is None:
                fouten.append(f"{pad} vereist een aanname met reden of een snapshotverwijzing")
            continue
        if waarde == OPENINGSVERWIJZING:
            fouten.append(f"{pad}: het snapshot heeft deze post niet op de openingsdatum")
            continue
        item = _vind(waarde, snapshot, pad, fouten)
        if item is None:
            continue
        object_[veld] = item.waarde
        gegevens: Document = {"verwijzing": waarde, **item.herkomst}
        if reden is not None:
            gegevens["reden"] = reden
        periode = _periode_van_omzet(item, start) if pad == "opening.omzet" else None
        gegevens.update({"periode": periode} if periode is not None else {})
        if pad == "p0":
            if item.handelsdatum is None:
                fouten.append("p0: handelsdatum ontbreekt in de snapshotbron")
            else:
                dag = item.handelsdatum.isoformat()
                gegevens["handelsdatum"] = dag
                waarden["peildatum"] = dag
                herkomst["peildatum"] = gegevens
        herkomst[pad] = gegevens
    _terugvalvoorbehoud(waarden, start, gevuld, herkomst)
    if fouten:
        raise ValueError("\n".join(fouten))
    return herkomst, openingsveld


def _vul_basislijn_in(waarden: Document, snapshot: SnapshotInvoer, herkomst: Document) -> Document:
    if _operationeel(waarden):
        return {}
    opening = cast(Document, waarden["opening"])
    basis = basislijn(snapshot, opening)

    def vul(houder: Document, veld: str, pad: str, sleutel: str) -> None:
        item = cast(Document, basis[sleutel])
        if veld not in houder and "waarde" in item:
            houder[veld] = item["waarde"]
            info: Document = {
                "bron": "basislijn",
                **({"oorsprong": "afgeleid"} if pad == "opening.werkkapitaal" else {}),
                "boekjaar": item["boekjaar"],
                "regel": item["regel"],
                **{
                    k: item[k]
                    for k in (
                        "periode",
                        "bronnen",
                        "mediaan",
                        "bronjaren",
                        "reden",
                        "voorbehoud",
                        "openingsdatum",
                    )
                    if k in item
                },
            }
            if veld in JAARVELDEN:
                periode = item.get("periode")
                tijd = (
                    f"TTM tot {periode['end']}"
                    if isinstance(periode, dict)
                    else f"boekjaar {item['boekjaar']}"
                )
                info["reden"] = f"volgt de basislijn: {item['regel']}, {tijd}"
            herkomst[pad] = info
            if veld == "overige_nietkas" and "reden" in item:
                info["voorbehoud"] = item["reden"]
                _voeg_voorbehoud_toe(
                    waarden,
                    {
                        "tekst": f"Overige niet-kasposten op 0 gezet. {item['reden']}",
                        "bron": "Basislijn uit het snapshot",
                    },
                )

    vul(opening, "werkkapitaal", "opening.werkkapitaal", "opening.werkkapitaal")
    scenarios = waarden.get("scenarios")
    for i, scenario in enumerate(scenarios if isinstance(scenarios, list) else []):
        if not isinstance(scenario, dict):
            continue
        jaren = scenario.get("jaren")
        for nr, jaar in enumerate(jaren if isinstance(jaren, list) else [], 1):
            if isinstance(jaar, dict):
                for veld in JAARVELDEN:
                    vul(
                        jaar, veld, f"{lijstpad('scenarios', i, scenario)}.jaren[{nr}].{veld}", veld
                    )
    return basis


def _los_ev_posten_op(
    waarden: Document, snapshot: SnapshotInvoer, start: Openingsdatum, herkomst: Document
) -> list[str]:
    """AF-04: AIMM vult de EV-posten zelf; een verwijzing van de agent telt niet. Kortlopende
    beleggingen volgen de openingsdatum van kas en schuld, bij een ontbrekende kwartaalwaarde
    het laatste boekjaareinde met voorbehoud; minderheidsbelangen het boekjaareinde.
    Zonder boekjaareinde geldt alleen een gevraagde aanname op de peildatum.
    Geeft de posten die nog ontbreken."""
    waarden.pop("ev_posten", None)
    posten: Document = {}
    ontbreekt: list[str] = []
    for begrip in _EV_POSTEN:
        pad = f"ev_posten.{begrip}"
        herkomst.pop(pad, None)
        item = op_kwartaalopening(start, begrip) if begrip == "kortlopende_beleggingen" else None
        gegevens: Document = {}
        if item is None:
            leest(begrip, "laatste_jaareinde")
            keuze = snapshot.openingskeuze
            post = keuze.posts[begrip] if keuze and begrip == "kortlopende_beleggingen" else None
            einde = post.on_date if post else snapshot.laatste_boekjaareinde
            items = [
                v
                for v in snapshot.zoek(begrip)
                if v.eenheid == "bedrag"
                and (
                    v.herkomst.get("oorsprong") == "aanname"
                    or (
                        einde is not None
                        and (
                            v.datum == einde
                            if v.periode is None
                            else v.periode.get("kind") == "boekjaar"
                            and v.periode.get("end") == einde.isoformat()
                        )
                    )
                )
            ]
            if len(items) != 1:
                ontbreekt.append(begrip)
                continue
            item = items[0]
            if start.soort == "kwartaal" and begrip == "kortlopende_beleggingen":
                voorbehoud: str | None
                if post is None:
                    # Oud snapshot zonder vastgelegde openingskeuze.
                    voorbehoud = (
                        f"Kortlopende beleggingen per boekjaareinde {einde}: geen kwartaalwaarde "
                        f"op de openingsdatum {start.datum}."
                    )
                else:
                    voorbehoud = post.reason if post.on_date else None
                if voorbehoud:
                    gegevens["voorbehoud"] = voorbehoud
                    _voeg_voorbehoud_toe(
                        waarden, {"tekst": voorbehoud, "bron": "Snapshot, laatste boekjaareinde"}
                    )
        posten[begrip] = item.waarde
        verwijzing: Document = {"snapshot": begrip}
        verwijzing.update(
            {"datum": str(item.datum)} if item.periode is None else {"periode": item.periode}
        )
        herkomst[pad] = {"verwijzing": verwijzing, **item.herkomst, **gegevens}
    if not ontbreekt:
        waarden["ev_posten"] = posten
    return ontbreekt


# De snapshotpost die een jaaruitkering staaft, met het deel van de vindplaats dat een bron
# moet noemen. Bruto inkoop staaft alleen een rapportage die de bruto aankoop eigen aandelen
# afzonderlijk tagt; een netto post zonder die tag (EODHD) staaft haar niet. Uitgifte heeft
# geen snapshotpost met de geleverde aandelen en hun koers (A.13) en blijft ongedateerd.
_BRUTO_INKOOP = "PaymentsToAcquireOrRedeemEntitysShares"
_UITKERINGSPOSTEN = {
    "dividend": ("betaald_dividend", ""),
    "inkoop": ("inkoop_eigen_aandelen", _BRUTO_INKOOP),
}


def _uitkeringsdag(
    snapshot: SnapshotInvoer, begrip: str, vindplaats: str, periode: Json
) -> date | None:
    """De vroegste bewezen openbaarmaking van de post over het opgegeven boekjaar, uit een
    bron waarvan de vindplaats `vindplaats` noemt, of None."""
    if not isinstance(periode, str) or not re.fullmatch(r"(FY)?\d{4}", periode.strip()):
        return None
    leest(begrip, "alle_boekjaren")
    jaar = snapshot.zoek(begrip, periode=periode.strip().removeprefix("FY"))
    bronnen = jaar[0].herkomst.get("bronnen") if len(jaar) == 1 else None
    return min(
        (
            date.fromisoformat(dag)
            for bron in (bronnen if isinstance(bronnen, list) else [])
            if isinstance(bron, dict)
            and isinstance(dag := bron.get("beschikbaar"), str)
            and vindplaats in str(bron.get("vindplaats"))
        ),
        default=None,
    )


def _dateer_uitkeringen(uitkeringen: Json, snapshot: SnapshotInvoer) -> Json:
    """De peildatum van een jaaruitkering is de bewezen beschikbaarheid van haar snapshotpost,
    nooit een datum van de agent; zonder bewijs vervalt ze. De beurswaarde rekent de kern zelf."""
    if not isinstance(uitkeringen, dict):
        return uitkeringen
    gedateerd: Document = {}
    for naam, invoer in uitkeringen.items():
        if naam == "beurswaarde":
            continue
        gedateerd[naam] = invoer
        if isinstance(invoer, dict):
            rij = {veld: waarde for veld, waarde in invoer.items() if veld != "peildatum"}
            post = _UITKERINGSPOSTEN.get(naam)
            dag = None if post is None else _uitkeringsdag(snapshot, *post, rij.get("periode"))
            gedateerd[naam] = rij if dag is None else {**rij, "peildatum": dag.isoformat()}
    return gedateerd


def _verwijder_kasbasis(waarden: Document) -> Document:
    herkomst: Document = {}
    scenarios = waarden.get("scenarios")
    for i, scenario in enumerate(scenarios if isinstance(scenarios, list) else []):
        if not isinstance(scenario, dict):
            continue
        jaren = scenario.get("jaren")
        for nr, jaar in enumerate(jaren if isinstance(jaren, list) else [], 1):
            if isinstance(jaar, dict) and "kasbasis" in jaar:
                jaar.pop("kasbasis")
                pad = f"{lijstpad('scenarios', i, scenario)}.jaren[{nr}].kasbasis"
                herkomst[pad] = {
                    "reden": "kasbasis verwijderd; de kern rekent de kasstroom op rekenversie 11."
                }
    return herkomst


NORMEN = ("q", "houdgrens", "verliesbudget", "concentratiegrens")


def _los_normen_op(
    waarden: Document, herkomst: Document, redenen: dict[str, str], bron: Beslisprofiel | Run
) -> None:
    if isinstance(bron, Beslisprofiel):
        for pad in NORMEN:
            if pad not in waarden:
                waarden[pad] = getattr(bron, pad)
                herkomst[pad] = {"bron": "beslisprofiel"}
            elif pad in ("verliesbudget", "concentratiegrens") and pad not in redenen:
                raise ValueError(f"{pad} vereist een waarde met een reden")
        return
    oud = cast(Document, bron.opgeloste_invoer["waarden"])
    bronnen = cast(Document, bron.opgeloste_invoer["herkomst"])
    for pad in NORMEN:
        vorige = oud.get(pad)
        keuze = waarden.get(pad, vorige)
        if keuze is not None:
            keuze = _decimaal(keuze, pad)
        if keuze == vorige:
            waarden[pad] = vorige
            herkomst.pop(pad, None)
            if pad in bronnen:
                herkomst[pad] = bronnen[pad]
        else:
            if pad not in redenen:
                raise ValueError(f"{pad} vereist een waarde met een reden")
            waarden[pad] = keuze
            herkomst[pad] = {"bron": EIGENAAR, "reden": redenen[pad]}


_BOEKJAAR_IN_REDEN = re.compile(
    r"\bboekjaar\s+(\d{4})\b(?!\s*(?:[/\u2013-]|,|en\b|of\b|tot\b|t/m)\s*\d)",
    re.IGNORECASE,
)
_TTM_IN_REDEN = re.compile(
    r"\b(?:ttm|ltm|twaalf maanden)\s+(?:tot(?: en met)?|t/m)\s+", re.IGNORECASE
)
_ISO_IN_REDEN = re.compile(r"\d{4}-\d{2}-\d{2}\b")


def _omzetperiode_uit_reden(reden: str) -> Document | None:
    """Lees een expliciet benoemde periode uit de bestaande aannamevorm."""
    boekjaren = set(_BOEKJAAR_IN_REDEN.findall(reden))
    ttm = list(_TTM_IN_REDEN.finditer(reden))
    if not ttm:
        return {"kind": "boekjaar", "label": boekjaren.pop()} if len(boekjaren) == 1 else None
    if boekjaren or len(ttm) != 1:
        return None
    gevonden = _ISO_IN_REDEN.match(reden, ttm[0].end())
    if gevonden is None:
        return None
    try:
        einde = date.fromisoformat(gevonden[0])
    except ValueError:
        return None
    return {"kind": "ttm", "end": einde.isoformat()}


def _bewaar_openingsbron(aannames: Document, herkomst: Document) -> None:
    originele_opening = aannames.get("opening")
    if isinstance(originele_opening, dict) and "reden" in originele_opening:
        originele_opening = originele_opening.get("waarde")
    if not isinstance(originele_opening, dict):
        return
    for veld, item in originele_opening.items():
        gegevens = herkomst.get(f"opening.{veld}")
        if (
            isinstance(item, dict)
            and "bron" in item
            and isinstance(gegevens, dict)
            and "reden" in gegevens
            and "verwijzing" not in gegevens
        ):
            bron = item["bron"]
            if (
                isinstance(bron, str)
                and bron.strip()
                and bron.strip().casefold() != "aannamebestand"
            ):
                gegevens["bron"] = bron.strip()
    aanname = originele_opening.get("omzet")
    omzetbron = herkomst.get("opening.omzet")
    if (
        not isinstance(aanname, dict)
        or not isinstance(omzetbron, dict)
        or "verwijzing" in omzetbron
    ):
        return
    reden = aanname.get("reden")
    if not isinstance(reden, str):
        return
    periode = (
        _omzetperiode(aanname["periode"])
        if "periode" in aanname
        else _omzetperiode_uit_reden(reden)
    )
    if periode is not None:
        omzetbron["periode"] = periode


def _tekst(waarde: Json) -> bool:
    return isinstance(waarde, str) and any(c.isalnum() for c in waarde)


def _schatting(begrip: str, snapshot: SnapshotInvoer, item: Document) -> Decimal:
    if "waarde" not in item:
        raise ValueError("AIMM mist de waarde bij de bron.")
    if not _tekst(item.get("bron")):
        raise ValueError("AIMM mist een bruikbare bron bij de waarde.")
    bewijs = snapshot.aanvulbewijs.get(begrip, {})
    if bewijs.get("antwoord") != item:
        raise ValueError("AIMM mist een bruikbare bron met controleerbaar bewijs bij de waarde.")
    if bewijs.get("fout"):
        raise ValueError(f"AIMM mist een bruikbare bron: {bewijs['fout']}.")
    waarde = _decimaal(item["waarde"], begrip)
    if begrip == "aandelen_uitstaand" and waarde <= 0:
        raise ValueError("AIMM vereist een positieve aandelenstand.")
    if snapshot.tekorten[begrip]["teken"] == "niet-negatief" and waarde < 0:
        raise ValueError("AIMM vereist een niet-negatieve waarde.")
    return waarde


def _antwoord(begrip: str, snapshot: SnapshotInvoer, item: Json) -> tuple[Decimal | None, str]:
    if not isinstance(item, dict) or not _tekst(item.get("reden")):
        return None, "AIMM mist een bruikbare reden."
    reden = f"Agent · {item['reden']}"
    if set(item) == {"reden"}:
        return None, f"Waarde open. {reden}"
    try:
        waarde = _schatting(begrip, snapshot, item)
    except ValueError as fout:
        return None, f"{fout} {reden}"
    doel = snapshot.tekorten[begrip]
    eenheid = doel["valuta"] or doel["eenheid"]
    bewijs = snapshot.aanvulbewijs[begrip].get("bewijs", {})
    perioden = ""
    if isinstance(bewijs, dict) and "bronwaarde" in bewijs:
        for naam, periode, datum in (
            ("Bron", bewijs.get("bronperiode"), bewijs.get("brondatum")),
            ("Schatting", doel["periode"], doel["datum"]),
        ):
            moment = periode["end"] if isinstance(periode, dict) else datum
            if isinstance(periode, dict):
                perioden += f" · {naam}: {periode['label']} t/m "
            else:
                perioden += f" · {naam} per "
            perioden += f"{date.fromisoformat(str(moment)):%d-%m-%Y}"
    return waarde, f"Schatting in {eenheid} · {waarde} · {item['reden']} · {item['bron']}{perioden}"


def invoerantwoorden(snapshot: SnapshotInvoer, invoer: Json) -> Document:
    """Vergelijk bij de definitieve uitkomst alle gevraagde begrippen met het antwoord."""
    antwoorden = invoer if isinstance(invoer, dict) else {}
    return {
        begrip: _antwoord(begrip, snapshot, antwoorden[begrip])[1]
        if begrip in antwoorden
        else "AIMM meldt dat het antwoord ontbreekt."
        for begrip in snapshot.tekorten
    }


def _aanvullen(snapshot: SnapshotInvoer, invoer: Json) -> tuple[SnapshotInvoer, Document]:
    """Neem alleen gemotiveerde vervangingen op in de rekenkopie. Historie blijft feitelijk."""
    if not isinstance(invoer, dict):
        raise ValueError("ontbrekende_invoer vereist een object")
    extra = []
    aannames: Document = {}
    for begrip, item in invoer.items():
        doel = snapshot.tekorten.get(begrip)
        if doel is None:
            raise ValueError(f"{begrip} is geen gevraagd tekort")
        waarde, _ = _antwoord(begrip, snapshot, item)
        if waarde is None or not isinstance(item, dict):
            continue
        periode = cast(Document | None, doel["periode"])
        dag = date.fromisoformat(str(doel["datum"])) if doel["datum"] else None
        if snapshot.zoek(begrip, periode=periode, datum=str(dag) if dag else None):
            raise ValueError(f"{begrip} heeft al een snapshotwaarde")
        bron: Document = {
            **doel,
            "oorsprong": "aanname",
            "bron": item["bron"],
            "reden": item["reden"],
            "waarde": waarde,
            "bewijs": snapshot.aanvulbewijs[begrip]["bewijs"],
        }
        aannames[begrip] = bron
        extra.append(SnapshotGetal(begrip, periode, dag, waarde, str(doel["eenheid"]), bron))
    return replace(snapshot, waarden=(*snapshot.waarden, *extra)), aannames


def _vul_markt_in(
    waarden: Document, snapshot: SnapshotInvoer
) -> tuple[Document, OntbrekendeMarktinvoerError | None]:
    if "markt" in waarden:
        if waarden["markt"] is None:
            raise ValueError("markt vereist expliciete marktgegevens")
        return {}, None
    try:
        markt, herkomst = markt_uit_snapshot(snapshot)
    except OntbrekendeMarktinvoerError as fout:
        if snapshot.gereedheid.get(fout.begrip) != "ontbrekend":
            raise
        # Geen vervangende getallen voor CAPM. Projecties en kasbrug blijven mogelijk.
        waarden["markt"] = None
        return {}, fout
    waarden["markt"] = document_van(markt)
    return herkomst, None


def los_op(
    aannames: Document, snapshot: SnapshotInvoer, profiel: Beslisprofiel | Run
) -> tuple[Invoer, Document]:
    eigenaar: set[str] = set()
    fouten: list[str] = []
    waarden, redenen = ontvouw(aannames, eigenaar, fouten)
    snapshot, aanvullingen = _aanvullen(snapshot, waarden.pop("ontbrekende_invoer", {}))
    redenen = {k: v for k, v in redenen.items() if not k.startswith("ontbrekende_invoer.")}
    marktbron, markttekort = _vul_markt_in(waarden, snapshot)
    herkomst, openingsveld = _vul_in(waarden, snapshot, redenen)
    _bewaar_openingsbron(aannames, herkomst)
    herkomst.update(_verwijder_kasbasis(waarden))
    basis = _vul_basislijn_in(waarden, snapshot, herkomst)
    herkomst.update(marktbron)
    start = openingsdatum(snapshot)
    ev_ontbreekt = _los_ev_posten_op(waarden, snapshot, start, herkomst)
    eigenaar = {pad for pad in eigenaar if not pad.startswith("ev_posten")}
    if waarden.get("k_e_zoekinterval") is not None and "k_e_zoekinterval" not in redenen:
        raise ValueError("k_e_zoekinterval vereist een waarde met een reden")
    for pad in ("stresspad", "core_fcfe_referentie"):
        if pad in waarden and pad not in redenen:
            raise ValueError(f"{pad} vereist een waarde met een reden")
    leeg = "core_fcfe_referentie" in waarden and waarden["core_fcfe_referentie"] is None
    if leeg and not _oude_referentie(profiel):
        raise ValueError("core_fcfe_referentie vereist een waarde met een reden")
    for pad in eigenaar:
        bron: Document = {"bron": EIGENAAR, "reden": redenen[pad]}
        if pad == "opening.omzet":
            bron.update(
                {k: v for k, v in cast(Document, herkomst.get(pad, {})).items() if k == "periode"}
            )
        herkomst[pad] = bron
    _los_normen_op(waarden, herkomst, redenen, profiel)
    grens = waarden.pop("houdgrens")
    houdgrens = None if grens is None else _decimaal(grens, "houdgrens")
    aanvullend: Document = {
        pad: waarden.pop(pad)
        for pad in (
            "uitkeringen",
            "alternatieven",
            "gevoeligheden",
            "waarderingsbasis",
            "historische_kasbasis",
            "kasbrugafwijking",
        )
        if pad in waarden
    }
    _indexvoorbehoud(waarden, aanvullend, snapshot)
    if "kasbrugafwijking" in aanvullend and "kasbrugafwijking" not in redenen:
        raise ValueError("kasbrugafwijking vereist een waarde met een reden")
    if "uitkeringen" in aanvullend:
        aanvullend["uitkeringen"] = _dateer_uitkeringen(aanvullend["uitkeringen"], snapshot)
    aanvullend["historie"] = list(snapshot.historie)
    aanvullend["ev_bij_p0"] = _ev_bij_p0(snapshot, start)
    invoer = rekeninvoer(waarden, tuple(fouten))
    if invoer.opening.omzet <= 0:
        raise ValueError("opening.omzet moet positief zijn")
    if houdgrens is not None and not 0 <= houdgrens <= invoer.q:
        raise ValueError("houdgrens moet tussen 0 en q liggen")
    if invoer.ev_posten is None and any(
        isinstance(s.verkoopaanname, EvEbitdaVerkoop) for s in invoer.scenarios
    ):
        raise ValueError(
            "EV/EBITDA-verkoop vereist ev_posten; het snapshot mist " + ", ".join(ev_ontbreekt)
        )
    return invoer, {
        **_adviesbasis(snapshot, aanvullingen, herkomst, markttekort),
        "basislijn": basis,
        "waarden": {**document_van(invoer), "houdgrens": houdgrens},
        "herkomst": herkomst,
        "snapshot_peildatum": snapshot.peildatum.isoformat(),
        "aanvullend": aanvullend,
        "openingsdatum": openingsveld,
    }


def blokkeert_oordeel(begrip: str, status: Json) -> bool:
    """EV-posten worden al getoetst bij de verkoopaanname van elk scenario.
    De overige verplichte posten gelden ongeacht de verkoopmethode."""
    return status == "ontbrekend" and begrip not in _EV_POSTEN


def _adviesbasis(
    snapshot: SnapshotInvoer,
    aanvullingen: Document,
    herkomst: Document,
    markttekort: OntbrekendeMarktinvoerError | None,
) -> Document:
    for info in herkomst.values():
        if isinstance(info, dict) and info.get("oorsprong") == "aanname":
            info.pop("verwijzing", None)
    herkomst.update({f"ontbrekende_invoer.{k}": v for k, v in aanvullingen.items()})
    oorzaken = {}
    if snapshot.peildatum_aandelen_reden:
        oorzaken["aandelen_uitstaand"] = (
            f"aandelen_uitstaand ontbreekt. {snapshot.peildatum_aandelen_reden}"
        )
    if markttekort:
        oorzaken[markttekort.begrip] = str(markttekort)
    tekorten = [
        oorzaken.get(k, f"{k} ontbreekt")
        for k, status in snapshot.gereedheid.items()
        if blokkeert_oordeel(k, status) and k not in aanvullingen
    ]
    for pad, info in herkomst.items():
        if (
            pad.startswith("opening.")
            and isinstance(info, dict)
            and "reden" in info
            and "verwijzing" not in info
            and not info.get("regel")
            and not info.get("bron")
        ):
            tekorten.append(f"{pad} mist een bron")
    if snapshot.gereedheid.get("opening") == "verouderd":
        tekorten.insert(0, snapshot.verouderd or "opening verouderd")
    aannames: Document = {
        pad: info
        for pad, info in herkomst.items()
        if isinstance(info, dict)
        and info.get("reden")
        and info.get("bron")
        and not (info.get("bron") == "basislijn" and "regel" in info)
        and "verwijzing" not in info
    }
    return {
        "advies_aannames": aannames,
        "gereedheid": {**snapshot.gereedheid, **dict.fromkeys(aanvullingen, "aanname")},
        "geen_oordeel": "Geen oordeel. " + "; ".join(tekorten) if tekorten else None,
    }
