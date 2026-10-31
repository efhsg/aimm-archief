"""Single-user toegang: sleutelcontrole en sessietokens, zonder HTTP-objecten.

Een sessietoken is `<verloopmoment>.<HMAC-SHA256>`, ondertekend met de API-sleutel.
Zo bewaart de server geen sessies, controleert hij het verloop zelf, en vervallen alle
cookies zodra de sleutel wordt vervangen. Vergelijkingen lopen in constante tijd.
"""

import hashlib
import hmac

_SESSION_CONTEXT = b"aimm-session:"


def key_matches(api_key: str, candidate: str) -> bool:
    # `surrogatepass`: een losse surrogaat uit JSON is geen fout (500) maar een niet-match.
    return hmac.compare_digest(api_key.encode(), candidate.encode("utf-8", "surrogatepass"))


def _signature(api_key: str, expires: str) -> str:
    return hmac.new(
        api_key.encode(), _SESSION_CONTEXT + expires.encode(), hashlib.sha256
    ).hexdigest()


def issue_session_token(api_key: str, *, now: float, lifetime_seconds: int) -> str:
    expires = str(int(now) + lifetime_seconds)
    return f"{expires}.{_signature(api_key, expires)}"


def session_token_valid(api_key: str, token: str, *, now: float) -> bool:
    expires, separator, signature = token.partition(".")
    if not separator or not expires.isascii() or not expires.isdigit():
        return False
    expected = _signature(api_key, expires)
    return hmac.compare_digest(expected.encode(), signature.encode()) and int(expires) > now
