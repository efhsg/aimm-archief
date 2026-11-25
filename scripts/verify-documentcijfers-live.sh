#!/bin/sh
# Live-proef cijfers uit documenten (documentcijfers, ai-providers), alleen op aanvraag, in een
# eigen wegwerpproject met de code van deze werkboom; nooit aimm-dev. Codex leest met het
# externe volume `aimm-codex` (de device-login), Claude met CLAUDE_CODE_OAUTH_TOKEN uit de
# omgeving. Bouwt de image met een nieuwe AIMM_AI_CLI_REFRESH en zonder vastgezette versie,
# en toont per CLI de versie naast de nieuwste release in de officiële bron (GitHub-release
# van Codex, release-manifest van Claude); een verschil laat de proef falen.
# Daarna, vóór de betaalde import, controleert het met die image de login van elke gekozen
# provider: `codex login status` met het volume (verwacht `Logged in using ChatGPT`) en één
# Claude-beurt `Antwoord alleen: ok`; een mislukte controle stopt de proef met een reden.
# Maakt Ahold Delhaize aan met de esef-identifier 724500C9GNBV20UYRX36 en de eodhd-identifier
# AD.AS, importeert ESEF-filing 23719 (gratis) en de EODHD-fundamentals (één betaalde
# data-request, ook met --provider beide), legt de boekjaren 2025 en 2024 vast en bevestigt
# hun kwartalen zoals verify-f2.9-live.sh. Daarna voegt het via de API het Q4 2025-rapport van
# Ahold Delhaize toe vanaf de vaste URL hieronder (brontype kwartaalbericht), controleert de
# SHA-256 en wacht op tekstextractie en de figure-run van de eerste provider. Bij de tweede
# provider trekt het eerst de automatische waarnemingen van het document in (de bestaande
# intrekroute), herstart de api met die provider en start "Cijfers opnieuw lezen". Per
# provider toont en controleert het:
# - de provider en CLI-versie van de run;
# - de vier vereiste waarden met hun pagina, alleen met de run_id van díe run
#   (underlying_bedrijfsresultaat op p. 6 of p. 30); een ontbrekende vereiste waarde, of een
#   ander bedrag of andere pagina bij dat begrip en die periode, laat de proef falen; extra
#   geaccepteerde waarden zijn toegestaan;
# - dat underlying_bedrijfsresultaat 2025 bruikbaar is;
# - bij Codex: dat de JSON-uitvoer van de CLI alleen een antwoord, redenering of melding
#   bevat, geen toolaanroep; bij Claude blijft `items` leeg en eindigt de run alleen
#   `gereed` als `is_error` onwaar en `permission_denials` leeg is (de adapter);
# daarna, alleen als Claude een gekozen provider is (bruto-schuld-grote-jaarverslagen; Claude
# leest als laatste): legt het de boekjaren 2021-2023 vast, voegt het Q4 2021-bericht toe
# (brontype kwartaalbericht), wacht op de figure-run van Claude en controleert Meetbare
# acceptatie 6: underlying_bedrijfsresultaat 2021 bruikbaar met 3331 mln EUR uit díe
# Claude-run, en bruto_schuld_zonder_leases afgeleid en bruikbaar op de vijf jaareinden, als
# verschil van EODHD-jaarwaarden van één levering die elk zelfstandig tellen (positief, EUR;
# een leveranciersnul telt niet, ook niet naast een gelijke documentwaarde) en binnen 0,5% van
# de gepubliceerde afleiding; met alleen Codex slaat het die stap over, met een melding;
# en tot slot dat geen sleutel of token in een log staat.
# Weigert zonder EODHD_API_KEY in de omgeving, bij Codex zonder het volume aimm-codex en bij
# Claude zonder CLAUDE_CODE_OAUTH_TOKEN. Alleen met Codex (of --login) koppelt het dat volume.
# Sleutel en token gaan alleen via de omgeving: de sleutel met `-e EODHD_API_KEY` naar de
# importcontainer, het token naar de dienst api.
#
# Gebruik:
#   sh scripts/verify-documentcijfers-live.sh --login
#       bouwt de image en draait alleen `codex login --device-auth` interactief, met het
#       volume aimm-codex (eenmalig; maakt het volume aan als het ontbreekt)
#   EODHD_API_KEY=… CLAUDE_CODE_OAUTH_TOKEN=… sh scripts/verify-documentcijfers-live.sh
#       [--provider codex|claude|beide] [--keep | --acceptatie]
#       de proef, standaard met beide providers; met --keep blijft het wegwerpproject
#       draaien en toont het script de URL van het dossier. Ruim daarna op met
#       sh scripts/verify-cleanup.sh --apply --max-age 0.
# Log: artifacts/verify-documentcijfers-live-<UTC>.log.
set -u
usage() {
    echo 'Gebruik: sh scripts/verify-documentcijfers-live.sh [--provider codex|claude|beide] [--keep | --acceptatie] | --login' >&2
    exit 2
}
mode=proef
acceptatie=
providers="codex claude"
while [ $# -gt 0 ]; do
    case $1 in
        --keep) [ "$mode" = proef ] || usage; mode=keep ;;
        --acceptatie) [ "$mode" = proef ] || usage; mode=keep; acceptatie=1 ;;
        --login) [ "$mode" = proef ] || usage; mode=login ;;
        --provider)
            [ $# -ge 2 ] || usage
            case $2 in
                codex | claude) providers=$2 ;;
                beide) providers="codex claude" ;;
                *) usage ;;
            esac
            shift
            ;;
        *) usage ;;
    esac
    shift
