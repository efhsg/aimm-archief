#!/bin/sh
# Proef banken en verzekeraars buiten de modelvorm met NN Group (NN.AS, XAMS, EUR): EODHD op
# abonnement en ESEF. Maakt NN Group aan, stelt de rapportage-identiteit vast, importeert
# EODHD en ESEF en legt de vier marktbegrippen vast uit aangeleverde bronnotities (rente, ERP
# en tarief uit backend/tests/fixtures/market-observations.json, zoals de Ahold-keten; de
# sectorbèta uit de rij Insurance (Life) van dezelfde Damodaran-editie). Toetst dat Bevestiging
# de reden met "Insurance" geeft zonder `attention` voor ontbrekende waarden, en dat een nieuw
# snapshot de reden en alle marktwaarden bevat zonder verplicht tekort. Daarna verwijdert de
# proef dat snapshot: Inrichten staat dan op stap 4 en de eigenaar maakt zelf het snapshot dat
# hij analyseert. Met --acceptatie blijft Claude in de API aan voor die analyse.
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
[ -n "$eodhd_key" ] || { echo 'EODHD_API_KEY ontbreekt (omgeving of worktree-.env).' >&2; exit 2; }
claude_token=
if [ -n "$acceptatie" ]; then
    claude_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
    [ -n "$claude_token" ] || { echo 'CLAUDE_CODE_OAUTH_TOKEN ontbreekt voor de analyse van de eigenaar.' >&2; exit 2; }
fi

verify_name=verify-financials-buiten-modelvorm-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

api_code='
import json
import os
import sys
import time
import urllib.parse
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

# Aangeleverde bronnotities via document en waarneming (zoals scripts/marktbegrippen-proef.py);
# de zoekbeurt van Marktgegevens is een live AI-beurt en geen onderdeel van deze proef.
sources = [s for s in json.loads(sys.argv[1]) if s["concept"] != "ongeleverde_sectorbeta"]
sources.append({
    "concept": "ongeleverde_sectorbeta", "period": "2026-01-09", "value": "0.48",
    "source_url": "https://pages.stern.nyu.edu/~adamodar/pc/datasets/betaEurope.xls",
    "text": "Aangeleverde bronnotitie: Damodaran Europa, volledige gegevensupdate 9 januari 2026 "
            "(https://pages.stern.nyu.edu/adamodar/New_Home_Page/datacurrent.html). betaEurope.xls, "
            "rij Insurance (Life), kolom Unlevered beta: 15 ondernemingen, 0,48 zonder kascorrectie; "
            "kasgecorrigeerd 0,65.",
    "reason": "Damodaran Europa, volledige gegevensupdate 9 januari 2026: betaEurope.xls, rij "
              "Insurance (Life), kolom Unlevered beta: ongeleverde sectorbèta 0,48 zonder kascorrectie.",
})
for source in sources:
    query = urllib.parse.urlencode({"filename": source["concept"] + ".txt",
                                    "source_type": "statistiek", "source_url": source["source_url"]})
    request = urllib.request.Request(root + base + "/documents?" + query, data=source["text"].encode(),
                                     headers=headers | {"Content-Type": "text/plain"}, method="POST")
    with urllib.request.urlopen(request, timeout=180) as response:
        added = json.load(response)
    deadline = time.monotonic() + 60
    while True:
        document = next(d for d in call("GET", base + "/documents") if d["id"] == added["id"])
        extraction = document["extraction"]
        if extraction and extraction["status"] == "gereed":
            break
        assert time.monotonic() < deadline and (not extraction or extraction["status"] == "bezig"), document
        time.sleep(0.25)
    call("POST", base + "/observations", {key: source[key] for key in ("concept", "period", "value", "reason")}
         | {"document_id": added["id"], "position": 1})
print("OK marktbegrippen vastgelegd:", ", ".join(s["concept"] for s in sources), flush=True)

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
begin "Database en API van de proef, met EODHD"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "NN Group aanmaken, importeren, marktbegrippen, Bevestiging en snapshot toetsen"
must dc exec -T api python -c "$api_code" "$(cat "$root/backend/tests/fixtures/market-observations.json")"
nn=$(sed -n 's/^NN \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$nn" ] || fail "NN-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    begin "EODHD-toegang sluiten; API met Claude en web voor de eigenaar"
    unset EODHD_API_KEY
    CLAUDE_CODE_OAUTH_TOKEN=$claude_token
    AIMM_AI_PROVIDER=claude
    export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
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
