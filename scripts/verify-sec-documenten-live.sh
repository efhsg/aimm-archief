#!/bin/sh
# Live-proef van bugfix sec-documenten-en-afwezige-posten, alleen op aanvraag of bij de
# acceptatie, met de code van deze werkboom; nooit aimm-dev.
#
# De api moet een niet-lege AIMM_CONTACT krijgen (met --acceptatie uit de .env van de worktree,
# anders uit de omgeving); zonder stopt de proef met exit 2 en de reden "AIMM_CONTACT ontbreekt".
# EODHD_API_KEY en CLAUDE_CODE_OAUTH_TOKEN komen uit de .env van de worktree (één betaalde
# EODHD-request; de cijfers leest Claude).
#
# Maakt Fiserv aan (US3377381088, FISV.US), importeert de EODHD-fundamentals en start
# Documenten ophalen met de standaardketen (sec,model). Toetst: elke kandidaat heeft bron `sec`
# en de zoekrun deed geen modelbeurt; de 10-K 2025 (fi-20251231.htm, accession
# 0000798354-26-000009) en de 10-Q's 2026-Q1 t/m Q3 van www.sec.gov staan erin. Daarna, voor
# 2025 uit die 10-K, tolerantie 0,5%: resultaat vóór belasting 4.264.000.000 USD,
# leasebetalingen 345.000.000, minderheidsbelangen 17.000.000; geen documentwaarde
# 1.408.000.000 voor betaalde rente buiten CFO (onder US GAAP in CFO). De 10-Q's worden zoals
# elk nieuw document ook gelezen; de proef toetst alleen de 10-K.
# Met --acceptatie (of --keep) blijft de omgeving draaien: Fiserv → Documenten en Bevestiging.
#
# Gebruik: sh scripts/verify-sec-documenten-live.sh [--keep | --acceptatie]
# Log: artifacts/verify-sec-documenten-live-<UTC>.log.
set -u
usage() {
    echo 'Gebruik: sh scripts/verify-sec-documenten-live.sh [--keep | --acceptatie]' >&2
    exit 2
}
mode=proef
acceptatie=
[ $# -le 1 ] || usage
case ${1:-} in
    "") ;;
    --keep) mode=keep ;;
    --acceptatie) mode=keep; acceptatie=1 ;;
    *) usage ;;
esac
worktree_env=$(dirname "$0")/../.env
eodhd_key=$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)
claude_token=$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" 2>/dev/null | tail -n 1)
if [ -z "$eodhd_key" ] || [ -z "$claude_token" ]; then
    echo "Geweigerd: EODHD_API_KEY of CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de worktree-.env." >&2
    exit 2
fi
verify_name=verify-sec-documenten-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
CLAUDE_CODE_OAUTH_TOKEN=$claude_token
AIMM_AI_PROVIDER=claude
AIMM_REPORT_SOURCES=sec,model
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER AIMM_REPORT_SOURCES

body='{"company_name":"Fiserv, Inc.","name":"Fiserv","isin":"US3377381088","share_class":"Gewoon","listings":[{"exchange":"XNAS","symbol":"FISV","currency":"USD","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"FISV.US","valid_from":"2020-01-01"}]}]}'

# argv[1] "nieuw" met de effect-JSON, of het effect-ID met "ophalen" of "cijfers".
#   nieuw    "EFFECT <id>"
#   ophalen  start Documenten ophalen, wacht tot de zoekrun klaar is en toetst kandidaten en
#            bronnen; "KANDIDAAT|<bron>|<periode>|<uitkomst>|<url>|<reden>", "TENK <document-id>"
#   cijfers  wacht op de cijfers van de 10-K en toetst de waarden voor 2025: "WAARDE|..."
api_code='
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from decimal import Decimal

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
TENK = "https://www.sec.gov/Archives/edgar/data/798354/000079835426000009/fi-20251231.htm"

def call(method, path="", body=None):
    request = urllib.request.Request(root + path, method=method, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=120) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)

def line(*fields):
    print("|".join("-" if f is None else str(f) for f in fields), flush=True)

if sys.argv[1] == "nieuw":
    status, security = call("POST", "", json.loads(sys.argv[2]))
    if status != 201:
        sys.exit("effect niet aangemaakt: HTTP " + str(status))
    print("EFFECT", security["id"])
    sys.exit()

