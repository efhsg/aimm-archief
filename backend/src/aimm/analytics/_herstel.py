"""Pas gerichte wijzigingen atomair toe op de ruwe, nog te toetsen aannames."""

import json
from copy import deepcopy
from dataclasses import dataclass
from decimal import Context, Decimal, localcontext
from typing import cast

from pydantic import TypeAdapter

from aimm.analytics._run_input import blokkeert_oordeel
from aimm.analytics.basislijn import JAARVELDEN
from aimm.analytics.contracts import Invoer
from aimm.analytics.rapportinvoer import aanvulling, zonder_aanvulling
from aimm.analytics.run_contracts import (
    EIGENAAR,
    Beslisprofiel,
    Document,
    Json,
    RapportAanvullingen,
    Run,
    SnapshotInvoer,
)
from aimm.analytics.run_output import bereken_kasbrug, kasbrugbasis
from aimm.analytics.runs import (
    NORMEN,
    invoerantwoorden,
    json_tekst,
    lees_document,
    lijstpad,
    los_op,
    veldpad,
)
from aimm.analytics.snapshotvariant import snapshotvariant
from aimm.evidence.contracts import FIGURE_SCALES, MarketConversion

SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {"wijzigingen_json": {"type": "string"}},
    "required": ["wijzigingen_json"],
    "additionalProperties": False,
}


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


def aannamevorm(gevraagd: tuple[str, ...] = ()) -> dict[str, object]:
    """Rekencontract en optionele rapportinvoer, ook voor gerichte aanvullingen."""
    vorm = TypeAdapter(Invoer).json_schema()
    aanvullingen = TypeAdapter(RapportAanvullingen).json_schema()
    vorm["properties"].update(aanvullingen["properties"])
    vorm["$defs"].update(aanvullingen["$defs"])
    vorm["properties"]["k_e_zoekinterval"] = {
        "type": "object",
        "properties": {
            "waarde": {"$ref": "#/$defs/GroeiInterval"},
            "reden": {"type": "string", "pattern": r"\S"},
        },
        "required": ["waarde", "reden"],
        "additionalProperties": False,
        "description": "Gemotiveerd zoekinterval voor de gewogen omslag-k_e; grenzen als fracties.",
    }
    vorm["required"].append("k_e_zoekinterval")
    tekst = {"type": "string", "pattern": "[^\\W_]"}
    antwoord = {
        "type": "object",
        "properties": {
            "waarde": {"type": "number"},
            "reden": tekst,
            "bron": tekst,
            "bewijs": {
                "oneOf": [
                    {
                        "type": "object",
                        "properties": {
                            "snapshot": tekst,
                            "periode": tekst,
                            "datum": {"type": "string", "format": "date"},
                        },
                        "required": ["snapshot"],
                        "additionalProperties": False,
                    },
                    {
                        "type": "object",
                        "properties": {
                            "document_id": {"type": "string", "format": "uuid"},
                            "position": {"type": "integer", "minimum": 1},
                            "label": tekst,
                            "column": tekst,
                            "shown": tekst,
                            "scale": {"type": "integer", "enum": list(FIGURE_SCALES)},
                            "conversion": TypeAdapter(MarketConversion).json_schema(),
                        },
                        "required": [
                            "document_id",
                            "position",
                            "label",
                            "column",
                            "shown",
                            "scale",
                        ],
                        "additionalProperties": False,
                    },
                ]
            },
        },
        "required": ["reden"],
        "oneOf": [{"required": ["waarde", "bron", "bewijs"]}, {"maxProperties": 1}],
        "additionalProperties": False,
    }
    vorm["properties"]["ontbrekende_invoer"] = {
        "type": "object",
        "properties": dict.fromkeys(gevraagd, antwoord),
        "required": list(gevraagd),
        "additionalProperties": False,
    }
    if gevraagd:
        vorm["required"].append("ontbrekende_invoer")
    vorm["properties"]["beslissende_lacunes"] = {
        "type": "array",
        "maxItems": 8,
        "items": {
            "type": "object",
            "properties": {
                "tekst": {"type": "string", "maxLength": 200},
                "bron": {
                    "type": "string",
                    "description": "Leesbare vindplaats; leeg als die ontbreekt.",
                },
            },
            "required": ["tekst", "bron"],
            "additionalProperties": False,
        },
        "description": "Hooguit 8 voorbehouden, elk één korte zin met vindplaats.",
    }
    for soort, velden in (
        ("Jaarinvoer", JAARVELDEN),
        ("Stand", ("omzet", "cash", "bruto_schuld", "werkkapitaal")),
    ):
        definitie = vorm["$defs"][soort]
        definitie["required"] = [v for v in definitie["required"] if v not in velden]
    jaarvelden = vorm["$defs"]["Jaarinvoer"]["properties"]
    jaarvelden["dividendvloer"] = {
        "type": "object",
        "properties": {
            "waarde": jaarvelden["dividendvloer"],
            "eenheid": {"const": "bedrag_per_aandeel"},
            "reden": {"type": "string"},
        },
        "required": ["waarde", "eenheid"],
        "additionalProperties": False,
        "description": "Dividendvloer per gewoon aandeel; de kern vermenigvuldigt met aandelen.",
    }
    return vorm