done
codex_volume=aimm-codex
live_key=${EODHD_API_KEY:-}
live_token=${CLAUDE_CODE_OAUTH_TOKEN:-}
if [ "$mode" != login ]; then
    if [ -z "$live_key" ]; then
        echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
        exit 2
    fi
    case " $providers " in *" claude "*)
        if [ -z "$live_token" ]; then
            echo "Geweigerd: CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de omgeving; er is niets gestart." >&2
            exit 2
        fi
    esac
    case " $providers " in *" codex "*)
        if ! docker volume inspect "$codex_volume" >/dev/null 2>&1; then
            echo "Geweigerd: het volume $codex_volume ontbreekt; maak eerst de login met" \
                "sh scripts/verify-documentcijfers-live.sh --login." >&2
            exit 2
        fi
    esac
fi
verify_name=verify-documentcijfers-live
. "$(dirname "$0")/verify-live-lib.sh"
# verify-lib.sh wist geërfde variabelen; de sleutel gaat alleen via `-e` naar de import, het
# token alleen naar de dienst api (compose.yaml).
EODHD_API_KEY=$live_key
CLAUDE_CODE_OAUTH_TOKEN=$live_token
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN
unset AIMM_AI_PROVIDER AIMM_CLAUDE_MODEL AIMM_CODEX_VERSION AIMM_CLAUDE_VERSION
# Het externe loginvolume in plaats van het lege volume van het project (compose.yaml), alleen
# voor --login en als Codex leest; met alleen Claude gebruikt het project zijn eigen lege
# volume, zodat een Engine zonder aimm-codex volstaat.
unset AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL
case "$mode $providers " in login* | *" codex "*)
    AIMM_CODEX_VOLUME=$codex_volume
    AIMM_CODEX_EXTERNAL=true
    export AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL
