#!/bin/sh
# Live-proef van esef-tags-en-grote-jaarverslagen, alleen op aanvraag of bij de acceptatie,
# met de code van deze werkboom; nooit aimm-dev. Geen EODHD; Claude leest met
# CLAUDE_CODE_OAUTH_TOKEN uit de omgeving (het token gaat alleen naar de dienst api).
#
# 1. Maakt ASML aan met ESEF-identifier 724500Y6DUVHQD6OXN27 en importeert ESEF-filing 23718
#    (gratis). Controleert exact uit ESEF: gewogen_gemiddeld_aantal_aandelen 2025 388.500.000,
#    gewogen_gemiddeld_aantal_aandelen_verwaterd 2025 388.900.000 en minderheidsbelangen
#    31-12-2025 0.
# 2. Voegt via de URL-route het Q1 2026-overzicht toe (kwartaalbericht) en controleert de
#    SHA-256; de figure-run is niet geweigerd op de onderneming en eindigt `gereed`.
# 3. Voegt via de URL-route het jaarverslag 2025 toe (jaarverslag, ruim 300.000 tekens) en
#    controleert de SHA-256; de figure-run leest het in delen en eindigt `gereed`, met
#    leaseverplichtingen 31-12-2025 251,4 mln EUR van p. 291 of 292 en
#    bruto_schuld_zonder_leases 31-12-2025 4.390,9 mln EUR als som van twee cellen op p. 272
#    (2.709,0 + 1.681,9); tolerantie 0,5%.
# Met --acceptatie (of --keep) blijft de omgeving draaien voor de eigenaar: ASML → Bevestiging
# en Documenten.
#
# Gebruik:
#   CLAUDE_CODE_OAUTH_TOKEN=… sh scripts/verify-esef-tags-en-grote-jaarverslagen-live.sh
#       [--keep | --acceptatie]
# Log: artifacts/verify-esef-tags-en-grote-jaarverslagen-live-<UTC>.log.
set -u
usage() {
    echo 'Gebruik: sh scripts/verify-esef-tags-en-grote-jaarverslagen-live.sh [--keep | --acceptatie]' >&2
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
. "$(dirname "$0")/live-sleutel.sh"
live_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(live_sleutel CLAUDE_CODE_OAUTH_TOKEN)}
if [ -z "$live_token" ]; then
    echo "Geweigerd: CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-esef-tags-en-grote-jaarverslagen-live
. "$(dirname "$0")/verify-live-lib.sh"
# verify-lib.sh wist de EODHD-variabelen: deze proef haalt niets bij EODHD.
CLAUDE_CODE_OAUTH_TOKEN=$live_token
AIMM_AI_PROVIDER=claude
export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
unset AIMM_CLAUDE_MODEL AIMM_CODEX_VERSION AIMM_CLAUDE_VERSION AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL

lei=724500Y6DUVHQD6OXN27
filing=23718
body='{"company_name":"ASML Holding N.V.","name":"ASML","isin":"NL0010273215","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"ASML","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2020-01-01"}]}]}'
quarter_url=https://ourbrand.asml.com/asset/3f4235e1-ad38-4af8-a39b-de0d39cb71d1/Financial-statements-US-GAAP-Q1-2026.pdf
quarter_sha=2ae13ad34e9044295a2b766d0985f00981f0766fe7e55f5120ffbf3cdd483e2a
annual_url=https://ourbrand.asml.com/m/6ea363f69344ebd4/original/asml-2025-annual-report-based-on-ifrs.pdf
annual_sha=96f8d536307b38ca2da624810b2314cf74798be976ad82655e0e0b7cfe5b7f1a

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID of
# "nieuw" (dan argv[3] de body), argv[2] het commando. Uitvoer per regel, velden met |:
#   effect                    "EFFECT|<id>"
#   esef                      per gecontroleerde ESEF-waarde "ESEF|<begrip>|<periode>|<waarde>|<bronpad>";
#                             exit 1 als een verwachte waarde niet exact uit ESEF komt
#   document <url> <soort> <sha256>
#                             voegt de URL toe: "DOCUMENT|<id>", "SHA|<sha256>"; exit 1 bij een
#                             andere SHA-256. Wacht tot extractie en figure-run klaar zijn
#                             (hoogstens twee uur): "EXTRACTIE|<status>|<pagina's>",
#                             "RUN|<id>|<status>|<geaccepteerd>|<afgewezen>|<reden>" en per
#                             afwijzing "AFGEWEZEN|<begrip>|<periode>|<positie>|<reden>"
#   jaarverslag <document-id> per gecontroleerde waarde "WAARDE|<begrip>|<datum>|<waarde>|p. <positie>|<cellen>";
#                             exit 1 als een verwachte waarde ontbreekt of afwijkt
api_code='
import json, os, sys, time, urllib.error, urllib.request
from decimal import Decimal
security_id, command, args = sys.argv[1], sys.argv[2], sys.argv[3:]
root = "http://127.0.0.1:8000/api/v1/securities"
base = root + "/" + security_id
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, url, body=None):
    request = urllib.request.Request(url, method=method, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=300) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
