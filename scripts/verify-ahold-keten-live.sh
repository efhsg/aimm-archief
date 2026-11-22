#!/bin/sh
# Ahold door de analyseketen in een leeg wegwerpproject.
# Start vanuit de runworktree met sh scripts/verify-ahold-keten-live.sh.
set -eu
[ "$#" -eq 0 ] || exit 2
worktree_env=$(dirname "$0")/../.env
eodhd_key=$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" | tail -n 1)
claude_token=$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" | tail -n 1)
[ -n "$eodhd_key" ] && [ -n "$claude_token" ] || {
    echo "EODHD_API_KEY of CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de worktree-.env." >&2
    exit 2
}
verify_name=verify-ahold-keten-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
CLAUDE_CODE_OAUTH_TOKEN=$claude_token
AIMM_AI_PROVIDER=claude
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER

source_commit start
begin "Lege database en API"
create_project
must dc build db api
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

api='
import json, os, sys, time, urllib.request

base = "http://127.0.0.1:8000/api/v1/securities"
def request(path="", data=None):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, headers=headers,
        data=None if data is None else json.dumps(data).encode())
    with urllib.request.urlopen(req, timeout=180) as answer:
        return json.load(answer)

if len(sys.argv) == 1:
    security = request(data={
        "company_name": "Koninklijke Ahold Delhaize N.V.", "name": "Ahold Delhaize",
        "isin": "NL0011794037", "share_class": "Gewoon", "listings": [{
            "exchange": "XAMS", "symbol": "AD", "currency": "EUR", "quote_unit": "1",
            "provider_identifiers": [
                {"provider": "esef", "code": "724500C9GNBV20UYRX36", "valid_from": "2020-01-01"},
                {"provider": "eodhd", "code": "AD.AS", "valid_from": "2020-01-01"}],
        }],
    })
    print(security["id"])
    sys.exit(0)

base += "/" + sys.argv[1]
command = sys.argv[2]
if command == "kwartalen":
    proposals = request("/fiscal-calendar")["quarter_proposals"]
    assert len(proposals) == 24, len(proposals)
    for proposal in proposals:
        request("/fiscal-calendar", {"kind": "kwartaal",
            **{key: proposal[key] for key in ("label", "start", "end")}})
elif command == "document":
    url = sys.argv[3]
    document = request("/documents/url", {"url": url, "source_type": "kwartaalbericht"})
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        found = next(d for d in request("/documents") if d["id"] == document["id"])
        extraction, run = found["extraction"], found["figures"]
        if extraction and extraction["status"] not in ("bezig", "gereed"):
            sys.exit("Tekstextractie mislukt: " + url)
        if run and run["status"] != "bezig":
            print("DOCUMENT", url, found["id"], found["sha256"], flush=True)
            print("LEESRUN", run["status"], run["accepted"], run["rejected"],
                  run["reason"], flush=True)
            if run["status"] != "gereed":
                sys.exit("Documentlezing mislukt: " + url)
            break
        time.sleep(5)
    else:
        sys.exit("Documentlezing overschreed 900 seconden: " + url)
elif command == "snapshot":
    rows = request("/confirmation")["rows"]
    pension = next((r for r in rows if r["concept"] == "pensioenverplichtingen"
                   and r["on_date"] == "2025-12-28"), None)
    if pension and pension["status"] == "ontbrekend":
        # Q4 2025 p. 15 en jaarverslag 2025 Note 24.
        digest = "175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd"
        report = next(d for d in request("/documents") if d["sha256"] == digest)
        request("/observations", {
            "concept": "pensioenverplichtingen", "period": "2025", "value": "504000000",
            "currency": "EUR", "document_id": report["id"], "position": 15,
            "reason": "Balanspost pensioenverplichtingen Q4 2025 p. 15 en jaarverslag Note 24.",
        })
    snapshot = request("/snapshots", {"reference_date": "2026-11-20"})
    print(snapshot["id"])
'
call_api() { dc exec -T api python -c "$api" "$@"; }
must call_api
security_id=$(cat "$out")

begin "EODHD-koersen, fundamentals en vijf ESEF-boekjaren importeren"
for dataset in eod fundamentals; do
    must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset"
done
must dc run --rm -T api aimm import esef "$security_id"

begin "Boekjaarkalender 2020–2025"
while read -r year first last; do
    must dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar         --label "$year" --begin "$first" --einde "$last" --eodhd "$year-12-31" --bron "Ahold Q4 $year"