esac
# Elke CLI draait met een vaste, minimale omgeving, zoals in de adapters: alleen PATH, een HOME
# en de eigen login. Zo krijgt het CLI-proces geen DATABASE_URL, AIMM_API_KEY of EODHD-sleutel
# uit de omgeving van de dienst api (beschermde invariant).
cli_path=/usr/local/bin:/usr/bin:/bin
codex_env="env -i PATH=$cli_path HOME=/data/codex CODEX_HOME=/data/codex"
# Claude: het token gaat via de omgeving, niet via argv; HOME, CLAUDE_CONFIG_DIR en de werkmap
# zijn leeg en tijdelijk, met de vlaggen van de adapter.
claude_ok_code='
import os, sys, tempfile
home, config, work = (tempfile.mkdtemp() for _ in range(3))
os.chdir(work)
env = {"PATH": "'$cli_path'", "HOME": home, "CLAUDE_CONFIG_DIR": config,
       "CLAUDE_CODE_OAUTH_TOKEN": os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "")}
argv = ["claude", "-p", "Antwoord alleen: ok", "--tools", "", "--strict-mcp-config",
        "--no-session-persistence", "--setting-sources", "", "--disable-slash-commands"]
os.execvpe("claude", argv, env)
'

if [ "$mode" = login ]; then
    source_commit start
    begin "Image bouwen en Codex-login in volume $codex_volume"
    create_project
    docker volume inspect "$codex_volume" >/dev/null 2>&1 ||
        must docker volume create "$codex_volume"
    must dc build api
    say "Volg de aanwijzingen van de CLI; de code en de inlog-URL staan hieronder."
    dc run --rm --no-deps -it api $codex_env codex login --device-auth || fail "codex login exit $?"
    dc run --rm --no-deps -T api $codex_env codex login status 2>&1 | stamp
    source_commit end
    say "LOGIN KLAAR: volume $codex_volume"
    exit 0
fi
# De laag met de CLI's opnieuw bouwen: de nieuwste release op dit moment (Meetbare acceptatie 6).
AIMM_AI_CLI_REFRESH=live-$started
export AIMM_AI_CLI_REFRESH

lei=724500C9GNBV20UYRX36
code=AD.AS
filing=23719
body='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"'$lei'","valid_from":"2026-01-01"},{"provider":"eodhd","code":"'$code'","valid_from":"2026-01-01"}]}]}'

report_url=https://www.vfb.be/Media/Default/pdf/aholddelhaizeq42025summaryreport.pdf
report_sha=175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd

