#!/bin/sh
# Live-proef rapporten zoeken (rapporten-zoeken), alleen op aanvraag, in een eigen
# wegwerpproject met de code van deze werkboom; nooit aimm-dev. Codex zoekt en leest met het
# externe volume `aimm-codex` (de device-login); Claude zoekt met CLAUDE_CODE_OAUTH_TOKEN uit de
# omgeving. Vóór de betaalde import controleert het de login van beide providers, zoals
# verify-documentcijfers-live.sh.
#
# 1. Maakt het dossier van Ahold Delhaize aan (esef 724500C9GNBV20UYRX36, eodhd AD.AS),
#    importeert ESEF-filing 23719 (gratis) en de EODHD-fundamentals (één betaalde
#    data-request), legt de boekjaren 2025 en 2024 vast en bevestigt hun kwartalen. Daarnaast
#    een zoekdossier met dezelfde ondernemingsnaam, de echte ISIN en dezelfde kalender, maar
#    zonder ESEF of EODHD; het dossier krijgt daarom de proef-ISIN NLAIMPROEF17 (een ISIN is
#    uniek). Beide vragen dezelfde perioden: zonder documenten is elk kalenderjaar en
#    -kwartaal open.
# 2. Start met Codex "Rapporten zoeken" via de API in het zoekdossier en wacht op de zoekrun,
#    de extracties en de figure-runs van de toegevoegde documenten (hoogstens twee uur).
# 3. Toont per kandidaat URL, periode en uitkomst. Toetst in het zoekdossier de figure-run
#    en elk actief kwartaalbedrag van resultaat_voor_belasting waarvoor een referentiewaarde
#    is vastgelegd. Bij het gevraagde kwartaal controleert de proef ook de vindplaats.
# 3b. Een gevraagd kwartaal zonder passende kandidaat krijgt een gerichte vervolgzoekopdracht
#    die geprobeerde URL's uitsluit; ook die kandidaten worden in het zoekdossier getoetst.
#    Hoogstens twee kwartalen, twee zoekbeurten en drie URL's per kwartaal.
# 3c. Alleen een passende kandidaat komt in het dossier (overname) en wordt daar opnieuw
#    getoetst. Wijkt die tweede lezing af, dan leest de documentknop "Cijfers opnieuw lezen"
#    hem nog hoogstens twee keer; een lezing met het juiste bedrag vervangt de afwijkende
#    waarde. Blijft hij afwijken, dan faalt de proef. Zo komt een afgewezen bedrag nooit
#    in de bevestiging van het dossier: alleen een figure-run van hetzelfde document trekt
#    een automatische waarde in.
# 4. Controleert Meetbare acceptatie 6: de kwartaalberichten 2025-Q1 tot en met 2025-Q4 zijn
#    toegevoegd, elk met een geslaagde naamcontrole (figure-run `gereed`); de figure-run van elk
#    levert resultaat_voor_belasting voor zijn kwartaal met het vastgelegde bedrag en de pagina
#    (alleen waarnemingen met de run_id van die run); daarna is resultaat_voor_belasting voor
#    2025-Q1 tot en met 2025-Q4 bruikbaar.
# 4b. Controleert lease-definitie, Meetbare acceptatie 4: leasebetalingen 2024-Q1 tot en met
#    2025-Q4 zijn bruikbaar en tellen via de jaarsom, met als jaaranker de ESEF-waarde van
#    hun boekjaar; geen actieve automatische leaseaflossingen is gelijk aan een waarde van
#    leasebetalingen in hetzelfde kwartaal.
# 5. Doet per provider (Codex en Claude) één zoekbeurt voor 2025-Q3, zonder extra import, en
#    toont provider, CLI-versie en kandidaten; elk levert ten minste één geldige kandidaat
#    (https en de gevraagde periode).
# Tot slot: geen sleutel of token in een log. Met --keep blijft het wegwerpproject draaien en
# toont het script de URL van het dossier en het pad van zijn env-bestand. De voortgang van een
# zoekrun en "Opnieuw zoeken" bewijst los hiervan scripts/verify-rapporten-zoeken-nazorg-live.sh.
#
# De bedragen (€ miljoen, kolom van het kwartaal zelf) las de bouwer op 17 november 2026 uit de
# interim reports op aholddelhaize.com (pdftotext -layout): "Income before income taxes"
# Q1 723 (p. 10), Q2 691 (p. 11), Q3 748 (p. 12), Q4 733 (p. 13); samen 2.895, gelijk aan het
# boekjaar 2025.
quarter_expectations='2025-Q1 723000000 10
2025-Q2 691000000 11
2025-Q3 748000000 12
2025-Q4 733000000 13'
#
# Gebruik:
#   EODHD_API_KEY=… CLAUDE_CODE_OAUTH_TOKEN=… sh scripts/verify-rapporten-zoeken-live.sh [--keep | --acceptatie]
#       Ruim na --keep op met sh scripts/verify-cleanup.sh --apply --max-age 0.
# Log: artifacts/verify-rapporten-zoeken-live-<UTC>.log.
set -u
mode=proef
acceptatie=
[ $# -le 1 ] || { echo 'Gebruik: sh scripts/verify-rapporten-zoeken-live.sh [--keep | --acceptatie]' >&2; exit 2; }
case ${1:-} in
    "") ;;
    --keep) mode=keep ;;
    --acceptatie) mode=keep; acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-rapporten-zoeken-live.sh [--keep | --acceptatie]' >&2; exit 2 ;;
