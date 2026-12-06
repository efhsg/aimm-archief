#!/bin/sh
# Lege proefomgeving met echte rapportagebronnen. De API-proef ruimt beide aandelen op;
# met --acceptatie blijft de webomgeving beschikbaar om ze via Nieuw aandeel aan te maken.
set -eu
acceptatie=
case "${1:-}" in
    "") ;;
    --acceptatie) acceptatie=1; shift ;;
    *) echo "Gebruik: sh scripts/verify-identiteit-zelf-live.sh [--acceptatie]" >&2; exit 2 ;;
esac
[ "$#" -eq 0 ] || exit 2
worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] || { echo "EODHD_API_KEY ontbreekt (omgeving of worktree-.env)." >&2; exit 2; }
verify_name=verify-identiteit-zelf-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

proef_code='
import json
import os
from datetime import UTC, datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000/api/v1/securities"
auth = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
today = datetime.now(UTC).date().isoformat()
cases = (
    ("ASML", "ASML Holding N.V.", "NL0010273215", "XAMS", "EUR", "ASML.AS", "confirmed"),
    ("MSFT", "Microsoft Corporation", "US5949181045", "XNAS", "USD", "MSFT.US", "without_esef"),
)

def request(url, method, body=None):
    if body is None:
        req = Request(url, method=method, headers=auth)
    else:
        req = Request(url, data=json.dumps(body).encode(), method=method,
                      headers={**auth, "Content-Type": "application/json"})
    with urlopen(req, timeout=120) as answer:
        return answer.status, json.load(answer) if answer.status != 204 else None

failed = False
created = []
try:
    for ticker, name, isin, mic, currency, code, expected in cases:
        label = "Microsoft" if ticker == "MSFT" else ticker
        try:
            _, security = request(base, "POST", {
                "company_name": name, "name": label, "isin": isin, "share_class": "Gewoon",
                "listings": [{"exchange": mic, "symbol": ticker, "currency": currency, "quote_unit": "1",
                    "provider_identifiers": [{"provider": "eodhd", "code": code, "valid_from": today}]}],
            })
            url = base + "/" + security["id"]
            created.append((label, url))
            _, result = request(url + "/reporting-identity/establish", "POST")
            actual = result["status"]
            print(f"EIS {label} {isin} {code}: {actual}, verwacht {expected}", flush=True)
            if actual != expected:
                for notice in result.get("search", {}).get("notices", []):
                    print(f"MELDING {label}: {notice}", flush=True)
                failed = True
                continue
            _, saved = request(url, "GET")
            identifiers = [i for listing in saved["listings"] for i in listing["provider_identifiers"]
                           if i["provider"] == "esef"]
            if expected == "confirmed":
                identity = identifiers[0] if len(identifiers) == 1 else {}
                for field, value in (("code", "724500Y6DUVHQD6OXN27"), ("legal_name", name)):
                    found = identity.get(field)
                    print(f"EIS {label} {field}: {found!r}, verwacht {value!r}", flush=True)
                    failed |= found != value
            else:
                marker = saved["without_esef_on"]
                print(f"EIS {label} datum zonder ESEF: {marker}, verwacht {today}", flush=True)
                failed |= marker != today or bool(identifiers)
        except (URLError, TimeoutError) as error:
            print(f"EIS {label} {isin} {code}: {error}, verwacht {expected}", flush=True)
            failed = True
finally:
    for label, url in created:
        try:
            status, _ = request(url, "DELETE")
        except HTTPError as error:
            status = error.code
        except (URLError, TimeoutError) as error:
            status = str(error)
        print(f"EIS {label} verwijderd: {status}, verwacht HTTP 204", flush=True)
        failed |= status != 204
raise SystemExit(1 if failed else 0)
'

source_commit start
begin "Lege database met API (EODHD-sleutel) en web"
live_project
must dc build db api web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
must dc up -d --wait --no-deps web

begin "ASML en Microsoft aanmaken, identiteit vaststellen en verwijderen"
must dc exec -T api python -c "$proef_code"
grep -qF -- "$EODHD_API_KEY" "$log" && fail "de sleutel staat in het verify-log"
say "WEB: $origin"
say "CONTROLE EIGENAAR: maak ASML (Euronext Amsterdam) aan via Aandelen → Nieuw aandeel."
say "Maak Microsoft in een tweede tabblad aan terwijl ASML nog ESEF importeert."
say "Controleer dat Microsoft Zonder ESEF toont, wacht en na het vrijkomen van het importslot zonder klik doorgaat tot stap 3. ESEF hoort niet in de voortgang van Microsoft."
if [ -n "$acceptatie" ]; then
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD"
