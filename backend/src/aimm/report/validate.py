"""Structurele controle van de schema-8-invoer vóór het tekenen; rekent niets na.

Geport uit aandeel 3.57.2: report7.py (validate, zonder model- en detailcontroles),
presentation_contract.py (REPORT_SCHEMA_VERSION, PAGE_LAYOUTS, validate_advice zonder
detail.decision_checks/detail.policy), weighted_results.py (action_label), model_result.py
(ADVICE) en cover_widgets.py (validate_template, via cover.py).
"""

from typing import Any

from aimm.report.cover import validate_template

REPORT_SCHEMA_VERSION = 8
PAGE_LAYOUTS = ("cover", "business", "confidence", "company", "audit")
# GEEN ADVIES: AIMM-terugval zonder aanbeveling bij een modelzone zonder handelingslabel.
ADVICE = (
    "KOPEN",
    "HOUDEN",
    "AFBOUWEN",
    "VERKOPEN",
    "ONVOLDOENDE BASIS",
    "GEEN ADVIES",
    "GEEN OORDEEL",
)


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError("Schema 8: " + message)


def action_label(advice: str, current_position: object) -> str:
    """Vertaal het advies met de expliciet bekende positie (weighted_results.action_label)."""
    if current_position == 0 and advice in ("VERKOPEN", "HOUDEN"):
        return "NIET INSTAPPEN"
    return advice


def validate(data: dict[str, Any]) -> None:
    advice = data.get("advice")
    _require(advice in ADVICE, "onbekend of ontbrekend advies.")
    cover = data.get("cover")
    position = cover.get("current_position") if isinstance(cover, dict) else None
    _require(
        data.get("action") == action_label(str(advice), position),
        "handelingslabel spreekt advies of positie tegen.",
    )
    validate_template(cover)
    _require(data.get("schema_version") == REPORT_SCHEMA_VERSION, "schema_version moet 8 zijn")
    _require(
        data.get("pages") == [{"layout": v} for v in PAGE_LAYOUTS],
        "vijf directe pagina’s in vaste volgorde vereist",  # noqa: RUF001 — Nederlandse apostrof
    )
    _require(
        all(data.get(k) for k in ("company_page", "audit_page", "sources7")),
        "onvolledige directe rapportuitvoer",
    )
    business = data.get("business_page")
    _require(
        isinstance(business, dict) and bool(business.get("price_quality_data")),
        "pagina 2 mist prijs-/kwaliteitsoverdracht; publiceer actuele invoer opnieuw",
    )
    _require(
        bool(data["audit_page"].get("prepared")),
        "verantwoording mist voorbereide pagina; publiceer actuele invoer opnieuw",
    )
