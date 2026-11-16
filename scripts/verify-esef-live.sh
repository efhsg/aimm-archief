#!/bin/sh
# Aansluitproef ESEF-import (spec esef-import, acceptatietest eigenaar), alleen op
# aanvraag: één echte filing uit het openbare register filings.xbrl.org (geen sleutel), in
# een eigen wegwerpproject, nooit aimm-dev. Maakt een effect met de esef-identifier van
# Ahold Delhaize (LEI 724500C9GNBV20UYRX36), importeert alleen filing 23719 (boekjaar tot
# 28 december 2025) met `aimm import esef <effect-id> --filing 23719` (twee requests:
# rapportages vinden en het xBRL-JSON-bestand) en leest daarna terug met geblokkeerd
# netwerk: elke netwerkaanroep vanuit Python faalt en wordt geteld; de database loopt via
# libpq en blijft bereikbaar. Het teruglezen controleert alle waarden van de eigenaartest
# (deze filing en haar vergelijkende cijfers), met de code van deze werkboom en zonder
# bestand buiten Git. Daarna zoekt de API van de rapportage-identiteit (GLEIF en het
# register, spec identiteit-op-isin) op een naam die GLEIF niet letterlijk kent; de ISIN
# van het effect vindt de LEI, die voorgeselecteerd is.
# Log: artifacts/verify-esef-live-<UTC>.log. Gebruik: sh scripts/verify-esef-live.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-esef-live.sh' >&2; exit 2; }
verify_name=verify-esef-live
. "$(dirname "$0")/verify-lib.sh"

lei=724500C9GNBV20UYRX36
filing=23719
body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2026-01-01"}]}]}'

# Maakt het effect uit de JSON in argv[1] aan.
create_code='
import json, os, sys, urllib.request
request = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities",
    data=sys.argv[1].encode(), method="POST", headers={"Content-Type": "application/json",
    "Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=10) as answer:
    print("EFFECT", json.load(answer)["id"])
'

# Leest de actuele selectie van effect argv[1] met geblokkeerd netwerk. De blokkade staat
# er vóór het laden van aimm, zodat ook een vroeg gebonden urlopen haar raakt.
read_code='
import socket, sys, urllib.request
from uuid import UUID
calls = []
def blocked(*args, **kwargs):
    calls.append(1)
    raise OSError("netwerk geblokkeerd")
socket.create_connection = blocked
urllib.request.urlopen = blocked
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
runtime = Runtime(load_settings())
try:
    security_id = UUID(sys.argv[1])
    security = use_cases.get_security(runtime.securities, security_id)
    content = use_cases.company_reports(runtime.securities, runtime.evidence, security_id,
        listing_id=security.listings[0].id)
finally:
    runtime.dispose()
for record in content.imports:
    print("FILING", record.report.source_id, "download-hash", record.download_hash,
        "normalisatieversie", record.normalization_version, "pakket", record.report.location)
for item in content.financials:
    print("WAARDE", item.report_id, item.provider_key, item.concept, item.value / 1000000,
        item.source_path)
print("REQUESTS", len(calls))
'

# Zoekt de rapportage-identiteit van effect argv[1] op naam argv[2] via de API; drukt de
# voorselectie af als "VOORSELECTIE <bron> <code>".
search_code='
import json, os, sys, urllib.parse, urllib.request
url = ("http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1] + "/reporting-identity/search?"
    + urllib.parse.urlencode({"q": sys.argv[2]}))
request = urllib.request.Request(url, headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=120) as answer:
    preselected = json.load(answer)["preselected"] or {}
print("VOORSELECTIE", preselected.get("provider"), preselected.get("code"))
'

source_commit start

begin "Wegwerpproject en images"
create_project
must dc build db api

begin "Database, migratie, API en effect met esef-identifier $lei"
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
run dc exec -T api python -c "$create_code" "$body" || fail "effect niet aangemaakt"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

begin "Import van filing $filing uit het echte register"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" || fail "import exit $rc"

begin "Teruglezen met geblokkeerd netwerk"
run dc exec -T api python -c "$read_code" "$security_id" || fail "lezen exit $rc"
expect "REQUESTS 0"
expect_regex "^FILING $filing download-hash [0-9a-f]{64} normalisatieversie 5 "
expect_regex "^WAARDE $filing 2025-12-28 netto_omzet 92352(\\.0*)? $filing ifrs-full:Revenue "
# Waarden van de eigenaartest, in miljoenen per einddatum.
value() { expect_regex "^WAARDE $filing $1 $2 $3(\\.0*)? "; }
value 2025-12-28 resultaat_voor_belasting 2895
value 2025-12-28 leasebetalingen 1944
value 2025-12-28 liquide_middelen 3547
value 2024-12-29 netto_omzet 89356
value 2024-12-29 handelsvorderingen 2721
value 2024-12-29 kortlopende_beleggingen 323
value 2024-12-29 liquide_middelen 6157
# Getagde begrippen voor rente, schuld en beëindigde activiteiten (normalisatieversie 2).
value 2025-12-28 leaserente 465
value 2025-12-28 opname_schuld 499
value 2025-12-28 aflossing_schuld 623
value 2025-12-28 rentelasten_totaal 815
value 2024-12-29 leaserente 422
value 2024-12-29 opname_schuld 1594
value 2024-12-29 aflossing_schuld 782
# Gewogen gemiddeld aantal aandelen uit de EPS-toelichting (normalisatieversie 3).
value 2025-12-28 gewogen_gemiddeld_aantal_aandelen 901
value 2025-12-28 gewogen_gemiddeld_aantal_aandelen_verwaterd 905
value 2024-12-29 gewogen_gemiddeld_aantal_aandelen 930
value 2024-12-29 gewogen_gemiddeld_aantal_aandelen_verwaterd 933
# Mutatie werkkapitaal als verschil van twee tags (normalisatieversie 4).
value 2025-12-28 mutatie_werkkapitaal 163
# Afschrijvingen uit de toelichting kosten naar aard, netto inkoop eigen aandelen en
# minderheidsbelangen als restant van de balans (normalisatieversie 5).
value 2025-12-28 afschrijvingen_amortisatie 3586
value 2024-12-29 afschrijvingen_amortisatie 3477
value 2025-12-28 inkoop_eigen_aandelen 1008
for end in 2025-12-28 2024-12-29; do
    expect_regex "^WAARDE $filing $end resultaat_beeindigde_activiteiten 0(\\.0*)?(E[-+]?[0-9]+)? "
    expect_regex "^WAARDE $filing $end minderheidsbelangen 0(\\.0*)?(E[-+]?[0-9]+)? "
done
concepts=$(grep -c "^WAARDE $filing 2025-12-28 " "$out")
[ "$concepts" -eq 29 ] || fail "verwacht 29 begrippen voor 2025-12-28, gevonden $concepts"

begin "Rapportage-identiteit zoeken op naam en ISIN bij GLEIF en het register"
run dc exec -T api python -c "$search_code" "$security_id" "Koninklijke Ahold Delhaize NV" ||
    fail "zoeken exit $rc"
grep -qx "VOORSELECTIE esef $lei" "$out" || fail "niet voorgeselecteerd: esef $lei"

source_commit end
say "VERIFICATIE GESLAAGD: filing $filing geïmporteerd, met geblokkeerd netwerk teruggelezen en identiteit op ISIN gevonden"