# De API van het dossier, met de sleutel van de API-container. argv[1] is het effect-ID.
# Elke uitvoerregel komt uit JSON-velden, met | tussen de velden.
#   kwartalen         bevestigt elk kwartaalvoorstel: "BEVESTIGD|<n met 200>|<n voorstellen>"
#   document <url> <sha256 of ->
#                     voegt de URL toe als kwartaalbericht: "DOCUMENT|<id>" en
#                     "SHA|<sha256 van het document>"; exit 1 als die afwijkt (niet bij -). Wacht daarna
#                     tot extractie en figure-run klaar zijn (hoogstens 30 minuten):
#                     "EXTRACTIE|<status>|<pagina's>" en de run (zie RUN hieronder)
#   intrekken <document-id>
#                     trekt elke actieve automatische waarde van dat document in:
#                     "INGETROKKEN|<n ingetrokken>|<n daarna nog actief>"
#   herlezen <document-id>
#                     "Cijfers opnieuw lezen" en wacht tot die run klaar is (zie RUN)
#   waarden <document-id> <run-id>
#                     per regel "REGEL|<begrip>|<periode>|<status>|<ja/nee bruikbaar>" en per
#                     actieve automatische waarde van dat document uit die run
#                     "WAARDE|<begrip>|<periode>|<waarde>|<valuta>|p. <positie>"
#   afleiding <jaareinde>=<gepubliceerd> ...
#                     per jaareinde de afgeleide bruto schuld zonder leases:
#                     "AFLEIDING|<jaareinde>|<afgeleid>|<totaal>|<leases>|<gepubliceerd>|<afwijking %>"
#                     en "MELDING|<jaareinde>|<melding>"; exit 1 als de waarde niet afgeleid
#                     of niet bruikbaar is, niet het verschil is van de EODHD-jaarwaarden van
#                     één levering en balansdatum waarmee totaal en leases zonder keuze tellen,
#                     een van die jaarwaarden niet zelfstandig telt (niet positief of niet in
#                     EUR: een leveranciersnul telt alleen dankzij een document), of meer dan
#                     0,5% van de gepubliceerde afleiding afwijkt
# RUN: "RUN|<id>|<provider>|<status>|<geaccepteerd>|<afgewezen>|<cli-versie>|<model>|<reden>",
# "ITEMS|<soorten uitvoer, gesorteerd>" en per afgewezen waarde
# "AFGEWEZEN|<begrip>|<periode>|<positie>|<reden>".
api_code='
import json, os, re, sys, time, urllib.error, urllib.request
from decimal import Decimal
security_id, command, args = sys.argv[1], sys.argv[2], sys.argv[3:]
base = "http://127.0.0.1:8000/api/v1/securities/" + security_id
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
def call(method, path, body=None):
    request = urllib.request.Request(base + path, method=method, headers=headers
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
def wait(document_id, run_id):
    deadline = time.monotonic() + 1800
    while True:
        status, documents = call("GET", "/documents")
        found = next(d for d in documents if d["id"] == document_id)
        extraction, run = found["extraction"], found["figures"]
        done = extraction is not None and extraction["status"] != "bezig" and (
            extraction["status"] != "gereed" or (run is not None and run["status"] != "bezig"
            and (run_id is None or run["id"] == run_id)))
        if done or time.monotonic() > deadline:
            return extraction, run
        time.sleep(10)
def show(run):
    if run is None:
        sys.exit("geen figure-run")
    line("RUN", run["id"], run["provider"], run["status"], run["accepted"], run["rejected"],
        run["cli_version"], run["model"], run["reason"])
    line("ITEMS", ",".join(sorted(run["items"])))
    for item in run["rejections"]:
        line("AFGEWEZEN", item["concept"], item["period"], item["position"], item["reason"])
def automatic(document_id):
    status, body = call("GET", "/confirmation")
    for row in body["rows"]:
        for value in row["values"]:
            observation = value["observation"]
            if (observation and observation["figure"] and observation["document_id"] == document_id
                    and observation["withdrawn_at"] is None):
                yield row, observation
if command == "kwartalen":
    status, body = call("GET", "/fiscal-calendar")
    proposals = body["quarter_proposals"]
    confirmed = 0
    for proposal in proposals:
        answer, _ = call("POST", "/fiscal-calendar", {"kind": "kwartaal", "label": proposal["label"],
            "start": proposal["start"], "end": proposal["end"]})
        confirmed += answer == 200
    line("BEVESTIGD", confirmed, len(proposals))
elif command == "document":
    url, expected = args
    status, document = call("POST", "/documents/url", {"url": url, "source_type": "kwartaalbericht"})
    if status not in (200, 201):
        sys.exit("document niet toegevoegd: HTTP " + str(status) + " " + json.dumps(document))
    line("DOCUMENT", document["id"])
    line("SHA", document["sha256"])
    if expected != "-" and document["sha256"] != expected:
        sys.exit("SHA-256 wijkt af: " + document["sha256"] + ", verwacht " + expected)
    extraction, run = wait(document["id"], None)
    line("EXTRACTIE", extraction and extraction["status"], extraction and extraction["item_count"])
    show(run)
elif command == "intrekken":
    (document_id,) = args
    withdrawn = 0
    for row, observation in list(automatic(document_id)):
        status, _ = call("POST", "/observations/" + observation["id"] + "/withdrawal",
            {"reason": "live-proef: lezen met de volgende provider"})
        if status != 200:
            sys.exit("intrekken mislukt: HTTP " + str(status))
        withdrawn += 1
    line("INGETROKKEN", withdrawn, len(list(automatic(document_id))))
elif command == "herlezen":
    (document_id,) = args
    status, run = call("POST", "/documents/" + document_id + "/figures")
    if status != 202:
        sys.exit("herlezen niet gestart: HTTP " + str(status))
    show(wait(document_id, run["id"])[1])
elif command == "waarden":
    document_id, run_id = args
    status, body = call("GET", "/confirmation")
    for row in body["rows"]:
        period = row["period"]["label"] if row["period"] else row["on_date"]
        line("REGEL", row["concept"], period, row["status"], "ja" if row["usable"] else "nee")
    for row, observation in automatic(document_id):
        if observation["figure"]["run_id"] == run_id:
            line("WAARDE", observation["concept"], observation["period_label"],
                plain(observation["value"]), observation["currency"], "p. " + str(observation["position"]))
elif command == "afleiding":
    status, body = call("GET", "/confirmation")
    rows = {(row["concept"], row["on_date"]): row for row in body["rows"] if row["on_date"]}
    def counted(concept, day, delivery, amount):
        # Het bronpad van de EODHD-jaarwaarde van `delivery` waarmee de regel telt, of None.
        # Telt de regel automatisch (geen keuze), dan is de eerste waarde de getelde waarde.
        # Die jaarwaarde telt alleen zelfstandig als ze positief is en in EUR: een
        # leveranciersnul telt alleen dankzij een gelijke document- of ESEF-waarde.
        row = rows.get((concept, day))
        if (row is None or not row["usable"] or row["current_choice"] is not None
                or row["status"] not in ("leidend", "bevestigd") or not row["values"]
                or Decimal(row["values"][0]["value"]) != amount or amount <= 0):
            return None
        return next((v["source_path"] for v in row["values"] if v["source"] == "eodhd"
            and v["origin"] == delivery and Decimal(v["value"]) == amount
            and v["currency"] == "EUR" and ".yearly." in v["source_path"]), None)
    failed = []
    for item in args:
        day, published = item.split("=")
        row = rows.get(("bruto_schuld_zonder_leases", day))
        if row is None or row["status"] != "afgeleid" or not row["usable"] or row["derived_value"] is None:
            failed.append(day + ": niet afgeleid of niet bruikbaar")
            continue
        notice = row["notice"] or ""
        line("MELDING", day, notice)
        found = re.fullmatch(r"afgeleid: bruto_schuld_totaal (\S+) EUR - leaseverplichtingen (\S+) EUR"
            r" = (\S+) EUR \(EODHD-levering (\S+)\)", notice)
        derived = Decimal(row["derived_value"])
        if found is None:
            failed.append(day + ": melding zonder formule")
            continue
        total, leases, difference = (Decimal(found.group(n)) for n in (1, 2, 3))
        delivery = found.group(4)
        deviation = abs(derived - Decimal(published)) / Decimal(published)
        line("AFLEIDING", day, plain(derived), plain(total), plain(leases), published,
            format(deviation * 100, ".3f"))
        if difference != derived or total - leases != derived:
            failed.append(day + ": afgeleid is niet totaal min leases")
        paths = (counted("bruto_schuld_totaal", day, delivery, total),
            counted("leaseverplichtingen", day, delivery, leases))
        if None in paths:
            failed.append(day + ": bronwaarden niet de getelde EODHD-jaarwaarden van levering " + delivery)
        elif len({path.split(".")[3] for path in paths}) != 1:
            failed.append(day + ": bronwaarden van verschillende balansdatums: " + ", ".join(paths))
        if deviation > Decimal("0.005"):
            failed.append(day + ": afwijking boven 0,5%")
    if failed:
        sys.exit("; ".join(failed))
'
api() { run dc exec -T api python -c "$api_code" "$security_id" "$@" || fail "API-hulp $1 exit $rc"; }

expect_line() { grep -qxF -- "$1" "$out" || fail "verwacht als regel in uitvoer: $1"; }

# Vereiste waarde van de run: begrip en periode komen voor, en elke waarde met dat begrip en
# die periode heeft het verwachte bedrag, de munt en een toegestane pagina. Andere
# geaccepteerde waarden van dezelfde run mogen er naast staan.
expect_value() {
    grep -q "^WAARDE|$1|$2|" "$out" || fail "vereiste waarde ontbreekt: $1 $2"
    if grep "^WAARDE|$1|$2|" "$out" | grep -qvE "^WAARDE\|$1\|$2\|$3$"; then
        fail "vereiste waarde wijkt af: $1 $2"
    fi
}

create_code='
import json, os, sys, urllib.request
request = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities",
    data=sys.argv[1].encode(), method="POST", headers={"Content-Type": "application/json",
    "Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
with urllib.request.urlopen(request, timeout=10) as answer:
    print("EFFECT", json.load(answer)["id"])
'

# De nieuwste release in de officiële bron, gelezen vanuit de api-container.
latest_code='
import json, urllib.request
def get(url):
    with urllib.request.urlopen(url, timeout=30) as answer:
        return answer.read()
tag = json.loads(get("https://api.github.com/repos/openai/codex/releases/latest"))["tag_name"]
print("NIEUWSTE|codex|" + tag.removeprefix("rust-v"))
print("NIEUWSTE|claude|" + get("https://downloads.claude.ai/claude-code-releases/latest").decode().strip())
'

# Leest het document met provider $1; de eerste provider via de figure-run na het toevoegen,
# een volgende na intrekken en "Cijfers opnieuw lezen". Telt alleen waarden van díe run.
read_with() {
    provider=$1
    begin "Cijfers lezen met $provider"
    AIMM_AI_PROVIDER=$provider
    export AIMM_AI_PROVIDER
    must dc up -d --wait api
    if [ -z "${document_id:-}" ]; then
        api document "$report_url" "$report_sha"
        document_id=$(sed -n 's/^DOCUMENT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
        [ -n "$document_id" ] || fail "geen document-ID"
        expect_line "SHA|$report_sha"
        expect_regex "^EXTRACTIE\|gereed\|36$"
    else
        api intrekken "$document_id"
        expect_regex "^INGETROKKEN\|[0-9]+\|0$"
        api herlezen "$document_id"
    fi
    expect_regex "^RUN\|[0-9a-f-]{36}\|$provider\|gereed\|[0-9]+\|[0-9]+\|[^|-][^|]*\|[^|-][^|]*\|-$"
    run_id=$(sed -n 's/^RUN|\([0-9a-f-]\{36\}\)|.*$/\1/p' "$out")
    run_line=$(grep '^RUN|' "$out")
    items=$(sed -n 's/^ITEMS|//p' "$out")
    if [ "$provider" = codex ]; then
        [ -n "$items" ] || fail "geen soorten uitvoer van de Codex CLI"
        for item in $(printf '%s' "$items" | tr ',' ' '); do
            case $item in
                agent_message | reasoning | error) ;;
                *) fail "toolaanroep of onbekende uitvoer in de CLI-uitvoer: $item" ;;
            esac
        done
    else
        [ -z "$items" ] || fail "soorten uitvoer bij Claude, verwacht leeg: $items"
    fi
    say "Provider $provider, CLI-versie $(printf '%s' "$run_line" | cut -d '|' -f 7), model $(printf '%s' "$run_line" | cut -d '|' -f 8); soorten uitvoer: ${items:-geen}"

    begin "Geaccepteerde waarden van de run van $provider ($run_id) met hun pagina"
    api waarden "$document_id" "$run_id"
    grep '^WAARDE|' "$out" | stamp
    expect_value underlying_bedrijfsresultaat 2025-Q4 "994000000\|EUR\|p\. (6|30)"
    expect_value underlying_bedrijfsresultaat 2025 "3734000000\|EUR\|p\. (6|30)"
    expect_value resultaat_voor_belasting 2025-Q4 "733000000\|EUR\|p\. 13"
    expect_value operationele_kasstroom 2025-Q4 "2701000000\|EUR\|p\. 17"
    expect_regex "^REGEL\|underlying_bedrijfsresultaat\|2025\|[^|]+\|ja$"
    passed="$passed $provider"
}

source_commit start

begin "Wegwerpproject en images, met de nieuwste CLI's (AIMM_AI_CLI_REFRESH=$AIMM_AI_CLI_REFRESH)"
live_project
must dc build db api
[ "$mode" != keep ] || must dc build web

begin "CLI-versies in de image en de nieuwste release in de officiële bron"
run dc run --rm --no-deps -T api $codex_env codex --version || fail "codex --version exit $rc"
codex_version=$(sed -n 's/^codex-cli \(.*\)$/\1/p' "$out")
run dc run --rm --no-deps -T api env -i PATH=$cli_path HOME=/tmp claude --version || fail "claude --version exit $rc"
claude_version=$(sed -n 's/^\([^ ]*\) (Claude Code)$/\1/p' "$out")
run dc run --rm --no-deps -T api python -c "$latest_code" || fail "nieuwste release niet te lezen"
for cli in codex claude; do
    eval "installed=\$${cli}_version"
    latest=$(sed -n "s/^NIEUWSTE|$cli|//p" "$out")
    say "CLI|$cli|in de image ${installed:-onbekend}|nieuwste release ${latest:-onbekend}"
    [ -n "$installed" ] && [ "$installed" = "$latest" ] ||
        fail "$cli in de image (${installed:-onbekend}) is niet de nieuwste release (${latest:-onbekend})"
done

# Vóór de betaalde EODHD-request: een mislukte login stopt de proef met een reden.
begin "Logins met de image van deze werkboom, vóór de betaalde import"
case " $providers " in *" codex "*)
    run dc run --rm --no-deps -T api $codex_env codex login status || fail "Codex-login ongeldig: codex login status exit $rc; maak" \
        "de login opnieuw met sh scripts/verify-documentcijfers-live.sh --login"
    grep -qF 'Logged in using ChatGPT' "$out" || fail "Codex-login ongeldig: verwacht" \
        "'Logged in using ChatGPT'; maak de login opnieuw met --login"
