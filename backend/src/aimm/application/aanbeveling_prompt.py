"""Eén getypeerd advies uit runmodel en de snapshotpassages van de run; de tekst staat in
`prompts/advies.md`, brontekst is invoer."""

import json

from aimm.analytics.run_contracts import Document, Json, Run
from aimm.application.aanbeveling_validatie import koersdatum
from aimm.application.analysis_read import historische_verkoopband, verkoopsoort
from aimm.application.prompts import prompt
from aimm.equity_intelligence.contracts import (
    AANBEVELING_MAX_LENGTH,
    ONDERBOUWING_MAX_LENGTH,
    TEKST_MIN_LENGTH,
)
from aimm.evidence.contracts import SnapshotPassage


def _object(properties: dict[str, object]) -> dict[str, object]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


_ADVIESTEKST: dict[str, object] = {
    "type": "string",
    "minLength": TEKST_MIN_LENGTH,
    "maxLength": AANBEVELING_MAX_LENGTH,
}
_BRON = _object({"document_id": _ADVIESTEKST, "positie": {"type": "integer", "minimum": 1}})
_BRONNEN = {"type": "array", "items": _BRON, "minItems": 1}
_OORDEELTEKST = {**_ADVIESTEKST, "maxLength": ONDERBOUWING_MAX_LENGTH}
_DEEL = _object({"tekst": _OORDEELTEKST, "bronnen": _BRONNEN})
SCHEMA = _object(
    {
        "uitkomst": {
            **_ADVIESTEKST,
            "enum": ["KOPEN", "HOUDEN", "AFBOUWEN", "VERKOPEN", "ONVOLDOENDE BASIS"],
        },
        "these": _ADVIESTEKST,
        "dragende_aannames": {
            "type": "array",
            "minItems": 1,
            "maxItems": 3,
            "items": _object(
                {
                    "aanname": _ADVIESTEKST,
                    "anker": _ADVIESTEKST,
                    "bereik": _ADVIESTEKST,
                    "tegenbewijs": _ADVIESTEKST,
                    "omslagvoorwaarde": _ADVIESTEKST,
                    "bronnen": _BRONNEN,
                }
            ),
        },
        "tegenbewijs": _ADVIESTEKST,
        "auteur": _ADVIESTEKST,
        "onderbouwing": {
            "anyOf": [
                _object(
                    {
                        "kwaliteitsoordeel": _DEEL,
                        "kans": _DEEL,
                        "risico": _DEEL,
                    }
                ),
                _object(
                    {
                        "kwaliteitsoordeel": _DEEL,
                        "kans": _DEEL,
                        "risico": _DEEL,
                        "afwijking": _DEEL,
                    }
                ),
            ]
        },
    }
)


def snapshotpassages(passages: tuple[SnapshotPassage, ...]) -> list[Document]:
    """Per vindplaats het document, de positie en de snapshotcitaten die er staan
    (documentketen 4b); de volledige passage blijft voor de brontoets."""
    return [
        {
            "document_id": str(p.passage.document_id),
            "positie": p.passage.position,
            "citaten": list(p.quotes),
        }
        for p in passages
    ]


def _gegevens(waarde: Json) -> Document:
    return waarde if isinstance(waarde, dict) else {}


def _maat(waarde: Json, eenheid: str) -> Document:
    if isinstance(waarde, dict):
        return {**waarde, "eenheid": eenheid}
    return {
        "waarde": waarde,
        "eenheid": eenheid,
        **({"status": "ontbrekend"} if waarde is None else {}),
    }


def _feiten(run: Run) -> Document:
    historie = _gegevens(run.opgeloste_invoer.get("aanvullend")).get("historie")
    laatste = _gegevens(historie[-1]) if isinstance(historie, list) and historie else {}
    waarden = _gegevens(laatste.get("waarden"))
    herkomst = _gegevens(laatste.get("herkomst"))
    kasstroom = "vrije_kasstroom_onderneming"
    if waarden.get(kasstroom) is None and waarden.get("vrije_kasstroom_ahold") is not None:
        kasstroom = "vrije_kasstroom_ahold"
    feiten: Document = {"boekjaar": laatste.get("jaar", "ontbrekend")}
    for begrip in (kasstroom, "betaald_dividend", "inkoop_eigen_aandelen"):
        bron = _gegevens(herkomst.get(begrip))
        # Snapshotinvoer normaliseert de kasstroomnaam, maar bewaart de bron onder haar naam.
        if begrip == "vrije_kasstroom_onderneming" and not bron:
            bron = _gegevens(herkomst.get("vrije_kasstroom_ahold"))
        valuta = str(bron.get("valuta") or "ontbrekend")
        feiten[begrip] = {**_maat(waarden.get(begrip), valuta), "valuta": valuta}
    return feiten


def _kwaliteit(historie: Json) -> Document:
    """De kwaliteitsmaatstaven uit de historie van de run: per boekjaar de jaarmaatstaven, het
    rendement op kapitaal en de cyclus."""
    bewaard = _gegevens(historie)
    rijen = bewaard.get("boekjaren")
    boekjaren = [_gegevens(j) for j in rijen] if isinstance(rijen, list) else []
    if not boekjaren:
        return {
            "status": bewaard.get("status", "ontbrekend"),
            "redenen": bewaard.get("redenen") or ["De run bevat geen boekjaarhistorie."],
        }
    return {
        "jaarmaatstaven": [
            {"jaar": j.get("jaar"), **_gegevens(j.get("maatstaven"))} for j in boekjaren
        ],
        "rendement_op_kapitaal": _maat(bewaard.get("rendement_op_kapitaal"), "fractie"),
        "cyclus": bewaard.get("cyclus", {"status": "ontbrekend"}),
        "eenheden": "marges, groei, kasconversie en rendement als fractie; bedragen en vrije "
        "kasstroom per aandeel in de rekenvaluta van het snapshot",
    }