esac
codex_volume=aimm-codex
live_key=${EODHD_API_KEY:-}
live_token=${CLAUDE_CODE_OAUTH_TOKEN:-}
if [ -z "$live_key" ]; then
    echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
if [ -z "$live_token" ]; then
    echo "Geweigerd: CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
if ! docker volume inspect "$codex_volume" >/dev/null 2>&1; then
    echo "Geweigerd: het volume $codex_volume ontbreekt; maak eerst de login met" \
        "sh scripts/verify-documentcijfers-live.sh --login." >&2
    exit 2
fi
verify_name=verify-rapporten-zoeken-live
. "$(dirname "$0")/verify-live-lib.sh"
# verify-lib.sh wist geërfde variabelen; de sleutel gaat alleen via `-e` naar de import, het
# token alleen naar de dienst api (compose.yaml).
EODHD_API_KEY=$live_key
CLAUDE_CODE_OAUTH_TOKEN=$live_token
AIMM_CODEX_VOLUME=$codex_volume
AIMM_CODEX_EXTERNAL=true
AIMM_AI_PROVIDER=codex
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL AIMM_AI_PROVIDER
unset AIMM_CLAUDE_MODEL AIMM_CODEX_VERSION AIMM_CLAUDE_VERSION

# Logincontrole met een vaste, minimale omgeving, zoals in de adapters.
cli_path=/usr/local/bin:/usr/bin:/bin
codex_env="env -i PATH=$cli_path HOME=/data/codex CODEX_HOME=/data/codex"
claude_ok_code='
import os, tempfile
home, config, work = (tempfile.mkdtemp() for _ in range(3))
os.chdir(work)
env = {"PATH": "'$cli_path'", "HOME": home, "CLAUDE_CONFIG_DIR": config,
       "CLAUDE_CODE_OAUTH_TOKEN": os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "")}
argv = ["claude", "-p", "Antwoord alleen: ok", "--tools", "", "--strict-mcp-config",
        "--no-session-persistence", "--setting-sources", "", "--disable-slash-commands"]
os.execvpe("claude", argv, env)
'

lei=724500C9GNBV20UYRX36
code=AD.AS
filing=23719
body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NLAIMPROEF17","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2026-01-01"},{"provider":"eodhd","code":"'$code'","valid_from":"2026-01-01"}]}]}'