esac
case " $providers " in *" claude "*)
    # Het token komt uit de omgeving van de dienst api (compose.yaml); de CLI krijgt alleen
    # de omgeving uit claude_ok_code.
    run dc run --rm --no-deps -T api python -c "$claude_ok_code" ||
        fail "Claude-login ongeldig: claude -p exit $rc; maak een nieuw token met claude setup-token"
    grep -qixE 'ok\.?' "$out" || fail "Claude-login ongeldig: verwacht 'ok'; maak een nieuw" \
        "token met claude setup-token"
esac

begin "Database, migratie, API en effect $code met esef-identifier $lei"
set -- $providers
AIMM_AI_PROVIDER=$1
export AIMM_AI_PROVIDER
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
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2025 \
    --begin 2024-12-30 --einde 2025-12-28 --eodhd 2025-12-31 --bron "ESEF filing $filing" ||
    fail "vastleggen 2025 exit $rc"
run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label 2024 \
    --begin 2024-01-01 --einde 2024-12-29 --bron "ESEF filing $filing" ||
    fail "vastleggen 2024 exit $rc"
api kwartalen
expect_line "BEVESTIGD|8|8"

document_id=
passed=
for provider in $providers; do
    read_with "$provider"
done

# Underlying 2021 en de afgeleide bruto schuld (bruto-schuld-grote-jaarverslagen), alleen met
# Claude: Meetbare acceptatie 6 vraagt een eigen geslaagde Claude-run; een Codex-run telt niet.
# Claude leest als laatste, dus de api draait hier met Claude. Het Q4 2021-bericht noemt
# underlying 2021 en de geregistreerde naam op p. 1.
interim_2021=https://www.aholddelhaize.com/media/qkrfrcpb/ahold-delhaize-q4-2021-summary-report.pdf
case " $providers " in
    *" claude "*) acceptance_6=ja ;;
    *) acceptance_6= ;;