def _met_reden(waarde: object) -> bool:
    return (
        isinstance(waarde, dict)
        and set(waarde) == {"waarde", "reden"}
        and isinstance(waarde["reden"], str)
        and bool(waarde["reden"].strip())
    )


def waarde(waarde: object) -> object:
    return waarde["waarde"] if isinstance(waarde, dict) and _met_reden(waarde) else waarde


def _dividendeenheden(inhoud: Document, nummer: int) -> list[str]:
    """Toets de AI-eenheid vóór vertaling naar het ongewijzigde runcontract."""
    jaren = waarde(inhoud.get("jaren"))
    if not isinstance(jaren, list):
        return []  # De gewone analysevalidatie meldt de ongeldige jaarinvoer.
    fouten = []
    for jaar_nr, item in enumerate(jaren, 1):
        jaar = waarde(item)
        if not isinstance(jaar, dict):
            continue
        dividend = jaar.get("dividendvloer")
        if (
            not isinstance(dividend, dict)
            or dividend.get("eenheid") != "bedrag_per_aandeel"
            or set(dividend)
            not in (
                {"waarde", "eenheid"},
                {"waarde", "eenheid", "reden"},
            )
        ):
            fouten.append(
                f"scenario {nummer}.jaren[{jaar_nr}].dividendvloer vereist "
                '{"waarde": getal, "eenheid": "bedrag_per_aandeel"}, eventueel met reden; '
                "de kern vermenigvuldigt dit met de aandelen op jaarultimo. "
                "Een totaaldividend is geen bedrag per aandeel."
            )
            continue
        # Bewaar een eventuele bronreden in de bestaande aannamevorm.
        jaar["dividendvloer"] = (
            {"waarde": dividend["waarde"], "reden": dividend["reden"]}
            if "reden" in dividend
            else dividend["waarde"]
        )
    return fouten


def _peildatumaandelen(opening: object, peildatum: str, ontbrekend: bool) -> bool:
    if not isinstance(opening, dict):
        return False
    aandelen = waarde(opening.get("aandelen"))
    peil = {"snapshot": "aandelen_uitstaand", "datum": peildatum}
    if aandelen == peil:
        return True
    if ontbrekend and (
        aandelen is None
        or (isinstance(aandelen, dict) and aandelen.get("snapshot") == "aandelen_uitstaand")
    ):
        # Alleen een aanvulling voor de peildatum mag de ontbrekende stand invullen.
        opening["aandelen"] = peil
        return True
    return False