done <<'CALENDAR'
2020 2019-12-30 2021-01-03
2021 2021-01-04 2022-01-02
2022 2022-01-03 2023-01-01
2023 2023-01-02 2023-12-31
2024 2024-01-01 2024-12-29
2025 2024-12-30 2025-12-28
CALENDAR
must call_api "$security_id" kwartalen

begin "Q4-berichten toevoegen en per document laten lezen"
while read -r url; do
    must call_api "$security_id" document "$url"
done <<'DOCUMENTS'
https://www.aholddelhaize.com/media/qkrfrcpb/ahold-delhaize-q4-2021-summary-report.pdf
https://media.aholddelhaize.com/media/witnloxp/interim-report-q4-2022.pdf
https://media.aholddelhaize.com/media/tbpm0n3o/interim-report-q4-2023.pdf
https://media.aholddelhaize.com/media/iyrlp2fe/interim-report-q4-2024.pdf
https://media.aholddelhaize.com/media/bdsnpbxm/ahold-delhaize-q4-2025-summary-report.pdf
DOCUMENTS

begin "Snapshot op 20 november 2026"
must call_api "$security_id" snapshot
snapshot_id=$(cat "$out")

begin "Leverancierstoegang sluiten en Evidence tellen"
unset EODHD_API_KEY
CLAUDE_CODE_OAUTH_TOKEN=
AIMM_AI_PROVIDER=
export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
must dc up -d --wait --no-deps --force-recreate api
must dc exec -T api python -c '
import os
assert "EODHD_API_KEY" not in os.environ
assert not os.environ.get("AIMM_AI_PROVIDER")
assert not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
assert not os.path.exists("/data/codex/auth.json")
'
db_sql() {
    must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"
}
counts='SELECT (SELECT count(*) FROM evidence.imports), (SELECT count(*) FROM evidence.deliveries)'
db_sql "$counts"
before=$(cat "$out")

begin "Run, toon en herhaal met gesloten toegang"
aannames="$root/.ai/features/.archive/08-ahold-keten/ahold-aannames.json"
analyse_stdin() {
    # Log de opdracht en de uitvoer; het bestand gaat alleen naar stdin.
    input=$1
    shift
    dc exec -T api aimm analyse "$@" <"$input"
}
must analyse_stdin "$aannames" run --effect "$security_id" --snapshot "$snapshot_id"
run_id=$(awk '/^Run / {print $2}' "$out")
must dc exec -T api aimm analyse toon "$run_id"
expect "Peildatum snapshot 2026-11-20 · koersdatum P0 2026-11-20"
expect "Positielimiet niet vastgesteld"
must dc exec -T api aimm analyse herhaal "$run_id"
expect "0 verschillen"

begin "Margevariant met bronreden"
scratch=$(mktemp -d "$root/artifacts/.$verify_name-XXXXXX")
variant="$scratch/variant.json"
dc exec -T api python -c '
import json, sys
data = json.load(sys.stdin)
basis = next(s for s in data["scenarios"] if s["rol"] == "basis")
for jaar in basis["jaren"]:
    jaar["ebitmarge"] = {
        "waarde": "0.034",
        "reden": "Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets "
                 "vier jaar aanhoudende prijsinvesteringen en cybernasleep.",
    }
json.dump(data, sys.stdout)
' <"$aannames" >"$variant"
must analyse_stdin "$variant" variant "$run_id"
variant_id=$(awk '/^Run / {print $2}' "$out")
must dc exec -T api aimm analyse toon "$variant_id"
expect "Ouderrun $run_id"

begin "Een ontbrekende snapshotverwijzing stopt vóór opslag"
ontbrekend="$scratch/ontbrekend.json"
dc exec -T api python -c '
import json, sys
data = json.load(sys.stdin)
data["opening"]["omzet"] = {"snapshot": "netto_omzet", "periode": "2026"}
json.dump(data, sys.stdout)
' <"$aannames" >"$ontbrekend"
if run analyse_stdin "$ontbrekend" run --effect "$security_id" --snapshot "$snapshot_id"; then
    fail "analyse met ontbrekende waarde slaagde"
fi
[ "$rc" = 1 ] || fail "verwacht exit 1 voor ontbrekende waarde"
expect "opening.omzet"
expect "netto_omzet"
expect "ontbreekt in het snapshot"
expect_not "Run "
db_sql 'SELECT count(*) FROM analytics.runs'
[ "$(cat "$out")" = 2 ] || fail "verwacht precies een run en een variant"
db_sql "$counts"
[ "$(cat "$out")" = "$before" ] || fail "aantal Evidence-imports of leveringen veranderd"
source_commit end
say "VERIFICATIE GESLAAGD"
