#!/bin/sh
# Live-proef document toevoegen vanaf een URL (spec document-url, acceptatietest eigenaar),
# alleen op aanvraag, in een eigen wegwerpproject met de code van deze werkboom; nooit
# aimm-dev. Geen sleutel en geen betaalde request.
# Maakt een effect aan en voegt via de API toe: de officiële Ahold-PDF (SHA-256 en 111
# pagina's gecontroleerd, daarna dezelfde URL opnieuw: 200 met hetzelfde document) en RFC
# 9110 als HTML-pagina (titel, een passage met `HTTP Semantics`, geen `<script`). Twee
# interne adressen moeten 422 geven, zonder document. Wijkt de hash of de titel af, dan
# faalt de proef met de afwijkende waarde in het log.
# Log: artifacts/verify-document-url-live-<UTC>.log. Gebruik: sh scripts/verify-document-url-live.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-document-url-live.sh' >&2; exit 2; }
verify_name=verify-document-url-live
. "$(dirname "$0")/verify-live-lib.sh"

body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[]}]}'
pdf_url=https://media.aholddelhaize.com/media/xiknotj4/financial-statements-and-sustainability-notes.pdf
pdf_sha=b4f2e280c883925ef8f6650f40832d53bb51363a495fcc40198ffe5d90fdae91
rfc_url=https://www.rfc-editor.org/rfc/rfc9110.html
rfc_title='RFC 9110: HTTP Semantics'

# Een hele regel van de uitvoer, exact: `EXTRACTIE gereed 1110` of een titel met een
# toevoeging telt niet als `EXTRACTIE gereed 111` of de verwachte titel.
expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

# Maakt het effect uit de JSON in argv[1] aan.
create_code='
import json, os, sys, urllib.request
request = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities",
    data=sys.argv[1].encode(), method="POST", headers={"Content-Type": "application/json",
    "Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=10) as answer:
    print("EFFECT", json.load(answer)["id"])
'

# argv: effect-ID, URL. Voegt de URL toe via de API en drukt status, documentvelden, het
# aantal documenten en, na wachten op de extractie, de uitkomst en de passagecontroles af.
add_code='
import json, os, sys, time, urllib.error, urllib.request
security_id, url = sys.argv[1:3]
base = "http://127.0.0.1:8000/api/v1/securities/" + security_id + "/documents"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def get(path):
    with urllib.request.urlopen(urllib.request.Request(base + path, headers=headers), timeout=30) as answer:
        return json.load(answer)
request = urllib.request.Request(base + "/url", method="POST",
    data=json.dumps({"url": url, "source_type": "jaarverslag"}).encode(),
    headers=headers | {"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(request, timeout=120) as answer:
        status, document = answer.status, json.load(answer)
except urllib.error.HTTPError as error:
    status, document = error.code, json.load(error)
print("STATUS", status)
if status not in (200, 201):
    print("MELDING", document.get("detail"))
    print("DOCUMENTEN", len(get("")))
    sys.exit(0)
print("DOCUMENT", document["id"])
print("MEDIATYPE", document["media_type"])
print("SHA256", document["sha256"])
for origin in document["origins"]:
    print("HERKOMST", origin["requested_url"], "titel:", origin["title"])
deadline = time.monotonic() + 300
while True:
    extraction = next(d for d in get("") if d["id"] == document["id"])["extraction"]
    if extraction["status"] != "bezig" or time.monotonic() > deadline:
        break
    time.sleep(2)
print("EXTRACTIE", extraction["status"], extraction["item_count"])
if document["media_type"] == "text/html" and extraction["status"] == "gereed":
    texts = [get("/" + document["id"] + "/passages/" + str(n))["text"]
             for n in range(1, extraction["item_count"] + 1)]
    print("PASSAGE HTTP Semantics", "ja" if any("HTTP Semantics" in t for t in texts) else "nee")
    print("PASSAGE <script", "ja" if any("<script" in t for t in texts) else "nee")
'

source_commit start

begin "Wegwerpproject en images"
create_project
must dc build db api

begin "Database, migratie, API en effect"
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
run dc exec -T api python -c "$create_code" "$body" || fail "effect niet aangemaakt"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

begin "Ahold-PDF vanaf de URL"
run dc exec -T api python -c "$add_code" "$security_id" "$pdf_url" || fail "toevoegen exit $rc"
expect_line "STATUS 201"
expect_line "MEDIATYPE application/pdf"
expect_line "SHA256 $pdf_sha"
expect_line "EXTRACTIE gereed 111"
pdf_id=$(sed -n 's/^DOCUMENT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$pdf_id" ] || fail "geen document-ID"

begin "Dezelfde PDF-URL opnieuw"
run dc exec -T api python -c "$add_code" "$security_id" "$pdf_url" || fail "opnieuw exit $rc"
expect_line "STATUS 200"
expect_line "DOCUMENT $pdf_id"

begin "RFC 9110 als HTML-pagina"
run dc exec -T api python -c "$add_code" "$security_id" "$rfc_url" || fail "toevoegen exit $rc"
expect_line "STATUS 201"
expect_line "MEDIATYPE text/html"
expect_line "HERKOMST $rfc_url titel: $rfc_title"
expect_regex "^EXTRACTIE gereed [1-9][0-9]*$"
expect_line "PASSAGE HTTP Semantics ja"
expect_line "PASSAGE <script nee"

begin "Interne adressen worden geweigerd, zonder document"
for internal in http://127.0.0.1:8000/health/live http://169.254.169.254/; do
    run dc exec -T api python -c "$add_code" "$security_id" "$internal" || fail "weigering exit $rc"
    expect_line "STATUS 422"
    expect_line "DOCUMENTEN 2"
done

source_commit end
say "VERIFICATIE GESLAAGD: PDF en HTML vanaf een URL toegevoegd, interne adressen geweigerd"
