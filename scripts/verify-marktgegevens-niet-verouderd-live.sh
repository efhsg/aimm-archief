#!/bin/sh
# Gebruik: sh scripts/verify-marktgegevens-niet-verouderd-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-marktgegevens-niet-verouderd-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
claude_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] && [ -n "$claude_token" ] || {
    echo "EODHD_API_KEY of CLAUDE_CODE_OAUTH_TOKEN ontbreekt (omgeving of worktree-.env)." >&2
    exit 2
}
verify_name=verify-marktgegevens-niet-verouderd-live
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
from datetime import date
from uuid import UUID

from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.contracts import MarketProof

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}

def call(path="", body=None, *, content_type="application/json"):
    data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, data=data,
        headers=headers | {"Content-Type": content_type})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)

def wait(read, busy, timeout):
    deadline = time.monotonic() + timeout
    result = read()
    while result["status"] == busy:
        assert time.monotonic() < deadline, result
        time.sleep(2)
        result = read()
    return result

def document(document_id):
    return next(d for d in call(base + "/documents") if d["id"] == document_id)

apple = call(body={
    "company_name": "Apple Inc.", "name": "Apple", "isin": "US0378331005", "share_class": "Gewoon",
    "listings": [{"exchange": "XNAS", "symbol": "AAPL", "currency": "USD", "quote_unit": "1",
                  "provider_identifiers": [{"provider": "eodhd", "code": "AAPL.US",
                                            "valid_from": "2020-01-01"}]}],
})
base = "/" + apple["id"]
call(base + "/reporting-identity/without-esef", {})
for dataset in ("eod", "fundamentals"):
    status = call(base + "/imports/eodhd/" + dataset, {})
    assert status["last_success"] and not status["last_failure"], (dataset, status)

rente = "risicovrije_rente"
oude_datum = "2026-02-01"
bron = call(base + "/documents?filename=oude-rente.txt&source_type=statistiek",
            b"Risicovrije rente USD op 1 februari 2026: 3,95%. Proefinvoer uit het bugfixrapport.",
            content_type="text/plain")
extractie = wait(lambda: document(bron["id"])["extraction"], "bezig", 60)
assert extractie["status"] == "gereed", extractie
oud = call(base + "/observations", {
    "concept": rente, "period": oude_datum, "value": "0.0395", "document_id": bron["id"],
    "position": 1, "reason": "Bestaande rentewaarneming uit het bugfixrapport.",
})
assert oud["currency"] == "USD" and oud["period_end"] == oude_datum, oud

taak = call(base + "/marktimports", {})
assert taak["status"] == "bezig", taak
taak = wait(lambda: call(base + "/marktimports/" + taak["id"]), "bezig", 1200)
p = date.fromisoformat(taak["peildatum"])
assert (p - date.fromisoformat(oude_datum)).days > 45, taak
[rij] = [row for row in call(base + "/confirmation")["rows"] if row["concept"] == rente]
[bronwaarde] = rij["values"]
waarneming = bronwaarde["observation"]
publicatiedag = waarneming["period_end"]
assert rij["usable"] and waarneming["currency"] == "USD" and waarneming["id"] != oud["id"], rij

documentpad = base + "/documents/" + waarneming["document_id"]
[herkomst, *_] = document(waarneming["document_id"])["origins"]
assert herkomst["requested_url"] and waarneming["location"], waarneming
passage = call(documentpad + "/passages/" + str(waarneming["position"]))
bewijs = dict(line.split(": ", 1) for line in waarneming["reason"].splitlines()[-4:])
bron_datum = date.fromisoformat(publicatiedag)
proof = MarketProof(
    bewijs["Brongetal"], bewijs["Broncontext"], bewijs["Kolom"] or None,
    bewijs["Omzetting"].replace(" ", "_"), observation_date=bron_datum,
)
runtime = Runtime(load_settings())
try:
    with runtime.evidence() as evidence:
        bevestigd = evidence.market_source_passage(
            UUID(apple["id"]), UUID(waarneming["document_id"]), proof, waarneming["value"],
            reader=runtime.document_reader,
        )
finally:
    runtime.dispose()
assert bevestigd.position == waarneming["position"] and bevestigd.text == passage["text"], waarneming
assert 0 <= (p - bron_datum).days <= 45, (taak, waarneming)
[markt] = [t for t in call(base + "/activiteit")["taken"] if t["soort"] == "Marktgegevens aanvullen"]
assert markt["marktwaarde"]["begrip"] == rente and markt["marktwaarde"]["peildatum"] == publicatiedag, markt
print("Risicovrije rente", publicatiedag, waarneming["value"], herkomst["requested_url"],
      waarneming["location"], flush=True)
print("Apple", apple["id"], flush=True)
'

source_commit start
begin "Database en API van de proef"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Apple importeren en de risicovrije rente vernieuwen"
must dc exec -T api python -c "$api_code"
apple=$(sed -n 's/^Apple \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$apple" ] || fail "Apple-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
    keep_project
fi
say "Open Apple in Bedrijfsdata: $origin/aandelen/$apple#bedrijfsdata"
source_commit end
say "VERIFICATIE GESLAAGD"