def aannames(
    basis: Document, peildatum: str, horizon: Json = 5, *, aandelen_ontbreken: bool = False
) -> Document:
    # Behoud de getaltypen en laat de eenheidsvertaling alleen de kopie wijzigen.
    aannames = deepcopy(basis)
    # De belegger koos de horizon (spec 36), of het vertrekpunt; `los_op` rekent met deze h.
    aannames["h"] = deepcopy(horizon)
    fouten = []
    # Een herziening op een nieuwer snapshot neemt de gemotiveerde verwijzingen van
    # `snapshotvariant` over; de verwijzing zelf blijft dezelfde.
    if waarde(aannames.get("p0")) != {"snapshot": "slotkoers", "datum": peildatum}:
        fouten.append("p0 vereist de slotkoers op de snapshotpeildatum")
    if not _peildatumaandelen(waarde(aannames.get("opening")), peildatum, aandelen_ontbreken):
        fouten.append("opening.aandelen vereist een snapshotverwijzing naar aandelen_uitstaand")
    for veld in ("markt", "q", "houdgrens", "verliesbudget", "concentratiegrens"):
        if veld in aannames:
            fouten.append(f"Laat {veld} weg; AIMM leest het snapshot en het beslisprofiel")
    if not _met_reden(aannames.get("methode")):
        fouten.append("methode vereist een waarde met een reden")
    scenarios = aannames.get("scenarios")
    if isinstance(scenarios, list):
        for nummer, scenario in enumerate(scenarios, 1):
            if not _met_reden(scenario):
                fouten.append(f"scenario {nummer} vereist een waarde met een reden")
                continue
            inhoud = scenario.get("waarde") if isinstance(scenario, dict) else None
            gewicht = inhoud.get("gewicht") if isinstance(inhoud, dict) else None
            # Een kans die de eigenaar via Nieuwe analyse koos, draagt ook `bron: eigenaar`.
            if isinstance(gewicht, dict) and gewicht.get("bron") == EIGENAAR:
                gewicht = {k: v for k, v in gewicht.items() if k != "bron"}
            if not isinstance(inhoud, dict) or not _met_reden(gewicht):
                fouten.append(f"scenario {nummer}: gewicht vereist een waarde met een bronreden")
            if isinstance(inhoud, dict):
                fouten.extend(_dividendeenheden(inhoud, nummer))
    if fouten:
        raise ValueError("\n".join(fouten))
    return aannames


def dividendschaal(
    aannames: Document, snapshot: SnapshotInvoer, profiel: Beslisprofiel | Run
) -> tuple[Invoer, Document]:
    """Herken een evidente totaalschaal, los van de financierbaarheid van de run.

    Honderd jaaromzetten laat ook uitzonderlijke uitkeringen ruim toe. We toetsen
    iedere vloer bij dezelfde openingsaandelen, zonder toekomstige aandelenmutaties
    of een tweede snapshotoplosser. Dit is een schaalreferentie, geen dividendplafond
    voor de rekenkern; alleen gegenereerde eerste analyses doorlopen deze controle.
    """
    invoer, opgelost = los_op(aannames, snapshot, profiel)
    opening = invoer.opening
    if opening.aandelen is None:
        return invoer, opgelost
    fouten = []
    with localcontext(Context(prec=34)):
        grens = Decimal(100) * opening.omzet
        for scenario in invoer.scenarios:
            for jaar_nr, jaar in enumerate(scenario.jaren, 1):
                totaal = jaar.dividendvloer * opening.aandelen
                if totaal > grens:
                    fouten.append(
                        f"scenario {scenario.rol}.jaren[{jaar_nr}].dividendvloer="
                        f"{jaar.dividendvloer:f}: verwacht bedrag_per_aandeel; "
                        f"bij opening.aandelen={opening.aandelen:f} stuks volgt "
                        f"totaaldividend={totaal:f} valuta-eenheden. "
                        f"Schaalreferentie uit dezelfde opgeloste snapshotinvoer: "
                        f"opening.omzet={opening.omzet:f} valuta-eenheden per jaar; "
                        f"grens=100 * opening.omzet={grens:f}. "
                        "Evidente schaalverwisseling: leid een bedrag per aandeel af "
                        "als de bron een totaaldividend noemt."
                    )
    if fouten:
        raise ValueError("\n".join(fouten))
    return invoer, opgelost


