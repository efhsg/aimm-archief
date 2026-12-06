"""Proef notering kiezen (spec 42, 45 en 47) in de API-container.

Vergelijkt ASML met een rechtstreeks EODHD-zoekrequest en controleert Shell, Novo Nordisk
en Microsoft via de API, plus het filter Euronext Amsterdam voor Shell.
Drukt per eis een regel `EIS <eis>: GESLAAGD|MISLUKT (<waarden>)`.
De sleutels komen uit de containeromgeving en worden nooit geprint.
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


def read_api(path: str, **params: str) -> tuple[dict, str]:
    request = urllib.request.Request(
        "http://127.0.0.1:8000/api/v1/securities/" + path + "?" + urllib.parse.urlencode(params),
        headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            result = json.load(answer)
        if isinstance(result, dict):
            return result, ""
        return {}, "; antwoord van de API is geen object"
    except urllib.error.HTTPError as error:
        return {}, f"; API gaf HTTP {error.code}"
    except (OSError, ValueError) as error:
        return {}, f"; API onbruikbaar: {type(error).__name__}"


asml_result, api_problem = read_api("search", q="ASML")
matches = asml_result.get("matches", [])
raw = EodhdClient(
    os.environ["EODHD_API_KEY"], os.environ.get("EODHD_BASE_URL") or "https://eodhd.com/api"
).search("ASML")
items = json.loads(raw.body or b"[]") if raw.http_status == 200 else []
own = next((i for i in items if i.get("Code") == "ASML" and i.get("Exchange") == "AS"), {})
failed: list[str] = []


def eis(name: str, ok: bool, detail: str, problem: str = api_problem) -> None:
    if not ok:
        failed.append(name)
    print(f"EIS {name}: {'GESLAAGD' if ok else 'MISLUKT'} ({detail}{'' if ok else problem})")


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


def check_listing(
    query: str, code: str, fields: dict[str, str], *, isin: str | None = None
) -> None:
    result, problem = read_api("search", q=query)
    listing = next(
        (
            listing
            for match in result.get("matches", [])
            if isin is None or match["isin"] == isin
            for listing in match["listings"]
            if listing["provider_code"] == code
        ),
        None,
    )
    expected = f"{code} ({isin})" if isin else code
    eis(f"notering {expected}", listing is not None, f"gevonden={listing is not None}", problem)
    for field, value in fields.items():
        actual = listing.get(field) if listing else None
        ok = actual is not None and (
            Decimal(actual) == Decimal(value) if field == "quote_unit" else actual == value
        )
        eis(f"{code} {field} {value}", ok, f"{field}={actual}", problem)


check_listing(
    "Shell",
    "SHEL.LSE",
    {"currency": "GBP", "quote_unit": "0.01", "mic": "XLON"},
    isin="GB00BP6MXD84",
)
check_listing("Novo Nordisk", "NOVO-B.CO", {"currency": "DKK", "quote_unit": "1", "mic": "XCSE"})
result, mic_problem = read_api("search/mic", code="MSFT.US")
eis("MSFT.US MIC XNAS", result.get("mic") == "XNAS", f"mic={result.get('mic')}", mic_problem)

shell_result, shell_problem = read_api("search", q="shell", exchange="AS")
shell_matches = shell_result.get("matches", [])
shell_isins = [match["isin"] for match in shell_matches]
eis(
    "shell op AS geeft alleen onderneming GB00BP6MXD84",
    shell_isins == ["GB00BP6MXD84"],
    f"ISIN's={shell_isins}",
    shell_problem,
)
shell_listings = next(
    (match["listings"] for match in shell_matches if match["isin"] == "GB00BP6MXD84"), []
)
shell_codes = [item["provider_code"] for item in shell_listings]
eis(
    "shell op AS geeft alleen SHELL.AS",
    shell_codes == ["SHELL.AS"],
    f"codes={shell_codes}",
    shell_problem,
)
shell_listing = next((item for item in shell_listings if item["provider_code"] == "SHELL.AS"), {})
for field, expected_value in (
    ("exchange_name", "Euronext Amsterdam"),
    ("close_currency", "EUR"),
    ("primary", False),
):
    value = shell_listing.get(field)
    eis(
        f"SHELL.AS {field} {expected_value}",
        value == expected_value,
        f"{field}={value}",
        shell_problem,
    )

exchange_result, exchange_problem = read_api("search/exchanges")
amsterdam = next(
    (item for item in exchange_result.get("exchanges", []) if item["code"] == "AS"), {}
)
eis(
    "beurzenlijst noemt AS als Euronext Amsterdam",
    amsterdam.get("name") == "Euronext Amsterdam",
    f"AS={amsterdam.get('name')}",
    exchange_problem,
)

print("NOTERING KIEZEN GETOETST" if not failed else f"{len(failed)} EISEN MISLUKT")
sys.exit(1 if failed else 0)