create_code='
import json, os, sys, urllib.request
request = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities",
    data=sys.argv[1].encode(), method="POST", headers={"Content-Type": "application/json",
    "Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=10) as answer:
    print("EFFECT", json.load(answer)["id"])
'

# De API van een dossier, met de sleutel van de API-container. argv[1] is het effect-ID.
# Elke uitvoerregel komt uit JSON-velden, met | tussen de velden.
#   kwartalen  bevestigt elk kwartaalvoorstel: "BEVESTIGD|<n met 200>|<n voorstellen>"
#   zoeken     (zoekdossier) start "Rapporten zoeken" en wacht tot de zoekrun, de extracties en de
#              figure-runs van de toegevoegde documenten klaar zijn (hoogstens twee uur):
#              "ZOEKRUN|<status>|<provider>|<cli-versie>|<model>|<reden>",
#              "GEVRAAGD|<perioden>", per kandidaat
#              "KANDIDAAT|<periode>|<uitkomst>|<document-id>|<url>|<reden>" en per document
#              met een figure-run
#              "RUN|<document-id>|<run-id>|<status>|<geaccepteerd>|<afgewezen>|<reden>"
#   waarden    per regel "REGEL|<begrip>|<periode>|<status>|<ja/nee bruikbaar>", bij een
#              jaarsom "JAARSOM|<begrip>|<periode>|<boekjaar>|<jaaranker>", per
#              bronwaarde "BRONWAARDE|<begrip>|<periode>|<bron>|<waarde>" en per actieve
#              automatische waarde "WAARDE|<document-id>|<run-id>|<begrip>|<periode>|
#              <waarde>|<valuta>|p. <positie>"
#   zoekdossier maakt het zoekdossier aan: "ZOEKDOSSIER|<effect-id>"
#   toetsen <verwachtingen> (zoekdossier) per toegevoegde kandidaat van de zoekrun
#              "PROEF|<periode>|passend of afgewezen|<document-id>|<url>|zoekrun"
#   aanvullen <kwartaal> <geprobeerde URL's> <verwachtingen>
#              (zoekdossier) per zoekbeurt "VERVOLG|<provider>|<cli-versie>|<model>|<reden>" en
#              per geprobeerde URL "PROEF|<kwartaal>|<uitkomst>|<document-id>|<url>|<reden>";
#              stopt na de eerste passende proef
#   overnemen <periode> <document-id in het zoekdossier> <url> <verwachtingen>
#              <effect-id van het zoekdossier>
#              voegt de URL met hetzelfde brontype aan het dossier toe; per lezing de RUN-regel,
#              per herlezing "HERLEZING|<periode>|<document-id>|<url>|<reden>" en na een
#              passende lezing "KANDIDAAT|<periode>|toegevoegd|<document-id>|<url>|overname"
api_code='
import json, os, re, sys, time, urllib.error, urllib.request
from dataclasses import replace
from decimal import Decimal
security_id, command = sys.argv[1], sys.argv[2]
root = "http://127.0.0.1:8000/api/v1/securities"
base = root + "/" + security_id
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, path, body=None, at=None):
    request = urllib.request.Request((at or base) + path, method=method, headers=headers
        | ({} if body is None else {"Content-Type": "application/json"}),
        data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(request, timeout=180) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
def line(*fields):
    print("|".join("-" if f is None else str(f) for f in fields), flush=True)
def plain(value):
    return format(Decimal(value).normalize(), "f")
def automatic(value):
    observation = value["observation"]
    if observation and observation["figure"] and observation["withdrawn_at"] is None:
        return observation
    return None
def wait_for_figures(document_id, deadline, at=None):
    while time.monotonic() < deadline:
        _, documents = call("GET", "/documents", at=at)
        document = next((d for d in documents if d["id"] == document_id), None)
        if document is None:
            return None
        extraction, run = document["extraction"], document["figures"]
        if extraction and extraction["status"] not in ("bezig", "gereed"):
            return None
        if run and run["status"] != "bezig":
            return run
        time.sleep(15)
    return None
def expected_quarters(text):
    return {period: (amount, page) for period, amount, page in map(str.split, text.splitlines())}
def delivered_by(run, observation):
    return (observation["figure"]["run_id"] == run["id"]
        or observation["id"] in run["redelivered_observation_ids"])
def fits(document_id, run, label, expectations, at=None):
    if run is None or run["status"] != "gereed":
        return False
    status, body = call("GET", "/confirmation", at=at)
    if status != 200:
        sys.exit("bevestiging niet gelezen: HTTP " + str(status))
    values = [o for row in body["rows"] if row["concept"] == "resultaat_voor_belasting"
        for value in row["values"] if (o := automatic(value)) is not None
        and o["document_id"] == document_id and o["period_kind"] == "kwartaal"
        and o["period_label"] in expectations]
    if label in expectations and not any(o["period_label"] == label for o in values):
        return False
    for observation in values:
        period = observation["period_label"]
        amount, page = expectations[period]
        # Een vergelijkend cijfer kan in dit document op een andere pagina staan.
        if (not delivered_by(run, observation) or plain(observation["value"]) != amount
                or observation["currency"] != "EUR"
                or (period == label and str(observation["position"]) != page)):
            return False
    return True
if command == "kwartalen":
    status, body = call("GET", "/fiscal-calendar")
    proposals = body["quarter_proposals"]
    confirmed = 0
    for proposal in proposals:
        answer, _ = call("POST", "/fiscal-calendar", {"kind": "kwartaal", "label": proposal["label"],
            "start": proposal["start"], "end": proposal["end"]})
        confirmed += answer == 200
    line("BEVESTIGD", confirmed, len(proposals))
elif command == "zoeken":
    status, search = call("POST", "/report-searches")
    if status != 202:
        sys.exit("zoeken niet gestart: HTTP " + str(status) + " " + json.dumps(search))
    deadline = time.monotonic() + 7200
    while True:
        _, search = call("GET", "/report-searches/latest")
        _, documents = call("GET", "/documents")
        added = {c["document_id"] for c in search["candidates"] if c["outcome"] == "toegevoegd"}
        busy = search["status"] == "bezig" or any(
            d["id"] in added and (d["extraction"] is None or d["extraction"]["status"] == "bezig"
                or (d["extraction"]["status"] == "gereed"
                    and (d["figures"] is None or d["figures"]["status"] == "bezig")))
            for d in documents)
        if not busy or time.monotonic() > deadline:
            break
        time.sleep(15)
    line("ZOEKRUN", search["status"], search["provider"], search["cli_version"], search["model"],
        search["reason"])
    line("GEVRAAGD", ",".join(p["label"] for p in search["periods"]))
    for c in search["candidates"]:
        line("KANDIDAAT", c["period"], c["outcome"], c["document_id"], c["url"], c["reason"])
    for d in documents:
        run = d["figures"]
        if d["id"] in added and run is not None:
            line("RUN", d["id"], run["id"], run["status"], run["accepted"], run["rejected"],
                run["reason"])
elif command == "zoekdossier":
    # Dezelfde ondernemingsnaam (naamcontrole) en de echte ISIN (zoekvraag), zonder bronnen.
    status, probe = call("POST", "", {"company_name": "Koninklijke Ahold Delhaize N.V.",
        "name": "Zoekdossier", "isin": "NL0011794037", "share_class": "Gewoon",
        "listings": [{"exchange": "XAMS", "symbol": "ZOEK", "currency": "EUR",
        "quote_unit": "1", "provider_identifiers": []}]}, at=root)
    if status != 201:
        sys.exit("zoekdossier niet aangemaakt: HTTP " + str(status) + " " + json.dumps(probe))
    line("ZOEKDOSSIER", probe["id"])
elif command == "toetsen":
    expectations = expected_quarters(sys.argv[3])
    _, search = call("GET", "/report-searches/latest")
    _, documents = call("GET", "/documents")
    runs = {d["id"]: d["figures"] for d in documents}
    for c in search["candidates"]:
        if c["outcome"] == "toegevoegd":
            passed = fits(c["document_id"], runs.get(c["document_id"]), c["period"], expectations)
            line("PROEF", c["period"], "passend" if passed else "afgewezen", c["document_id"],
                c["url"], "zoekrun")
elif command == "aanvullen":
    from datetime import date
    from aimm.application.bootstrap import report_finder
    from aimm.application.config import Settings, load_ai_settings
    from aimm.evidence.contracts import ReportPeriod, ReportSearchRequest
    label, tried = sys.argv[3], set(sys.argv[4].splitlines())
    expectations = expected_quarters(sys.argv[5])
    _, calendar = call("GET", "/fiscal-calendar")
    (period,) = [p for p in calendar["calendar"] if p["label"] == label]
    request = ReportSearchRequest("Koninklijke Ahold Delhaize N.V.", "NL0011794037",
        (ReportPeriod("kwartaal", label, date.fromisoformat(period["start"]),
            date.fromisoformat(period["end"])),))
    finder = report_finder(Settings(database_url="postgresql+psycopg://niet.gebruikt/aimm"),
        load_ai_settings())
    urls = 0
    deadline = time.monotonic() + 3600
    for _ in range(2):
        found = finder.find(replace(request, excluded_urls=tuple(sorted(tried))))
        line("VERVOLG", finder.provider, found.cli_version, found.model, found.reason)
        for c in found.candidates:
            if urls == 3 or time.monotonic() >= deadline:
                break
            if c.period != label or not c.url.startswith("https://") or c.url in tried:
                continue
            tried.add(c.url)
            urls += 1
            document = {"url": c.url, "source_type": "kwartaalbericht"}
            status, trial = call("POST", "/documents/url", document)
            if status != 201:
                line("PROEF", label, "overgeslagen", trial.get("id"), c.url, "HTTP " + str(status))
                continue
            run = wait_for_figures(trial["id"], deadline)
            if not fits(trial["id"], run, label, expectations):
                line("PROEF", label, "afgewezen", trial["id"], c.url,
                    "geen passend kwartaalresultaat")
                continue
            line("PROEF", label, "passend", trial["id"], c.url, "vervolgzoeken")
            sys.exit(0)
        if urls == 3 or time.monotonic() >= deadline:
            break
elif command == "overnemen":
    label, trial_id, url = sys.argv[3:6]
    expectations = expected_quarters(sys.argv[6])
    search_dossier = root + "/" + sys.argv[7]
    _, trials = call("GET", "/documents", at=search_dossier)
    (trial,) = [d for d in trials if d["id"] == trial_id]
    if not fits(trial_id, trial["figures"], label, expectations, at=search_dossier):
        sys.exit("kandidaat " + url + " voldoet niet aan de proef")
    status, added = call("POST", "/documents/url", {"url": url, "source_type": trial["source_type"]})
    if status != 201:
        line("KANDIDAAT", label, "overgeslagen", added.get("id"), url, "HTTP " + str(status))
        sys.exit(0)
    deadline = time.monotonic() + 3600
    run = wait_for_figures(added["id"], deadline)
    for reading in range(3):
        if run is not None:
            line("RUN", added["id"], run["id"], run["status"], run["accepted"], run["rejected"],
                run["reason"])
        if fits(added["id"], run, label, expectations):
            line("KANDIDAAT", label, "toegevoegd", added["id"], url, "overname")
            sys.exit(0)
        if reading == 2:
            break
        line("HERLEZING", label, added["id"], url, "lezing wijkt af van de proef")
        status, _ = call("POST", "/documents/" + added["id"] + "/figures")
        if status != 202:
            sys.exit("herlezing van " + url + " niet gestart: HTTP " + str(status))
        run = wait_for_figures(added["id"], deadline)
    sys.exit("de lezing van " + url + " in het dossier blijft afwijken van de proef")
elif command == "waarden":
    status, body = call("GET", "/confirmation")
    _, documents = call("GET", "/documents")
    runs = {d["id"]: d["figures"] for d in documents}
    for row in body["rows"]:
        period = row["period"]["label"] if row["period"] else row["on_date"]
        line("REGEL", row["concept"], period, row["status"], "ja" if row["usable"] else "nee")
        summed = re.match(r"jaarsom: .*? boekjaar (\S+) is ([-0-9.E+]+)", row["notice"] or "")
        if summed:
            line("JAARSOM", row["concept"], period, summed[1], plain(summed[2]))
        for value in row["values"]:
            line("BRONWAARDE", row["concept"], period, value["source"], plain(value["value"]))
            observation = automatic(value)
            if observation is not None:
                document_id = observation["document_id"]
                run = runs.get(document_id)
                run_id = run["id"] if run and delivered_by(run, observation) else observation["figure"]["run_id"]
                line("WAARDE", document_id, run_id,
                    observation["concept"], observation["period_label"], plain(observation["value"]),
                    observation["currency"], "p. " + str(observation["position"]))
'
api() { run dc exec -T api python -c "$api_code" "$security_id" "$@" || fail "API-hulp $1 exit $rc"; }
zoek() { run dc exec -T api python -c "$api_code" "$search_id" "$@" || fail "API-hulp $1 exit $rc"; }

# Eén zoekbeurt met de adapter van provider $1 voor 2025-Q3, zonder import of opslag:
# "BEURT|<provider>|<cli-versie>|<model>|<reden>" en per kandidaat
# "BEURTKANDIDAAT|<periode>|<brontype>|<url>".
probe_code='
import sys
from datetime import date
from pathlib import Path
from aimm.application.bootstrap import report_finder
from aimm.application.config import Settings, load_ai_settings
from aimm.evidence.contracts import ReportPeriod, ReportSearchRequest
finder = report_finder(Settings(database_url="postgresql+psycopg://niet.gebruikt/aimm"), load_ai_settings())
request = ReportSearchRequest("Koninklijke Ahold Delhaize N.V.", "NL0011794037",
    (ReportPeriod("kwartaal", "2025-Q3", date(2025, 7, 14), date(2025, 10, 5)),))
found = finder.find(request)
print("|".join(str(f or "-") for f in ("BEURT", finder.provider, found.cli_version, found.model, found.reason)))
for c in found.candidates:
    print("|".join(("BEURTKANDIDAAT", c.period, c.source_type, c.url)))
'

expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

# Boekjaren 2025 en 2024 en hun kwartalen voor effect $1 (het dossier of het zoekdossier);
# verdere argumenten gaan naar het boekjaar 2025 (de EODHD-koppeling, alleen in het dossier).
fiscal_calendar() {
    fc_id=$1
    shift
    run dc exec -T api aimm kalender vastleggen "$fc_id" --soort boekjaar --label 2025 \
        --begin 2024-12-30 --einde 2025-12-28 "$@" --bron "ESEF filing $filing" ||
        fail "vastleggen 2025 exit $rc"
    run dc exec -T api aimm kalender vastleggen "$fc_id" --soort boekjaar --label 2024 \
        --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing $filing" ||
        fail "vastleggen 2024 exit $rc"
    run dc exec -T api python -c "$api_code" "$fc_id" kwartalen || fail "API-hulp kwartalen exit $rc"
    expect_line "BEVESTIGD|8|8"
}

quarter_run() {
    # $out bevat de bevestiging van het dossier; controleer de vindplaats en het resultaat van
    # de laatste run van een overgenomen kandidaat.
    for candidate in $(printf '%s\n' "$dossier_out" |
        sed -n "s/^KANDIDAAT|$1|toegevoegd|\([0-9a-f-]\{36\}\)|.*$/\1/p"); do
        run_id=$(printf '%s\n' "$dossier_out" | sed -n "s/^RUN|$candidate|\([0-9a-f-]\{36\}\)|gereed|.*$/\1/p" | tail -n 1)
        [ -n "$run_id" ] || continue
        prefix="WAARDE|$candidate|$run_id|resultaat_voor_belasting|$1|"
        expected_line="$prefix$2|EUR|p. $3"
        grep -qxF "$expected_line" "$out" || continue
        grep -F "$prefix" "$out" | grep -qvxF "$expected_line" && continue
        printf '%s %s\n' "$candidate" "$run_id"
        return 0
    done
    return 1
}

source_commit start

begin "Wegwerpproject en images"
live_project
must dc build db api
[ "$mode" != keep ] || must dc build web

begin "Logins met de image van deze werkboom, vóór de betaalde import"
run dc run --rm --no-deps -T api $codex_env codex login status || fail "Codex-login ongeldig: codex login status exit $rc"
grep -qF 'Logged in using ChatGPT' "$out" || fail "Codex-login ongeldig: verwacht 'Logged in using ChatGPT'"
run dc run --rm --no-deps -T api python -c "$claude_ok_code" ||
    fail "Claude-login ongeldig: claude -p exit $rc; maak een nieuw token met claude setup-token"
grep -qixE 'ok\.?' "$out" || fail "Claude-login ongeldig: verwacht 'ok'"

begin "Database, migratie, API en effect $code met esef-identifier $lei"
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
run dc exec -T api python -c "$create_code" "$body" || fail "effect niet aangemaakt"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"

begin "Import van ESEF-filing $filing (gratis) en EODHD-fundamentals (één data-request)"
run dc run --rm -T api aimm import esef "$security_id" --filing "$filing" || fail "import esef exit $rc"
run dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset fundamentals ||
    fail "import fundamentals exit $rc"

begin "Kalender: boekjaren 2025 en 2024 vastleggen, kwartaalvoorstellen bevestigen via de API"
fiscal_calendar "$security_id" --eodhd 2025-12-31

begin "Zoekdossier: dezelfde naam, de echte ISIN en dezelfde kalender, zonder bronnen"
api zoekdossier
search_id=$(sed -n 's/^ZOEKDOSSIER|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$search_id" ] || fail "geen zoekdossier"
say "Zoekdossier $search_id: een kandidaat komt pas na een passende proef in het dossier"
fiscal_calendar "$search_id"

begin "Rapporten zoeken met Codex in het zoekdossier; wachten op zoekrun, extracties en figure-runs"
zoek zoeken
expect_regex "^ZOEKRUN\|gereed\|codex\|[^|-][^|]*\|[^|-][^|]*\|-$"
grep -E '^(GEVRAAGD|KANDIDAAT|RUN)\|' "$out" | stamp
search_out=$(cat "$out")

begin "Kandidaten van de zoekrun toetsen in het zoekdossier"
zoek toetsen "$quarter_expectations"
grep -E '^PROEF\|' "$out" | stamp
search_out=$(printf '%s\n' "$search_out"; grep -E '^PROEF\|' "$out" || true)

# Stap 3b: een gevraagd kwartaal zonder passende kandidaat.
missing=$(printf '%s\n' "$search_out" | sed -n 's/^GEVRAAGD|//p' | tr ',' '\n' |
    grep -E '^[0-9]{4}-Q[1-4]$' | while read -r period; do
        printf '%s\n' "$search_out" | grep -q "^PROEF|$period|passend|" || echo "$period"
    done | awk '!seen[$0]++' | head -n 2)
for period in $missing; do
    begin "Gerichte vervolgzoekopdracht voor $period (geen passende kandidaat)"
    tried=$(printf '%s\n' "$search_out" | sed -n -e 's/^KANDIDAAT|[^|]*|[^|]*|[^|]*|\([^|]*\)|.*$/\1/p' \
        -e 's/^PROEF|[^|]*|[^|]*|[^|]*|\([^|]*\)|.*$/\1/p')
    zoek aanvullen "$period" "$tried" "$quarter_expectations"
    grep -E '^(VERVOLG|PROEF)\|' "$out" | stamp
    search_out=$(printf '%s\n' "$search_out"; grep -E '^PROEF\|' "$out" || true)
done

# Stap 3c: alleen passende kandidaten naar het dossier, elk één keer.
begin "Passende kandidaten overnemen in het dossier en daar opnieuw toetsen"
printf '%s\n' "$search_out" | grep '^PROEF|[^|]*|passend|' | awk -F '|' '!seen[$5]++' >"$out.passend"
dossier_out=
while IFS='|' read -r _ period _ trial url _; do
    api overnemen "$period" "$trial" "$url" "$quarter_expectations" "$search_id"
    grep -E '^(RUN|HERLEZING|KANDIDAAT)\|' "$out" | stamp
    dossier_out=$(printf '%s\n' "$dossier_out"; grep -E '^(RUN|KANDIDAAT)\|' "$out" || true)
done <"$out.passend"
rm -f "$out.passend"

begin "Waarden van de figure-runs van de kwartaalberichten 2025"
api waarden
grep -E '^WAARDE\|' "$out" | stamp
# Per kwartaal: het toegevoegde document, zijn geslaagde figure-run (naamcontrole geslaagd) en
# resultaat_voor_belasting met het bedrag en de pagina, alleen uit die run.
while read -r period value page; do
    verified=$(quarter_run "$period" "$value" "$page") ||
        fail "geen kwartaalbericht voor $period met een geslaagde run en resultaat_voor_belasting $value EUR op p. $page"
    set -- $verified
    say "$period: document $1, run $2, resultaat_voor_belasting $value EUR op p. $page"
done <<EOF
$quarter_expectations
EOF
# Pas daarna de bruikbaarheid: een documentkwartaal telt via de jaarsom (esef-leidend-5), dus
# een ontbrekend kwartaal maakt ook de andere onbruikbaar; de controles hierboven noemen dan
# het kwartaal dat ontbreekt.
for period in 2025-Q1 2025-Q2 2025-Q3 2025-Q4; do
    expect_regex "^REGEL\|resultaat_voor_belasting\|$period\|[^|]+\|ja$"
    say "$period: resultaat_voor_belasting bruikbaar"
done
# Capex en afschrijvingen tellen via de jaarsom over gemengde kwartalen (esef-leidend-6).
for concept in capex_totaal afschrijvingen_amortisatie; do
    for period in 2025-Q1 2025-Q2 2025-Q3 2025-Q4; do
        expect_regex "^REGEL\|$concept\|$period\|[^|]+\|ja$"
        say "$period: $concept bruikbaar"
    done
done

# Lease-definitie: één kasstroomregel met hoofdsom en rente is leasebetalingen; de kwartalen
# tellen via de jaarsom met de ESEF-waarde van hun boekjaar als jaaranker. Alleen bruikbaar
# bewijst dat niet: een documentjaarwaarde kan ook het anker zijn.
for year in 2024 2025; do
    esef=$(sed -n "s/^BRONWAARDE|leasebetalingen|$year|esef|\([^|]*\)$/\1/p" "$out" | head -n 1)
    [ -n "$esef" ] || fail "geen ESEF-waarde voor leasebetalingen $year"
    for quarter in Q1 Q2 Q3 Q4; do
        period=$year-$quarter
        expect_regex "^REGEL\|leasebetalingen\|$period\|[^|]+\|ja$"
        expect_line "JAARSOM|leasebetalingen|$period|$year|$esef"
        say "$period: leasebetalingen bruikbaar via de jaarsom op ESEF $year ($esef)"
    done
done
grep '^WAARDE|[^|]*|[^|]*|leaseaflossingen|' "$out" | cut -d '|' -f 5,6 >"$out.lease" || true
while IFS='|' read -r period value; do
    grep -qx "BRONWAARDE|leasebetalingen|$period|[a-z]*|$value" "$out" &&
        fail "automatische leaseaflossingen $period ($value) is gelijk aan leasebetalingen"
done <"$out.lease"
say "Geen automatische leaseaflossingen gelijk aan leasebetalingen ($(wc -l <"$out.lease" | tr -d ' ') waarden)"
rm -f "$out.lease"

for provider in codex claude; do
    begin "Eén zoekbeurt met $provider voor 2025-Q3, zonder import"
    AIMM_AI_PROVIDER=$provider
    export AIMM_AI_PROVIDER
    run dc run --rm --no-deps -T api python -c "$probe_code" || fail "zoekbeurt $provider exit $rc"
    expect_regex "^BEURT\|$provider\|[^|-][^|]*\|[^|-][^|]*\|-$"
    grep -qE '^BEURTKANDIDAAT\|2025-Q3\|[^|]+\|https://' "$out" ||
        fail "geen geldige kandidaat van $provider (https en periode 2025-Q3)"
    say "Provider $provider: $(grep '^BEURT|' "$out" | cut -d '|' -f 3,4 | tr '|' ' ')"
done

begin "Sleutel en token nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
for secret in "$EODHD_API_KEY" "$CLAUDE_CODE_OAUTH_TOKEN"; do
    grep -qF -- "$secret" "$out" && fail_without_logs "een sleutel of token staat in een containerlog"
    grep -qF -- "$secret" "$log" && fail_without_logs "een sleutel of token staat in het verify-log"
done
say "Sleutel en token niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: rapporten zoeken bij Ahold Delhaize; resultaat_voor_belasting 2025-Q1 tot en met 2025-Q4 uit de gevonden kwartaalberichten; leasebetalingen 2024-Q1 tot en met 2025-Q4 bruikbaar via de jaarsom op het ESEF-jaar"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Wegwerpproject $project blijft draaien. Dossier: $origin/aandelen/$security_id#documenten"
    keep_project
fi
