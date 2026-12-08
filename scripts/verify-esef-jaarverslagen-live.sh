#!/bin/sh
# Controleer de ESEF-selectie en boekjaren van Novo Nordisk B via de API.
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-esef-jaarverslagen-live.sh [--acceptatie]' >&2; exit 2 ;;
esac

worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] || { echo 'EODHD_API_KEY ontbreekt (omgeving of worktree-.env).' >&2; exit 2; }
verify_name=verify-esef-jaarverslagen-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

api_code='
import json
import os
import sys
from datetime import UTC, datetime
from urllib.error import HTTPError
from urllib.request import Request, urlopen

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}
today = datetime.now(UTC).date().isoformat()
lei = "549300DAQ1CVT6CXN342"

def call(path, method="GET", body=None):
    request = Request(root + path, method=method, headers=headers,
                      data=None if body is None else json.dumps(body).encode())
    try:
        with urlopen(request, timeout=600) as response:
            return json.load(response)
    except HTTPError as error:
        sys.exit(f"{method} {path}: HTTP {error.code} ({error.read().decode()[:500]})")

def eis(naam, toestand, waargenomen):
    uitkomst = "GESLAAGD" if toestand else "MISLUKT"
    print(f"EIS {naam}: {uitkomst} ({waargenomen})", flush=True)
    return bool(toestand)

share = call("", "POST", {
    "company_name": "Novo Nordisk A/S", "name": "Novo Nordisk B", "isin": "DK0062498333",
    "share_class": "Klasse B", "listings": [{"exchange": "XCSE", "symbol": "NOVO-B",
        "currency": "DKK", "quote_unit": "1", "provider_identifiers": [
            {"provider": "eodhd", "code": "NOVO-B.CO", "valid_from": today}
        ]}],
})
path = "/" + share["id"]
identity = call(path + "/reporting-identity/establish", "POST")
saved = identity.get("security", {})
if identity["status"] == "choice":
    search = identity["search"]
    if search["preselected"] == {"provider": "esef", "code": lei} and search["preselected_listing_id"]:
        saved = call(path + "/reporting-identity", "POST", {
            "listing_id": search["preselected_listing_id"], "provider": "esef", "code": lei,
        })
codes = [i["code"] for listing in saved.get("listings", []) for i in listing["provider_identifiers"]
         if i["provider"] == "esef"]
if not eis("rapportage-identiteit Novo Nordisk B", codes == [lei], codes or identity["status"]):
    sys.exit(1)

fundamentals = call(path + "/imports/eodhd/fundamentals", "POST")["last_success"]
if not eis("fundamentals geïmporteerd", fundamentals, (fundamentals or {}).get("outcome")):
    sys.exit(1)
outcomes = call(path + "/imports/esef", "POST")["outcomes"]
for outcome in outcomes:
    report, record = outcome["report"], outcome["record"] or {}
    status = outcome["error"] or record.get("error") or record.get("outcome", "actueel")
    print(f"ESEF {report["source_id"]} {report["period_end"]}: {status}", flush=True)

selections = (
    ("ESEF-importselectie", [outcome["report"]["period_end"] for outcome in outcomes]),
    ("actuele ESEF-selectie", [record["report"]["period_end"] for record in call(path + "/reports")["imports"]]),
)
checks = [eis(f"{name} bevat alleen 31 december", ends and all(end.endswith("-12-31") for end in ends), ends)
          for name, ends in selections]
confirmation = call(path + "/confirmation")
years = {p["label"] for p in confirmation["calendar"] if p["kind"] == "boekjaar"
         and p["end"] < today and p["source"].startswith("ESEF:")}
checks.append(eis("minstens vijf afgesloten ESEF-boekjaren, inclusief 2021–2025",
                  {str(year) for year in range(2021, 2026)} <= years, sorted(years)))
gaps = [gap["reason"] for gap in confirmation["gaps"]
        if gap["reason"].startswith("boekjaren uit ESEF of EODHD:")
        and "afgesloten boekjaarperioden" in gap["reason"] and gap["reason"].endswith("nodig 5")]
checks.append(eis("geen melding over tekort aan vijf boekjaren", not gaps, gaps or "geen melding"))
print("EFFECT|" + share["id"])
sys.exit(0 if all(checks) else 1)
'

source_commit start
begin 'Database en API van de proef'
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin 'Novo Nordisk B aanmaken, identiteit en imports vastleggen en boekjaren controleren'
must dc exec -T api python -c "$api_code"
security_id=$(sed -n 's/^EFFECT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
    say "Novo Nordisk B: $origin/aandelen/$security_id#bevestiging"
    keep_project
fi
source_commit end
say 'VERIFICATIE GESLAAGD: ESEF-jaarverslagen van Novo Nordisk B'