def line(*fields):
    print("|".join("-" if f is None else str(f) for f in fields), flush=True)
def plain(value):
    return format(Decimal(value).normalize(), "f")
def rows():
    status, body = call("GET", base + "/confirmation")
    if status != 200:
        sys.exit("bevestiging niet te lezen: HTTP " + str(status))
    return body["rows"]
def row_for(concept, when):
    for row in rows():
        label = row["period"]["label"] if row["period"] else row["on_date"]
        if row["concept"] == concept and label == when:
            return row
    return None
if command == "effect":
    status, security = call("POST", root, json.loads(args[0]))
    if status not in (200, 201):
        sys.exit("effect niet aangemaakt: HTTP " + str(status))
    line("EFFECT", security["id"])
elif command == "esef":
    failed = []
    for concept, when, expected in (
        ("gewogen_gemiddeld_aantal_aandelen", "2025", 388500000),
        ("gewogen_gemiddeld_aantal_aandelen_verwaterd", "2025", 388900000),
        ("minderheidsbelangen", "2025-12-31", 0),
    ):
        row = row_for(concept, when)
        values = [] if row is None else [v for v in row["values"] if v["source"] == "esef"]
        for value in values:
            line("ESEF", concept, when, plain(value["value"]), value["source_path"])
        if not any(Decimal(v["value"]) == expected for v in values):
            failed.append(concept + " " + when + ": geen ESEF-waarde " + str(expected))
    if failed:
        sys.exit("; ".join(failed))
elif command == "document":
    url, kind, expected = args
    status, document = call("POST", base + "/documents/url", {"url": url, "source_type": kind})
    if status not in (200, 201):
        sys.exit("document niet toegevoegd: HTTP " + str(status) + " " + json.dumps(document))
    line("DOCUMENT", document["id"])
    line("SHA", document["sha256"])
    if document["sha256"] != expected:
        sys.exit("SHA-256 wijkt af: " + document["sha256"] + ", verwacht " + expected)
    deadline = time.monotonic() + 7200
    while True:
        status, documents = call("GET", base + "/documents")
        found = next(d for d in documents if d["id"] == document["id"])
        extraction, run = found["extraction"], found["figures"]
        done = extraction is not None and extraction["status"] != "bezig" and (
            extraction["status"] != "gereed" or (run is not None and run["status"] != "bezig"))
        if done or time.monotonic() > deadline:
            break
        time.sleep(15)
    line("EXTRACTIE", extraction and extraction["status"], extraction and extraction["item_count"])
    if run is None:
        sys.exit("geen figure-run")
    line("RUN", run["id"], run["status"], run["accepted"], run["rejected"], run["reason"])
    for item in run["rejections"]:
        line("AFGEWEZEN", item["concept"], item["period"], item["position"], item["reason"])
