#!/bin/sh
# Live-proef F2.8 zoeken (stap 2 van de Acceptatietest eigenaar van .ai/features/f2-8-zoeken),
# alleen op aanvraag. Draait in de acceptatieomgeving van deze worktree: het Compose-project
# uit de .env van de worktree, gestart met .promptmanager/acceptance-start.sh. Zo staat het
# document daarna in dezelfde omgeving als de browsercontrole. Weigert in de hoofdmap (daar
# draait aimm-dev). Geen sleutel en geen betaalde request; het jaarverslag is gratis.
# Zoekt het aandeel met ISIN NL0011794037 (stap 1 maakt het in de browser aan) en voegt via de
# API het officiële Ahold-jaarverslag toe vanaf de URL: 201, of 200 als het er al staat.
# Wacht op extractie `gereed` met 111 pagina's en controleert de SHA-256. Zoekt daarna
# `"income before income taxes"` en verwacht een treffer van dit document op pagina 3 met de
# woordgroep gemarkeerd. Wijkt een waarde af, dan faalt de proef met die waarde in het log.
# Log: artifacts/verify-f2.8-live-<UTC>.log. Gebruik: sh scripts/verify-f2.8-live.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-f2.8-live.sh' >&2; exit 2; }
verify_name=verify-f2.8-live
. "$(dirname "$0")/verify-lib.sh"

# Niet het wegwerpproject van verify-lib.sh: de acceptatieomgeving van deze worktree, via
# zijn .env. `owned` blijft leeg, dus cleanup ruimt hier niets op.
dc() { docker compose "$@"; }

isin=NL0011794037
pdf_url=https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf
pdf_sha=b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
phrase='"income before income taxes"'

expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

# argv: ISIN, URL, zoekterm. Zoekt het effect, voegt de URL toe, wacht op de extractie en
# zoekt; drukt per controle één regel af.
live_code='
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
isin, url, phrase = sys.argv[1:4]
api = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(path, body=None, timeout=30):
    request = urllib.request.Request(api + path, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
status, securities = call("")
found = [s["id"] for s in securities if s["isin"] == isin]
print("EFFECTEN MET ISIN", len(found))
if len(found) != 1:
    sys.exit(0)
documents = "/" + found[0] + "/documents"
status, document = call(documents + "/url", {"url": url, "source_type": "jaarverslag"}, 120)
print("STATUS", status)
if status not in (200, 201):
    print("MELDING", document.get("detail"))
    sys.exit(0)
print("DOCUMENT", document["id"])
print("MEDIATYPE", document["media_type"])
print("SHA256", document["sha256"])
deadline = time.monotonic() + 300
while True:
    listed = next(d for d in call(documents)[1] if d["id"] == document["id"])
    extraction = listed["extraction"]
    if extraction["status"] != "bezig" or time.monotonic() > deadline:
        break
    time.sleep(2)
print("EXTRACTIE", extraction["status"], extraction["item_count"])
status, result = call("/" + found[0] + "/passages?" + urllib.parse.urlencode({"q": phrase}))
print("ZOEKEN", status)
for hit in result.get("hits", []):
    if hit["document_id"] == document["id"]:
        marked = " | ".join(p["text"] for p in hit["fragment"] if p["hit"])
        print("TREFFER p.", hit["position"], "gemarkeerd:", marked or "-")
        if hit["position"] == 3:
            print("PAGINA 3", "gemarkeerd" if marked else "zonder markering")
'

source_commit start

begin "Acceptatieomgeving van deze worktree"
git_dir=$(git rev-parse --path-format=absolute --git-dir)
common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
[ "$git_dir" != "$common_dir" ] || fail "dit is de hoofdmap (aimm-dev); draai in een worktree"
[ -f .env ] || fail "geen .env; start eerst .promptmanager/acceptance-start.sh"
say "Compose-project $(sed -n "s/^COMPOSE_PROJECT_NAME=//p" .env | tail -n 1)"
must dc exec -T api true

begin "Ahold-jaarverslag vanaf de URL en zoeken op de woordgroep"
run dc exec -T api python -c "$live_code" "$isin" "$pdf_url" "$phrase" || fail "proef exit $rc"
! grep -qxF "EFFECTEN MET ISIN 0" "$out" || fail "geen aandeel met ISIN $isin; doe eerst stap 1"
expect_line "EFFECTEN MET ISIN 1"
expect_regex "^STATUS 20[01]$"
expect_line "MEDIATYPE application/pdf"
expect_line "SHA256 $pdf_sha"
expect_line "EXTRACTIE gereed 111"
expect_line "ZOEKEN 200"
expect_line "PAGINA 3 gemarkeerd"

source_commit end
say "VERIFICATIE GESLAAGD: jaarverslag in de acceptatieomgeving, gereed, treffer op pagina 3"
