#!/bin/sh
# Live-proef van bugfix sec-user-agent, alleen op aanvraag of bij de acceptatie, met de code
# van deze werkboom; nooit aimm-dev. Geen ESEF, geen EODHD, geen sleutel.
#
# De api moet een niet-lege AIMM_CONTACT krijgen: met --acceptatie uit de .env van de
# worktree (compose-setup.sh neemt hem over uit de hoofdmap), anders uit de omgeving. Krijgt
# de api hem niet, dan stopt de proef met exit 2 en de reden "AIMM_CONTACT ontbreekt". Het
# script leest of controleert de waarde niet zelf en zet haar nergens in de uitvoer; de
# geldigheid toetst de api bij de start (unittest configuratie).
#
# Maakt ASML aan en voegt via de URL-route het jaarverslag 2022 van sec.gov toe: het document
# staat erin (10.203.057 bytes, tolerantie 1%) met extractie `gereed`, gelezen met de huidige
# HTML-uitleesversie in 1.000 tot en met 2.500 passages, en passage 1 begint niet met de
# verborgen XBRL-kop (`0000937966`) (documentketen 3).
# Met --acceptatie (of --keep) blijft de omgeving draaien: ASML → Documenten.
#
# Gebruik: [AIMM_CONTACT=…] sh scripts/verify-sec-user-agent-live.sh [--keep | --acceptatie]
# Log: artifacts/verify-sec-user-agent-live-<UTC>.log.
set -u
usage() {
    echo 'Gebruik: sh scripts/verify-sec-user-agent-live.sh [--keep | --acceptatie]' >&2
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
verify_name=verify-sec-user-agent-live
. "$(dirname "$0")/verify-live-lib.sh"

body='{"company_name":"ASML Holding N.V.","name":"ASML","isin":"NL0010273215","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"ASML","currency":"EUR","quote_unit":"1","provider_identifiers":[]}]}'
url=https://www.sec.gov/Archives/edgar/data/937966/000093796623000014/asml-20221231.htm
size=10203057

# argv: de effect-JSON en de URL. Maakt het effect aan, voegt de URL toe als jaarverslag en
# wacht op de extractie: "STATUS <http>", "DOCUMENT <id>", "GROOTTE <bytes>",
# "EXTRACTIE <status>", "PASSAGES <aantal>", "VERSIE actueel|oud", "PASSAGE1-HTTP <http>" en
# bij 200 "PASSAGE1 <begin>";
# bij een fout "MELDING <detail>".
api_code='
import json, os, sys, time, urllib.error, urllib.request
root = "http://127.0.0.1:8000/api/v1/securities"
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
status, security = call("POST", root, json.loads(sys.argv[1]))
if status not in (200, 201):
    sys.exit("effect niet aangemaakt: HTTP " + str(status))
print("EFFECT", security["id"], flush=True)
base = root + "/" + security["id"] + "/documents"
status, document = call("POST", base + "/url", {"url": sys.argv[2], "source_type": "jaarverslag"})
print("STATUS", status, flush=True)
if status not in (200, 201):
    print("MELDING", document.get("detail"))
    sys.exit(0)
print("DOCUMENT", document["id"])
print("GROOTTE", document["size_bytes"], flush=True)
deadline = time.monotonic() + 900
while True:
    status, documents = call("GET", base)
    extraction = next(d for d in documents if d["id"] == document["id"])["extraction"]
    if (extraction and extraction["status"] != "bezig") or time.monotonic() > deadline:
        break
    time.sleep(5)
print("EXTRACTIE", extraction and extraction["status"])
if extraction and extraction["status"] == "gereed":
    from aimm.evidence.html_text import HTML_EXTRACTOR_VERSION
    current = extraction["extractor_version"] == HTML_EXTRACTOR_VERSION
    print("PASSAGES", extraction["item_count"])
    print("VERSIE", "actueel" if current else "oud")
    status, passage = call("GET", base + "/" + document["id"] + "/passages/1")
    print("PASSAGE1-HTTP", status)
    if status == 200:
        print("PASSAGE1", " ".join(passage["text"].split())[:80])
'
expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

source_commit start

begin "Project, images, database en API (geen ESEF, geen EODHD)"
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

begin "ASML aanmaken en het jaarverslag 2022 van sec.gov toevoegen via de URL-route"
run dc exec -T api python -c "$api_code" "$body" "$url" || fail "API-hulp exit $rc"
expect_regex '^STATUS 20[01]$'
expect_line "EXTRACTIE gereed"
got=$(sed -n 's/^GROOTTE \([0-9][0-9]*\)$/\1/p' "$out")
[ -n "$got" ] || fail "geen documentgrootte"
# Tolerantie 1%: |got - size| * 100 <= size.
diff=$((got - size))
[ "$diff" -ge 0 ] || diff=$((-diff))
[ $((diff * 100)) -le "$size" ] || fail "grootte $got bytes wijkt meer dan 1% af van $size"
expect_line "VERSIE actueel"
passages=$(sed -n 's/^PASSAGES \([0-9][0-9]*\)$/\1/p' "$out")
[ -n "$passages" ] || fail "geen aantal passages"
[ "$passages" -ge 1000 ] && [ "$passages" -le 2500 ] ||
    fail "$passages passages, verwacht 1.000 tot en met 2.500"
say "Passages: $passages"
expect_line "PASSAGE1-HTTP 200"
grep -q '^PASSAGE1 ' "$out" || fail "passage 1 niet gelezen"
! grep -q '^PASSAGE1 0000937966' "$out" || fail "passage 1 begint met de XBRL-kop"
say "$(grep '^PASSAGE1 ' "$out")"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

source_commit end
say "VERIFICATIE GESLAAGD: jaarverslag 2022 van sec.gov toegevoegd ($got bytes, extractie gereed, $passages passages)"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Dossier: $origin/aandelen/$security_id (Documenten)"
    keep_project
fi
