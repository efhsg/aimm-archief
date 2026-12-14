"""Aannamevorm en invoer van de aannamebeurt; de tekst staat in `prompts/aanname.md`."""

import json
from dataclasses import asdict

from pydantic import TypeAdapter

from aimm.analytics.contracts import Invoer
from aimm.analytics.run_contracts import (
    Beslisprofiel,
    Document,
    RapportAanvullingen,
    SnapshotInvoer,
)
from aimm.analytics.run_output import historische_waardering
from aimm.analytics.runs import JAARVELDEN, basislijn, ev_posten_ontbreken, json_tekst, ttm_kolom
from aimm.application.aanbeveling_prompt import snapshotpassages
from aimm.application.prompts import prompt
from aimm.evidence.contracts import Snapshot, SnapshotPassage

SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {"aannames_json": {"type": "string"}},
    "required": ["aannames_json"],
    "additionalProperties": False,
}

EENHEDEN = {
    "bedrag": (
        "opening.omzet/cash/bruto_schuld/werkkapitaal; bufferpad; "
        "jaren.overige_nietkas/cashcorrectie/nieuwe_schuld/aflossing; "
        "emissie.bedrag; vrijwillige_inkoop.bedrag; sbc.afwikkelingswaarde; "
        "core_fcfe_referentie"
    ),
    "aantal": "opening.aandelen",
    "bedrag_per_aandeel": (
        "p0; jaren.dividendvloer/compensatie_inkoopprijs; emissie.prijs; "
        "vrijwillige_inkoop.prijs; sbc.referentieprijs; "
        "verkoopaanname.bedrag_per_aandeel"
    ),
    "fractie": (
        "gewicht; jaren.omzetgroei/ebitmarge/afschrijvingsratio/sbc_ratio/"
        "schuldrentevoet/cashrentevoet/belastingtarief/werkkapitaalratio/"
        "capexratio/payout; sbc.fractie_openingsaandelen; "
        "terminaal.groei/rendement_nieuw_eigen_vermogen/"
        "cashbeloningsratio; zoekinterval; "
        "k_e_zoekinterval.waarde.ondergrens/bovengrens; marges"
    ),
    "multiple": "verkoopaanname.ev_ebitda",
    "jaren": "h; n",
}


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
                            "scale": {"type": "integer", "enum": [1, 1000, 1000000, 1000000000]},
                            "conversion": {
                                "enum": [
                                    "geen",
                                    "procent_naar_fractie",
                                    "continu_procent_naar_fractie",
                                    "basispunten_naar_fractie",
                                ]
                            },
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


def vraag(  # noqa: PLR0913 — horizon is de keuze van de belegger (spec 36)
    snapshot: Snapshot,
    profiel: Beslisprofiel,
    passages: tuple[SnapshotPassage, ...],
    documenten: dict[str, str],
    snapshotinvoer: SnapshotInvoer,
    *,
    horizon: int = 5,
    vertrekpunt: Document | None = None,
) -> str:
    """De aannamebeurt: `prompts/aanname.md` met de invoer als JSON. Met een `vertrekpunt`
    volgt `prompts/herzien.md` en staat dat aannamebestand als `vertrekpunt` in de invoer."""
    ev_ebitda = not ev_posten_ontbreken(snapshotinvoer)
    invoer = json.dumps(
        {
            "snapshot": asdict(snapshot),
            "gereedheid": snapshotinvoer.gereedheid,
            "verouderd": snapshotinvoer.verouderd,
            "gevraagde_invoer": snapshotinvoer.tekorten,
            "boekjaarhistorie": snapshotinvoer.historie,
            **ttm_kolom(snapshotinvoer),
            **(
                {"historische_waardering": historische_waardering(snapshotinvoer.historie)}
                if ev_ebitda
                else {}
            ),
            "basislijn": basislijn(snapshotinvoer),
            "beslisprofiel": asdict(profiel),
            "horizon": horizon,
            "aannamevorm": aannamevorm(tuple(snapshotinvoer.tekorten)),
            "eenheden": EENHEDEN,
            "documenten": documenten,
            "passages": snapshotpassages(passages),
        },
        default=str,
        ensure_ascii=False,
    )
    if vertrekpunt is None:
        return prompt("aanname").tekst + "\n" + invoer
    # Getallen blijven exacte JSON-getallen, zodat een overgenomen waarde gelijk blijft.
    invoer = invoer[:-1] + ', "vertrekpunt": ' + json_tekst(vertrekpunt, behoud_schaal=True) + "}"
    return prompt("aanname").tekst + "\n" + prompt("herzien").tekst + "\n" + invoer