def _verkoopvergelijking(scenario: Document, uitvoer: Document) -> Document:
    soort = verkoopsoort(scenario)
    if soort == "EV/EBITDA":
        verkoop = _gegevens(scenario.get("verkoopaanname")).get("ev_ebitda")
    elif soort == "P/FCFE":
        verkoop = _gegevens(uitvoer.get("p_fcfe_toets")).get("multiple")
    else:
        verkoop = {"waarde": None, "status": "niet van toepassing" if soort else "ontbrekend"}
    eenheid = soort if soort in {"EV/EBITDA", "P/FCFE"} else "multiple"
    return {
        "verkoopmultiple": _maat(verkoop, eenheid),
        "eindmultiple": _maat(scenario.get("eindmultiple"), eenheid),
        "historische_band": _maat(historische_verkoopband(uitvoer.get("historie"), soort), eenheid),
    }


def vraag(
    run: Run,
    passages: tuple[SnapshotPassage, ...],
    beperking: str | None = None,
) -> str:
    """`beperking`: waarom het aandeel van het snapshot buiten de modelvorm valt."""
    waarden = run.opgeloste_invoer["waarden"]
    uitvoer = run.uitvoer
    if not isinstance(waarden, dict):
        raise ValueError("Modelinvoer ontbreekt")
    gewogen = uitvoer.get("gewogen")
    waardering = uitvoer.get("waardering")
    stress = uitvoer.get("stress")
    scenarios = uitvoer.get("scenarios")
    if not isinstance(scenarios, list):
        scenarios = []
    herkomst = _gegevens(run.opgeloste_invoer.get("herkomst"))
    kasbrug = _gegevens(uitvoer.get("kasbrugtoets"))
    kasherkomst = _gegevens(kasbrug.get("herkomst"))
    gerealiseerde_valuta = str(
        _gegevens(kasherkomst.get("operationele_kasstroom")).get("valuta") or "ontbrekend"
    )
    # Basis J1 bouwt haar kasbedragen op vanuit de omzet, niet vanuit de slotkoers.
    modelvaluta = str(_gegevens(herkomst.get("opening.omzet")).get("valuta") or "ontbrekend")
    model = {
        "aannames_met_bron": run.opgeloste_invoer.get("advies_aannames", {}),
        "modelzone": uitvoer.get("modelzone"),
        "gewogen_irr": gewogen.get("irr") if isinstance(gewogen, dict) else None,
        "q": waarden.get("q"),
        "q_toets": uitvoer.get("q_toets"),
        "houdgrens": uitvoer.get("houdgrens"),
        "k_q": gewogen.get("koopgrens") if isinstance(gewogen, dict) else None,
        "houdprijs": uitvoer.get("houdprijs"),
        "v0": waardering.get("gewogen_v0") if isinstance(waardering, dict) else None,
        "stressverlies": stress.get("verlies_p0") if isinstance(stress, dict) else None,
        "kasrendement_j1": _maat(uitvoer.get("kasrendement_j1"), "fractie"),
        "uitkeringsrendement": _maat(
            _gegevens(uitvoer.get("uitkeringsrendement")).get("totaal"), "fractie"
        ),
        "kasbrugtoets": {
            "status": kasbrug.get("status", "ontbrekend"),
            "duiding": kasbrug.get("duiding", "ontbrekend"),
            "redenen": kasbrug.get("redenen", "ontbrekend"),
            "definitie": kasbrug.get("definitie", "ontbrekend"),
            "boekjaar": kasbrug.get("boekjaar", "ontbrekend"),
            "gerealiseerd": _maat(kasbrug.get("gerealiseerd"), gerealiseerde_valuta),
            "basis_j1": _maat(kasbrug.get("basis_j1"), modelvaluta),
        },
        "kwaliteit": _kwaliteit(uitvoer.get("historie")),
        "omslaggewicht": _maat(uitvoer.get("omslaggewicht"), "procentpunten"),
        "omslag_k_e": _maat(uitvoer.get("omslag_k_e"), "fractie"),
        "eigenvermogenskosten": _maat(uitvoer.get("eigenvermogenskosten"), "fractie"),
        "beslissende_lacunes": waarden.get("beslissende_lacunes", "ontbrekend"),
        "scenarios": [
            {
                "rol": s.get("rol"),
                "gewicht": s.get("gewicht"),
                "gewicht_eenheid": "fractie",
                "gewicht_reden": _gegevens(herkomst.get(f"scenarios[{s.get('rol')}].gewicht")).get(
                    "reden", "ontbrekend"
                ),
                "irr": s.get("horizonrendement"),
                **_verkoopvergelijking(s, uitvoer),
            }
            for s in scenarios
            if isinstance(s, dict)
        ],
    }
    return (
        prompt("advies").tekst
        + "\n"
        + json.dumps(
            {
                **({"B": beperking} if beperking else {}),
                "P": str(run.opgeloste_invoer["snapshot_peildatum"]),
                "koersdatum": str(koersdatum(run)),
                "M": model,
                "F": _feiten(run),
                "passages": snapshotpassages(passages),
            },
            default=str,
            ensure_ascii=False,
        )
    )