def _kasbrugherstel(run: Run) -> str | None:
    toets = run.uitvoer.get("kasbrugtoets")
    if not isinstance(toets, dict) or toets.get("status") != "afwijkend":
        return None
    if toets.get("duiding") == "verklaard":
        return None
    rijen = cast(list[Document], toets.get("rijen", []))
    posten = sorted(rijen, key=lambda r: abs(cast(Decimal, r["verschil"])), reverse=True)
    herkomst = cast(Document, run.opgeloste_invoer["herkomst"])
    # De uitleg staat in `prompts/herstel.md`; hier alleen de berekening als JSON.
    return "Kasbrug groter dan 10%: " + json_tekst(
        {
            "boekjaar": toets.get("boekjaar"),
            "status": toets.get("status"),
            "gerealiseerd": toets.get("gerealiseerd"),
            "basis_j1": toets.get("basis_j1"),
            "verschil": toets.get("verschil"),
            "verschilposten": cast(list[Json], posten),
            "vindplaatsen": {
                "boekjaar": toets.get("herkomst"),
                "modelaannames": {
                    pad: bron
                    for pad, bron in herkomst.items()
                    if pad.startswith("scenarios[basis].jaren[1]")
                },
            },
        }
    )


@dataclass(slots=True)
class _KasbrugContext:
    feedback: Document | None = None
    bevestigd: tuple[Document, Json] | None = None
    vooraf: Json = None
    # De kasbrugberekening en bevestigde verklaring van het vertrekpunt van een herziening.
    vertrekpunt: tuple[Document, Json] | None = None

    def voorbereiden(
        self,
        aannames: Document,
        vorige: Json,
        snapshot: SnapshotInvoer,
        profiel: Beslisprofiel | Run,
    ) -> None:
        verklaring = aannames.pop("kasbrugafwijking", None)
        # Dezelfde aanvulling als de runopslag, zodat de kasbrug hier dezelfde basis toetst. De
        # aannames zelf blijven zonder: de runopslag vult en verklaart haar (`Runs.maak`).
        gevuld = {**aannames, **aanvulling(aannames, snapshot)}
        invoer, opgelost = dividendschaal(gevuld, snapshot, profiel)
        if self.feedback is None:
            self.vooraf = verklaring.get("reden") if isinstance(verklaring, dict) else None
        elif _met_reden(verklaring) and waarde(verklaring) is True:
            actueel = kasbrugbasis(bereken_kasbrug(invoer, opgelost))
            reden = cast(Document, verklaring)["reden"]
            vorige_reden = vorige.get("reden") if isinstance(vorige, dict) else None
            if reden not in (vorige_reden, self.vooraf) and actueel == kasbrugbasis(self.feedback):
                self.bevestigd = actueel, deepcopy(verklaring)
        # Een bevestigde verklaring, ook die van het vertrekpunt, blijft alleen bij dezelfde
        # berekening staan.
        if self.bevestigd is None and self.vertrekpunt is None:
            return
        toets = bereken_kasbrug(invoer, opgelost)
        actueel = kasbrugbasis(toets)
        if self.bevestigd is not None and self.bevestigd == (actueel, verklaring):
            aannames["kasbrugafwijking"] = verklaring
            return
        if self.vertrekpunt is None:
            return
        basis, oude = self.vertrekpunt
        if actueel == basis:
            raise ValueError(
                "kasbrugafwijking: de kasbrugberekening is gelijk aan die van het vertrekpunt; "
                "neem de verklaring van het vertrekpunt letterlijk over: " + json_tekst(oude)
            )
        # Een andere berekening: de verklaring van het vertrekpunt telt niet meer. Een nieuwe
        # verklaring telt pas na deze berekening, zoals in de gewone kasbrugcontrole.
        self.feedback = toets
        raise ValueError(
            "Kasbrugberekening gewijzigd ten opzichte van het vertrekpunt: "
            + json_tekst({"vertrekpunt": basis, "nu": actueel})
            + ". Geef kasbrugafwijking een nieuwe reden die deze berekening verklaart, met bron."
        )

    def beoordeel(self, run: Run) -> str | None:
        toets = run.uitvoer.get("kasbrugtoets")
        self.feedback = toets if isinstance(toets, dict) else None
        return _herstelreden(run)


