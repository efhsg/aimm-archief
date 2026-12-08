#!/bin/sh
# Bouw het Novo-dossier in een eigen proefproject of in de aangewezen acceptatieomgeving.
# Onderbreek de marktimport terwijl ze bezig is en lees de stand via beide activiteitroutes.
set -eu

acceptatie=
case "${1:-}" in
    "") ;;
    --acceptatie) acceptatie=1; shift ;;
    *) echo "Gebruik: sh scripts/verify-activiteit-live.sh [--acceptatie]" >&2; exit 2 ;;
esac
[ "$#" -eq 0 ] || exit 2

worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] || { echo "EODHD_API_KEY ontbreekt (omgeving of worktree-.env)." >&2; exit 2; }
verify_name=verify-activiteit-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

api_code='
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
command, *args = sys.argv[1:]

def call(path, method="GET", body=None):
    request = urllib.request.Request(root + path, method=method,
        headers=headers | ({"Content-Type": "application/json"} if body is not None else {}),
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(request, timeout=600) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        sys.exit(f"{method} {path}: HTTP {error.code} ({error.read().decode()[:500]})")

def eis(naam, toestand, waargenomen):
    print(f"EIS {naam}: " + ("GESLAAGD" if toestand else "MISLUKT") + f" ({waargenomen})", flush=True)
    return bool(toestand)

if command == "inrichten":
    share = call("", "POST", {"company_name": "Novo Nordisk A/S", "name": "Novo Nordisk B",
        "isin": "DK0062498333", "share_class": "Klasse B", "listings": [{"exchange": "XCSE",
        "symbol": "NOVO-B", "currency": "DKK", "quote_unit": "1", "provider_identifiers": [
            {"provider": "eodhd", "code": "NOVO-B.CO", "valid_from": date.today().isoformat()}
        ]}]})
    path = "/" + share["id"]
    identity = call(path + "/reporting-identity/establish", "POST")
    if identity["status"] == "choice":
        found = identity["search"]
        if not found["preselected"] or not found["preselected_listing_id"]:
            sys.exit("Het register gaf geen eenduidige rapportage-identiteit voor Novo Nordisk B")
        identifier = found["preselected"]
        saved = call(path + "/reporting-identity", "POST", {
            "listing_id": found["preselected_listing_id"],
            "provider": identifier["provider"], "code": identifier["code"],
        })
    else:
        saved = identity["security"]
    if not any(i["provider"] == "esef" for listing in saved["listings"] for i in listing["provider_identifiers"]):
        sys.exit("Novo Nordisk B heeft geen bevestigde ESEF-identifier")
    print("Rapportage-identiteit bevestigd", flush=True)
    for dataset in ("eod", "div", "splits"):
        result = call(path + "/imports/eodhd/" + dataset, "POST")
        if not result["last_success"] or result["last_failure"]:
            sys.exit(f"Import {dataset} niet geslaagd")
        print("Import", dataset, result["last_success"]["outcome"], flush=True)
    esef = call(path + "/imports/esef", "POST")["outcomes"]
    if not esef:
        print("ESEF-import gaf geen rapportages", flush=True)
    esef_standen = set()
    for outcome in esef:
        report = "{source_id} ({period_end})".format(**outcome["report"])
        record = outcome["record"] or {}
        error = outcome["error"] or record.get("error")
        status = f"failed: {error}" if error else record.get("outcome", "actueel")
        print(f"ESEF-rapportage {report}: {status}", flush=True)
        if record or not error:
            esef_standen.add(record.get("outcome", "actueel"))
    verwacht = "klaar"
    if "failed" in esef_standen:
        verwacht = "onvolledig" if esef_standen - {"failed"} else "mislukt"
    call(path + "/snapshots", "POST", {})
    print("Snapshot gemaakt", flush=True)
    success = call(path + "/imports/eodhd/fundamentals", "POST")["last_success"]
    if not success or success["outcome"] != "published":
        sys.exit("Fundamentals leverde geen nieuwe waarden op")
    print("Fundamentals bijgewerkt na het snapshot", flush=True)
    print("EFFECT|" + share["id"])
    print("BEDRIJFSDATA|" + verwacht)
elif command == "start":
    effect, = args
    task = call("/" + effect + "/marktimports", "POST")
    if not eis("marktimport bezig vóór de herstart", task["status"] == "bezig", task["status"]):
        sys.exit(1)
elif command == "stand":
    effect, verwacht = args
    result = call("/" + effect + "/activiteit")
    taken = {task["soort"]: task for task in result["taken"]}
    markt = taken["Marktgegevens aanvullen"]
    data = taken["Bedrijfsdata importeren"]
    row = next(item for item in call("/activiteit") if item["security_id"] == effect)
    data_stand = "{status}, nieuwer={nieuwer_dan_snapshot}".format(**data)
    lijst_stand = "{status} · {soort}".format(**row)
    tests = [
        eis("Marktgegevens aanvullen mislukt", markt["status"] == "mislukt", markt["status"]),
        eis("Marktgegevens aanvullen heeft een herstartreden",
            "onderbroken door een herstart" in (markt["reden"] or ""), markt["reden"]),
        eis("Marktgegevens aanvullen heeft een gevolg", bool(markt["gevolg"]), markt["gevolg"]),
        eis("Bedrijfsdata importeren volgt de importuitkomsten",
            data["status"] == verwacht, f"{data_stand}, verwacht={verwacht}"),
        eis("Bedrijfsdata importeren is nieuwer dan het snapshot",
            data["nieuwer_dan_snapshot"], data_stand),
        eis("snapshot_verouderd", result["snapshot_verouderd"], result["snapshot_verouderd"]),
        eis("Aandelen toont mislukt bij Novo",
            row["status"] == "mislukt" and
            row["soort"] == (data["soort"] if verwacht == "mislukt" else markt["soort"]), lijst_stand),
    ]
    sys.exit(0 if all(tests) else 1)
'

source_commit start
begin "Lege database en API van deze worktree"
live_project
must dc build db api web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Novo Nordisk B inrichten tot en met de nieuwe fundamentals"
must dc exec -T api python -c "$api_code" inrichten
security_id=$(sed -n 's/^EFFECT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
verwacht=$(sed -n 's/^BEDRIJFSDATA|//p' "$out")

begin "Marktimport onderbreken zodra die bezig meldt"
must dc exec -T api python -c "$api_code" start "$security_id"
must dc restart -t 0 api
must dc up -d --wait api web

begin "Activiteit in Novo Nordisk B en Aandelen controleren"
must dc exec -T api python -c "$api_code" stand "$security_id" "$verwacht"
say "Aandelen: $origin/"
say "Novo Nordisk B: $origin/aandelen/$security_id"
source_commit end
if [ -n "$acceptatie" ]; then keep_project; fi
say "VERIFICATIE GESLAAGD"
