"""JSON voor de ruwe opslag en het decimaal teruglezen van leveringen."""

import json
from decimal import Decimal

from aimm.evidence.contracts import InvalidDeliveryError

_ESCAPED_NUL = "\\u0000"


def _reject_constant(name: str) -> object:
    raise InvalidDeliveryError(f"ongeldig getal {name}")


def parse_payload(text: str) -> object:
    """JSON met decimale getallen; NaN en Infinity zijn ongeldig."""
    try:
        return json.loads(text, parse_float=Decimal, parse_constant=_reject_constant)
    except json.JSONDecodeError:
        raise InvalidDeliveryError("geen JSON") from None


def payload_json(body: bytes) -> str:
    """De inhoud als JSON voor JSONB; geen JSON (bijvoorbeeld een foutpagina) wordt een string."""
    text = body.decode("utf-8", errors="replace").replace("\x00", "�")
    if _ESCAPED_NUL not in text:  # JSONB weigert een NUL-teken in tekst
        try:
            parse_payload(text)
        except InvalidDeliveryError:
            pass
        else:
            return text
    return json.dumps(text)


def parse_esef_payload(payload: str) -> object:
    """Herstel alleen de extra tekstlaag die payload_json voor NUL-tekens bewaart."""
    try:
        document = json.loads(payload, parse_float=str)
        if isinstance(document, str) and _ESCAPED_NUL in document:
            return json.loads(document, parse_float=str, parse_constant=_reject_constant)
        return document
    except json.JSONDecodeError:
        raise InvalidDeliveryError("geen JSON") from None
