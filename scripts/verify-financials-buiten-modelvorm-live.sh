#!/bin/sh
# Proef banken en verzekeraars buiten de modelvorm met NN Group (NN.AS, XAMS, EUR): EODHD op
# abonnement, ESEF en Claude (stap Marktgegevens). Maakt NN Group aan, stelt de
# rapportage-identiteit vast, importeert EODHD en ESEF en draait Marktgegevens. Toetst dat
# Bevestiging de reden met "Insurance" geeft zonder `attention` voor ontbrekende waarden, en
# dat een nieuw snapshot de reden en alle marktwaarden bevat zonder verplicht tekort. Daarna
# verwijdert de proef dat snapshot: Inrichten staat dan op stap 4 en de eigenaar maakt zelf
# het snapshot dat hij analyseert. Met --acceptatie blijft Claude aan voor die analyse.
# Gebruik: sh scripts/verify-financials-buiten-modelvorm-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-financials-buiten-modelvorm-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
claude_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] && [ -n "$claude_token" ] || {
    echo 'EODHD_API_KEY of CLAUDE_CODE_OAUTH_TOKEN ontbreekt (omgeving of worktree-.env).' >&2
    exit 2
}

verify_name=verify-financials-buiten-modelvorm-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
CLAUDE_CODE_OAUTH_TOKEN=$claude_token
AIMM_AI_PROVIDER=claude
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER

api_code='
import json
import os
import time
import urllib.request

from aimm.evidence.catalog import MARKET_CONCEPTS

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}

def call(method, path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data, method=method)
    with urllib.request.urlopen(request, timeout=600) as response:
        return None if response.status == 204 else json.load(response)

security = call("POST", body={
    "company_name": "NN Group N.V.", "name": "NN Group", "isin": "NL0010773842",
    "share_class": "Gewoon",
    "listings": [{"exchange": "XAMS", "symbol": "NN", "currency": "EUR", "quote_unit": "1",
                  "provider_identifiers": [{"provider": "eodhd", "code": "NN.AS",
                                            "valid_from": "2020-01-01"}]}],
})
base = "/" + security["id"]
outcome = call("POST", base + "/reporting-identity/establish")
if outcome["status"] == "choice":
    # Meer kandidaten: bevestig de voorselectie van de API, zoals Inrichten haar aanbiedt.
    search = outcome["search"]
    chosen = search["preselected"]
    assert chosen and search["preselected_listing_id"], search
    call("POST", base + "/reporting-identity", {"listing_id": search["preselected_listing_id"],
                                                "provider": chosen["provider"], "code": chosen["code"]})
else:
    assert outcome["status"] == "confirmed", outcome
print("OK rapportage-identiteit vastgesteld", flush=True)
for dataset in ("eod", "div", "splits", "fundamentals"):
    status = call("POST", base + "/imports/eodhd/" + dataset)
    assert status["last_success"] and not status["last_failure"], (dataset, status)
reports = call("POST", base + "/imports/esef")["outcomes"]
# Een leeg `message` zegt alleen dat het register rapportages gaf; elk jaarverslag kan apart mislukken.
imported = [o for o in reports if o["error"] is None and o["record"] and o["record"]["outcome"] != "failed"]
assert imported, reports
print("OK EODHD en ESEF geïmporteerd:", len(imported), "van", len(reports), "jaarverslagen", flush=True)

call("POST", base + "/marktimports", {})
deadline = time.monotonic() + 1200
while (task := call("GET", base + "/marktimports")["taak"])["status"] == "bezig":
    assert time.monotonic() < deadline, "Marktgegevens overschrijden 1200 seconden"
    time.sleep(3)
assert task["status"] in ("geslaagd", "actueel"), task
print("OK Marktgegevens", task["status"], flush=True)

confirmation = call("GET", base + "/confirmation")
reason = confirmation["model_scope_reason"]
assert reason and "Insurance" in reason, reason
assert any(v["source"] == "esef" for r in confirmation["rows"] for v in r["values"]), "geen ESEF-waarde"
missing = [r for r in confirmation["rows"] if r["attention"] == "geen bruikbare waarde"]
assert not missing, missing
waiting = [(r["concept"], r["period_label"]) for r in confirmation["rows"] if r["wait"]]
assert not waiting, waiting
assert not any(r["required"] for r in confirmation["rows"]), "verplichte regel buiten de modelvorm"
print("OK Bevestiging:", reason, flush=True)

snapshot = call("POST", base + "/snapshots", {})
assert snapshot["model_scope_reason"] == reason, snapshot["model_scope_reason"]
short = [c for c in snapshot["completeness"] if c["obligation"] == "V" and c["status"] != "beschikbaar"]
assert not short, short
market = {c.key for c in MARKET_CONCEPTS} - {v["concept"] for v in snapshot["values"]}
assert not market, market
print("OK snapshot", snapshot["id"], "met reden en marktwaarden, zonder verplicht tekort", flush=True)
# Inrichten toont stap 4 zolang er geen snapshot is; de eigenaar maakt het zelf.
call("DELETE", base + "/snapshots/" + snapshot["id"])
assert call("GET", base + "/snapshots") == [], "snapshot blijft staan"
print("OK proefsnapshot verwijderd", flush=True)
print("NN", security["id"], flush=True)
'

source_commit start
begin "Database en API van de proef, met EODHD en Claude"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "NN Group aanmaken, importeren, Marktgegevens, Bevestiging en snapshot toetsen"
must dc exec -T api python -c "$api_code"
nn=$(sed -n 's/^NN \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$nn" ] || fail "NN-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    begin "EODHD-toegang sluiten; API met Claude en web voor de eigenaar"
    unset EODHD_API_KEY
    must dc up -d --wait --no-deps --force-recreate api web
    say "Open NN Group in Overzicht: $origin/aandelen/$nn"
    say "Inrichten staat op stap 4; stap 3 noemt ‘buiten de modelvorm’ met de reden."
    say "Open Bevestiging: $origin/aandelen/$nn#bevestiging"
    say "De melding ‘Verzekeraar (GICS Insurance) …’ staat onder de kopregel; de tab heeft geen teller."
    say "Maak het snapshot in stap 4 en start de analyse: $origin/aandelen/$nn#analyse"
    say "Boven het advies staat ‘Beperking: Verzekeraar (GICS Insurance) …’."
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: NN Group valt buiten de modelvorm, zonder open punten"