elif command == "jaarverslag":
    (document_id,) = args
    failed = []
    for concept, when, millions, pages, cells in (
        ("leaseverplichtingen", "2025-12-31", Decimal("251.4"), (291, 292), None),
        ("bruto_schuld_zonder_leases", "2025-12-31", Decimal("4390.9"), (272,), {"27090", "16819"}),
    ):
        row = row_for(concept, when)
        found = [] if row is None else [v["observation"] for v in row["values"]
            if v["observation"] and v["observation"]["document_id"] == document_id
            and v["observation"]["figure"] and v["observation"]["withdrawn_at"] is None]
        if not found:
            failed.append(concept + " " + when + ": geen automatische waarde uit het jaarverslag")
            continue
        for observation in found:
            shown = [c["shown"] for c in observation["figure"]["cells"]]
            positions = [c["position"] for c in observation["figure"]["cells"]] or [observation["position"]]
            line("WAARDE", concept, when, plain(observation["value"]), "p. " + str(observation["position"]),
                ",".join("p. %s %s" % (p, s) for p, s in zip(positions, shown)))
            deviation = abs(Decimal(observation["value"]) - millions * 1000000) / (millions * 1000000)
            if observation["currency"] != "EUR" or deviation > Decimal("0.005"):
                failed.append(concept + ": " + plain(observation["value"]) + " wijkt meer dan 0,5% af")
            if any(p not in pages for p in positions):
                failed.append(concept + ": pagina " + str(positions) + ", verwacht " + str(pages))
            digits = {"".join(ch for ch in s if ch.isdigit()) for s in shown}
            if cells is not None and digits != cells:
                failed.append(concept + ": geen som van de cellen 2.709,0 en 1.681,9: " + str(shown))
    if failed:
        sys.exit("; ".join(failed))
'
api() { run dc exec -T api python -c "$api_code" "$@" || fail "API-hulp $2 exit $rc"; }
expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

source_commit start

begin "Project, images, database en API (Claude leest, geen EODHD)"
live_project
must dc build db api
[ "$mode" != keep ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "ASML aanmaken (esef $lei) en ESEF-filing $filing importeren (gratis)"
api nieuw effect "$body"
security_id=$(sed -n 's/^EFFECT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" || fail "import esef exit $rc"

begin "Gewogen aantallen en minderheidsbelangen exact uit ESEF"
api "$security_id" esef
grep '^ESEF|' "$out" | stamp

begin "Q1 2026-overzicht via de URL-route: niet geweigerd op de onderneming"
api "$security_id" document "$quarter_url" kwartaalbericht "$quarter_sha"
grep -E '^(EXTRACTIE|RUN|AFGEWEZEN)\|' "$out" | stamp
expect_line "SHA|$quarter_sha"
expect_regex '^EXTRACTIE\|gereed\|[0-9]+$'
expect_regex '^RUN\|[0-9a-f-]{36}\|gereed\|[0-9]+\|[0-9]+\|-$'

begin "Jaarverslag 2025 via de URL-route: gelezen in delen"
api "$security_id" document "$annual_url" jaarverslag "$annual_sha"
grep -E '^(EXTRACTIE|RUN|AFGEWEZEN)\|' "$out" | stamp
expect_line "SHA|$annual_sha"
expect_regex '^EXTRACTIE\|gereed\|[0-9]+$'
expect_regex '^RUN\|[0-9a-f-]{36}\|gereed\|[0-9]+\|[0-9]+\|-$'
annual_id=$(sed -n 's/^DOCUMENT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$annual_id" ] || fail "geen document-ID voor het jaarverslag"

begin "Leaseverplichtingen en bruto schuld zonder leases uit het jaarverslag"
api "$security_id" jaarverslag "$annual_id"
grep '^WAARDE|' "$out" | stamp

begin "Token nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
grep -qF -- "$CLAUDE_CODE_OAUTH_TOKEN" "$out" && fail_without_logs "het token staat in een containerlog"
grep -qF -- "$CLAUDE_CODE_OAUTH_TOKEN" "$log" && fail_without_logs "het token staat in het verify-log"
say "Token niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: ASML uit ESEF-filing $filing en twee documenten (Q1 2026, jaarverslag 2025)"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Dossier: $origin/aandelen/$security_id (Bevestiging en Documenten)"
    keep_project
fi
