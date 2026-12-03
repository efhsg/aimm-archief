"""Pas gerichte wijzigingen atomair toe op de ruwe, nog te toetsen aannames."""

import json
from copy import deepcopy
from decimal import Decimal
from typing import cast

from aimm.analytics.run_contracts import Document, Json
from aimm.analytics.runs import lees_document, lijstpad, veldpad
from aimm.application.eerste_analyse_prompt import aannamevorm

SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {"wijzigingen_json": {"type": "string"}},
    "required": ["wijzigingen_json"],
    "additionalProperties": False,
}

INSTRUCTIE = (
    "\nGebruik het samengestelde aannamebestand als basis. Lever alleen wijzigingen_json: "
    "een string met een JSON-lijst van wijzigingen, geen volledig aannamebestand. "
    'Vervang of vul aan met {"pad": "opening.cash", "waarde": '
    '{"waarde": 0, "reden": "Motiveer de aanname waar vereist."}}. '
    'Verwijder met {"pad": "veld", "verwijderen": true}. '
    "Gebruik de bestaande veldpaden: scenarios[basis].jaren[1].payout; "
    "scenario's via hun rol, jaren vanaf 1, andere lijsten vanaf 0. "
    "Waarden volgen dezelfde aannamevorm en eenheden als in de eerste beurt. "
    "Niet genoemde velden blijven behouden. Een niet-toepasbare lijst verandert de basis niet."
)


def lees_basis(output: object) -> Document:
    if not isinstance(output, dict) or not isinstance(output.get("aannames_json"), str):
        raise ValueError("Verwacht aannames_json met één JSON-aannamebestand")
    return lees_document(output["aannames_json"])


def _vorm(vorm: Document, definities: Document) -> Document:
    """Lees veldnamen uit dezelfde vorm als de eerste vraag, zonder waarden te toetsen."""
    if "$ref" in vorm:
        return _vorm(cast(Document, definities[str(vorm["$ref"]).rsplit("/", 1)[1]]), definities)
    eigenschappen = cast(Document, vorm.get("properties", {})).copy()
    for alternatief in cast(list[Document], vorm.get("anyOf", vorm.get("oneOf", []))):
        eigenschappen.update(cast(Document, _vorm(alternatief, definities).get("properties", {})))
    return {**vorm, "properties": eigenschappen}


def _inhoud(waarde: Json, vorm: Document, definities: Document) -> tuple[Json, Document]:
    """Ontvouw de gemotiveerde waarde en haar eventuele schemaomhulling samen."""
    vorm = _vorm(vorm, definities)
    if isinstance(waarde, dict) and set(waarde) == {"waarde", "reden"}:
        waarde = waarde["waarde"]
        eigenschappen = cast(Document, vorm.get("properties", {}))
        if set(eigenschappen) == {"waarde", "reden"}:
            vorm = _vorm(cast(Document, eigenschappen["waarde"]), definities)
    return waarde, vorm


def _doel(
    waarde: Json, vorm: Document, definities: Document, gezocht: str, pad: str = ""
) -> tuple[Document | list[Json], str | int]:
    # Redenen blijven om hun veld staan; veldpaden bevatten geen .waarde-segment.
    waarde, vorm = _inhoud(waarde, vorm, definities)
    if isinstance(waarde, dict):
        eigenschappen = cast(Document, vorm.get("properties", {}))
        for veld in waarde.keys() | eigenschappen.keys():
            sleutel = veldpad(pad, veld)
            if gezocht == sleutel:
                return waarde, veld
            if gezocht.startswith((sleutel + ".", sleutel + "[")):
                deelvorm = cast(Document, eigenschappen.get(veld, {}))
                if veld not in waarde and _vorm(deelvorm, definities).get("properties"):
                    waarde[veld] = {}
                return _doel(waarde.get(veld), deelvorm, definities, gezocht, sleutel)
    elif isinstance(waarde, list):
        for index, item in enumerate(waarde):
            sleutel = lijstpad(pad, index, item)
            if gezocht == sleutel:
                return waarde, index
            if gezocht.startswith((sleutel + ".", sleutel + "[")):
                return _doel(
                    item, cast(Document, vorm.get("items", {})), definities, gezocht, sleutel
                )
        # Ontbrekende scenario's gebruiken dezelfde rolpaden als bestaande scenario's.
        itemvorm = _vorm(cast(Document, vorm.get("items", {})), definities)
        eigenschappen = cast(Document, itemvorm.get("properties", {}))
        rolvorm = _vorm(cast(Document, eigenschappen.get("rol", {})), definities)
        if any(
            gezocht == lijstpad(pad, len(waarde), {"rol": rol})
            for rol in cast(list[Json], rolvorm.get("enum", []))
        ):
            return waarde, len(waarde)
        # Het eerstvolgende item kan ontbreken; nummering blijft die van lijstpad.
        if "items" in vorm and gezocht == lijstpad(pad, len(waarde), None):
            return waarde, len(waarde)
    raise ValueError(f"{gezocht}: onbekend of niet bereikbaar veldpad; basis ongewijzigd")


def pas_toe(basis: Document, output: object) -> Document:
    if not isinstance(output, dict) or not isinstance(output.get("wijzigingen_json"), str):
        raise ValueError("Verwacht wijzigingen_json met een JSON-lijst; basis ongewijzigd")
    wijzigingen = json.loads(
        output["wijzigingen_json"], parse_float=Decimal, parse_constant=Decimal
    )
    if not isinstance(wijzigingen, list):
        raise ValueError("Wijzigingen moeten een JSON-lijst zijn; basis ongewijzigd")
    samengesteld = deepcopy(basis)
    vorm = cast(Document, aannamevorm())
    definities = cast(Document, vorm["$defs"])
    for wijziging in wijzigingen:
        if (
            not isinstance(wijziging, dict)
            or not isinstance(wijziging.get("pad"), str)
            or not (
                set(wijziging) == {"pad", "waarde"}
                or (set(wijziging) == {"pad", "verwijderen"} and wijziging["verwijderen"] is True)
            )
        ):
            raise ValueError(
                "Elke wijziging vereist pad en waarde of verwijderen=true; basis ongewijzigd"
            )
        doel, veld = _doel(samengesteld, vorm, definities, wijziging["pad"])
        if isinstance(doel, dict) and isinstance(veld, str):
            if "waarde" in wijziging:
                doel[veld] = wijziging["waarde"]
            elif veld in doel:
                del doel[veld]
            else:
                raise ValueError(f"{wijziging['pad']}: veld ontbreekt; basis ongewijzigd")
        elif isinstance(doel, list) and isinstance(veld, int):
            if "waarde" in wijziging:
                # Vervang een item of vul het eerstvolgende aan.
                doel[veld : veld + 1] = [wijziging["waarde"]]
            elif veld < len(doel):
                del doel[veld]
            else:
                raise ValueError(f"{wijziging['pad']}: veld ontbreekt; basis ongewijzigd")
    return samengesteld