esac

if [ -n "$acceptance_6" ]; then
    [ "$AIMM_AI_PROVIDER" = claude ] || fail "de api draait met $AIMM_AI_PROVIDER, verwacht claude"

    begin "Kalender: boekjaren 2023, 2022 en 2021 vastleggen"
    for year in "2023 2023-01-02 2023-12-31" "2022 2022-01-03 2023-01-01" "2021 2021-01-04 2022-01-02"; do
        set -- $year
        run dc exec -T api aimm kalender vastleggen "$security_id" --soort boekjaar --label "$1" \
            --begin "$2" --einde "$3" --bron "jaarverslag $1" || fail "vastleggen $1 exit $rc"
    done

    begin "Q4 2021-bericht toevoegen en cijfers lezen met Claude"
    api document "$interim_2021" -
    interim_id=$(sed -n 's/^DOCUMENT|\([0-9a-f-]\{36\}\)$/\1/p' "$out")
    [ -n "$interim_id" ] || fail "geen document-ID voor het Q4 2021-bericht"
    expect_regex "^EXTRACTIE\|gereed\|[0-9]+$"
    expect_regex "^RUN\|[0-9a-f-]{36}\|claude\|gereed\|[0-9]+\|[0-9]+\|[^|-][^|]*\|[^|-][^|]*\|-$"
    interim_run=$(sed -n 's/^RUN|\([0-9a-f-]\{36\}\)|claude|gereed|.*$/\1/p' "$out")
    [ -n "$interim_run" ] || fail "geen geslaagde Claude-run voor het Q4 2021-bericht"

    begin "Meetbare acceptatie 6: underlying 2021 uit de Claude-run $interim_run"
    api waarden "$interim_id" "$interim_run"
    grep '^WAARDE|' "$out" | stamp
    expect_value underlying_bedrijfsresultaat 2021 "3331000000\|EUR\|p\. [0-9]+"
    expect_regex "^REGEL\|underlying_bedrijfsresultaat\|2021\|[^|]+\|ja$"

    begin "Meetbare acceptatie 6: bruto schuld zonder leases afgeleid op de vijf jaareinden"
    api afleiding 2022-01-02=5827000000 2023-01-01=5675000000 2023-12-31=5940000000 \
        2024-12-29=8062000000 2025-12-28=6430000000
    for day in 2022-01-02 2023-01-01 2023-12-31 2024-12-29 2025-12-28; do
        expect_regex "^AFLEIDING\|$day\|[0-9.]+\|[0-9.]+\|[0-9.]+\|[0-9]+\|[0-9.]+$"
    done
    passed="$passed; Meetbare acceptatie 6 met claude"
else
    say "Meetbare acceptatie 6 overgeslagen: vraagt een Claude-run; een Codex-run telt niet"
fi

begin "Sleutel en token nergens in log of containerlogs"
dc logs --no-color api db >"$out" 2>&1 || fail_without_logs "containerlogs niet leesbaar"
for secret in "$EODHD_API_KEY" "$CLAUDE_CODE_OAUTH_TOKEN"; do
    [ -n "$secret" ] || continue
    grep -qF -- "$secret" "$out" && fail_without_logs "een sleutel of token staat in een containerlog"
    grep -qF -- "$secret" "$log" && fail_without_logs "een sleutel of token staat in het verify-log"
done
say "Sleutel en token niet gevonden"

source_commit end
say "VERIFICATIE GESLAAGD: cijfers uit het Q4 2025-rapport van Ahold Delhaize (SHA-256 $report_sha) met:$passed (codex $codex_version, claude $claude_version)"
if [ "$mode" = keep ]; then
    must dc up -d --wait web
    say "Wegwerpproject $project blijft draaien. Dossier: $origin/aandelen/$security_id#documenten"
    keep_project
fi