def _herstelreden(run: Run) -> str | None:
    if run.uitvoer["eigenvermogenskosten"] is None:
        return _kasbrugherstel(run)
    zone = run.uitvoer.get("modelzone")
    redenen = []
    if isinstance(zone, dict) and zone.get("status") != "bruikbaar":
        redenen.append(
            "Modelzone niet bruikbaar: " + json.dumps(zone, default=str, ensure_ascii=False)
        )
    scenarios = run.uitvoer.get("scenarios")
    for scenario in scenarios if isinstance(scenarios, list) else []:
        if not isinstance(scenario, dict):
            continue
        verkoop = scenario.get("gekozen_verkoop")
        if isinstance(verkoop, dict) and verkoop.get("status") != "bruikbaar":
            redenen.append(
                f"Verkoopwaardering {scenario.get('rol')} niet bruikbaar: "
                + json.dumps(verkoop, default=str, ensure_ascii=False)
            )
    kasbrug = _kasbrugherstel(run)
    if kasbrug:
        redenen.append(kasbrug)
    return "\n".join(redenen) if redenen else None


def vertrekpunt(ouder: Run, snapshot: SnapshotInvoer) -> Document:
    """De aannames van het vertrekpunt in de aannamevorm van de vraag: op een nieuwer snapshot
    zoals `snapshotvariant`, zonder wat AIMM vult en met de dividendvloer per aandeel."""
    basis = ouder.aannames if ouder.snapshot_id == snapshot.id else snapshotvariant(ouder, snapshot)
    aannames = zonder_aanvulling(deepcopy(basis))
    # AIMM vult h en de normen; een weggelaten norm houdt die van het vertrekpunt (`los_op`).
    for veld in ("h", *NORMEN):
        aannames.pop(veld, None)
    scenarios = aannames.get("scenarios")
    for scenario in scenarios if isinstance(scenarios, list) else []:
        inhoud = waarde(scenario)
        jaren = waarde(inhoud.get("jaren")) if isinstance(inhoud, dict) else None
        for item in jaren if isinstance(jaren, list) else []:
            jaar = waarde(item)
            if isinstance(jaar, dict) and "dividendvloer" in jaar:
                vloer = jaar["dividendvloer"]
                jaar["dividendvloer"] = {
                    "waarde": waarde(vloer),
                    "eenheid": "bedrag_per_aandeel",
                    **({"reden": cast(Document, vloer)["reden"]} if _met_reden(vloer) else {}),
                }
    return aannames


def vertrekbasis(ouder: Run | None, horizon: int) -> tuple[Json, _KasbrugContext]:
    """Horizon en kasbrugcontext. Een herziening houdt de h van haar vertrekpunt en diens
    bevestigde kasbrugverklaring, zolang de berekening dezelfde blijft."""
    kasbrug = _KasbrugContext()
    if ouder is None:
        return horizon, kasbrug
    verklaring = ouder.aannames.get("kasbrugafwijking")
    toets = ouder.uitvoer.get("kasbrugtoets")
    if verklaring is not None and isinstance(toets, dict):
        kasbrug.bevestigd = kasbrug.vertrekpunt = kasbrugbasis(toets), deepcopy(verklaring)
    return ouder.aannames.get("h", horizon), kasbrug


def zonder_feit(oud: Json, nieuw: Json) -> bool:
    return (
        isinstance(oud, dict)
        and isinstance(nieuw, dict)
        and {"waarde", "reden"} <= oud.keys() <= {"waarde", "reden", "bron"}
        and {"waarde", "reden"} <= nieuw.keys() <= {"waarde", "reden", "bron"}
        and oud["reden"] == nieuw["reden"]
        and oud["waarde"] != nieuw["waarde"]
    )


def uitval(error: Exception, snapshot: SnapshotInvoer | None, basis: Document | None) -> str:
    reden = str(error) if isinstance(error, ValueError) else "Eerste analyse afgebroken"
    if snapshot:
        ontbrekend = [k for k, v in snapshot.gereedheid.items() if blokkeert_oordeel(k, v)]
        if isinstance(error, ValueError) and (ontbrekend or snapshot.verouderd):
            reden = "Geen oordeel. " + "; ".join(
                filter(None, [snapshot.verouderd, *ontbrekend, reden])
            )
        uitleg = invoerantwoorden(snapshot, (basis or {}).get("ontbrekende_invoer"))
        for begrip, tekst in uitleg.items():
            reden += f"\n{begrip} · {tekst}"
    return reden
