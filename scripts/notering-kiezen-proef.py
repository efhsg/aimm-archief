"""Proef notering kiezen (spec 42) in de API-container, voor verify-notering-kiezen-live.sh.

Eén zoekopdracht "ASML" via de API en daarna één eigen EODHD-zoekrequest; drukt per eis een
regel `EIS <eis>: GESLAAGD|MISLUKT (<waarden>)`. De sleutels komen uit de containeromgeving en
worden nooit geprint.
"""

# ruff: noqa: S310 — uitsluitend de vaste lokale API

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from aimm.evidence.adapters.eodhd import EodhdClient

req = urllib.request.Request(
    "http://127.0.0.1:8000/api/v1/securities/search?q=" + urllib.parse.quote("ASML"),
    headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]},
)
# Ook zonder bruikbaar zoekantwoord volgt elke eis, met de reden erbij.
matches: list[dict] = []
api_problem = ""
try:
    with urllib.request.urlopen(req, timeout=60) as answer:
        matches = json.load(answer)["matches"]
except urllib.error.HTTPError as error:
    api_problem = f"; zoek-API gaf HTTP {error.code}"
except (OSError, ValueError, KeyError, TypeError) as error:
    api_problem = f"; zoek-API onbruikbaar: {type(error).__name__}"
raw = EodhdClient(
    os.environ["EODHD_API_KEY"], os.environ.get("EODHD_BASE_URL") or "https://eodhd.com/api"
).search("ASML")
items = json.loads(raw.body or b"[]") if raw.http_status == 200 else []
own = next((i for i in items if i.get("Code") == "ASML" and i.get("Exchange") == "AS"), {})
failed: list[str] = []


def eis(name: str, ok: bool, detail: str) -> None:
    if not ok:
        failed.append(name)
    print(f"EIS {name}: {'GESLAAGD' if ok else 'MISLUKT'} ({detail}{'' if ok else api_problem})")


isins = [m["isin"] for m in matches]
for isin in ("NL0010273215", "USN070592100"):
    eis(f"onderneming {isin}", isin in isins, f"{len(isins)} ondernemingen: {' '.join(isins)}")
asml = next((m for m in matches if m["isin"] == "NL0010273215"), {"listings": []})
listing = next((x for x in asml["listings"] if x["provider_code"] == "ASML.AS"), None) or {}
eis(
    "primaire notering ASML.AS", listing.get("primary") is True, f"primary={listing.get('primary')}"
)
eis(
    "beursnaam Euronext Amsterdam",
    listing.get("exchange_name") == "Euronext Amsterdam",
    f"exchange_name={listing.get('exchange_name')}",
)
eis(
    "close_currency EUR",
    listing.get("close_currency") == "EUR",
    f"close_currency={listing.get('close_currency')}",
)
close, reference = listing.get("previous_close"), own.get("previousClose")
ok = (
    close is not None
    and isinstance(reference, int | float)
    and reference > 0
    and abs(Decimal(close) - Decimal(str(reference))) <= Decimal("0.005") * Decimal(str(reference))
)
eis(
    "slotkoers binnen 0,5% van eigen EODHD-request",
    ok,
    f"API {close}, EODHD {reference}, HTTP {raw.http_status}",
)
day = listing.get("previous_close_date")
today = datetime.now(UTC).date()
limit = today - timedelta(days=7)
eis(
    "slotdatum hoogstens 7 dagen oud",
    day is not None and limit <= date.fromisoformat(day) <= today,
    f"slotdatum {day}, toegestaan {limit} tot en met {today}",
)
print("NOTERING KIEZEN GETOETST" if not failed else f"{len(failed)} EISEN MISLUKT")
sys.exit(1 if failed else 0)