security, command = sys.argv[1:3]
base = "/" + security
failed = []
if command == "ophalen":
    status, search = call("POST", base + "/report-searches")
    if status != 202:
        sys.exit("zoeken niet gestart: HTTP " + str(status))
    deadline = time.monotonic() + 3600
    while search["status"] == "bezig" and time.monotonic() < deadline:
        time.sleep(5)
        _, search = call("GET", base + "/report-searches/latest")
    line("ZOEKRUN", search["status"], search["cli_version"], search["model"], search["reason"])
    for c in search["candidates"]:
        line("KANDIDAAT", c["source"], c["period"], c["outcome"], c["url"], c["reason"])
    if search["status"] != "gereed":
        failed.append("zoekrun niet gereed")
    if search["cli_version"] is not None or search["model"] is not None:
        failed.append("de zoekrun deed een modelbeurt")
    if any(c["source"] != "sec" for c in search["candidates"]):
        failed.append("een kandidaat zonder bron sec")
    found = {c["period"]: c for c in search["candidates"] if c["outcome"] in ("toegevoegd", "al aanwezig")}
    # Het opgeslagen document zelf: actief, met het juiste brontype en herkomst www.sec.gov;
    # de drie 10-Q-filings zijn drie verschillende documenten.
    _, documents = call("GET", base + "/documents")
    stored = {d["id"]: d for d in documents if d["withdrawn_at"] is None}
    kinds = {"2025": "jaarverslag", "2026-Q1": "kwartaalbericht", "2026-Q2": "kwartaalbericht",
             "2026-Q3": "kwartaalbericht"}
    for period, kind in kinds.items():
        c = found.get(period)
        d = stored.get(c and c["document_id"])
        hosts = {urllib.parse.urlsplit(o["final_url"]).hostname for o in (d or {}).get("origins", [])}
        line("DOCUMENT", period, d and d["source_type"], d and d["filename"], ",".join(sorted(map(str, hosts))))
        if c is None or not c["url"].startswith("https://www.sec.gov/") or d is None:
            failed.append(period + ": geen document van www.sec.gov")
        elif d["source_type"] != kind or hosts != {"www.sec.gov"}:
            failed.append(period + ": document is geen " + kind + " van www.sec.gov")
    quarters = {(found.get(p) or {}).get("document_id") for p in ("2026-Q1", "2026-Q2", "2026-Q3")}
    if len(quarters - {None}) != 3:
        failed.append("2026-Q1 t/m Q3: geen drie verschillende 10-Q-documenten")
    if found.get("2025", {}).get("url") != TENK:
        failed.append("2025: niet de 10-K " + TENK)
    else:
        line("TENK", found["2025"]["document_id"])
elif command == "cijfers":
    document_id = sys.argv[3]
    deadline = time.monotonic() + 5400
    while True:
        _, documents = call("GET", base + "/documents")
        document = next(d for d in documents if d["id"] == document_id)
        figures = document.get("figures")
        extraction = document.get("extraction") or {}
        done = extraction.get("status") == "mislukt" or (figures and figures["status"] != "bezig")
        if done or time.monotonic() > deadline:
            break
        time.sleep(15)
    line("CIJFERS", extraction.get("status"), figures and figures["status"], figures and figures["reason"])
    _, confirmation = call("GET", base + "/confirmation")
    expected = {
        "resultaat_voor_belasting": Decimal("4264000000"),
        "leasebetalingen": Decimal("345000000"),
        "minderheidsbelangen": Decimal("17000000"),
    }
    def values(concept):
        found = [
            v for r in confirmation["rows"]
            if r["concept"] == concept and r["period_label"] == "2025"
            and r["on_date"] in (None, "2025-12-31")
            for v in r["values"]
            if v["source"] == "document" and v["observation"]
            and v["observation"]["document_id"] == document_id
        ]
        for v in found:
            line("WAARDE", concept, v["value"], v["currency"], v["observation"]["position"])
        return found
    def near(v, amount):
        return v["currency"] == "USD" and abs(Decimal(v["value"]) - amount) <= amount * Decimal("0.005")
    for concept, amount in expected.items():
        if not any(near(v, amount) for v in values(concept)):
            failed.append(concept + " 2025: geen documentwaarde " + str(amount) + " USD uit de 10-K")
    if any(near(v, Decimal("1408000000")) for v in values("betaalde_rente_buiten_cfo")):
        failed.append("betaalde_rente_buiten_cfo 2025: documentwaarde 1.408.000.000 (rente in CFO)")
    open_rows = [r["concept"] for r in confirmation["rows"]
                 if r["required"] and r["period_label"] == "2025" and r["status"] == "ontbreekt"]
    line("OPEN2025", ",".join(open_rows))
for reason in failed:
    line("AFWIJKING", reason)
'
expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }
api() {
    run dc exec -T api python -c "$api_code" "$@" || fail "API-hulp exit $rc"
    stamp <"$out"
    if grep -q '^AFWIJKING|' "$out"; then fail "$(grep '^AFWIJKING|' "$out" | head -n 1)"; fi
}

source_commit start

begin "Project, images, database en API"
live_project
must dc build db api
[ "$mode" != keep ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "De api krijgt een niet-lege AIMM_CONTACT"
# Alleen de exitstatus; de waarde blijft in de container.
if ! dc exec -T api sh -c 'test -n "${AIMM_CONTACT:-}"' >/dev/null 2>&1; then
    failure="AFWIJKING in stap $step: AIMM_CONTACT ontbreekt"
    say "$failure"
    exit 2
fi
say "AIMM_CONTACT is gezet"

begin "Fiserv aanmaken en de EODHD-fundamentals importeren"
api nieuw "$body"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset fundamentals

begin "Documenten ophalen met de standaardketen: alleen sec, geen modelbeurt"
api "$security_id" ophalen
tenk=$(sed -n 's/^TENK|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$tenk" ] || fail "geen document-ID van de 10-K 2025"
say "10-K 2025 en 10-Q's 2026-Q1 t/m Q3 van www.sec.gov; elke kandidaat met bron sec"

begin "Cijfers 2025 uit de 10-K"
api "$security_id" cijfers "$tenk"
say "Waarden 2025 uit de 10-K binnen 0,5%; betaalde rente niet als buiten CFO"

source_commit end
say "VERIFICATIE GESLAAGD: Fiserv-documenten uit de SEC en de waarden 2025"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Dossier: $origin/aandelen/$security_id#documenten en #bevestiging"
    keep_project
fi
