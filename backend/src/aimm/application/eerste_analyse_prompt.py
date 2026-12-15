"""Aannamevorm en invoer van de aannamebeurt; de tekst staat in `prompts/aanname.md`."""

import json
from dataclasses import asdict, replace

from aimm.analytics.analyse import aannamevorm
from aimm.analytics.run_contracts import (
    Beslisprofiel,
    Document,
    SnapshotInvoer,
)
from aimm.analytics.run_output import historische_waardering
from aimm.analytics.runs import basislijn, ev_posten_ontbreken, json_tekst, ttm_kolom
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
    bron = snapshotinvoer.bron or snapshot
    valuta = bron.currency
    if valuta and valuta.factors:
        # P0 en de boekjaarhistorie volstaan voor de beurt. De dagreeksen blijven lokaal.
        valuta = replace(valuta, rates=(), factors=replace(valuta.factors, days={}))
    invoer = json.dumps(
        {
            # De afzonderlijke passages hieronder zijn beperkt tot het gekozen effect.
            "snapshot": asdict(
                replace(bron, passages=None, analysis=None, meaning=None, currency=valuta)
            ),
            **(
                {"openingskeuze": asdict(snapshotinvoer.openingskeuze)}
                if snapshotinvoer.openingskeuze
                else {}
            ),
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
