#!/bin/sh
# Ahold door de analyseketen in een leeg wegwerpproject.
# Start vanuit de runworktree met sh scripts/verify-ahold-keten-live.sh [--keep | --acceptatie].
# Zonder opties: alle stappen. --keep: alle stappen behalve die met keep=nee in de tabel; het
# project blijft staan. --acceptatie: de basisimport komt uit een momentopname (anders koud
# opgebouwd en bewaard) en daarna draaien alleen de stappen van de opdracht uit
# PROMPTMANAGER_TASK_PATH met hun afhankelijkheden; aan het eind logt de proef 'warm' of
# 'koud', de scriptduur, de stappenduur en de voorbereidingstijd.
set -eu
t_start=$(date +%s%3N)
acceptatie=
case "${1:-}" in
    "") mode=run ;;
    --keep) mode=keep; shift ;;
    --acceptatie) mode=keep; acceptatie=1; shift ;;
    *) exit 2 ;;
esac
[ "$#" -eq 0 ] || exit 2
taak=
if [ -n "$acceptatie" ]; then
    taak=$(basename "${PROMPTMANAGER_TASK_PATH:-geen}")
fi
basis_documenten=ja
if [ "$taak" = overige-nietkas-zonder-documentbewijs ]; then
    basis_documenten=nee
fi
worktree_env=$(dirname "$0")/../.env
eodhd_key=$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" | tail -n 1)
[ -n "$eodhd_key" ] || {
    echo "EODHD_API_KEY ontbreekt in de worktree-.env." >&2
    exit 2
}
claude_token=
if [ "$basis_documenten" = ja ]; then
    claude_token=$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" | tail -n 1)
    [ -n "$claude_token" ] || {
        echo "CLAUDE_CODE_OAUTH_TOKEN ontbreekt in de worktree-.env." >&2
        exit 2
    }
fi
verify_name=verify-ahold-keten-live
. "$(dirname "$0")/verify-live-lib.sh"
open_toegang() {
    EODHD_API_KEY=$eodhd_key
    CLAUDE_CODE_OAUTH_TOKEN=$claude_token
    AIMM_AI_PROVIDER=
    if [ "$basis_documenten" = ja ]; then
        AIMM_AI_PROVIDER=claude
    fi
    export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
}
open_toegang

# Stappen na de basis, in uitvoervolgorde: id, keep (ja: ook bij --keep), de opdrachtmappen
# die de stap toetst en de stappen waarvan hij gegevens gebruikt (- voor geen). Met
# --acceptatie draaien de stappen die de map van PROMPTMANAGER_TASK_PATH noemen, met hun
# afhankelijkheden; noemt geen stap die map, dan de Ahold-ouderrun.
stappen='
marktaanvulling nee 05-marktgegevens-aanvullen,21-marktgegevens-bij-importeren -
marktbegrippen ja 01-catalogus-met-geldigheid,48-een-bron-voor-begrippen -
eersteanalyse   ja 02-eerste-analyse-opstellen,23-gerichte-herstelbeurt,24-analyse-altijd-bruikbaar,25-aanbeveling-na-eerste-analyse,26-eerste-analyse-voor-het-rapport,28-basislijn-uit-historie,29-advies-als-beoordeling,30-kasstroom-zonder-kasbasis,31-analyse-pagina-overzicht,32-voorbehouden-kort,33-opening-op-de-peildatum,35-voortgang-eerste-analyse,36-uitgangspunten-per-analyse,08-ketenproef-koud-na-afwijking,rentelast-boven-modelrente,rapport-na-het-advies,53-normen-per-analyse,56-eindfase-naast-verkoop,57-laatste-twaalf-maanden,ttm-zonder-periodestart,ttm-zonder-documentbewijs,overige-nietkas-zonder-documentbewijs,ev-brug-en-multiples-op-opening,rentevoeten-en-nettoschuld,peildatum-uitkeringsrendement-en-index,aanbeveling-op-doel,34-prompts-snoeien marktbegrippen
aannamesherzien nee aannames-herzien                                                       marktbegrippen
kasbrug         ja  kasbrug-kruistoets                                                     -
actualiteit     ja  documenten-actueel                                                    -
aanbeveling     ja  aanbeveling-opdracht,aanbeveling-tekstregel,56-eindfase-naast-verkoop,aanbeveling-op-doel                             actualiteit
codexadvies     nee aanbeveling-tekstregel                                                 actualiteit
ouderrun        ja  08-ahold-keten                                                         -
marge           ja  08-ahold-keten                                                         ouderrun
ontbrekend      ja  08-ahold-keten                                                         -
regressie       ja  08-ahold-keten                                                         ouderrun
verkoop         ja  09-verkoop-omslag                                                      ouderrun
raster          nee gevoeligheidsraster,49-rekenpunten-alleen-wat-ze-lezen                  verkoop
broncontrole    nee data-eisen-naar-gevoeligheid,49-rekenpunten-alleen-wat-ze-lezen          verkoop
terugvullen     ja  09-verkoop-omslag                                                      verkoop
verkoopcontrole ja  09-verkoop-omslag                                                      marge,verkoop,terugvullen
apitoon         ja  18-analysescherm,analysescherm-ruwe-weergave,56-eindfase-naast-verkoop,57-laatste-twaalf-maanden,ttm-zonder-periodestart,ttm-zonder-documentbewijs,ev-brug-en-multiples-op-opening,rentevoeten-en-nettoschuld ouderrun,marge,verkoop
nieuweanalyse   ja  nieuwe-analyse,variant-nieuwe-rekenversie,gevoeligheidsraster,begrippen-voor-het-oordeel,53-normen-per-analyse apitoon
verwijderen     ja  snapshot-analyse-verwijderen                                           nieuweanalyse
profiel         nee r1-rekenregels-skill                                                   -
uitkering       nee r1-herstel,peildatum-uitkeringsrendement-en-index                                                             apitoon
r2run           nee r2-rapport,rapport-gevoeligheden-argumenten                            uitkering,verkoop
r2documenten    nee r2-rapport                                                             -
r2advies nee r2-rapport,aanbeveling-opdracht r2run,r2documenten
r2rapport       nee r2-rapport,rapport-maatstaf-en-periode,rapport-gevoeligheden-argumenten,rapport-lacunes,rapport-voorpagina r2advies
koersbereik     nee rapport-lacunes,rapport-voorpagina                                     r2rapport
kasblokken      nee rapport-kasblokken                                                     r2rapport
tekstruimte nee 27-rapport-zonder-placeholders,rapport-tekstruimte,rapport-bronnenlijst,rapport-herkomsten,rapport-kasblokken,rapport-lacunes,rapport-voorpagina,aanbeveling-opdracht r2advies,kasblokken
voorpagina nee rapport-voorpagina,voorpagina-opmaak,aanbeveling-opdracht,volgmoment-model,56-eindfase-naast-verkoop r2rapport
advies ja 19-beslissen,aanbeveling-opdracht ouderrun,marge
overzicht nee 05-overzicht-kwaliteit-prijs ouderrun,marge,advies
googl           nee ttm-zonder-documentbewijs                                             -
usd             ja  18-analysescherm,analysescherm-ruwe-weergave,06-modelzone-geblokkeerd  -
usdadvies ja 19-beslissen,aanbeveling-opdracht usd
web             ja  18-analysescherm,analysescherm-ruwe-weergave                           usd
documentverwijderen ja document-volledig-verwijderen,05-tegenhouderlabels                 -
documententaak  ja  09-documenten-taakgericht,10-documenten-gaten-dichten,37-bevestiging-waarop-een-begrip-wacht,38-leesversie-documentcijfers,12-documenten-lijst-en-cijfers -
documentketen2a ja documentketen-2a-gelijkheid-en-keuze,documentketen-2b-vindplaats-en-controle -
broncontroleopdracht nee 02-broncontrole-opdracht verkoop
automatischnalezen nee automatisch-nalezen -
'
if [ -n "$acceptatie" ]; then
    selectie_modus=acceptatie
else
    selectie_modus=$mode
fi
selectie=$(printf '%s\n' "$stappen" |
    awk -v modus="$selectie_modus" -v taak="$taak" -v documenten="$basis_documenten" '
    NF == 4 { n++; id[n] = $1; keep[$1] = $2; mappen[$1] = "," $3 ","; deps[$1] = $4 }
    END {
        for (i = 1; i <= n; i++) {
            s = id[i]
            # Deze alternatieve eerste analyse begint uitsluitend op de kale basis.
            if (s == "marktaanvulling" && modus != "acceptatie") continue
            # De herziening begint met een eigen eerste analyse op een Ahold zonder analyse.
            if (s == "aannamesherzien" && modus != "acceptatie") continue
            # GOOGL vraagt het SEC-contactadres van de acceptatieomgeving.
            if (s == "googl" && modus != "acceptatie") continue
            if (modus == "run" || (modus == "keep" && keep[s] == "ja") ||
                (modus == "acceptatie" && index(mappen[s], "," taak ","))) { kies[s] = 1; k++ }
        }
        if (!k) kies["ouderrun"] = 1
        do {
            nieuw = 0
            for (i = 1; i <= n; i++) {
            if (!(id[i] in kies) || (id[i] == "eersteanalyse" && documenten == "nee")) continue
                m = split(deps[id[i]], d, ",")
                for (j = 1; j <= m; j++) if (d[j] != "-" && !(d[j] in kies)) { kies[d[j]] = 1; nieuw = 1 }
            }
        } while (nieuw)
        for (i = 1; i <= n; i++) if (id[i] in kies) printf "%s ", id[i]
    }')

source_commit start
begin "Lege database en API"
live_project
say "Stappen${taak:+ voor opdracht $taak}: $selectie"
must dc build db api web
must dc up -d --wait db

# basis:begin — de sleutel van de momentopname hasht dit blok, met de migraties en de basiscode.
api='
import json, os, sys, time, urllib.request

api = "http://127.0.0.1:8000/api/v1"
base = api + "/securities"
def request(path="", data=None, method=None, *, root=None):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request((root or base) + path, headers=headers, method=method,
        data=None if data is None else json.dumps(data).encode())
    with urllib.request.urlopen(req, timeout=180) as answer:
        return json.load(answer)

if sys.argv[1:] == ["beslisprofiel"]:
    base = base.removesuffix("/securities")
    print(json.dumps(request("/beslisprofiel")))
    sys.exit(0)
if sys.argv[1:] == ["usd"]:
    security = request(data={
        "company_name": "USD-proefdossier", "name": "USD-proefdossier",
        "isin": "US0378331005", "share_class": "Gewoon", "listings": [{
            "exchange": "XNAS", "symbol": "AAPL", "currency": "USD", "quote_unit": "1",
            "provider_identifiers": [
                {"provider": "eodhd", "code": "AAPL.US", "valid_from": "2020-01-01"}],
        }],
    })
    print(security["id"])
    sys.exit(0)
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
if command == "document":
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
elif command == "usd-snapshot":
    print(request("/snapshots", {"reference_date": "2026-11-03"})["id"])
elif command == "eersteanalyse":
    stand = request("/eerste-analyse")
    assert stand["snapshot_id"] and not request("/analyses"), stand
    print("EERSTE ANALYSE KLAARGEZET", stand["snapshot_id"])
elif command == "analyse":
    print(json.dumps(request("/analyses/" + sys.argv[3])))
elif command == "normenvariant":
    from decimal import Decimal

    ouder_id = sys.argv[3]
    ouderpad = "/analyses/" + ouder_id
    ouder = request(ouderpad)
    normen = ouder["normen"]
    bronnen = ouder["normherkomst"]
    profiel = request("/beslisprofiel", root=api)
    assert normen == profiel and bronnen == {n: {"bron": "beslisprofiel"} for n in normen}
    samenvatting = next(r for r in request("/analyses") if r["id"] == ouder_id)
    assert samenvatting["q"] == normen["q"]
    assert samenvatting["houdgrens"] == normen["houdgrens"]
    print("OUDERSAMENVATTING q", samenvatting["q"], "houdgrens", samenvatting["houdgrens"])
    q_nieuw = str(Decimal(samenvatting["q"]) + Decimal("0.02"))
    verwacht = profiel | {"q": q_nieuw}
    assert request("/beslisprofiel", verwacht, "PUT", root=api) == verwacht
    print("STANDAARD BEWAARD q", q_nieuw)

    kansen = {
        s["rol"].replace("bescheiden tegenvaller", "tegenvaller"): s["gewicht"]
        for s in ouder["scenarios"]
    }
    kansen["positief"] = str(Decimal(kansen["positief"]) + Decimal("0.02"))
    variant = request("/analyses", {
        "ouder_id": ouder_id, "snapshot_id": ouder["snapshot_id"], "kansen": kansen,
        "reden": "Proef normen per analyse: het positieve scenario weegt zwaarder.",
    })
    detail = request("/analyses/" + variant["id"])
    assert detail["ouder_id"] == ouder_id
    assert detail["normen"] == normen and detail["normherkomst"] == bronnen, detail["normen"]
    assert (variant["q"], variant["houdgrens"]) == (samenvatting["q"], samenvatting["houdgrens"])
    assert request(ouderpad)["normherkomst"] == bronnen and request(ouderpad)["normen"] == normen
    print("NORMENVARIANT", variant["id"], "q", variant["q"], "houdgrens", variant["houdgrens"],
          "herkomst", detail["normherkomst"])
elif command == "snapshot":
    if sys.argv[3:] != ["zonder-documenten"]:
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
# De basisimport, live: lege database met migraties, Ahold, EODHD, ESEF (de boekjaren)
# en het snapshot. Q4-berichten dienen de proeven die documentcijfers nodig hebben.
basis() {
    must dc run --rm -T migrate
    must dc up -d --wait api
    must call_api
    security_id=$(cat "$out")

    begin "EODHD-koersen, fundamentals en vijf ESEF-boekjaren importeren"
    for dataset in eod fundamentals; do
        must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset"
    done
    must dc run --rm -T api aimm import esef "$security_id"

    if [ "$basis_documenten" = nee ]; then
        begin "Snapshot op 20 november 2026 uit EODHD en ESEF"
        must call_api "$security_id" snapshot zonder-documenten
        snapshot_id=$(cat "$out")
        return
    fi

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
}
# basis:einde

# Momentopnamen van de basisimport, alleen voor --acceptatie: buiten Git en buiten elke worktree.
# Het canonieke pad (zonder /./, .. en symlinks) mag in geen enkele Git-worktree liggen.
momentopnamen=$(realpath -m "$HOME/.cache/aimm-acceptatie-momentopnamen") ||
    fail "geen canoniek pad voor de momentopnamen"
while IFS= read -r werkboom; do
    [ -n "$werkboom" ] || continue
    werkboom=$(realpath -m "$werkboom") || fail "geen canoniek pad voor worktree $werkboom"
    case $momentopnamen/ in
        "$werkboom"/*) fail "momentopnamen mogen niet in worktree $werkboom staan" ;;
    esac
done <<WERKBOMEN
$root
$(git worktree list --porcelain | sed -n 's/^worktree //p')
WERKBOMEN
# De effectieve, niet-geheime instellingen van de basisimport en de documentlezing: de api-
# container van het koude pad (dezelfde Compose-voorrang, shell boven env-bestand) laat de
# loaders van de backend ze bepalen, met hun standaardwaarden. Daarbij de SHA-256 van de CLI
# die de documentlezing in de gebouwde image start: zo telt ook een nieuwe versie via
# `latest` of een buildrefresh, die niet in de configuratie staat.
basis_instellingen() {
    dc run --rm --no-deps -T api python -c '
import hashlib, shutil, sys
from aimm.application.config import load_ai_settings, load_eodhd_settings
print(f"EODHD_BASE_URL={load_eodhd_settings().base_url}")
if sys.argv[1] == "ja":
    ai = load_ai_settings()
    cli = shutil.which(ai.provider)
    with open(cli, "rb") as binary:
        digest = hashlib.file_digest(binary, "sha256").hexdigest()
    print(f"AIMM_AI_PROVIDER={ai.provider}\nAIMM_CLAUDE_MODEL={ai.claude_model}")
    print(f"AI_CLI={cli} sha256={digest}")
' "$basis_documenten" 2>>"$log"
}
# De sleutel: de gecommitte migraties, basiscode en de Compose-configuratie die de bronnen
# kiest (source_commit start eist een schone werkboom), de effectieve instellingen ($1) en
# het basisblok van dit script.
basis_sleutel() {
    {
        git ls-files -s -- backend/migrations backend/src/aimm/evidence backend/src/aimm/securities \
            backend/src/aimm/text_search.py backend/src/aimm/application/use_cases.py \
            backend/src/aimm/application/bootstrap.py backend/src/aimm/application/cli.py \
            backend/src/aimm/application/http.py backend/src/aimm/application/config.py \
            backend/pyproject.toml backend/uv.lock docker/backend.Dockerfile docker/db.Dockerfile \
            docker/db-init.sh docker/eodhd-search.env compose.yaml
        printf 'basis_documenten=%s\n%s\n' "$basis_documenten" "$1"
        sed -n '/^# basis:begin/,/^# basis:einde/p' "$root/scripts/verify-ahold-keten-live.sh"
    } | sha256sum | cut -c1-16
}
dump_database() { dc exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner' >"$1"; }
herstel_database() {
    dc exec -T db sh -c 'psql -X -q -v ON_ERROR_STOP=1 -o /dev/null -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <"$1"
}
documentenlijst() {
    dc exec -T api sh -c 'cd /data/documents && find . -type f | LC_ALL=C sort | xargs -r sha256sum' >"$1"
}
documenten_tar() { dc exec -T api tar -C /data/documents -cf - . >"$1"; }
herstel_documenten() {
    dc run --rm --no-deps -T api sh -c 'tar -x -C /data/documents &&
        cd /data/documents && find . -type f | LC_ALL=C sort | xargs -r sha256sum' <"$1" >"$2"
}
# Database (zonder de willekeurige \restrict-regels van pg_dump), bronbestanden en toetsinvoer.
vingerafdruk() {
    {
        sed '/^\\\(un\)\{0,1\}restrict /d' "$1" | sha256sum
        sha256sum <"$2"
        sha256sum <"$3"
    } | sha256sum | cut -c1-64
}
sluit_toegang() {
    unset EODHD_API_KEY
    CLAUDE_CODE_OAUTH_TOKEN=
    AIMM_AI_PROVIDER=
    export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
}
scratch=$(mktemp -d "$root/artifacts/.$verify_name-XXXXXX")

# Hetzelfde inclusieve venster als Evidence.snapshot_close / make_snapshot.
slotkoers_bruikbaar() {
    koers=$(date -u -d "$1" +%s 2>/dev/null) || return 1
    peil=$(date -u -d "$2" +%s) || return 1
    [ -n "$1" ] && [ "$koers" -le "$peil" ] && [ "$koers" -ge "$((peil - 7 * 86400))" ]
}

basis_bron=koud
if [ -n "$acceptatie" ]; then
    instellingen=$(basis_instellingen) || fail "kan de instellingen van de basisimport niet bepalen"
    sleutel=$(basis_sleutel "$instellingen")
    say "Instellingen van de basisimport: $(printf '%s' "$instellingen" | tr '\n' ' ')"
    opname=$momentopnamen/$sleutel
    if [ ! -f "$opname/gemaakt" ]; then
        reden="geen momentopname voor sleutel $sleutel"
    elif [ $(($(date +%s) - $(cat "$opname/gemaakt"))) -ge 604800 ]; then
        reden="momentopname $sleutel is ouder dan zeven dagen"
    elif printf '%s\n' "$selectie" | grep -qw marktaanvulling &&
        ! slotkoers_bruikbaar "$(cat "$opname/slotkoersdag" 2>/dev/null)" "$(date -u +%F)"; then
        reden="marktimport vereist een basis met een bruikbare slotkoers voor vandaag"
    else
        basis_bron=warm
        reden="momentopname $sleutel van $(date -u -d "@$(cat "$opname/gemaakt")" +%FT%TZ)"
    fi
    say "Basisimport $basis_bron: $reden"
fi

if [ "$basis_bron" = warm ]; then
    begin "Basisimport terugzetten uit momentopname $sleutel"
    sluit_toegang
    must herstel_database "$opname/database.sql"
    must herstel_documenten "$opname/documenten.tar" "$scratch/documenten.lijst"
    security_id=$(sed -n 's/^security_id=//p' "$opname/toetsinvoer")
    snapshot_id=$(sed -n 's/^snapshot_id=//p' "$opname/toetsinvoer")
    must dump_database "$scratch/database.sql"
    afdruk=$(vingerafdruk "$scratch/database.sql" "$scratch/documenten.lijst" "$opname/toetsinvoer")
    if [ "$afdruk" = "$(cat "$opname/vingerafdruk")" ]; then
        say "Basis-vingerafdruk $afdruk gelijk aan de koude opbouw ($(wc -l <"$scratch/documenten.lijst") bronbestanden)"
    else
        basis_bron=koud
        say "Basisimport koud: teruggezette database, bronbestanden of toetsinvoer wijken af van de koude opbouw"
        must dc down --volumes --remove-orphans
        must dc up -d --wait db
        open_toegang
    fi
    rm -f "$scratch/database.sql"
fi
if [ "$basis_bron" = koud ]; then
    basis
fi

if [ "$basis_bron" = koud ] && [ -n "$acceptatie" ]; then
    begin "Momentopname $sleutel bewaren"
    (umask 077 && mkdir -p "$momentopnamen") || fail "kan $momentopnamen niet maken"
    # Afgebroken opslag en verlopen opnamen van eerdere aanroepen opruimen.
    find "$momentopnamen" -mindepth 1 -maxdepth 1 -name '.*' -mmin +120 -exec rm -rf {} +
    for oud in "$momentopnamen"/*/gemaakt; do
        [ ! -f "$oud" ] || [ $(($(date +%s) - $(cat "$oud"))) -lt 604800 ] || rm -rf "$(dirname "$oud")"
    done
    nieuw=$(mktemp -d "$momentopnamen/.nieuw-$sleutel-XXXXXX") || fail "geen tijdelijke map in $momentopnamen"
    printf 'security_id=%s\nsnapshot_id=%s\n' "$security_id" "$snapshot_id" >"$nieuw/toetsinvoer"
    must dump_database "$nieuw/database.sql"
    must documentenlijst "$nieuw/documenten.lijst"
    must documenten_tar "$nieuw/documenten.tar"
    for geheim in "$eodhd_key" "$claude_token" "$(env_value AIMM_API_KEY)" "$(env_value POSTGRES_PASSWORD)" \
        "$(env_value AIMM_DB_APP_PASSWORD)" "$(env_value AIMM_DB_TEST_PASSWORD)"; do
        [ -z "$geheim" ] || ! grep -qaF -e "$geheim" "$nieuw"/* ||
            { rm -rf "$nieuw"; fail "momentopname bevat een geheim; niet bewaard"; }
    done
    vingerafdruk "$nieuw/database.sql" "$nieuw/documenten.lijst" "$nieuw/toetsinvoer" >"$nieuw/vingerafdruk"
    dc exec -T api python -c '
import sys
from datetime import UTC, datetime
from uuid import UUID
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application import use_cases
runtime = Runtime(load_settings())
try:
    now = datetime.now(UTC)
    security = UUID(sys.argv[1])
    with runtime.securities() as securities:
        effect = securities.get_security(security)
    listings = use_cases._source_listings(effect, now, strict=False)
    with runtime.evidence() as evidence:
        found = evidence.snapshot_close(listings.eodhd, now.date())
    if found is not None and found[1].close is not None:
        print(found[1].trade_date.isoformat())
finally:
    runtime.dispose()
' "$security_id" >"$nieuw/slotkoersdag" || fail "slotkoerscontrole van de basis mislukt"
    date +%s >"$nieuw/gemaakt"
    # Pas na het hernoemen bestaat de opname onder haar sleutel; een afgebroken opslag laat
    # alleen een .nieuw-map achter en de volgende aanroep bouwt koud op.
    if [ -d "$opname" ]; then
        mv -T "$opname" "$momentopnamen/.oud-$sleutel-$$" || fail "kan verlopen momentopname niet vervangen"
    fi
    mv -T "$nieuw" "$opname" || { rm -rf "$nieuw"; say "Een andere aanroep bewaarde $sleutel al"; }
    rm -rf "$momentopnamen/.oud-$sleutel-$$"
    say "Basis-vingerafdruk $(cat "$opname/vingerafdruk") van de koude opbouw ($(wc -l <"$opname/documenten.lijst") bronbestanden); momentopname $opname"
fi

begin "Leverancierstoegang sluiten en Evidence tellen"
sluit_toegang
if [ "$mode" = keep ]; then
    must dc up -d --wait --no-deps --force-recreate api web
else
    must dc up -d --wait --no-deps --force-recreate api
fi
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

if [ "$basis_bron" = warm ] && [ "$basis_documenten" = ja ]; then
    begin "Teruggezet brondocument openen"
    must dc exec -T api python -c '
import hashlib, json, os, sys, urllib.request
base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1] + "/documents"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
with urllib.request.urlopen(urllib.request.Request(base, headers=headers), timeout=60) as answer:
    document = json.load(answer)[0]
with urllib.request.urlopen(urllib.request.Request(base + "/" + document["id"], headers=headers),
                            timeout=60) as answer:
    inhoud = answer.read()
assert hashlib.sha256(inhoud).hexdigest() == document["sha256"], document
print("BRONDOCUMENT OPENT", document["id"], document.get("title"), len(inhoud), "bytes")
' "$security_id"
    expect "BRONDOCUMENT OPENT"
fi

aannames="$root/.ai/features/.archive/08-ahold-keten/ahold-aannames.json"
analyse_stdin() {
    # Log de opdracht en de uitvoer; het bestand gaat alleen naar stdin.
    input=$1
    shift
    dc exec -T api aimm analyse "$@" <"$input"
}
python_stdin() {
    # Zoals analyse_stdin: `must` zet stdin op /dev/null, dus het bestand opent binnen de opdracht.
    input=$1
    shift
    dc exec -T api python -c "$@" <"$input"
}
run_urls=
run_document() {
    db_sql "SELECT jsonb_build_object('invoer', resolved_input->'waarden', 'uitvoer', output)::text
            FROM analytics.runs WHERE id = '$1'"
    cp "$out" "$2"
}
rapport_pdf() {
        dc exec -T api python -c '
import os, sys, urllib.error, urllib.request
req = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1] +
    "/analyses/" + sys.argv[2] + "/rapport.pdf",
    headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
try:
    answer = urllib.request.urlopen(req, timeout=180)
except urllib.error.HTTPError as error:
    # De weigering staat in de body (paginanaam uit ReportError); zonder die regel blijft de oorzaak onbekend.
    print("RAPPORT GEWEIGERD HTTP", error.code, error.read().decode("utf-8", "replace")[:2000], file=sys.stderr)
    sys.exit(1)
with answer:
    assert answer.headers["Content-Type"] == "application/pdf"
    sys.stdout.buffer.write(answer.read())
' "$1" "$2" >"$3"
}
proefadvies() {
    dc exec -T api python -c "$(cat "$root/scripts/aanbeveling-proef.py")" "$@"
}

run_url() { run_urls="$run_urls$1: $origin/aandelen/$2#analyse/$3
"; }

stap_marktbegrippen() {
    begin "Vier marktbegrippen uit aangeleverde bronnotities op 28 november 2026"
    must dc exec -T api python -c "$(cat "$root/scripts/marktbegrippen-proef.py")" \
        "$security_id" "$(cat "$root/backend/tests/fixtures/market-observations.json")"
    expect "MARKTBEGRIPPEN GETOETST"
}

stap_marktaanvulling() {
    begin "Marktimport, snapshot op vandaag en Eerste analyse met vier marktbegrippen"
    CLAUDE_CODE_OAUTH_TOKEN=$claude_token
    AIMM_AI_PROVIDER=claude
    export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
    must dc up -d --wait --no-deps --force-recreate api
    must dc exec -T api python -c '
import os
from aimm.application.config import load_ai_settings
ai = load_ai_settings()
assert ai.provider == "claude" and ai.claude_token
assert "EODHD_API_KEY" not in os.environ
print("AI-LOGIN VOOR MARKTAANVULLING BESCHIKBAAR; EODHD AFGESLOTEN")
'
    must dc exec -T api python -c "$(cat "$root/scripts/marktaanvulling-proef.py")" "$security_id"
    expect "MARKTAANVULLING GETOETST"
    mkdir -p "$root/artifacts/acceptatie"
    cp "$out" "$root/artifacts/acceptatie/marktaanvulling-waarden.log"
    say "MARKTAANVULLING GETOETST: $origin/aandelen/$security_id#analyse"
}

stap_aannamesherzien() {
    begin "Ahold: eerste analyse en daarna de aannames laten herzien op hetzelfde snapshot (echt model)"
    CLAUDE_CODE_OAUTH_TOKEN=$claude_token
    AIMM_AI_PROVIDER=claude
    export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
    must dc up -d --wait --no-deps --force-recreate api
    must dc exec -T api python -c '
import json, os, sys, time, urllib.request

base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1]
def request(path, data=None):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, headers=headers,
        data=None if data is None else json.dumps(data).encode())
    with urllib.request.urlopen(req, timeout=180) as answer:
        return json.load(answer)

def wacht(start, naam):
    # Dezelfde opdracht en voortgang als in de browser; een beurt duurt doorgaans 10-20 minuten.
    einde = time.monotonic() + 3600
    while time.monotonic() < einde:
        opdracht = request("/eerste-analyse")["opdracht"]
        if opdracht["id"] == start["id"] and opdracht["status"] != "bezig":
            print(naam, opdracht["status"], opdracht["reden"], "run", opdracht["run_id"],
                  "model", opdracht["model"], flush=True)
            return opdracht
        time.sleep(15)
    sys.exit(naam + " duurde langer dan een uur")

def zone(run):
    return json.dumps(run["modelzone"], ensure_ascii=False, default=str)

assert not request("/analyses"), "Ahold heeft al een analyse"
eerste = wacht(request("/eerste-analyse", {"horizon": 5}), "EERSTE ANALYSE")
assert eerste["status"] == "gereed" and eerste["run_id"], eerste
# Herstelbeurten van de eerste analyse; een bewaarde tussenrun staat dan ook in de lijst.
herstel = [s for s in request("/eerste-analyse")["stappen"]
           if s["opdracht_id"] == eerste["id"] and s["soort"] == "bijstellen"]
print("EERSTE ANALYSE HERSTELBEURTEN", len(herstel), "analyses", len(request("/analyses")),
      flush=True)
# GET /analyses/{id} draagt de id in samenvatting.id.
vertrekpunt_id = eerste["run_id"]
vertrekpunt = request("/analyses/" + vertrekpunt_id)
assert vertrekpunt["samenvatting"]["id"] == vertrekpunt_id, vertrekpunt["samenvatting"]
print("VERTREKPUNT", vertrekpunt_id, "snapshot", vertrekpunt["snapshot_id"], flush=True)
print("MODELZONE OUD", zone(vertrekpunt), flush=True)

start = request("/eerste-analyse", {"horizon": 5, "vertrekpunt_id": vertrekpunt_id})
assert start["snapshot_id"] == vertrekpunt["snapshot_id"], "niet hetzelfde snapshot"
herzien = wacht(start, "HERZIENING")
assert herzien["status"] == "gereed", herzien
if herzien["reden"] == "Geen aanname gewijzigd":
    # De analyse die de opdracht als uitkomst meldt; een tussenrun van de eerste analyse
    # mag bestaan, maar het tabblad toont standaard het vertrekpunt.
    assert herzien["run_id"] == vertrekpunt_id, herzien
    analyses = [r["id"] for r in request("/analyses")]
    assert analyses[0] == vertrekpunt_id, analyses
    print("MODELZONE NIEUW", zone(vertrekpunt), "(geen nieuwe analyse)")
    print("UITKOMST Geen aanname gewijzigd; de getoonde analyse blijft", vertrekpunt_id)
else:
    nieuw_id = herzien["run_id"]
    nieuw = request("/analyses/" + nieuw_id)
    assert nieuw["samenvatting"]["id"] == nieuw_id, nieuw["samenvatting"]
    assert nieuw["ouder_id"] == vertrekpunt_id, nieuw["ouder_id"]
    print("MODELZONE NIEUW", zone(nieuw), flush=True)
    print("UITKOMST NIEUWE ANALYSE", nieuw_id, "herbeoordeling van", vertrekpunt_id,
          "met", len(nieuw["invoerverschillen"]), "gewijzigde aannames")
    for verschil in nieuw["invoerverschillen"]:
        oud, nieuwe = verschil["oud"] or {}, verschil["nieuw"] or {}
        print("WIJZIGING", verschil["pad"],
              "| oud", json.dumps(oud.get("waarde"), ensure_ascii=False, default=str),
              "| nieuw", json.dumps(nieuwe.get("waarde"), ensure_ascii=False, default=str),
              "| feit", nieuwe.get("reden") or "GEEN REDEN")
    print("NIEUWE-ANALYSE", nieuw_id)
print("AANNAMES HERZIEN GETOETST")
' "$security_id"
    expect "AANNAMES HERZIEN GETOETST"
    mkdir -p "$root/artifacts/acceptatie"
    cp "$out" "$root/artifacts/acceptatie/aannames-herzien.log"
    vertrekpunt=$(awk '/^VERTREKPUNT / {print $2}' "$out")
    run_url "Vertrekpunt" "$security_id" "$vertrekpunt"
    nieuw=$(awk '/^NIEUWE-ANALYSE / {print $2}' "$out")
    if [ -n "$nieuw" ]; then
        run_url "Herziene analyse" "$security_id" "$nieuw"
        say "AANNAMES HERZIEN: nieuwe analyse $origin/aandelen/$security_id#analyse/$nieuw"
    else
        say "AANNAMES HERZIEN: geen aanname gewijzigd $origin/aandelen/$security_id#analyse/$vertrekpunt"
    fi
}

stap_eersteanalyse() {
    if [ "$taak" = overige-nietkas-zonder-documentbewijs ]; then
        begin "Ahold: analyse met overige niet-kasposten uit het snapshot"
        must python_stdin "$aannames" '
import sys
from decimal import Context, Decimal, localcontext
from uuid import UUID

from aimm.analytics.runs import lees_document
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings

effect, snapshot_id = map(UUID, sys.argv[1:])
aannames = lees_document(sys.stdin.read())
for scenario in aannames["scenarios"]:
    for jaar in scenario["jaren"]:
        jaar.pop("overige_nietkas")
runtime = Runtime(load_settings())
try:
    run = use_cases.analyse_run(runtime.dossier, aannames, effect_id=effect,
                               snapshot_id=snapshot_id).run
    with runtime.dossier() as dossier:
        opgelost = dossier.analytics.toon(run.id).opgeloste_invoer
        company = dossier.securities.get_security(effect).company_id
        bron = dossier.evidence.snapshot(company, run.snapshot_id)
    assert all(b.source != "document" for v in bron.values for b in v.sources), bron.id
    overige = opgelost["basislijn"]["overige_nietkas"]
    waarden = opgelost["waarden"]
    assert abs(overige["mediaan"] - Decimal(".00287")) <= Decimal(".0001"), overige
    assert overige["bronjaren"] == [str(jaar) for jaar in range(2020, 2026)], overige
    omzet = waarden["opening"]["omzet"]
    with localcontext(Context(prec=34)):
        assert overige["waarde"] == overige["mediaan"] * omzet, overige
    assert all("Overige niet-kasposten" not in v["tekst"]
               for v in waarden["beslissende_lacunes"]), waarden["beslissende_lacunes"]
    print("AHOLD-RUN", run.id)
    print("overige_nietkas", overige["waarde"], "mediaan", overige["mediaan"] * 100,
          "%", "bronjaren", overige["bronjaren"], "opening.omzet", omzet)
finally:
    runtime.dispose()
' "$security_id" "$snapshot_id"
        run_url "Ahold met overige niet-kasposten uit de basislijn" \
            "$security_id" "$(awk '/^AHOLD-RUN / {print $2}' "$out")"
        return
    fi
    begin "Ahold met nieuwste snapshot en zonder analyse voor de eerste analyse"
    # Na de controles met afgesloten toegang krijgt alleen deze acceptatie-API de
    # bestaande Claude-configuratie terug. De eigenaar start de analyse via de browser.
    if [ -n "$acceptatie" ]; then
        CLAUDE_CODE_OAUTH_TOKEN=$claude_token
        AIMM_AI_PROVIDER=claude
        export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
        must dc up -d --wait --no-deps --force-recreate api
        must dc exec -T api python -c '
import os
from aimm.application.config import load_ai_settings
ai = load_ai_settings()
assert ai.provider == "claude" and ai.claude_token
assert "EODHD_API_KEY" not in os.environ
print("AI-LOGIN VOOR EERSTE ANALYSE BESCHIKBAAR; EODHD AFGESLOTEN")
'
    fi
    must call_api "$security_id" eersteanalyse
    expect "EERSTE ANALYSE KLAARGEZET"
    if [ "$taak" = rentevoeten-en-nettoschuld ]; then
        begin "Ahold: rentevoeten op het laatste boekjaar (AF-08)"
        must dc exec -T api python -c '
import sys
from uuid import UUID

from aimm.analytics.runs import basislijn
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.use_cases import snapshot_invoer

effect, snapshot_id = map(UUID, sys.argv[1:3])
runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        security = dossier.securities.get_security(effect)
        snapshot = dossier.evidence.snapshot(security.company_id, snapshot_id)
        basis = basislijn(snapshot_invoer(dossier, snapshot))
finally:
    runtime.dispose()
for veld in ("schuldrentevoet", "cashrentevoet"):
    item = basis[veld]
    assert "/ opening." not in item["regel"], item
    print("AHOLD", veld, "boekjaar", item["boekjaar"], item["regel"],
          item.get("waarde", item.get("reden")))
' "$security_id" "$snapshot_id"
    fi
    if [ "$taak" = 57-laatste-twaalf-maanden ] || [ "$taak" = ttm-zonder-periodestart ] || [ "$taak" = ttm-zonder-documentbewijs ]; then
        begin "Ahold: TTM-grondslag en kwartaalbeleggingen in het snapshot"
        must dc exec -T api python -c '
import sys
from decimal import Decimal
from uuid import UUID

from aimm.analytics.runs import basislijn
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.use_cases import snapshot_invoer
from aimm.evidence.normalization import TTM_CONCEPTS

effect, snapshot_id = map(UUID, sys.argv[1:3])
taak = sys.argv[3]
runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        security = dossier.securities.get_security(effect)
        snapshot = dossier.evidence.snapshot(security.company_id, snapshot_id)
        invoer = snapshot_invoer(dossier, snapshot)
        overige = basislijn(invoer)["overige_nietkas"]
    if taak == "57-laatste-twaalf-maanden":
        assert set(invoer.ttm_redenen) == set(TTM_CONCEPTS), invoer.ttm_redenen
    for begrip in TTM_CONCEPTS:
        reden = invoer.ttm_redenen.get(begrip)
        if reden is not None:
            assert "niet bewezen aansluitend" not in reden, reden
            print("BOEKJAAR 2025", begrip, reden)
        else:
            (waarde,) = [v for v in snapshot.values if v.concept == begrip and
                         v.on_date == snapshot.reference_date]
            print("TTM", waarde.sources[0].on_date, begrip, waarde.value)
    for begrip, bedrag in (("netto_omzet", 92352000000), ("bedrijfsresultaat_ifrs", 3542000000)):
        (waarde,) = [v for v in snapshot.values if v.concept == begrip and
                     v.period and v.period.label == "2025"]
        assert waarde.currency == "EUR" and abs(waarde.value - bedrag) <= Decimal(".005") * bedrag
        assert any(b.source == "esef" for b in waarde.sources), waarde
        print("ESEF 2025", begrip, waarde.value)
    (beleggingen,) = [v for v in snapshot.values if v.concept == "kortlopende_beleggingen"
                      and v.on_date == snapshot.reference_date]
    assert beleggingen.currency == "EUR"
    assert abs(beleggingen.value - 407000000) <= Decimal(".005") * 407000000
    assert "Balance_Sheet.quarterly.2026-09-30" in beleggingen.sources[0].source_path
    print("KWARTAALBELEGGINGEN", beleggingen.value, beleggingen.sources[0].source_path)
    if "mediaan" in overige:
        print("overige_nietkas", overige["waarde"], "mediaan", overige["mediaan"],
              "bronjaren", overige["bronjaren"])
    else:
        print("overige_nietkas open", overige["reden"])
finally:
    runtime.dispose()
' "$security_id" "$snapshot_id" "$taak"
        dc exec -T api python -c '
import sys
from aimm.analytics.runs import json_tekst, lees_document
data = lees_document(sys.stdin.read())
data["opening"].pop("omzet")
print(json_tekst(data))
' <"$aannames" >"$scratch/ttm-aannames.json"
        aannames="$scratch/ttm-aannames.json"
    fi
    if [ -n "$acceptatie" ]; then
        # Bekende afgeronde duren van een ander aandeel, drie per soort, voor de schatting
        # 'Analyse ~uu:mm · advies ~uu:mm'. Het demo-aandeel krijgt een echte run op een kopie
        # van het basissnapshot; de adviesmetingen horen bij die run, met alle sleutels actief.
        must dc exec -T api aimm seed
        must python_stdin "$aannames" '
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from aimm.analytics.runs import lees_document
from aimm.application import use_cases
from aimm.application.aanbeveling_contracts import Aanbevelingsopdracht
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.eerste_analyse_contracts import EersteAnalyseStap
from aimm.application.eerste_analyse_voortgang import METINGEN, medianen
from aimm.evidence.adapters.postgres import PostgresEvidenceStore
from aimm.securities.contracts import FictitiousSecuritySeed

settings = load_settings()
runtime = Runtime(settings)
ahold, basis = UUID(sys.argv[1]), UUID(sys.argv[2])
aannames = lees_document(sys.stdin.read())
demo = use_cases.seed_demo_security(runtime.securities)
with runtime.dossier() as dossier:
    bron = dossier.evidence.snapshot(dossier.securities.get_security(ahold).company_id, basis)
    assert dossier.analytics.voor_effect(ahold) == (), "Ahold heeft al een analyse"
# Proefdata via de opslagroute van Evidence, zoals de integratietests: een eigen UUID en
# de onderneming van het demo-aandeel; alle sleutels blijven actief.
engine = create_engine(settings.database_url)
try:
    with Session(engine) as session, session.begin():
        kopie = PostgresEvidenceStore(session).add_snapshot(replace(
            bron, id=uuid4(), company_id=demo.company_id,
            completeness=replace(bron.completeness, company_id=demo.company_id))).snapshot
    run = use_cases.analyse_run(runtime.dossier, aannames, effect_id=demo.id,
                                snapshot_id=kopie.id).run
    nu = datetime.now(UTC)
    duren = {"aannames": (8, 10, 12), "controle": (0.33, 0.5, 0.67), "bijstellen": (4, 5, 6)}
    with runtime.dossier() as dossier:
        for i in range(3):
            opdracht, begin = uuid4(), nu - timedelta(days=1, hours=-i)
            for nummer, (soort, minuten) in enumerate(duren.items(), 1):
                einde = begin + timedelta(minutes=minuten[i])
                dossier.eerste_analyses.bewaar_stap(EersteAnalyseStap(
                    opdracht, nummer, demo.id, soort, 1, begin, einde, "klaar"))
                begin = einde
    # Drie adviesopdrachten na elkaar op dezelfde run, zoals Opnieuw opstellen: elke afgeronde
    # opdracht blijft een meting. Mislukt met een eigen reden: er is geen advies geschreven.
    for adviesduur in (3, 4, 5):
        with runtime.dossier() as dossier:
            advies = Aanbevelingsopdracht(
                run.id, uuid4(), datetime.now(UTC) - timedelta(minutes=adviesduur),
                "bezig", None, "claude")
            dossier.opdrachten.start(advies)
            dossier.opdrachten.bewaar(replace(
                advies, status="mislukt", reden="Proefmeting voor de voortgang (spec 35)."))
    with Session(engine) as session:
        eigenaars = session.execute(text(
            "SELECT DISTINCT r.security_id FROM application.adviesmetingen m "
            "JOIN analytics.runs r ON r.id = m.run_id")).scalars().all()
    if sys.argv[3] == "53-normen-per-analyse":
        with runtime.securities() as securities:
            tweede = securities.ensure_fictitious_security(FictitiousSecuritySeed(
                "53-normen-per-analyse", "AIMM Normenproef", "AIMM Normenproef",
                "NORMENPROEF", "DEMO", "EUR"))
        with Session(engine) as session, session.begin():
            PostgresEvidenceStore(session).add_snapshot(replace(
                bron, id=uuid4(), company_id=tweede.company_id,
                completeness=replace(bron.completeness, company_id=tweede.company_id)))
        print("TWEEDE DOSSIER", tweede.id)
finally:
    engine.dispose()
assert eigenaars == [demo.id], eigenaars
with runtime.dossier() as dossier:
    mediaan = medianen(dossier.eerste_analyses.duren(METINGEN))
    assert dossier.analytics.voor_effect(ahold) == (), "Ahold heeft al een analyse"
    assert dossier.analytics.voor_effect(demo.id)[0].id == run.id
seconden = {k: round(v.total_seconds()) for k, v in mediaan.items()}
assert seconden == {"aannames": 600, "controle": 30, "bijstellen": 300, "advies": 240}, seconden
print("ADVIESMETINGEN BIJ DEMO-RUN", run.id, "van", demo.id)
print("AHOLD ZONDER ANALYSE", ahold)
print("GEMETEN DUREN KLAARGEZET", seconden)
' "$security_id" "$snapshot_id" "$taak"
        expect "ADVIESMETINGEN BIJ DEMO-RUN"
        expect "AHOLD ZONDER ANALYSE"
        expect "GEMETEN DUREN KLAARGEZET"
        if [ "$taak" = 53-normen-per-analyse ]; then
            tweede=$(awk '/^TWEEDE DOSSIER/ {print $3}' "$out")
            must call_api "$tweede" eersteanalyse
            expect "EERSTE ANALYSE KLAARGEZET"
            say "TWEEDE DOSSIER MET SNAPSHOT ZONDER ANALYSE: $origin/aandelen/$tweede#analyse"
        fi
    fi
    # De marktbegrippenstap heeft het nieuwe snapshot al gemaakt; de eigenaar start de analyse.
    say "EERSTE ANALYSE KLAARGEZET: $origin/aandelen/$security_id#analyse"
}

stap_kasbrug() {
    begin "Kasbrug: v7 op broncontrole 2025, opslag, herhaling en PDF-tekst"
    cat >"$scratch/kasbrug.py" <<'PYKAS'
import copy, json, sys
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import UUID
from aimm.analytics.api import CALCULATION_VERSION
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.rapport import rapport_pdf
from aimm.application.rapport_schema import Rapportinvoer, schema8
from aimm.report import render
from aimm.analytics.runs import lees_document
from aimm.evidence.contracts import ObservationInput

D = Decimal
runtime = Runtime(load_settings())
effect, oud_id = map(UUID, sys.argv[1:3])
nu = lambda: datetime.now(UTC)
aannames = lees_document(Path(sys.argv[3]).read_text())
basis = next(s for s in aannames["scenarios"] if s["rol"] == "basis")
for jaar in basis["jaren"]:
    jaar["ebitmarge"] = {"waarde": "0.034", "reden":
        "Ahold Q3 2026 Interim Report, Outlook en Subsequent events: toets "
        "vier jaar aanhoudende prijsinvesteringen en cybernasleep."}
with runtime.dossier() as dossier:
    security = dossier.securities.get_security(effect)
    oud = dossier.evidence.snapshot(security.company_id, oud_id)
    docs = dossier.evidence.documents(effect)
doc = next(d for d in docs if d.sha256 == "175a4dce4ebf29a5ad50467077cfa7bab53be47db1d31c6e36f431d93959abbd")
bron = "Ahold Q4 2025 p. 17; jaarverslag 2025 Note 28 en broncontrole canonical §3: "        "bruto kascapex zonder leaseactivering; Interest paid exclusief gecombineerde leases; "        "beide betalingen buiten CFO."
for jaar, posten in (("2025", (261000000, 2564000000, 1944000000)),
                     ("2024", (230000000, 2299000000, 1743000000))):
    for begrip, getal in zip(("betaalde_rente_buiten_cfo", "capex_totaal", "leasebetalingen"), posten):
        def rij():
            overzicht = use_cases.confirmation(runtime.securities, runtime.evidence, effect,
                                               nu()).overview
            return next(r for r in overzicht.rows if r.concept == begrip
                        and r.period is not None and r.period.label == jaar)
        def leg_vast(corrects=None):
            return use_cases.record_observation(runtime.securities, runtime.evidence, effect,
                ObservationInput(begrip, jaar, str(getal), "EUR", doc.id, 17, bron,
                                 corrects=corrects), nu(),
                marktbegrip_lock=runtime.marktbegrip_lock)
        wijze = "automatisch"
        if begrip == "betaalde_rente_buiten_cfo":
            r = rij()
            assert r.status == "leidend" and r.usable, r
        else:
            # Besluit D2: de documentwaarde telt boven EODHD; wijkt ESEF af, dan vervangt een
            # correctie de ESEF-waarde, zodat de broncontrole telt.
            leg_vast()
            r = rij()
            if r.status == "conflict" and r.values[0].value.source == "esef":
                leg_vast("esef")
                wijze = "correctie esef"
                r = rij()
            assert r.usable and (r.status != "conflict" or r.values[0].value.source == "document"), r
        print("BRONVOLGORDE", jaar, begrip, r.status, wijze)
snapshot = use_cases.make_snapshot(runtime.securities, runtime.evidence, effect,
                                    oud.reference_date, nu()).snapshot
for jaar, verwacht in (("2025", D(261000000)), ("2024", D(230000000))):
    rente = next(v for v in snapshot.values if v.concept == "betaalde_rente_buiten_cfo"
                 and v.period is not None and v.period.label == jaar)
    assert rente.value == verwacht and rente.sources, rente
    assert all(b.source_path.strip() and b.value == verwacht for b in rente.sources), rente
    print("SNAPSHOT LENINGRENTE", jaar, rente.value, rente.sources)
# Het model gebruikt de FY-basislijn voor leaseaflossing en overige niet-kasposten.
for scenario in aannames["scenarios"]:
    for jaar in scenario["jaren"]:
        jaar.pop("kasbasis", None)
        jaar.pop("leaseaflossingsratio", None)
        jaar.pop("overige_nietkas", None)
aannames["historische_kasbasis"] = {"waarde": {
    jaar: {"leasebetalingen_buiten_cfo": True, "vindplaats": bron} for jaar in ("2024", "2025")
}, "reden": bron}
verklaring = ("De modelkasstroom wijkt af door de margeaanname van 3,4% en de aannames in het "
              "Basispad; kascapex, betaalde leningrente en leases volgen de broncontrole over 2025.")
assert len(verklaring) == 163
aannames["kasbrugafwijking"] = {"waarde": True, "reden": verklaring}
run = use_cases.analyse_run(runtime.dossier, aannames, effect_id=effect,
                           snapshot_id=snapshot.id).run
assert run.calculation_version == CALCULATION_VERSION
toets = run.uitvoer["kasbrugtoets"]
assert toets["gerealiseerd"]["status"] == "bruikbaar", toets
assert toets["gerealiseerd"]["waarde"] == 2220000000, toets
assert len(toets["rijen"]) == 6 and toets["rijen"][-1]["naam"] == "Leaseaflossing", toets
assert len(toets["scenario_op_h"]) == 4, toets
assert abs(sum(r["verschil"] for r in toets["rijen"]) - toets["verschil"]) <= max(
    D("1e-9"), abs(toets["verschil"]) * D("1e-8")), toets
with runtime.dossier() as dossier:
    bewaard = dossier.analytics.toon(run.id)
    assert bewaard == run
    assert dossier.analytics.herhaal(run.id) == ()
    assert dossier.evidence.snapshot(security.company_id, oud_id) == oud
Path("/tmp/kasbrug.pdf").write_bytes(rapport_pdf(runtime.dossier, effect, run.id))
# Ontbrekende historische onderbouwing verbergt geen scenariopunten op H. Een expliciet lege
# kasbasis blijft staan; weggelaten zou AIMM haar uit het snapshot vullen (spec 34).
onbewezen = copy.deepcopy(aannames)
onbewezen["historische_kasbasis"] = {}
zonder = use_cases.analyse_run(runtime.dossier, onbewezen, effect_id=effect,
                             snapshot_id=snapshot.id).run
assert not zonder.uitvoer["kasbrugtoets"]["rijen"]
assert len(zonder.uitvoer["kasbrugtoets"]["scenario_op_h"]) == 4
Path("/tmp/kasbrug-onbewezen.pdf").write_bytes(rapport_pdf(runtime.dossier, effect, zonder.id))
# V6-rapportproef op een kopie in geheugen, zonder een opgeslagen run te veranderen.
v6 = replace(run, calculation_version=6)
Path("/tmp/kasbrug-v6.pdf").write_bytes(render(schema8(
    Rapportinvoer(security, v6, snapshot, None, {}, {}))))
Path("/tmp/kasbrug.json").write_text(json.dumps(toets, default=str))
print("KASBRUG", run.id, "2025", toets["gerealiseerd"]["waarde"], "Basis J1", toets["basis_j1"],
      toets["status"], toets["duiding"], "0 verschillen")
runtime.dispose()
PYKAS
    must dc cp "$aannames" api:/tmp/kasbrug-aannames.json
    must dc exec -T api python -c "$(cat "$scratch/kasbrug.py")" "$security_id" "$snapshot_id" /tmp/kasbrug-aannames.json
    kasbrug_run=$(awk '/^KASBRUG / {print $2}' "$out")
    run_url "Kasbrug 2025 tegenover Basis J1 (klik Rapport maken)" "$security_id" "$kasbrug_run"
    must dc exec -T api pdftotext -raw /tmp/kasbrug.pdf /tmp/kasbrug.txt
    must dc exec -T api pdftotext -raw /tmp/kasbrug-onbewezen.pdf /tmp/kasbrug-onbewezen.txt
    must dc exec -T api pdftotext -raw /tmp/kasbrug-v6.pdf /tmp/kasbrug-v6.txt
    must dc exec -T api python -c '
import json
from decimal import Decimal
from pathlib import Path
assert "niet in deze versie" in Path("/tmp/kasbrug-v6.txt").read_text().split("\f")[3]
p = Path("/tmp/kasbrug.txt").read_text().split("\f")
t = json.loads(Path("/tmp/kasbrug.json").read_text(), parse_float=Decimal)
for pagina in (p[1], p[3]):
    assert t["definitie"] in pagina, pagina
assert "Kasbrugtoets" in p[3] and t["duiding"] in p[3]
for rij in t["rijen"]:
    assert rij["naam"] in p[3], rij
# P. 2 en p. 4 tonen de opgeslagen waarden op hun eigen expliciete schaal.
for pagina, bedragen in ((p[1], [t["gerealiseerd"]["waarde"], *[r["waarde"] for r in t["scenario_op_h"]]]),
                         (p[3], [t["basis_j1"], t["verschil"], t["gerealiseerd"]["waarde"]])):
    deler = Decimal("1e9") if "mrd EUR" in pagina else Decimal("1e6") if "mln EUR" in pagina else Decimal(1)
    for bedrag in bedragen:
        tekst = f"{Decimal(bedrag) / deler:.1f}".replace(".", ",")
        assert tekst in pagina, (tekst, pagina)
onbewezen = Path("/tmp/kasbrug-onbewezen.txt").read_text().split("\f")
assert "kasbasis op H is onbewezen of ongelijk" not in " ".join(onbewezen[1].split())
assert "Vrije kasstroom" in onbewezen[1]
assert " ".join(t["redenen"]).strip() in " ".join(p[3].split()), p[3]
print("PDF MARGEVARIANT 3,4%: volledige reden", len(" ".join(t["redenen"])), "tekens")
assert t["definitie"] in onbewezen[1]
print("PDF KASBRUG p. 2 en p. 4: definitie, bedragen en status bewezen")'
    # De bestaande kasblokkenproef toetst ook deze v7-run, inclusief de volledige kasbuffer.
    r2_run=$kasbrug_run
    dc exec -T api cat /tmp/kasbrug.txt >"$scratch/r2-rapport.txt"
    stap_kasblokken
}

stap_actualiteit() {
    begin "Documentactualiteit: vaste voorgangers en zoeken op 28 november 2026"
    # Eerste analyse kan de API voor de browser met Claude laten draaien. Sluit de toegang
    # daarom af in de processen van de proef die zonder leveranciers werken.
    actualiteit_zonder_toegang() {
        dc exec -T api env -u CLAUDE_CODE_OAUTH_TOKEN -u AIMM_AI_PROVIDER -u EODHD_API_KEY \
            python - "$security_id" <"$scratch/$1"
    }
    cat >"$scratch/actualiteit-voorgangers.py" <<'PYTHON'
import os, sys
from datetime import UTC, date, datetime
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.contracts import ReportCandidate, ReportFinding

assert not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
assert "EODHD_API_KEY" not in os.environ
security_id = UUID(sys.argv[1])
p = date(2026, 11, 28)
now = lambda: datetime.now(UTC)

class VasteVoorgangers:
    source = "claude"
    urls = {
        "2025-Q1": "https://media.aholddelhaize.com/media/32fj3pya/interim-report-q1-2025.pdf",
        "2025-Q2": "https://media.aholddelhaize.com/media/lkjlmu5v/interim-report-q2-2025.pdf",
        "2025-Q3": "https://media.aholddelhaize.com/media/szrclaso/interim-report-q3-2025.pdf",
    }

    def find(self, request):
        assert self.urls.keys() <= {period.label for period in request.periods}
        return ReportFinding(None, None, tuple(
            ReportCandidate(url, label, "kwartaalbericht", label) for label, url in self.urls.items()))

runtime = Runtime(load_settings(), finder=VasteVoorgangers())
with runtime.securities() as securities:
    security = securities.get_security(security_id)
with runtime.evidence() as evidence:
    assert not any(d for d in evidence.documents(security_id) if "2026" in d.filename)
    before = evidence.document_actualiteit(security_id, p)
    assert before.status == "onbekend", before

start = use_cases.start_report_search(runtime.securities, runtime.evidence, security_id,
                                     "claude", now(), reference_date=p)
print("VOORGANGERS GEVRAAGD", p, [period.label for period in start.periods], flush=True)
seed = use_cases.run_report_search(runtime.securities, runtime.evidence,
    runtime.document_storage, runtime.document_file_lock, runtime.web_source,
    (VasteVoorgangers(),), security_id, start.id, now)
assert seed.search is not None and seed.search.status == "gereed", seed
assert all(c.document_id for c in seed.search.candidates), seed.search
assert {(c.period, c.url) for c in seed.search.candidates} == VasteVoorgangers.urls.items(), seed.search
with runtime.evidence() as evidence:
    perioden = evidence.document_periods(security_id)
    for kandidaat in seed.search.candidates:
        assert kandidaat.period in {period.label for period in perioden[kandidaat.document_id]}, kandidaat
        print("VOORGANGER GEKOPPELD", kandidaat.period, kandidaat.document_id, flush=True)
    stale = evidence.document_actualiteit(security_id, p)
print("VOOR ZOEKEN", stale, flush=True)
required = {"2026-Q1", "2026-Q2", "2026-Q3"}
assert stale.status == "verouderd" and required <= set(stale.missing), stale
runtime.dispose()
PYTHON
    must actualiteit_zonder_toegang actualiteit-voorgangers.py

    cat >"$scratch/actualiteit-zoeken.py" <<'PYTHON'
import os, sys
from datetime import UTC, date, datetime
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings, load_ai_settings
from aimm.evidence.adapters.claude import ClaudeReportFinder

assert "EODHD_API_KEY" not in os.environ
security_id = UUID(sys.argv[1])
now = lambda: datetime.now(UTC)
runtime = Runtime(load_settings())
with runtime.securities() as securities:
    security = securities.get_security(security_id)
with runtime.evidence() as evidence:
    stale = evidence.document_actualiteit(security_id, date(2026, 11, 28))
start = use_cases.start_report_search(runtime.securities, runtime.evidence, security_id,
                                     "claude", now(), date(2026, 11, 28))
ai = load_ai_settings()
finder = ClaudeReportFinder(os.environ["CLAUDE_CODE_OAUTH_TOKEN"], ai.claude_model)
# Alleen deze beurt heeft de AI-zoekpoort; de API houdt haar gesloten omgeving.
done = use_cases.run_report_search(runtime.securities, runtime.evidence,
    runtime.document_storage, runtime.document_file_lock, runtime.web_source,
    (finder,), security_id, start.id, now)
assert done.search is not None and done.search.status == "gereed", done
for label in stale.missing:
    candidates = [c for c in done.search.candidates if c.period == label]
    assert any(c.outcome == "toegevoegd" and c.document_id for c in candidates), (label, candidates)
runtime.dispose()
PYTHON
    # Alleen deze live zoekbeurt gebruikt Claude. De subshell beperkt de export tot die beurt.
    (
        CLAUDE_CODE_OAUTH_TOKEN=$claude_token
        export CLAUDE_CODE_OAUTH_TOKEN
        actualiteit_zoeken() {
            dc exec -T -e CLAUDE_CODE_OAUTH_TOKEN api env -u EODHD_API_KEY \
                python - "$security_id" <"$scratch/actualiteit-zoeken.py"
        }
        must actualiteit_zoeken
    ) || return "$?"

    cat >"$scratch/actualiteit-controle.py" <<'PYTHON'
import os, sys
from datetime import UTC, date, datetime
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings

assert not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
assert "EODHD_API_KEY" not in os.environ
security_id = UUID(sys.argv[1])
p = date(2026, 11, 28)
now = lambda: datetime.now(UTC)
runtime = Runtime(load_settings())
with runtime.securities() as securities:
    security = securities.get_security(security_id)
with runtime.evidence() as evidence:
    search = evidence.report_search(security_id)
assert search is not None and search.status == "gereed", search
required = {"2026-Q1", "2026-Q2", "2026-Q3"}
added = [c for c in search.candidates if c.outcome == "toegevoegd"]
asked = {period.label for period in search.periods}
assert all(c.period in asked and c.document_id for c in added), (
    "Toegevoegd zonder gevraagde periode of document", added)
for candidate in added:
    print("TOEGEVOEGD", candidate.period, candidate.url, candidate.document_id, flush=True)
for label in sorted(required):
    candidates = [c for c in search.candidates if c.period == label]
    assert any(c.outcome == "toegevoegd" and c.document_id for c in candidates), (label, candidates)
for candidate in search.candidates:
    if candidate.outcome != "toegevoegd":
        continue
    extraction = use_cases.start_extraction(runtime.evidence, security_id, candidate.document_id, now())
    result = use_cases.run_extraction(runtime.evidence, runtime.document_reader,
        security_id, candidate.document_id, extraction.run_id, now)
    assert result is not None and result.status == "gereed", result
    with runtime.evidence() as evidence:
        document = next(d for d in evidence.documents(security_id) if d.id == candidate.document_id)
        print("DOCUMENTTEKST", document.filename,
              evidence.passage(security_id, document.id, 1).text[:1800], flush=True)
with runtime.evidence() as evidence:
    current = evidence.document_actualiteit(security_id, p)
    assert current.status == "actueel" and current.period.label == "2026-Q3", current
print("NA ZOEKEN", current, flush=True)
runtime.dispose()
PYTHON
    must actualiteit_zonder_toegang actualiteit-controle.py
}

aanbeveling_live() {
    "$@" api python -c "$(cat "$root/scripts/aanbeveling-live-proef.py")" \
        "$security_id" "$snapshot_id" <"$aannames"
}

controleer_aanbeveling() {
    cp "$out" "$scratch/aanbeveling-advies.txt"
    aanbeveling_run=$(awk '/^AANBEVELINGSRUN / {print $2}' "$out")
    [ -n "$aanbeveling_run" ] || fail "geen geslaagde aanbevelingsrun"
    dc exec -T api python -c '
import sys
from uuid import UUID
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.rapport import rapport_pdf
runtime = Runtime(load_settings())
try:
    sys.stdout.buffer.write(rapport_pdf(runtime.dossier, UUID(sys.argv[1]), UUID(sys.argv[2])))
finally:
    runtime.dispose()
' "$security_id" "$aanbeveling_run" >"$scratch/aanbeveling.pdf" || fail "PDF faalde"
    dc exec -T api pdftotext -f 1 -l 1 - - <"$scratch/aanbeveling.pdf" >"$scratch/aanbeveling-p1.txt"
    python3 - "$scratch/aanbeveling-p1.txt" "$scratch/aanbeveling-advies.txt" <<'PYADVIES'
import sys
text = " ".join(open(sys.argv[1]).read().split())
assert "ADVIES · O" in text, text
for kop in ("KWALITEIT", "KANS", "RISICO", "VOLGMOMENT"):
    assert kop in text.upper(), (kop, text)
oordelen = {}
for line in open(sys.argv[2]):
    if line.startswith("OORDEEL "):
        _, veld, inhoud = line.strip().split(" ", 2)
        oordelen[veld] = inhoud.split(": ", 1)[0]
for veld in ("kwaliteitsoordeel", "kans", "risico"):
    assert oordelen[veld] in text, (veld, oordelen[veld], text)
print("PDF p. 1: ADVIES · O en drie opgeslagen onderbouwingskoppen")
PYADVIES
}

stap_aanbeveling() {
    begin "Aanbevelingsopdracht met Claude: actuele Ahold-run op 28 november 2026"
    if [ "$taak" = aanbeveling-op-doel ]; then
        # De adviesrun krijgt de historische kasbasis, zodat de kasconversie rekent.
        dc exec -T api python -c '
from aimm.analytics.runs import json_tekst, lees_document
import sys
aannames = lees_document(sys.stdin.read())
bron = "Ahold Q4 2025 p. 17; jaarverslag 2025 Note 28: leasebetalingen buiten CFO."
aannames["historische_kasbasis"] = {"waarde": {
    jaar: {"leasebetalingen_buiten_cfo": True, "vindplaats": bron} for jaar in ("2024", "2025")
}, "reden": bron}
print(json_tekst(aannames))
' <"$aannames" >"$scratch/kwaliteit-aannames.json" || fail "aannames met kasbasis faalden"
        aannames="$scratch/kwaliteit-aannames.json"
    fi
    # Alleen de worker krijgt het token; geen EODHD-toegang.
    (
        CLAUDE_CODE_OAUTH_TOKEN=$claude_token
        export CLAUDE_CODE_OAUTH_TOKEN
        must aanbeveling_live dc exec -T -e CLAUDE_CODE_OAUTH_TOKEN -e AIMM_AI_PROVIDER=claude
    ) || return "$?"
    controleer_aanbeveling
    if [ "$taak" = aanbeveling-op-doel ]; then
        begin "Ahold: kwaliteitsmaatstaven in de historie van de run met het gerede advies"
        must dc exec -T api python -c '
import sys
from uuid import UUID

from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings

runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(sys.argv[1]))
        status = dossier.opdrachten.laatste(run.id)
finally:
    runtime.dispose()
assert status is not None and status.status == "gereed", status
assert "historische_kasbasis" in run.opgeloste_invoer["aanvullend"], run.id
historie = run.uitvoer["historie"]
for jaar in historie["boekjaren"]:
    m = jaar["maatstaven"]
    for veld in ("kasconversie", "fcf_per_aandeel"):
        assert m[veld]["status"] in ("bruikbaar", "niet van toepassing"), (jaar["jaar"], m[veld])
    print("JAAR", jaar["jaar"], "kasconversie", m["kasconversie"]["waarde"],
          m["kasconversie"]["redenen"], "FCF/aandeel", m["fcf_per_aandeel"]["waarde"])
roic, cyclus = historie["rendement_op_kapitaal"], historie["cyclus"]
assert roic["status"] in ("bruikbaar", "niet van toepassing"), roic
assert cyclus["status"] == "bruikbaar" and cyclus["boekjaren"] >= 3, cyclus
print("ROIC", roic["waarde"], roic["redenen"])
print("CYCLUS", cyclus["boekjaren"], cyclus["ebitmarge"], cyclus["jaren_omzetdaling"],
      cyclus["grootste_omzetdaling"])
print("KWALITEIT EN ADVIES GEREED OP RUN", run.id)
' "$aanbeveling_run"
        expect "KWALITEIT EN ADVIES GEREED OP RUN"
    fi
    # De API blijft zonder AI-login: een handmatige herpoging bereidt de faalproef.
    run_url "Aanbevelingsopdracht (Rapport; Opnieuw opstellen voor de faalproef)" "$security_id" "$aanbeveling_run"
}

stap_codexadvies() {
    begin "Aanbevelingsopdracht met Codex: actuele Ahold-run op 28 november 2026"
    (
        AIMM_CODEX_VOLUME=aimm-codex
        AIMM_CODEX_EXTERNAL=true
        export AIMM_CODEX_VOLUME AIMM_CODEX_EXTERNAL
        docker volume inspect "$AIMM_CODEX_VOLUME" >/dev/null 2>&1 ||
            fail "Het volume $AIMM_CODEX_VOLUME ontbreekt; maak eerst de login met sh scripts/verify-documentcijfers-live.sh --login."
        run dc run --rm --no-deps -T api env -i PATH=/usr/local/bin:/usr/bin:/bin \
            HOME=/data/codex CODEX_HOME=/data/codex codex login status ||
            fail "Codex-login ongeldig: codex login status exit $rc"
        grep -qF 'Logged in using ChatGPT' "$out" ||
            fail "Codex-login ongeldig: verwacht 'Logged in using ChatGPT'"
        must aanbeveling_live dc run --rm --no-deps -T -e AIMM_AI_PROVIDER=codex
    ) || return "$?"
    controleer_aanbeveling
    run_url "Aanbevelingsopdracht met Codex (Analyse)" "$security_id" "$aanbeveling_run"
}

stap_documententaak() {
    begin "Documenten per periode: één overgeslagen kandidaat op 28 november 2026, daarna zonder dat adres"
    cat >"$scratch/documententaak.py" <<'PYTHON'
import json, os, sys, urllib.request
from datetime import UTC, date, datetime
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.contracts import ReportCandidate, ReportFinding

assert not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
assert "EODHD_API_KEY" not in os.environ
security_id = UUID(sys.argv[1])
now = lambda: datetime.now(UTC)
asked = []

def request(path):
    req = urllib.request.Request(f"http://127.0.0.1:8000/api/v1/securities/{security_id}{path}",
        headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as answer:
        return json.load(answer)

# Per boekjaar het eerste begrip uit `open_requirements` zonder documentwaarde: Bevestiging geeft
# precies die regels een wacht (spec 37).
waiting = {}
for row in request("/confirmation")["rows"]:
    if row["wait"] is not None and (row["period_label"] or "").isdigit():
        waiting.setdefault(row["period_label"], row["concept"])

class VasteVinder:
    source = "claude"
    def find(self, request):
        asked.extend(request.periods)
        period = next(p for p in request.periods if p.kind == "boekjaar" and p.label in waiting)
        url = f"http://example.invalid/{period.label}.pdf"
        return ReportFinding(None, None, (ReportCandidate(url, period.label, "jaarverslag", period.label),))

runtime = Runtime(load_settings(), finder=VasteVinder())
start = use_cases.start_report_search(runtime.securities, runtime.evidence, security_id,
                                     "claude", now(), date(2026, 11, 28))
if not any(p.kind == "boekjaar" and p.label in waiting for p in start.periods):
    sys.exit("geen vereiste rij zonder documentwaarde")
done = use_cases.run_report_search(runtime.securities, runtime.evidence,
    runtime.document_storage, runtime.document_file_lock, runtime.web_source,
    (VasteVinder(),), security_id, start.id, now)
label = next(p.label for p in asked if p.kind == "boekjaar" and p.label in waiting)
first_url = f"http://example.invalid/{label}.pdf"
# De eerste zoekrun is afgerond met precies de overgeslagen kandidaat.
assert done.search is not None and done.search.status == "gereed", done.search
assert [(c.url, c.period, c.outcome, c.reason) for c in done.search.candidates] == [
    (first_url, label, "overgeslagen", "geen https-adres")], done.search.candidates
excluded = []

class TweedeVinder:
    """Opnieuw zoeken: het overgeslagen adres van de vorige zoekrun is uitgesloten."""
    source = "claude"
    def find(self, request):
        excluded.append(request.excluded_urls)
        assert request.excluded_urls == (first_url,), request.excluded_urls
        return ReportFinding(None, None, ())

again = use_cases.start_report_search(runtime.securities, runtime.evidence, security_id,
                                     "claude", now(), date(2026, 11, 28))
assert again.status == "bezig", again
use_cases.run_report_search(runtime.securities, runtime.evidence,
    runtime.document_storage, runtime.document_file_lock, runtime.web_source,
    (TweedeVinder(),), security_id, again.id, now)
runtime.dispose()
assert excluded == [(first_url,)], excluded

search = request("/report-searches/latest")
assert search["id"] == str(again.id) and search["status"] == "gereed", search
assert search["candidates"] == [], search["candidates"]
documents = request("/documents")
assert not any(p["label"] == label for d in documents for p in d["periods"]), documents
open_list = request("/report-searches/open-periods")
open_periods = {p["label"]: p for p in open_list}
candidate = open_periods[label]["candidate"]
assert (candidate["url"], candidate["outcome"], candidate["reason"]) == (
    first_url, "overgeslagen", "geen https-adres"), candidate
actualiteit = request("/report-searches/actualiteit")
assert actualiteit["status"] in ("actueel", "verouderd", "onbekend"), actualiteit
# De jaren van het raster zoals Documenten ze kiest: de laatste vijf met een gevraagde of gedekte periode.
years = {int(p["label"][:4]) for d in documents if d["withdrawn_at"] is None for p in d["periods"]}
years |= {int(p["label"][:4]) for p in open_list if p["label"][:4].isdigit()}
# Elk Q4-bericht dat de basis via een URL toevoegde, precies één document zonder periode.
urls = sys.argv[2:]
assert len(urls) == 5, urls
basis = []
for url in urls:
    found = [d for d in documents if any(o["requested_url"] == url for o in d["origins"])]
    assert len(found) == 1 and found[0]["periods"] == [], (url, found)
    basis.append(found[0])
# Bevestiging zegt bij die rij waarop zij wacht: het ontbrekende jaarverslag, met de kandidaat.
concept = waiting[label]
row = next(r for r in request("/confirmation")["rows"]
           if (r["concept"], r["period_label"]) == (concept, label) and r["wait"] is not None)
wait = row["wait"]
assert (wait["kind"], wait["label"]) == ("ontbreekt", label), wait
assert (wait["candidate"]["url"], wait["candidate"]["outcome"], wait["candidate"]["reason"]) == (
    first_url, "overgeslagen", "geen https-adres"), wait
print("OPEN PERIODE", label, "geen https-adres", flush=True)
print("WACHT", concept, label, f"Wacht op jaarverslag {label}", flush=True)
print("ACTUALITEIT", actualiteit["status"],
      (actualiteit["period"] or {}).get("label") or ", ".join(actualiteit["missing"]) or actualiteit["reason"],
      flush=True)
print("RASTER", min(len(years), 5), "jaren", flush=True)
print("OVERIGE DOCUMENTEN", ", ".join(sorted(d["filename"] for d in basis)), flush=True)
PYTHON
    # De URL's van de Q4-berichten uit de basis, uit dit script zelf.
    basis_urls=$(sed -n "/<<'DOCUMENTS'\$/,/^DOCUMENTS\$/{/^https:/p;}" "$root/scripts/verify-ahold-keten-live.sh")
    documententaak() {
        # shellcheck disable=SC2086 # één URL per woord
        dc exec -T api python - "$security_id" $basis_urls <"$scratch/documententaak.py"
    }
    must documententaak

    begin "Leesversie: elke figure-run gereed van Ahold onder de huidige leesversie, geen Q4-bericht verouderd"
    # Spec 38: alleen lezen, geen run starten.
    db_sql "SELECT coalesce(json_agg(json_build_array(f.document_id, f.status, f.catalog_version, f.read_version)), '[]')
        FROM evidence.figure_runs f JOIN evidence.documents d ON d.id = f.document_id
        WHERE d.security_id = '$security_id'"
    cp "$out" "$scratch/leesversie-runs.json"
    cat >"$scratch/leesversie.py" <<'PYTHON'
import json, sys
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.api import outdated_figure_documents
from aimm.evidence.figures import FIGURE_READ_VERSION

security_id = UUID(sys.argv[1])
runs = [(UUID(d), status, catalog, read) for d, status, catalog, read in json.loads(sys.argv[2])]
urls = set(sys.argv[3:])
ready = [run for run in runs if run[1] == "gereed"]
assert ready, "geen figure-run gereed"
other = [run for run in ready if run[3] != FIGURE_READ_VERSION]
assert not other, other
runtime = Runtime(load_settings())
documents = use_cases.list_documents(runtime.securities, runtime.evidence, security_id)
runtime.dispose()
basis = [d for d in documents if any(o.requested_url in urls for o in d.origins)]
assert len(basis) == 5, [d.filename for d in basis]
outdated = set(outdated_figure_documents(documents, runs)) & {d.id for d in basis}
assert not outdated, sorted(d.filename for d in basis if d.id in outdated)
print("LEESVERSIE", FIGURE_READ_VERSION, f"{len(ready)} runs gereed, 0 van 5 Q4-berichten verouderd",
      flush=True)
PYTHON
    leesversie() {
        # shellcheck disable=SC2086 # één URL per woord
        dc exec -T api python - "$security_id" "$(cat "$scratch/leesversie-runs.json")" $basis_urls \
            <"$scratch/leesversie.py"
    }
    must leesversie
    expect "0 van 5 Q4-berichten verouderd"
}

stap_ouderrun() {
begin "Run, toon en herhaal met gesloten toegang"
must analyse_stdin "$aannames" run --effect "$security_id" --snapshot "$snapshot_id"
run_id=$(awk '/^Run / {print $2}' "$out")
run_url "Ahold-ouderrun" "$security_id" "$run_id"
must dc exec -T api aimm analyse toon "$run_id"
expect "Peildatum snapshot 2026-11-20 · koersdatum P0 2026-11-20"
expect "Positielimiet niet vastgesteld"
must dc exec -T api aimm analyse herhaal "$run_id"
expect "0 verschillen"
}

stap_marge() {
begin "Margevariant met bronreden"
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
run_url "Ahold-margevariant" "$security_id" "$variant_id"
must dc exec -T api aimm analyse toon "$variant_id"
expect "Ouderrun $run_id"
}

stap_ontbrekend() {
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
}

stap_regressie() {
begin "Regressie tegen de ongeronde toon-uitvoer van opdracht 8"
run_document "$run_id" "$scratch/regressie.json"
controle_regressie() {
    {
        cat "$scratch/regressie.json"
        sed -n '/^Rekenversie 2 · contractversie 2.0$/,/^Multiples boekjaar 2020 /p' \
            "$root/.ai/features/.archive/08-ahold-keten/implementation/report.md" | \
            sed '/^Multiples boekjaar 2020 /q'
    } | dc exec -T api python -c '
import sys
from decimal import Decimal
from aimm.analytics._run_input import rekeninvoer
from aimm.analytics.api import bereken
from aimm.analytics.projection import controle
from aimm.analytics.runs import json_waarde, lees_document

run = lees_document(sys.stdin.readline())
regels = sys.stdin.read().splitlines()
def getal(prefix):
    return Decimal(next(regel for regel in regels if regel.startswith(prefix)).split()[1])

invoer = run["invoer"]
uitvoer = run["uitvoer"]
p0, aandelen = getal("P0 "), getal("opening.aandelen ")
for concept, actueel, oud in (
    ("slotkoers", invoer["p0"], p0),
    ("aandelen_uitstaand", invoer["opening"]["aandelen"], aandelen),
):
    if actueel != oud:
        print(f"Snapshotwaarde afgeweken: {concept}, opdracht 8 {oud}, nieuwe import {actueel}")
if invoer["p0"] != p0 or invoer["opening"]["aandelen"] != aandelen:
    invoer["p0"], invoer["opening"]["aandelen"] = p0, aandelen
    uitvoer = json_waarde(bereken(rekeninvoer(invoer)))
    print("Regressie herberekend met de twee snapshotwaarden uit opdracht 8.")
else:
    print("Beide gebruikte snapshotwaarden zijn gelijk aan opdracht 8.")

def maat(tekst):
    return lees_document(tekst)["waarde"]

def toets(naam, verwacht, actueel):
    aansluiting = controle(naam, verwacht, actueel, "bedrag per aandeel")
    assert aansluiting.status == "geslaagd", aansluiting
    print(naam, verwacht, actueel)

toets("Gewogen K(q)", maat(next(r for r in regels if r.startswith("Gewogen koopgrens K(q) ")).split("K(q) ", 1)[1]), uitvoer["gewogen"]["koopgrens"]["waarde"])
toets("Gewogen IRR", maat(next(r for r in regels if r.startswith("Gewogen IRR ")).split("IRR ", 1)[1]), uitvoer["gewogen"]["irr"]["waarde"])
for scenario in uitvoer["scenarios"]:
    rol = scenario["rol"]
    index = regels.index(f"Scenario {rol}")
    v0, ph = regels[index + 1].split(" · P[H] ")
    grens = regels[index + 3].split(" · ", 1)[0]
    toets(f"{rol} V0", maat(v0.removeprefix("  V0 ")), scenario["waardering"]["v0"]["waarde"])
    toets(f"{rol} P[H]", maat(ph), scenario["waardering"]["p_h"]["waarde"])
    toets(f"{rol} K_s", maat(grens.removeprefix("  K_s ")), scenario["koopgrens"]["waarde"])
'
}
must controle_regressie
}

stap_verkoop() {
maak_verkoopvariant() {
    dc exec -T api python -c '
import sys
from decimal import Decimal
from aimm.analytics._run_input import OPENINGSVERWIJZING
from aimm.analytics.runs import json_tekst, lees_document

modus = sys.argv[1]
aannames = lees_document(sys.stdin.readline())
def aanname(waarde, reden):
    return {"waarde": waarde, "reden": reden}

if modus in ("ev", "stress", "rente", "terug-multiple"):
    aannames["ev_posten"] = {
        begrip: aanname({"snapshot": begrip, "datum": "2025-12-28"},
                       "Verkoopbrug op de stand van het laatste afgesloten boekjaar.")
        for begrip in ("kortlopende_beleggingen", "minderheidsbelangen")
    }
    aannames["k_e_zoekinterval"] = aanname(
        {"ondergrens": ".01", "bovengrens": ".12"}, "Omslag bij economische verkoop zoeken.")
    if modus == "ev":
        # AF-04: de EV-variant opent op automatische kas en schuld, zodat de brug één
        # balansdatum toont.
        for post in ("cash", "bruto_schuld"):
            aannames["opening"][post] = aanname(
                dict(OPENINGSVERWIJZING),
                "Proefinvoer AF-04: AIMM vult kas en schuld uit de openingsdatum van het snapshot.")
    if modus == "terug-multiple":
        multiple = lees_document(sys.stdin.readline())["uitvoer"]["gewogen_omslagmultiple"]["waarde"]
        assert multiple is not None
    for scenario in aannames["scenarios"]:
        if modus != "ev" and scenario["rol"] == "negatief":
            waarde, reden = "5.54", "Stress tegen de bodem van de historische band."
        elif modus == "terug-multiple":
            waarde, reden = multiple, "Ongeronde gewogen omslagmultiple teruggevuld."
        else:
            waarde, reden = "6.36", "EV/EBITDA bij P0 op het laatste afgesloten boekjaar."
        scenario["verkoopaanname"] = aanname({"naam": "EV/EBITDA op H", "ev_ebitda": waarde}, reden)
elif modus == "fcfe":
    for scenario in aannames["scenarios"]:
        scenario["verkoopaanname"] = aanname(
            {"naam": "P/FCFE op H", "p_fcfe": "zonder herwaardering"},
            "Verkoop tegen de P/FCFE op de peildatum.")
if modus in ("rente", "terug-rente"):
    markt = aannames["markt"]
    rf, erp = (Decimal(markt[key]["waarde"]) for key in ("rf", "erp"))
    if modus == "rente":
        beta = Decimal("0.70") * (1 + (1 - Decimal(".258")) * Decimal(".65"))
        reden = "Sectorbèta zonder kascorrectie, bruto D/E inclusief leases en wettelijk tarief."
    else:
        rente = lees_document(sys.stdin.readline())["uitvoer"]["omslag_k_e"]["waarde"]
        assert rente is not None
        beta = (rente - rf) / erp
        reden = "Ongeronde omslag-k_e bij economische verkoop teruggevuld."
    markt["beta"] = aanname(
        {**markt["beta"], "waarde": beta, "bron": reden}, reden)
print(json_tekst(aannames))
' "$1"
}

begin "EV/EBITDA, stress, k_e en P/FCFE op H"
verkoopvariant() {
    vr_modus=$1
    vr_ouder=$2
    vr_bron=${3:-/dev/null}
    # De eerste JSON-regel is het aannamebestand; terugvullen gebruikt ook opgeslagen uitvoer.
    {
        tr -d '\n' <"$aannames"
        printf '\n'
        cat "$vr_bron"
    } | maak_verkoopvariant "$vr_modus" >"$scratch/$vr_modus-aannames.json"
    must analyse_stdin "$scratch/$vr_modus-aannames.json" variant "$vr_ouder"
    vr_id=$(awk '/^Run / {print $2}' "$out")
    run_document "$vr_id" "$scratch/$vr_modus.json"
    must dc exec -T api aimm analyse toon "$vr_id"
}
verkoopvariant ev "$run_id"
ev_id=$vr_id
verkoopvariant stress "$ev_id"
stress_id=$vr_id
verkoopvariant rente "$stress_id"
verkoopvariant fcfe "$run_id"
fcfe_id=$vr_id
run_url "Ahold EV/EBITDA" "$security_id" "$ev_id"
run_url "Ahold stress" "$security_id" "$stress_id"
run_url "Ahold P/FCFE" "$security_id" "$fcfe_id"
}

stap_raster() {
    begin "Ahold P/FCFE-raster (vanaf v8), herhaling, API en PDF"
    must dc exec -T api aimm analyse herhaal "$fcfe_id"
    expect "0 verschillen"
    must dc exec -T api aimm analyse toon "$fcfe_id"
    expect "Omslaggewicht"
    expect "Gevoeligheidsraster"
    must call_api "$security_id" analyse "$fcfe_id"
    cp "$out" "$scratch/raster-api.json"
    rapport_pdf "$security_id" "$fcfe_id" "$scratch/raster.pdf" || fail "rasterrapport niet gedownload"
    dc exec -T api pdftotext -raw - - <"$scratch/raster.pdf" >"$scratch/raster.txt" \
        || fail "pdftotext raster faalde"
    cat >"$scratch/raster-controle.py" <<'PYRASTER'
import json
import re
import sys
from decimal import Decimal

from aimm.application.rapport_schema import maat, statusmaat

api = json.loads(sys.stdin.readline(), parse_float=Decimal)
samenvatting = api["samenvatting"]
assert samenvatting["id"] == sys.argv[1], samenvatting["id"]
assert api["rekenversie"] == 18, api["rekenversie"]
raster = api.get("gevoeligheidsraster")
assert isinstance(raster, dict), "Gevoeligheidsraster ontbreekt in het HTTP-analysedetail."
cellen = raster.get("cellen")
assert isinstance(cellen, list) and len(cellen) == 25, "Verwacht 25 rastercellen in het HTTP-analysedetail."
assert cellen[12]["irr"] == samenvatting["irr"]
assert cellen[12]["modelzone"] == api["modelzone"]
assert "status" in api["omslaggewicht"]
paginatekst = sys.stdin.read().split("\f")[:-1]
paginas = [" ".join(p.split()) for p in paginatekst]
laatste = paginas[-2]
assert "Waar rust het advies op?" in laatste and "Welke bron eerst?" in paginas[-1]
def procent(waarde):
    return f"{Decimal(str(waarde)) * 100:.1f}%".replace(".", ",").replace("-", "−")

def geld(waarde):
    bedrag = Decimal(str(waarde))
    tekst = f"{abs(bedrag):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return ("−" if bedrag < 0 else "") + "€" + tekst

basis = next(s for s in api["scenarios"] if s["rol"] == "basis")
multiple = f"{Decimal(str(api['p_fcfe_toets']['multiple'])):.1f}".replace(".", ",")
vergelijking = (f"Basis aan het einde van de prognose: verkoop {geld(basis['gekozen_verkoop']['waarde'])} "
                f"(P/FCFE {multiple}×) · economisch {geld(basis['p_h']['waarde'])}")
assert vergelijking in laatste, (vergelijking, laatste)
ke = api["omslag_k_e"]
assert ke["waarde"] is None
irr = maat(samenvatting["irr"], "samenvatting.irr")
rendement = procent(irr.waarde) if irr.waarde is not None else irr.reden()
rendementregel = (
    f"Gewogen IRR: {rendement} · Omslag-kₑ (economische verkoop, K(q) = P0): "
    + maat(ke, "omslag_k_e").reden()
)
assert " ".join(rendementregel.split()) in laatste, rendementregel
grootste = max(abs(Decimal(str(c["basis_fcfe_j1"]))) for c in cellen)
deler = Decimal("1e9") if grootste >= Decimal("1e9") else Decimal("1e6") if grootste >= Decimal("1e6") else Decimal(1)
for begin in range(0, 25, 5):
    rij = cellen[begin:begin + 5]
    for cel in rij:
        if cel["modelzone"]["waarde"] is not None:
            assert cel["modelzone"]["waarde"] + " · " + procent(cel["irr"]["waarde"]) in laatste
    assert geld(Decimal(str(rij[0]["basis_fcfe_j1"])) / deler) in laatste
# Toets de vijf cellen op hun eigen positie tussen de eerste twee marge-aslabels.
rij = cellen[:5]
aslabels = [f"{Decimal(str(cellen[i]['margeverschil'])) * 100:+.1f} pp".replace(".", ",")
           for i in (0, 5)]
rijtekst = laatste.split(aslabels[0], 1)[1].split(aslabels[1], 1)[0].strip()
patronen = []
zonder_zone = []
for kolom, cel in enumerate(rij):
    zone, irr = cel["modelzone"], cel["irr"]
    if zone["waarde"] is not None:
        patronen.append(re.escape(zone["waarde"] + " · " + procent(irr["waarde"])))
    else:
        rendement = procent(irr["waarde"]) + " · " if irr["status"] == "bruikbaar" and irr["waarde"] is not None else ""
        patronen.append(re.escape(rendement + zone["status"]) + rf" \((?P<reden{kolom}>[0-9]+)\)")
        zonder_zone.append((kolom, zone))
patronen.append(re.escape(geld(Decimal(str(rij[0]["basis_fcfe_j1"])) / deler)))
match = re.fullmatch(" ".join(patronen), rijtekst)
assert match is not None, ("Rasterrij", aslabels[0], rijtekst, patronen)
for kolom, zone in zonder_zone:
    verwijzing = match.group(f"reden{kolom}")
    reden = statusmaat(zone, "cel.modelzone").reden()
    assert " ".join(f"({verwijzing}) {reden}".split()) in laatste, (kolom, zone, verwijzing)
gewicht = api["omslaggewicht"]
rollen = {"negatief": "Negatief", "bescheiden tegenvaller": "Tegenvaller",
          "basis": "Basis", "positief": "Positief"}
gewichtmaat = maat(gewicht, "omslaggewicht")
regels = [" ".join(r.split()) for r in paginatekst[-2].splitlines() if r.strip()]
if gewichtmaat.bruikbaar:
    omslagregel = ("Omslaggewicht: +" + f"{gewichtmaat.waarde:.2f}".replace(".", ",")
                   + " pp op " + rollen[gewicht["scenario"]])
    assert omslagregel in regels, omslagregel
else:
    # De PDF kan de redenen op deze ene regel afkorten, ook tot alleen een ellips.
    omslagregel = " ".join(("Omslaggewicht: " + gewichtmaat.reden()).split())
    getoond = regels[regels.index(vergelijking) - 1]
    assert getoond == omslagregel or (
        getoond.endswith("…") and omslagregel.startswith(getoond.removesuffix("…").rstrip())
    ), (omslagregel, getoond)
print("RASTER GETOETST", samenvatting["id"], "25 cellen", gewicht)
print("MIDDENCEL", cellen[12])
print("BUITENCEL", cellen[24])
print("VERGELIJKING", vergelijking, "IRR", samenvatting["irr"], "omslag-k_e", ke)
PYRASTER
    controle_raster() {
        cat "$scratch/raster-api.json" "$scratch/raster.txt" \
            | dc exec -T api python -c "$(cat "$scratch/raster-controle.py")" "$fcfe_id"
    }
    must controle_raster
    expect "RASTER GETOETST"
    run_url "Ahold gevoeligheidsraster (klik Rapport)" "$security_id" "$fcfe_id"
}

stap_broncontrole() {
    begin "V9: eerste broncontrole op Ahold EV/EBITDA via API en PDF"
    must dc exec -T api aimm analyse herhaal "$ev_id"
    expect "0 verschillen"
    must dc exec -T api aimm analyse toon "$ev_id"
    expect "Eerste broncontrole"
    must call_api "$security_id" analyse "$ev_id"
    cp "$out" "$scratch/broncontrole-api.json"
    rapport_pdf "$security_id" "$ev_id" "$scratch/broncontrole.pdf" || fail "broncontrolerapport niet gedownload"
    dc exec -T api pdftotext -raw - - <"$scratch/broncontrole.pdf" >"$scratch/broncontrole.txt" \
        || fail "pdftotext broncontrole faalde"
    controle_broncontrole() {
        {
            cat "$scratch/broncontrole-api.json"
            cat "$scratch/broncontrole.txt"
        } | dc exec -T api python -c '
import json, sys
from decimal import Decimal

from aimm.analytics.broncontrole import POSTEN
from aimm.application.rapport_schema import statusmaat

api = json.loads(sys.stdin.readline(), parse_float=Decimal)
paginas = [" ".join(p.split()) for p in sys.stdin.read().split("\f")[:-1]]
assert api["rekenversie"] == 18, api["rekenversie"]
controle = api["broncontrole"]
posten = controle["posten"]
slot = paginas[-1]
assert slot.startswith("Welke bron eerst?"), slot[:80]
assert f"Alle posten ({len(posten)})" in slot, slot
beginzone = api["modelzone"]
if beginzone["waarde"] is None:
    assert controle["status"] == beginzone["status"], controle
    assert controle["redenen"] == beginzone["redenen"], controle
    assert [p["post"] for p in posten] == list(POSTEN), posten
    for post in posten:
        assert all(post[veld] is None for veld in ("afstand", "richting", "waarde_dan", "modelzone", "uitkomst")), post
    reden = statusmaat(controle, "broncontrole").reden()
    assert " ".join(reden.split()) in slot, reden
    assert slot.count("— —") == len(posten), slot
    uitkomst = (controle["status"],)
else:
    assert controle["status"] == "bruikbaar", controle
    eerste = posten[0]
    assert eerste["post"] == "opening.omzet" and eerste["afstand"] is not None, eerste
    met_afstand = [Decimal(str(p["afstand"])) for p in posten if p["afstand"] is not None]
    assert met_afstand == sorted(met_afstand), met_afstand
    assert "Omzet ligt het dichtst bij een omslag." in slot, slot
    procent = Decimal(str(eerste["afstand"])) * 100
    afstand = f"{procent:.2f}% ".replace(".", ",") + eerste["richting"]
    zone = eerste["modelzone"]["waarde"] or eerste["modelzone"]["status"]
    assert f"Is omzet {afstand}," in slot and f"dan wordt de modelzone {zone}." in slot, slot
    assert "de waarde is " + eerste["zekerheid"] + "." in slot, slot
    uitkomst = ("omzet", afstand, "→", zone, "·", eerste["zekerheid"])
print("BRONCONTROLE GETOETST", api["samenvatting"]["id"], *uitkomst, "·", len(posten), "posten")
for p in posten:
    print("POST", p["post"], p["zekerheid"], p["uitkomst"], p["afstand"], p["richting"],
          (p["modelzone"] or {}).get("waarde") or (p["modelzone"] or {}).get("status"))
'
    }
    must controle_broncontrole
    expect "BRONCONTROLE GETOETST"
    run_url "Ahold eerste broncontrole (klap Alle posten uit, klik Rapport)" "$security_id" "$ev_id"
}

stap_terugvullen() {
begin "Gewogen omslagpunten ongerond terugvullen via de CLI"
verkoopvariant terug-multiple "$stress_id" "$scratch/stress.json"
verkoopvariant terug-rente "$run_id" "$scratch/stress.json"
}

stap_verkoopcontrole() {
begin "Verkoopbrug, terugrekening en onafhankelijkheid van k_e"
controle_verkoopvarianten() {
    cat "$scratch/ev.json" "$scratch/stress.json" "$scratch/rente.json" "$scratch/fcfe.json" \
        "$scratch/terug-multiple.json" "$scratch/terug-rente.json" |
        dc exec -T api python -c '
import sys
from decimal import Decimal
from aimm.analytics.runs import lees_document

ev, stress, rente, fcfe, terug_multiple, terug_rente = [lees_document(r) for r in sys.stdin]
cent = Decimal(".01")
for variant in (ev, stress, rente, terug_multiple):
    for scenario in variant["uitvoer"]["scenarios"]:
        b = scenario["horizonbrug"]
        posten = b["ev_posten"]
        ebitda = b["ebit"] + b["afschrijvingen"]
        verkoop = scenario["gekozen_verkoop"]["waarde"]
        berekend = (verkoop * b["aandelen"] + b["bruto_schuld"] - b["cash"]
                    - posten["kortlopende_beleggingen"] + posten["minderheidsbelangen"]) / ebitda
        verwacht = Decimal(scenario["verkoopaanname"]["ev_ebitda"])
        assert berekend.quantize(cent) == verwacht.quantize(cent), (scenario["rol"], berekend, verwacht)
        print(scenario["rol"], "verkoop", verkoop, "EV/EBITDA", berekend.quantize(cent),
              "EBITDA", ebitda, "schuld", b["bruto_schuld"], "cash", b["cash"],
              "beleggingen", posten["kortlopende_beleggingen"],
              "minderheidsbelangen", posten["minderheidsbelangen"], "aandelen", b["aandelen"])

uitvoer = fcfe["uitvoer"]
basis = next(s for s in uitvoer["scenarios"] if s["rol"] == "basis")
assert (basis["gekozen_verkoop"]["waarde"].quantize(cent)
        == uitvoer["p_fcfe_toets"]["verkoopprijs"]["waarde"].quantize(cent))
for variant in (terug_multiple, terug_rente):
    grens = variant["uitvoer"]["gewogen"]["koopgrens"]
    p0 = variant["invoer"]["p0"]
    assert grens["status"] == "bruikbaar" and grens["waarde"].quantize(cent) == p0.quantize(cent)
    print("Teruggevuld: K(q)", grens["waarde"], "P0", p0)
a, b = stress["uitvoer"], rente["uitvoer"]
assert a["eigenvermogenskosten"] != b["eigenvermogenskosten"]
for maat in ("koopgrens", "irr"):
    assert a["gewogen"][maat] == b["gewogen"][maat]
assert a["stress"] == b["stress"]
print("K(q), IRR en stressverlies gelijk bij gewijzigde k_e.")
'
}
must controle_verkoopvarianten
db_sql 'SELECT count(*) FROM analytics.runs'
[ "$(cat "$out")" = 8 ] || fail "verwacht precies acht runs inclusief varianten en terugrekeningen"
db_sql "$counts"
[ "$(cat "$out")" = "$before" ] || fail "aantal Evidence-imports of leveringen veranderd"
}

stap_apitoon() {
begin "API en toon exact vergelijken voor ouder en margevariant"
compare_analysis() {
    {
        cat "$scratch/api-$1.json"
        cat "$scratch/toon-$1.txt"
    } | dc exec -T api python -c '
import json, sys
from decimal import Decimal

api = json.loads(sys.stdin.readline())
regels = sys.stdin.read().splitlines()
decoder = json.JSONDecoder(parse_float=Decimal, parse_int=Decimal)

def exact(label, opgeslagen, getoond):
    if isinstance(getoond, Decimal):
        gelijk = Decimal(opgeslagen) == getoond
    elif isinstance(getoond, dict):
        gelijk = opgeslagen.keys() == getoond.keys()
        for key in getoond:
            exact(label + "." + key, opgeslagen[key], getoond[key])
    elif isinstance(getoond, list):
        gelijk = len(opgeslagen) == len(getoond)
        for a, b in zip(opgeslagen, getoond, strict=True):
            exact(label, a, b)
    else:
        gelijk = opgeslagen == getoond
    assert gelijk, (label, opgeslagen, getoond)

def lees(tekst):
    return decoder.raw_decode(tekst)[0]

def toets(prefix, opgeslagen, bron=regels):
    regel = next(regel.removeprefix(prefix) for regel in bron if regel.startswith(prefix))
    exact(prefix.strip(), opgeslagen, lees(regel))
    print(prefix.strip(), regel)

toets("Gewogen koopgrens K(q) ", api["samenvatting"]["koopgrens"])
toets("Gewogen IRR ", api["samenvatting"]["irr"])
stress = api["stress"]
toets("Stresspad " + stress["rol"] + " · verlies bij P0 ", stress["verlies_p0"])
toets("Stressverlies bij K(q) ", stress["verlies_koopgrens"])
for scenario in api["scenarios"]:
    offset = regels.index("Scenario " + scenario["rol"])
    blok = regels[offset + 1:offset + 8]
    toets("  V0 ", scenario["v0"], blok)
    toets("P[H] ", scenario["p_h"], blok[0].split(" · ", 1)[1:])
    toets("  Verkoop op H ", scenario["gekozen_verkoop"], blok)
    toets("  K_s ", scenario["koopgrens"], blok)
multiples = api["multiples"]
toets("Bandbreedte EV/EBITDA ", multiples["ev_band"])
toets("Multiples bij P0 op boekjaar " + multiples["laatste_jaar"] + " ", multiples["bij_p0"])
if api["ouder_id"]:
    assert "Ouderrun " + api["ouder_id"] in regels
    begin = regels.index("Gewijzigde opgeloste invoer") + 1
    einde = regels.index("Effect van de variant")
    for verschil, regel in zip(api["invoerverschillen"], regels[begin:einde], strict=True):
        prefix = "  " + verschil["pad"] + " · oud "
        assert regel.startswith(prefix), regel
        oud, lengte = decoder.raw_decode(regel.removeprefix(prefix))
        nieuw = lees(regel[len(prefix) + lengte:].removeprefix(" · nieuw "))
        exact(verschil["pad"] + " oud", verschil["oud"], oud)
        exact(verschil["pad"] + " nieuw", verschil["nieuw"], nieuw)
        print(regel)
    assert len(api["effect"]) == len(regels[einde + 1:])
    for effect in api["effect"]:
        rol, maat = effect["rol"], effect["maat"]
        label = f"{rol} {maat}" if rol else ("Gewogen IRR" if maat == "IRR" else "Gewogen koopgrens K(q)")
        toets("  " + label + " ", effect["uitkomst"], regels[einde + 1:])
print("API gelijk aan toon vóór weergaveafronding", api["samenvatting"]["id"])
'
}
for id in "$run_id" "$variant_id"; do
    must dc exec -T api aimm analyse toon "$id"
    cp "$out" "$scratch/toon-$id.txt"
    must call_api "$security_id" analyse "$id"
    cp "$out" "$scratch/api-$id.json"
    must compare_analysis "$id"
done
must call_api "$security_id" analyse "$ev_id"
cp "$out" "$scratch/api-$ev_id.json"
cat >"$scratch/eindmultiple-controle.py" <<'PY'
import json, sys
from decimal import Context, Decimal, localcontext

uitvoer = json.load(open(sys.argv[1]), parse_float=Decimal)["uitvoer"]
api = json.load(open(sys.argv[2]))
per_rol = {s["rol"]: s for s in api["scenarios"]}
bruikbaar = {"bruikbaar", "conditioneel"}
with localcontext(Context(prec=34)):
    for scenario in uitvoer["scenarios"]:
        rol = scenario["rol"]
        brug = scenario["horizonbrug"]
        posten = brug["ev_posten"]
        p_h = scenario["waardering"]["p_h"]
        prijs = p_h["waarde"]
        status = p_h["status"]
        ebitda = brug["ebit"] + brug["afschrijvingen"]
        eind = scenario["eindmultiple"]
        getoond = per_rol[rol]
        assert "ev_ebitda" in scenario["verkoopaanname"] and getoond["multiplemaat"] == "EV/EBITDA"
        if status not in bruikbaar or prijs is None:
            verwacht_status = status if status not in bruikbaar else "onbeschikbaar"
            assert eind["redenen"] == (p_h["redenen"] or ["Economische waarde op H ontbreekt."]), (rol, eind, p_h)
        elif (not Decimal(prijs).is_finite() or prijs < 0 or brug["aandelen"] <= 0
              or posten is None or ebitda <= 0 or brug["operationele_leases"]):
            verwacht_status = "onbeschikbaar"
        else:
            verwacht_status = status
            ev = (prijs * brug["aandelen"] + brug["bruto_schuld"] - brug["cash"]
                  - posten["kortlopende_beleggingen"] + posten["minderheidsbelangen"])
            verwacht = ev / ebitda
            assert eind["waarde"] is not None, (rol, eind)
            assert abs(eind["waarde"] - verwacht) <= Decimal("1e-9"), (rol, eind, verwacht)
        assert eind["status"] == verwacht_status, (rol, eind, verwacht_status)
        if verwacht_status not in bruikbaar:
            assert eind["waarde"] is None, (rol, eind)

        getoonde_maat = getoond["eindmultiple"]
        getoonde_waarde = getoonde_maat["waarde"]
        assert (None if getoonde_waarde is None else Decimal(getoonde_waarde)) == eind["waarde"], getoond
        assert getoonde_maat["status"] == eind["status"], getoond
        assert getoonde_maat["redenen"] == eind["redenen"], getoond
        if rol == "basis" and "ankers" in uitvoer["waardering"]["curve"]:
            assert eind["waarde"] == uitvoer["waardering"]["curve"]["ankers"]["fundamenteel"]["waarde"]
        print("EINDMULTIPLE GETOETST", rol, eind["status"], eind["waarde"], getoond["multiplemaat"])
PY
must python3 "$scratch/eindmultiple-controle.py" "$scratch/ev.json" "$scratch/api-$ev_id.json"
if [ "$taak" = 57-laatste-twaalf-maanden ]; then
    must python_stdin "$scratch/api-$ev_id.json" '
import json, sys
from decimal import Decimal
analyse = json.load(sys.stdin)
assert abs(Decimal(analyse["opening"]["omzet"]) - 92352000000) <= Decimal(".005") * 92352000000
assert analyse["openingsherkomst"]["omzet"]["periode"]["label"] == "2025"
ev = analyse["multiples"]["bij_p0"]["ev_ebitda"]
assert ev["status"] == "bruikbaar" and ev["periode"] == {"kind": "boekjaar", "label": "2025"}, ev
print("ANALYSE BOEKJAAR 2025", analyse["opening"]["omzet"], "EV/EBITDA bij P0", ev["waarde"])
'
    rapport_pdf "$security_id" "$ev_id" "$scratch/ttm-rapport.pdf" || fail "TTM-rapport niet gedownload"
    dc exec -T api pdftotext -f 4 -l 4 -layout - - <"$scratch/ttm-rapport.pdf" >"$scratch/ttm-p4.txt"
    grep -F 'Basis: boekjaar 2025.' "$scratch/ttm-p4.txt" || fail "Omzetbasis ontbreekt op p. 4"
    say "RAPPORT P. 4 GETOETST: Basis: boekjaar 2025."
elif [ "$taak" = ttm-zonder-periodestart ] || [ "$taak" = ttm-zonder-documentbewijs ]; then
    must python_stdin "$scratch/api-$ev_id.json" '
import json, sys
analyse = json.load(sys.stdin)
omzet = analyse["openingsherkomst"]["omzet"]
ev = analyse["multiples"]["bij_p0"]["ev_ebitda"]
assert omzet["periode"]["kind"] == "ttm" or omzet.get("voorbehoud"), omzet
print("ANALYSE OMZET", omzet["periode"], analyse["opening"]["omzet"], omzet.get("voorbehoud", ""))
print("ANALYSE EV/EBITDA bij P0", ev["periode"], ev["waarde"])
'
elif [ "$taak" = ev-brug-en-multiples-op-opening ]; then
    # De EV-variant draagt een agentverwijzing naar 2025-12-28; AIMM negeert die (AF-04).
    db_sql "SELECT resolved_input->'herkomst' FROM analytics.runs WHERE id = '$ev_id'"
    cp "$out" "$scratch/ev-herkomst.json"
    cat >"$scratch/ev-brug-controle.py" <<'PY'
import json, sys
herkomst = json.load(open(sys.argv[1]))
analyse = json.load(open(sys.argv[2]))
datums = {}
for pad in ("opening.cash", "opening.bruto_schuld", "ev_posten.kortlopende_beleggingen"):
    bron = herkomst[pad]
    datums[pad] = next((b["datum"] for b in bron.get("bronnen", []) if b.get("datum")),
                       bron["verwijzing"].get("datum"))
    print("EV-BRUG BRONDATUM", pad, datums[pad], bron.get("voorbehoud", ""))
assert len(set(datums.values())) == 1, datums
belangen = herkomst["ev_posten.minderheidsbelangen"]
print("EV-BRUG minderheidsbelangen", belangen["verwijzing"])
for multiple, maat in analyse["multiples"]["bij_p0"].items():
    assert maat.get("aandelen_datum"), (multiple, maat)
    print("GRONDSLAG BIJ P0", multiple, maat["periode"], "aandelen per", maat["aandelen_datum"],
          maat["waarde"], maat["status"], "; ".join(maat["redenen"]))
PY
    must python3 "$scratch/ev-brug-controle.py" "$scratch/ev-herkomst.json" "$scratch/api-$ev_id.json"
elif [ "$taak" = rentevoeten-en-nettoschuld ]; then
    # AF-08 en AF-10: rentevoeten op het boekjaar, nettoschuld met kortlopende beleggingen.
    db_sql "SELECT (output->'historie')::text FROM analytics.runs WHERE id = '$run_id'"
    cp "$out" "$scratch/historie.json"
    must python_stdin "$scratch/historie.json" '
import json, sys
for jaar in json.load(sys.stdin)["boekjaren"]:
    maat = jaar["maatstaven"]["nettoschuld_ebitda"]
    print("AHOLD nettoschuld_ebitda (bruto_schuld_totaal - liquide_middelen - kortlopende_beleggingen)",
          jaar["jaar"], maat["waarde"], maat["status"], "; ".join(maat["redenen"]))
'
fi
}

stap_nieuweanalyse() {
begin "Nieuwe analyse via HTTP op een later snapshot"
# Proefinvoer: een ouder onder rekenversie 4 met een omzetverwijzing en handmatige overige
# openingswaarden; de beurswaarde rekent AIMM zelf (P0 maal aandelen bij P0). Het latere
# snapshot krijgt een andere koers (peildatum vandaag) en in een proefkopie een andere
# aandelenstand en netto-omzet 2025.
na_dag=$(date -u +%F)
python3 - "$aannames" "$scratch/api-$run_id.json" <<'PY' >"$scratch/na-ouder.json"
import json, sys
from decimal import Decimal
with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand)
with open(sys.argv[2]) as bestand:
    api = json.load(bestand)
p0, dag = Decimal(api["samenvatting"]["p0"]), api["samenvatting"]["koersdatum"]
aandelen = Decimal(api["opening"]["aandelen"])
aannames["opening"]["omzet"] = {
    "waarde": {"snapshot": "netto_omzet", "periode": "2025"},
    "reden": "Proefinvoer nieuwe analyse: netto-omzet boekjaar 2025 uit het snapshot.",
}
print(json.dumps(aannames))
PY
must analyse_stdin "$scratch/na-ouder.json" run --effect "$security_id" --snapshot "$snapshot_id"
na_ouder=$(awk '/^Run / {print $2}' "$out")
db_sql "UPDATE analytics.runs SET calculation_version = 4 WHERE id = '$na_ouder'"
expect "UPDATE 1"
must dc exec -T api python -c '
import sys
from datetime import UTC, date, datetime
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
runtime = Runtime(load_settings())
try:
    made = use_cases.make_snapshot(runtime.securities, runtime.evidence, UUID(sys.argv[1]),
                                   date.fromisoformat(sys.argv[2]), datetime.now(UTC))
    print(made.snapshot.id)
finally:
    runtime.dispose()
' "$security_id" "$na_dag"
na_bron=$(tail -n 1 "$out")
na_snapshot=$(python3 -c 'import uuid; print(uuid.uuid4())')
db_sql "INSERT INTO evidence.snapshots (id, company_id, reference_date, catalog_version,
        outcome, fingerprint, snapshot_values, completeness, recorded_at)
    SELECT '$na_snapshot', company_id, reference_date, catalog_version, outcome,
        md5('$na_snapshot'),
        (SELECT jsonb_agg(CASE
            WHEN v->>'concept' = 'aandelen_uitstaand' AND v->>'on_date' = reference_date::text
                AND jsonb_typeof(v->'period') = 'null'
            THEN v || jsonb_build_object('value', round((v->>'value')::numeric * 1.05)::text)
            WHEN v->>'concept' = 'netto_omzet' AND v->'period'->>'kind' = 'boekjaar'
                AND v->'period'->>'label' = '2025'
            THEN v || jsonb_build_object('value', round((v->>'value')::numeric * 1.01)::text)
            ELSE v END ORDER BY i)
         FROM jsonb_array_elements(snapshot_values) WITH ORDINALITY AS e(v, i)),
        completeness, recorded_at + interval '1 second'
    FROM evidence.snapshots WHERE id = '$na_bron'"
expect "INSERT 0 1"
cat >"$scratch/na-controle.py" <<'PY'
import json, os, sys, urllib.error, urllib.request
from decimal import Decimal
from aimm.analytics.api import CALCULATION_VERSION

effect, ouder, snapshot, dag = sys.argv[1:5]
base = "http://127.0.0.1:8000/api/v1/securities/" + effect
reden = "Nieuwe analyse op snapshot " + dag

def request(path, data=None):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, headers=headers,
        data=None if data is None else json.dumps(data).encode())
    try:
        with urllib.request.urlopen(req, timeout=180) as answer:
            return answer.status, answer.headers.get("Content-Type"), answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("Content-Type"), error.read()

def herkomst(waarde):
    """De herkomst van een snapshotwaarde zoals de run haar bewaart (use_cases._analysewaarde)."""
    assert waarde["origin"] != "keuze", waarde
    return {"eenheid": waarde["unit"], "valuta": waarde["currency"], "oorsprong": waarde["origin"],
            "bronnen": [{"bron": b["source"], "oorsprong": b["origin"], "vindplaats": b["source_path"],
                         "waarde": Decimal(str(b["value"])), "datum": b["on_date"]}
                        for b in waarde["sources"]]}

def opgeslagen(bewaard):
    """Opgeslagen herkomst zonder verwijzing, reden en handelsdatum, met exacte bronwaarden."""
    rest = {k: v for k, v in bewaard.items() if k not in ("verwijzing", "reden", "handelsdatum")}
    rest["bronnen"] = [{**b, "waarde": Decimal(str(b["waarde"]))} for b in rest.get("bronnen", [])]
    return rest

def binnen(a, b):
    a, b = Decimal(a), Decimal(b)
    return abs(a - b) <= max(Decimal("1e-9"), Decimal("1e-8") * max(abs(a), abs(b)))

body = {"ouder_id": ouder, "snapshot_id": snapshot}
eerste = request("/analyses", body)
tweede = request("/analyses", body)
assert eerste[0] == 201, eerste
assert tweede[0] == 200, tweede
run = json.loads(eerste[2])["id"]
assert json.loads(tweede[2])["id"] == run, (eerste, tweede)
detail = json.loads(request("/analyses/" + run)[2])
oud = json.loads(request("/analyses/" + ouder)[2])
snapshot_detail = json.loads(request("/snapshots/" + snapshot)[2])
proef = {w["concept"] + "@" + str((w["period"] or {}).get("label") or w["on_date"]): w
         for w in snapshot_detail["values"]}
koers, aandelen, omzet = proef["slotkoers@" + dag], proef["aandelen_uitstaand@" + dag], proef["netto_omzet@2025"]

assert (detail["ouder_id"], detail["snapshot_id"], detail["rekenversie"]) == (
    ouder, snapshot, CALCULATION_VERSION), detail
assert oud["rekenversie"] == 4, oud["rekenversie"]
p0 = detail["p0_bron"]
assert p0["verwijzing"] == {"snapshot": "slotkoers", "datum": dag}, p0
handelsdatum = koers["sources"][0]["on_date"]
assert (p0["reden"], p0["handelsdatum"], p0["valuta"]) == (reden, handelsdatum, "EUR"), p0
valuta = snapshot_detail["calculation_currency"]
assert (koers["currency"], valuta["listing_currency"], valuta["currency"]) == ("EUR", "EUR", "EUR"), valuta
koerseenheid = Decimal(valuta["quote_unit"])
assert koerseenheid == 1, valuta
oorspronkelijke_koers = Decimal(koers["value"])
verwachte_omrekening = {
    "oorspronkelijke_koers": oorspronkelijke_koers, "koersvaluta": "EUR",
    "koerseenheid": koerseenheid, "koersdatum": handelsdatum, "valutapaar": "EUR → EUR",
    "wisselkoers": Decimal(1), "fx_datum": None, "oorzaak": None,
}

def toets_koersherkomst(bewaard):
    bron = opgeslagen(bewaard)
    omrekening = bron.pop("omrekening", None)
    # Eenheid, valuta, oorsprong en iedere snapshotbron blijven exact getoetst.
    assert bron == herkomst(koers), (bron, koers)
    assert isinstance(omrekening, dict) and omrekening.keys() == verwachte_omrekening.keys(), omrekening
    omzetting = dict(omrekening)
    for veld in ("oorspronkelijke_koers", "koerseenheid", "wisselkoers"):
        omzetting[veld] = Decimal(str(omrekening[veld]))
    assert omzetting == verwachte_omrekening, (omrekening, verwachte_omrekening)

toets_koersherkomst(p0)
verwachte_p0 = oorspronkelijke_koers * koerseenheid * verwachte_omrekening["wisselkoers"]
assert binnen(detail["samenvatting"]["p0"], verwachte_p0), (detail["samenvatting"]["p0"], koers)
assert detail["samenvatting"]["p0"] != oud["samenvatting"]["p0"], "koers niet gewijzigd"
stand = detail["openingsherkomst"]["aandelen"]
assert stand["verwijzing"] == {"snapshot": "aandelen_uitstaand", "datum": dag}, stand
assert stand["reden"] == reden, stand
assert opgeslagen(stand) == herkomst(aandelen), (stand, aandelen)
assert binnen(detail["opening"]["aandelen"], aandelen["value"]), (detail["opening"], aandelen)
assert Decimal(detail["opening"]["aandelen"]) != Decimal(oud["opening"]["aandelen"]), "aandelen gelijk"
# De expliciet gekozen boekjaaromzet behoudt haar oude waarde en werkelijke periode.
omzetbron = detail["openingsherkomst"]["omzet"]
assert omzetbron["periode"]["label"] == "2025", omzetbron
assert omzetbron["reden"] == oud["openingsherkomst"]["omzet"]["reden"], omzetbron
assert Decimal(detail["opening"]["omzet"]) == Decimal(oud["opening"]["omzet"]), "omzet gewijzigd"
assert not binnen(detail["opening"]["omzet"], omzet["value"]), (detail["opening"], omzet)
# Behouden handmatige waarde.
for veld in ("cash", "bruto_schuld", "werkkapitaal"):
    assert Decimal(detail["opening"][veld]) == Decimal(oud["opening"][veld]), veld
    assert detail["openingsherkomst"][veld] == oud["openingsherkomst"][veld], veld
markt = detail["uitkeringsrendement"]["beurswaarde"]
# AF-11: P0 maal de aandelen bij P0 van het snapshot, uit proefkoers en proefaandelenstand en
# niet uit de opgeslagen P0 en aandelen: zo telt een afwijking in elk van beide mee.
verwacht = verwachte_p0 * Decimal(str(aandelen["value"]))
assert markt["status"] == "bruikbaar" and binnen(markt["bedrag"], verwacht), (markt, verwacht)
assert (markt["peildatum"], markt["valuta"]) == (handelsdatum, koers["currency"]), markt
assert markt["bron"] == ["P0 maal aandelen_uitstaand bij P0 uit het snapshot"], markt
print("KOERSHERKOMST GETOETST voor P0 en beurswaarde", handelsdatum, verwachte_omrekening["valutapaar"],
      "koerseenheid", koerseenheid, "wisselkoers", verwachte_omrekening["wisselkoers"])
pdf = request("/analyses/" + run + "/rapport.pdf")
assert pdf[0] == 200 and pdf[1] == "application/pdf" and pdf[2].startswith(b"%PDF"), pdf[:2]
# Zelfde snapshot: een ouder onder een oudere rekenversie geeft een run onder de huidige;
# diezelfde run op zijn eigen snapshot is geen variant meer.
eigen = oud["snapshot_id"]
nieuw = request("/analyses", {"ouder_id": ouder, "snapshot_id": eigen})
assert nieuw[0] == 201, nieuw
herrekend_id = json.loads(nieuw[2])["id"]
herrekend = json.loads(request("/analyses/" + herrekend_id)[2])
assert (herrekend["rekenversie"], herrekend["snapshot_id"], herrekend["ouder_id"]) == (
    CALCULATION_VERSION, eigen, ouder), herrekend
geweigerd = request("/analyses", {"ouder_id": herrekend_id, "snapshot_id": eigen})
assert geweigerd[0] == 422, geweigerd
assert json.loads(geweigerd[2])["detail"] == (
    "Een variant vereist een nieuw aannamebestand, snapshot, normen of rekenversie"), geweigerd
print("NIEUWE REKENVERSIE", herrekend_id, "op hetzelfde snapshot", herrekend["rekenversie"])
print("NIEUWE ANALYSE", run, "op later snapshot", "rekenversie", detail["rekenversie"],
      "P0", detail["samenvatting"]["p0"], "aandelen",
      detail["opening"]["aandelen"], "beurswaarde", markt["bedrag"], "PDF", len(pdf[2]), "bytes")
PY
must dc exec -T api python -c "$(cat "$scratch/na-controle.py")" "$security_id" "$na_ouder" "$na_snapshot" "$na_dag"
expect "NIEUWE ANALYSE"
na_run=$(awk '/^NIEUWE ANALYSE/ {print $3}' "$out")
run_url "Nieuwe analyse op later snapshot, variant van een ouder onder v4 (klik Rapport maken)" "$security_id" "$na_run"
na_herrekend=$(awk '/^NIEUWE REKENVERSIE/ {print $3}' "$out")
run_url "Ouder onder v4 op eigen snapshot, nu in de actieve rekenversie (klik Rapport)" "$security_id" "$na_herrekend"
# Historische K/W uit nettowinst en aandelen (begrippen-voor-het-oordeel): minstens één
# afgesloten boekjaar bruikbaar, een K/W-band met jaren en een K/W bij P0.
db_sql "SELECT jsonb_build_object(
    'kw', (SELECT jsonb_agg(jsonb_build_object('jaar', b->'jaar', 'kw', b->'multiples'->'kw'))
           FROM jsonb_array_elements(output->'historie'->'boekjaren') b),
    'kw_band', output->'historie'->'kw_band',
    'kw_p0', output->'historie'->'bij_p0'->'kw')::text FROM analytics.runs WHERE id = '$na_run'"
python3 - "$out" <<'PY' || fail "historische K/W niet gevuld"
import json, sys
with open(sys.argv[1]) as bestand:
    historie = json.loads(bestand.read().strip().splitlines()[-1])
assert any(j["kw"]["status"] == "bruikbaar" for j in historie["kw"] or []), historie["kw"]
assert historie["kw_band"]["jaren"], historie["kw_band"]
print("HISTORISCHE KW", historie["kw_band"], "P0", historie["kw_p0"])
PY
must dc exec -T api aimm analyse herhaal "$na_run"
expect "0 verschillen"
if [ "$taak" = 53-normen-per-analyse ]; then
    begin "Ahold: profiel wijzigen, variant houdt oudernormen"
    maak_profielrun
    must call_api "$security_id" normenvariant "$profiel_run"
    expect "OUDERSAMENVATTING"
    expect "STANDAARD BEWAARD"
    expect "NORMENVARIANT"
    normenvariant=$(awk '/^NORMENVARIANT/ {print $2}' "$out")
    run_url "Ahold-ouder met normen uit het profiel" "$security_id" "$profiel_run"
    run_url "Ahold-variant met dezelfde normen en herkomst" "$security_id" "$normenvariant"
fi
}

stap_verwijderen() {
begin "Analyse verwijderen via HTTP"
# De herrekende analyse heeft geen varianten: bevestigd met alleen haarzelf geeft 204, daarna
# 404. De variant van dezelfde ouder, die ouder en het snapshot van de variant blijven.
must dc exec -T api python -c '
import os, sys, urllib.error, urllib.request
effect, weg, run, ouder, bron = sys.argv[1:6]
base = "http://127.0.0.1:8000/api/v1/securities/" + effect
def request(path, method="GET"):
    req = urllib.request.Request(base + path, method=method,
        headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]})
    try:
        with urllib.request.urlopen(req, timeout=60) as answer:
            return answer.status
    except urllib.error.HTTPError as error:
        return error.code
status = request("/analyses/" + weg + "?analyses=" + weg, "DELETE")
assert status == 204, status
assert request("/analyses/" + weg) == 404
for pad in ("/analyses/" + run, "/analyses/" + ouder, "/snapshots/" + bron):
    assert request(pad) == 200, pad
print("VERWIJDERD", weg)
' "$security_id" "$na_herrekend" "$na_run" "$na_ouder" "$na_bron"
expect "VERWIJDERD"
run_url "Nieuwe analyse; kies Verwijderen bij haar snapshot" "$security_id" "$na_run"
}

stap_documentverwijderen() {
begin "Document volledig verwijderen: Proef verwijderen A weg, B bewaard"
# A en B krijgen elk één waarneming op het nieuwste boekjaar. A heeft geen tegenhouder: met de
# bevestiging van vóór de waarneming geeft verwijderen 409, met de actuele aantallen 204.
# B krijgt de getelde netto-omzet; een nieuw snapshot neemt die waarneming als bron op en
# houdt B tegen. B blijft staan.
must dc exec -T api python -c '
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1]
def request(path, data=None, method=None, raw=None, ctype="application/json"):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    body = raw if raw is not None else None if data is None else json.dumps(data).encode()
    if body is not None:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(base + path, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as answer:
            text = answer.read()
            return answer.status, json.loads(text) if text else None
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"null")
_, bevestiging = request("/confirmation")
jaar = max((p for p in bevestiging["calendar"] if p["kind"] == "boekjaar"), key=lambda p: p["end"])["label"]
rij = next(r for r in bevestiging["rows"]
           if r["concept"] == "netto_omzet" and r["period_label"] == jaar and r["values"])
telt = str(rij["values"][0]["value"])  # besluit D2: de eerste waarde telt
def proef(naam, waarde):
    query = urllib.parse.urlencode({"filename": naam + ".txt", "source_type": "presentatie"})
    status, document = request("/documents?" + query,
        raw=(naam + ": netto-omzet " + waarde + " EUR, synthetisch.\n").encode(), ctype="text/plain")
    assert status == 201, (status, document)
    for _ in range(60):  # de tekst wordt op de achtergrond uitgelezen
        if (gelezen(document["id"]).get("extraction") or {}).get("status") == "gereed":
            break
        time.sleep(1)
    return document["id"]
def waarneem(document, waarde):
    status, waarneming = request("/observations", {"concept": "netto_omzet", "period": jaar,
        "value": waarde, "currency": "EUR", "document_id": document, "position": 1,
        "reason": "proef"})
    assert status == 201, (status, waarneming)
    return waarneming["id"]
def gelezen(document):
    _, lijst = request("/documents")
    return next(d for d in lijst if d["id"] == document)
def gevolgen(document):
    return gelezen(document)["gevolgen"]
def verwijder(document, bevestigd):
    query = urllib.parse.urlencode({k: bevestigd[k] for k in ("uitkomst", "waarnemingen")})
    return request("/documents/" + document + "?" + query, method="DELETE")
a = proef("Proef verwijderen A", "1")
eerst = gevolgen(a)
assert (eerst["uitkomst"], eerst["waarnemingen"], eerst["tegenhouders"]) == ("verwijderen", 0, []), eerst
waarneem(a, "1")
status, conflict = verwijder(a, eerst)
assert status == 409 and conflict["gevolgen"]["uitkomst"] == "verwijderen", (status, conflict)
assert (conflict["gevolgen"]["waarnemingen"], conflict["gevolgen"]["tegenhouders"]) == (1, []), conflict
status, _ = verwijder(a, conflict["gevolgen"])
assert status == 204, status
assert all(d["id"] != a for d in request("/documents")[1])
b = proef("Proef verwijderen B", telt)
w = waarneem(b, telt)
status, snapshot = request("/snapshots", {})
assert status == 201, (status, snapshot)
assert any(s["source"] == "document" and s["origin"] == w
           for v in snapshot["values"] for s in v["sources"]), snapshot["values"]
tegen = gevolgen(b)["tegenhouders"]
assert [(t["soort"], t["id"]) for t in tegen] == [("snapshot", snapshot["id"])], tegen
print("DOCUMENT VERWIJDERD", a, "BEWAARD", b, "SNAPSHOT", snapshot["id"], "netto_omzet", jaar)
' "$security_id"
expect "DOCUMENT VERWIJDERD"
weg=$(awk '/^DOCUMENT VERWIJDERD/ {print $3}' "$out")
db_sql "SELECT 'ACHTERGEBLEVEN ' || ((SELECT count(*) FROM evidence.manual_observations
            WHERE document_id = '$weg') + (SELECT count(*) FROM evidence.documents WHERE id = '$weg'))"
expect "ACHTERGEBLEVEN 0"
run_urls="${run_urls}Dossier met Proef verwijderen B (Documenten): $origin/aandelen/$security_id#documenten
"
}

stap_documentketen2a() {
begin "Documentketen 2a: verschoven regel houdt documentbron, mislukte ronde houdt tekst"
# Synthetisch jaarverslag met een afwijkende netto-omzet. Een handmatige correctie op ESEF
# (1.234 mln) en de figure-run van een vaste lezer (1.234 mln) staan tegenover ESEF; volgens
# besluit D2 staat de correctie op de plaats van ESEF en telt, en de gelijke figure-waarde
# draagt haar mee. Opnieuw uitlezen zet één passage vooraan; dezelfde figure-run vindt de regel
# één passage verder. Zoals stap 3 straks leest die run onder een nieuwe leesversie (+1, alleen
# in dit proces), zodat de getelde waarde opnieuw wordt gevraagd. Draait na `documententaak`,
# omdat die alle runs op de huidige leesversie toetst.
cat >"$scratch/documentketen2a.py" <<'PYTHON'
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import aimm.evidence.api as evidence_api
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.api import DocumentReader
from aimm.evidence.contracts import (
    ExtractedText, FigureProposal, FigureReading, ObservationInput,
)

security_id = UUID(sys.argv[1])
base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[1]
def request(path, raw=None, ctype="application/json"):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    if raw is not None:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(base + path, data=raw, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as answer:
        return json.loads(answer.read())
bevestiging = request("/confirmation")
jaar = max((r for r in bevestiging["rows"] if r["concept"] == "netto_omzet" and r["period"]
            and r["period"]["kind"] == "boekjaar" and any(v["source"] == "esef" for v in r["values"])),
           key=lambda r: r["period"]["end"])["period_label"]
tekst = (f"Koninklijke Ahold Delhaize N.V., jaarverslag, synthetisch (documentketen 2a).\n\n"
         f"€ million            {jaar}\nNet sales           1,234\n")
query = urllib.parse.urlencode({"filename": "Proef documentketen 2a.txt", "source_type": "presentatie"})
document = request("/documents?" + query, raw=tekst.encode(), ctype="text/plain")
document_id = UUID(document["id"])
for _ in range(60):  # de tekst wordt op de achtergrond uitgelezen
    gelezen = next(d for d in request("/documents") if d["id"] == document["id"])
    if (gelezen.get("extraction") or {}).get("status") == "gereed":
        break
    time.sleep(1)
else:
    raise SystemExit("uitlezen niet gereed")

class VasteTekst(DocumentReader):
    def __init__(self, result):
        self.result = result
    def extract(self, document, storage_ref):
        return self.result

class VasteLezer:
    provider = "claude"
    def __init__(self, position):
        self.position = position
    def read(self, request):
        assert "netto_omzet" in {q.concept for q in request.questions}, request.questions
        return FigureReading("vast", "vaste lezer", (FigureProposal(
            "netto_omzet", jaar, self.position, "Net sales", jaar, "1,234", 1_000_000, "EUR"),),
            ("agent_message",))

runtime = Runtime(load_settings())
now = lambda: datetime.now(UTC)
def figure_run(position):
    run = use_cases.start_figure_run(runtime.evidence, security_id, document_id, "claude", now())
    done = use_cases.run_figure_run(runtime.securities, runtime.evidence, VasteLezer(position),
        security_id, document_id, run.id, now, recovery=runtime.figure_run_recovery)
    assert done is not None and done.status == "gereed", done
def uitlezen(result):
    started = use_cases.start_extraction(runtime.evidence, security_id, document_id, now())
    return use_cases.run_extraction(runtime.evidence, VasteTekst(result), security_id,
        document_id, started.run_id, now)
def automatisch():
    company_id = use_cases.get_security(runtime.securities, security_id).company_id
    with runtime.evidence() as evidence:
        return [o for o in evidence.manual_observations(company_id)
                if o.document_id == document_id and o.figure is not None]
def extractie():
    with runtime.evidence() as evidence:
        found = next(d for d in evidence.documents(security_id) if d.id == document_id)
        teksten = [evidence.passage(security_id, document_id, p).text
                   for p in range(1, found.extraction.item_count + 1)]
    return found.extraction, teksten

correctie = use_cases.record_observation(runtime.securities, runtime.evidence, security_id,
    ObservationInput("netto_omzet", jaar, "1234000000", "EUR", document_id, 1, "proef 2a",
                     corrects="esef"), now(),
    marktbegrip_lock=runtime.marktbegrip_lock)
use_cases.set_document_source(runtime.evidence, security_id, document_id, "jaarverslag", None)
figure_run(2)
(eerst,) = automatisch()

_, passages = extractie()
uitlezen(ExtractedText("vast", "1", ("Extra passage vooraan (documentketen 2a).", *passages)))
evidence_api.FIGURE_READ_VERSION += 1
figure_run(3)
(daarna,) = [o for o in automatisch() if o.withdrawn_at is None]
assert daarna.id == eerst.id, (daarna.id, eerst.id)
made = use_cases.make_snapshot(runtime.securities, runtime.evidence, security_id, None, now())
(waarde,) = [v for v in made.snapshot.values if v.concept == "netto_omzet"
             and v.period is not None and v.period.label == jaar]
assert waarde.origin == "bevestigd" and waarde.value == Decimal(1234000000), waarde
assert any(s.origin == str(correctie.id) for s in waarde.sources), waarde.sources
bronnen = [s for s in waarde.sources if s.source == "document" and s.origin == str(eerst.id)]
assert len(bronnen) == 1, waarde.sources
assert daarna.position == eerst.position + 1, (eerst.position, daarna.position)
print("CORRECTIE", correctie.id, "TELT · WAARNEMING", eerst.id, "GELIJK · POSITIE",
      eerst.position, "->", daarna.position, flush=True)
print("SNAPSHOT", made.snapshot.id, "DOCUMENTBRON", len(bronnen), bronnen[0].source_path, flush=True)

voor, tekst_voor = extractie()
mislukt = uitlezen(ExtractedText("vast", "2", (), "proef: uitlezen mislukt"))
na, tekst_na = extractie()
assert mislukt is not None and mislukt.status == "mislukt", mislukt
assert (na.item_count, na.extractor, na.extractor_version) == (
    voor.item_count, voor.extractor, voor.extractor_version), (voor, na)
assert tekst_na == tekst_voor
print("MISLUKTE RONDE: AANTAL", na.item_count, "EN", len(tekst_na), "PASSAGES GELIJK", flush=True)

# Documentketen 2b: een handmatige waarneming en een notitie op de verschoven omzetpassage
# (passage 3) en een tweede waarneming op de kop (passage 2), zonder nieuwe cijferrun.
from aimm.equity_intelligence.contracts import NoteInput

omzet, kop = daarna.position, daarna.position - 1
handmatig = use_cases.record_observation(runtime.securities, runtime.evidence, security_id,
    ObservationInput("netto_omzet", jaar, "1234000000", "EUR", document_id, omzet, "proef 2b"),
    now(), marktbegrip_lock=runtime.marktbegrip_lock)
weg = use_cases.record_observation(runtime.securities, runtime.evidence, security_id,
    ObservationInput("netto_omzet", jaar, "1000000000", "EUR", document_id, kop,
                     "proef 2b: tekst verdwijnt"), now(), marktbegrip_lock=runtime.marktbegrip_lock)
assert handmatig.quote and weg.quote, (handmatig.quote, weg.quote)
inhoud = {"type": "doc", "content": [{"type": "paragraph", "content": [
    {"type": "text", "text": "Omzet (documentketen 2b): "},
    {"type": "sourceReference", "attrs": {"documentId": str(document_id), "position": omzet}}]}]}
notitie = use_cases.create_note(runtime.securities, runtime.equity_intelligence, runtime.evidence,
    security_id, NoteInput("Proef documentketen 2b", inhoud), now())
waarden = {"AUTOMATISCH": daarna.id, "HANDMATIG": handmatig.id, "ZONDER TEKST": weg.id}

def vindplaatsen(fase):
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, now())
    gevonden = {naam: view.locations.get(i) for naam, i in waarden.items()}
    (bron,) = use_cases.get_note(runtime.equity_intelligence, runtime.evidence, security_id,
                                 notitie.id).sources
    gevonden["NOTITIE"] = bron.found_position
    snapshot = use_cases.snapshot(runtime.securities, runtime.evidence, security_id,
                                  made.snapshot.id)
    plekken = use_cases.snapshot_locations(runtime.evidence, snapshot)
    gevonden["SNAPSHOT"] = next(plekken.get((s.document_id, s.position, s.quote))
        for v in snapshot.values for s in v.sources
        if s.source == "document" and s.origin == str(daarna.id) and s.quote is not None)
    for naam, plek in gevonden.items():
        tekst = "citaat ontbreekt" if plek is None else f"passage {plek}"
        print(f"VINDPLAATS {fase} · {naam}:", tekst, flush=True)
    return gevonden

assert set(vindplaatsen("VOOR SAMENVOEGEN").values()) == {omzet, kop}
_, passages = extractie()
samen = (*passages[: kop - 1], passages[kop - 1] + "\n\n" + passages[omzet - 1], *passages[omzet:])
uitlezen(ExtractedText("vast", "3", samen))
na_samen = vindplaatsen("NA SAMENVOEGEN")
assert set(na_samen.values()) == {kop}, na_samen
zonder_kop = (*samen[: kop - 1], passages[omzet - 1], *samen[kop:])
uitlezen(ExtractedText("vast", "4", zonder_kop))
na_weg = vindplaatsen("NA WEGHALEN KOP")
assert na_weg.pop("ZONDER TEKST") is None and set(na_weg.values()) == {kop}, na_weg
print("OMZETPASSAGE", kop, "·", " ".join(daarna.quote.split()) if daarna.quote else "", flush=True)

# Een cijferrun die vóór een nieuwe uitleesronde start, legt niets vast.
class LosseLezer(VasteLezer):
    def read(self, request):
        return FigureReading("vast", "vaste lezer", (FigureProposal(
            "netto_omzet", jaar, self.position, "Net sales", jaar, "1,234", 1_000_000, "EUR"),),
            ("agent_message",))

voor_run = automatisch()
run = use_cases.start_figure_run(runtime.evidence, security_id, document_id, "claude", now())
uitlezen(ExtractedText("vast", "5", zonder_kop))
klaar = use_cases.run_figure_run(runtime.securities, runtime.evidence, LosseLezer(kop),
    security_id, document_id, run.id, now, recovery=runtime.figure_run_recovery)
assert klaar is not None and klaar.status == "mislukt", klaar
assert automatisch() == voor_run
print("CIJFERRUN", klaar.status, "·", klaar.reason, "· WAARDEN GELIJK", flush=True)
runtime.dispose()
PYTHON
documentketen2a() { dc exec -T api python - "$security_id" <"$scratch/documentketen2a.py"; }
must documentketen2a
expect "POSITIE"
expect "DOCUMENTBRON 1"
expect "PASSAGES GELIJK"
expect "VINDPLAATS NA WEGHALEN KOP · ZONDER TEKST: citaat ontbreekt"
expect "CIJFERRUN mislukt · document intussen opnieuw uitgelezen"
run_urls="${run_urls}Bevestiging van Ahold (netto-omzet, correctie uit documentketen 2a): $origin/aandelen/$security_id#bevestiging
Notities van Ahold (Proef documentketen 2b): $origin/aandelen/$security_id#notities
Snapshots van Ahold (snapshot uit documentketen 2a): $origin/aandelen/$security_id#snapshots
Documenten van Ahold (mislukte cijferrun, Proef documentketen 2a.txt): $origin/aandelen/$security_id#documenten
"
}

stap_broncontroleopdracht() {
begin "Broncontrole-opdracht: eerste bronpost omzet met één bron nalezen in een extra document"
# Ahold met de boekjaaromzet uit het snapshot. Heeft die al twee bronnen, dan zet de proef haar
# klaar: de EODHD-jaarwaarde wijkt 2% af (buiten 0,5%), zodat alleen ESEF haar draagt; aan
# het eind van de stap, of bij een fout, staat EODHD terug. Een vaste lezer leest een synthetisch jaarverslag via
# de use-case achter de knop; daarna een nieuwe analyse. Proef B laat de knop voor Erwin staan.
cat >"$scratch/broncontrole-opdracht.py" <<'PYTHON'
import json, os, sys, time, urllib.parse, urllib.request
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from aimm.application import analysis_read, broncontrole_opdracht, use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.contracts import FigureProposal, FigureReading, ObservationInput

modus, security_id = sys.argv[1], UUID(sys.argv[2])
runtime = Runtime(load_settings())
now = lambda: datetime.now(UTC)
base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[2]
def request(path, data=None, raw=None, ctype="application/json"):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    body = raw if raw is not None else None if data is None else json.dumps(data).encode()
    if body is not None:
        headers["Content-Type"] = ctype
    with urllib.request.urlopen(urllib.request.Request(base + path, data=body, headers=headers),
                                timeout=180) as answer:
        return json.loads(answer.read())

def jaaromzet(snapshot_id):
    snapshot = use_cases.snapshot(runtime.securities, runtime.evidence, security_id, snapshot_id)
    jaren = [v for v in snapshot.values if v.concept == "netto_omzet" and v.period is not None
             and v.period.kind == "boekjaar"]
    return snapshot, max(jaren, key=lambda v: v.period.end)

def eerste(run_id):
    """De eerste bronpost; stopt met status en redenen als de broncontrole er geen heeft."""
    analyse = analysis_read.analyse(runtime.dossier, run_id, effect_id=security_id)
    controle = analyse.broncontrole or {}
    post = next((p for p in controle.get("posten", []) if p["afstand"] is not None), None)
    print("BRONCONTROLE", run_id, controle.get("status"), "· eerste post",
          None if post is None else f'{post["post"]} {post["zekerheid"]}', flush=True)
    if controle.get("status") != "bruikbaar" or post is None:
        raise SystemExit(f"Geen eerste bronpost: broncontrole {controle.get('status')}, "
                         f"redenen {controle.get('redenen')}")
    return analyse, post

if modus == "omzet":
    _, omzet = jaaromzet(UUID(sys.argv[3]))
    print("OMZET", omzet.period.label, omzet.period.end, omzet.value, "BRONNEN",
          len(omzet.sources), *(s.source for s in omzet.sources), flush=True)
    runtime.dispose()
    sys.exit(0)

run_id = UUID(sys.argv[3])
if modus == "nieuw":
    nieuw = request("/analyses", {"ouder_id": str(run_id), "snapshot_id": sys.argv[4]})
    _, post = eerste(UUID(nieuw["id"]))
    assert post["post"] == "opening.omzet" and post["zekerheid"] == "bevestigd", post
    print("NIEUWE ANALYSE", nieuw["id"], "· omzet zekerheid", post["zekerheid"], "·", post["herkomst"],
          flush=True)
    runtime.dispose()
    sys.exit(0)

label = sys.argv[4]
analyse, post = eerste(run_id)
assert post["post"] == "opening.omzet" and post["zekerheid"] == "één bron", post
snapshot, omzet = jaaromzet(analyse.snapshot_id)
waarde = Decimal(str(post["waarde"]))
assert waarde == omzet.value and waarde % 1_000_000 == 0, (waarde, omzet.value)
getoond = f"{int(waarde / 1_000_000):,}"
print("EERSTE BRONPOST opening.omzet", label, waarde, "· zekerheid", post["zekerheid"], flush=True)
# Een gelijke waarde van een ander begrip over hetzelfde boekjaar laat het proefdocument bij
# dat boekjaar horen, zoals de pensioenpost bij het Q4-bericht.
ander = next(v for v in snapshot.values if v.period is not None and v.period.label == label
             and v.unit == "bedrag" and v.currency and v.concept != "netto_omzet"
             and any(s.source == "esef" for s in v.sources))

def proefdocument(naam):
    tekst = (f"Koninklijke Ahold Delhaize N.V., jaarverslag, synthetisch ({naam}).\n\n"
             f"€ million            {label}\nNet sales           {getoond}\n")
    query = urllib.parse.urlencode({"filename": f"Proef {naam}.txt", "source_type": "presentatie"})
    document = request("/documents?" + query, raw=tekst.encode(), ctype="text/plain")
    for _ in range(60):
        gelezen = next(d for d in request("/documents") if d["id"] == document["id"])
        if (gelezen.get("extraction") or {}).get("status") == "gereed":
            break
        time.sleep(1)
    else:
        raise SystemExit("uitlezen niet gereed")
    document_id = UUID(document["id"])
    use_cases.set_document_source(runtime.evidence, security_id, document_id, "jaarverslag", None)
    use_cases.record_observation(runtime.securities, runtime.evidence, security_id,
        ObservationInput(ander.concept, label, str(ander.value), ander.currency, document_id, 1,
                         "proef broncontrole-opdracht: document over dit boekjaar"), now(),
        marktbegrip_lock=runtime.marktbegrip_lock)
    return document_id

class VasteLezer:
    provider = "claude"
    gevraagd = set()
    def read(self, request):
        vragen = {(q.concept, q.period) for q in request.questions}
        assert ("netto_omzet", label) in vragen, vragen
        self.gevraagd |= vragen
        for i, pagina in enumerate(request.pages):
            if any("Net sales" in regel and getoond in regel for regel in pagina.splitlines()):
                return FigureReading("vast", "vaste lezer", (FigureProposal(
                    "netto_omzet", label, request.first + i, "Net sales", label, getoond,
                    1_000_000, "EUR"),), ("agent_message",))
        return FigureReading("vast", "vaste lezer", (), ("agent_message",))

proef_a = proefdocument("broncontrole-opdracht A")
opdracht = analysis_read.analyse(runtime.dossier, run_id, effect_id=security_id).broncontrole_opdracht
assert opdracht is not None and opdracht.documenten >= 1, opdracht
print("KNOP Laat omzet controleren ·", opdracht.documenten, "document(en) voor", opdracht.periode,
      flush=True)
runs, extra = broncontrole_opdracht.start(runtime.dossier, security_id, run_id, "claude", now())
print("CIJFERRUN GESTART", len(runs), "· EXTRA VRAAG", *(f"{c} {p}" for c, p in extra), flush=True)
lezer = VasteLezer()
for run in runs:
    klaar = use_cases.run_figure_run(runtime.securities, runtime.evidence, lezer, security_id,
        run.document_id, run.id, now, recovery=runtime.figure_run_recovery, extra=extra)
    assert klaar is not None and klaar.status == "gereed", klaar
assert ("netto_omzet", label) in lezer.gevraagd
view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, now())
(rij,) = [r for r in view.overview.rows if r.concept == "netto_omzet" and r.period is not None
          and r.period.label == label]
(documentwaarde,) = [v for v in rij.values if v.value.source == "document"
                     and v.observation is not None and v.observation.document_id == proef_a]
citaat = " ".join((documentwaarde.observation.quote or "").split())
assert documentwaarde.observation.value == waarde and getoond in citaat, (documentwaarde, citaat)
print("DOCUMENTWAARDE IN BEVESTIGING", documentwaarde.observation.value, "· CITAAT", citaat,
      flush=True)
proefdocument("broncontrole-opdracht B")
opdracht = analysis_read.analyse(runtime.dossier, run_id, effect_id=security_id).broncontrole_opdracht
assert opdracht is not None and opdracht.documenten >= 1, opdracht
print("KNOP VOOR ERWIN: Proef broncontrole-opdracht B.txt", flush=True)
runtime.dispose()
PYTHON
opdracht_py() { dc exec -T api python - "$@" <"$scratch/broncontrole-opdracht.py"; }
# De boekjaaromzet van Ahold in ESEF en EODHD (beide in evidence.financial_observations);
# $1 is de bron: 'esef' of 'fundamentals' (EODHD).
omzetrijen() {
    printf "%s" "concept = 'netto_omzet' AND period_kind = 'boekjaar'
        AND provider_key BETWEEN DATE '2025-12-28' - 40 AND DATE '2025-12-28' + 40
        AND delivery_id IN (SELECT d.id FROM evidence.deliveries d
            JOIN securities.listings l ON l.id = d.listing_id
            WHERE d.dataset = '$1' AND l.security_id = '$security_id')"
}
# Herkennen en herstellen: een eerdere proef verschoof ESEF én EODHD met 1 mln en zette niet
# terug (92.353 mln in beide). De opgegeven omzet 2025 is 92.352 mln.
for bron in esef fundamentals; do
    db_sql "UPDATE evidence.financial_observations SET value = 92352000000
            WHERE value = 92353000000 AND $(omzetrijen "$bron")"
done
must opdracht_py omzet "$security_id" "$snapshot_id"
bronsnapshot=$snapshot_id
read -r _ omzetlabel omzeteinde omzetwaarde _ omzetbronnen _ <<EOF_OMZET
$(grep '^OMZET ' "$out")
EOF_OMZET
# Klaarzetten: de EODHD-jaarwaarde wijkt 2% af, buiten de tolerantie van 0,5% waarmee bronnen
# als gelijk tellen, zodat alleen ESEF de omzet draagt. De EXIT-trap zet haar altijd terug,
# ook als de proef halverwege faalt, en houdt de exitstatus van de proef.
verschuiving=
eodhd_terug() {
    [ -n "$verschuiving" ] || return 0
    teruggezet=$(dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh \
        "UPDATE evidence.financial_observations SET value = value - $verschuiving
         WHERE value = $omzetwaarde + $verschuiving AND $(omzetrijen fundamentals)" 2>&1) ||
        teruggezet="mislukt: $teruggezet"
    say "EODHD-omzet teruggezet ($verschuiving eraf): $teruggezet"
    verschuiving=
}
if [ "${omzetbronnen:-0}" -ge 2 ]; then
    verschuiving=$(awk -v w="$omzetwaarde" 'BEGIN { printf "%d", w / 50 }')
    trap 'proefstatus=$?; set +e; eodhd_terug; (exit "$proefstatus"); cleanup' EXIT
    db_sql "UPDATE evidence.financial_observations SET value = value + $verschuiving
            WHERE value = $omzetwaarde AND $(omzetrijen fundamentals)"
    expect_not "UPDATE 0"
    must call_api "$security_id" snapshot
    bronsnapshot=$(cat "$out")
    must opdracht_py omzet "$security_id" "$bronsnapshot"
    expect "BRONNEN 1 esef"
fi
# De EV/EBITDA-variant van de keten (maak_verkoopvariant ev) met de omzet als verwijzing naar het
# boekjaar. Met de basisaannames en met die variant is de broncontrole op deze data
# 'geblokkeerd': in 'negatief' zakt de kas in jaar 2-4 onder de buffer van 2,5 mld (buffertekort),
# zodat geen post een afstand heeft. Een lagere buffer geeft een financieringstekort, omdat de kas
# zelf opraakt. De kleinste aanpassing die de broncontrole bruikbaar maakt: in 'negatief' 1 mld
# extra nieuwe schuld per jaar vanaf jaar 2. Op de Ahold-data is omzet dan de eerste bronpost.
{ tr -d '\n' <"$aannames"; printf '\n'; } | maak_verkoopvariant ev >"$scratch/broncontrole-ev.json"
python3 - "$scratch/broncontrole-ev.json" "$omzetlabel" <<'PY' >"$scratch/broncontrole-opdracht.json"
import json, sys
from decimal import Decimal
with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand, parse_float=Decimal)
aannames["opening"]["omzet"] = {"snapshot": "netto_omzet", "periode": sys.argv[2]}
(negatief,) = [s for s in aannames["scenarios"] if s["rol"] == "negatief"]
for jaar in negatief["jaren"][1:]:
    schuld = jaar["nieuwe_schuld"]
    waarde = schuld["waarde"] if isinstance(schuld, dict) else schuld
    jaar["nieuwe_schuld"] = {
        "waarde": str(Decimal(str(waarde)) + 1_000_000_000),
        "reden": "Proef broncontrole-opdracht: 1 mld extra schuld houdt negatief boven de buffer.",
    }
print(json.dumps(aannames, default=str))
PY
must analyse_stdin "$scratch/broncontrole-opdracht.json" run --effect "$security_id" --snapshot "$bronsnapshot"
bron_run=$(awk '/^Run / {print $2}' "$out")
say "Run voor Erwin (knop bij Eerste broncontrole): $origin/aandelen/$security_id#analyse/$bron_run"
must opdracht_py lezen "$security_id" "$bron_run" "$omzetlabel"
expect "EERSTE BRONPOST opening.omzet"
expect "CIJFERRUN GESTART"
expect "EXTRA VRAAG netto_omzet $omzetlabel"
expect "DOCUMENTWAARDE IN BEVESTIGING"
expect "KNOP VOOR ERWIN"
must call_api "$security_id" snapshot
nieuw_snapshot=$(cat "$out")
must opdracht_py nieuw "$security_id" "$bron_run" "$nieuw_snapshot"
expect "omzet zekerheid bevestigd"
nieuw_run=$(awk '/^NIEUWE ANALYSE / {print $3}' "$out")
geschoven=$verschuiving
eodhd_terug
trap cleanup EXIT
if [ -n "$geschoven" ]; then
    db_sql "SELECT 'EODHD-OMZET TERUGGEZET ' || count(*) FROM evidence.financial_observations
            WHERE value = $omzetwaarde AND $(omzetrijen fundamentals)"
    expect_not "TERUGGEZET 0"
fi
run_url "Ahold broncontrole-opdracht: knop ‘Laat omzet controleren’ bij Eerste broncontrole (Waarom deze uitkomst)" "$security_id" "$bron_run"
run_url "Ahold broncontrole-opdracht: nieuwe analyse, omzet ‘bevestigd’ (klap Alle posten uit)" "$security_id" "$nieuw_run"
run_urls="${run_urls}Bevestiging van Ahold (netto-omzet $omzetlabel, documentwaarde uit Proef broncontrole-opdracht A): $origin/aandelen/$security_id#bevestiging
"
}

stap_automatischnalezen() {
begin "Automatisch nalezen: de gewone cijferrun leest een omzet met één bron na en bevestigt binnen 0,5%"
# Ahold-omzet over het laatste vereiste boekjaar met een EODHD-waarde. Draagt ESEF haar mee, dan
# zet de proef die ESEF-rijen tijdelijk buiten de import (normalisatieversie + 1000); de
# documentwaarden en correcties van eerdere stappen (een volledige ketenproef) trekt zij
# tijdelijk in met een eigen reden. Zo draagt alleen EODHD haar; aan het eind van de stap, of bij een
# fout, staat alles terug. Een
# synthetisch jaarverslag noemt de omzet 0,3% lager; de gewone cijferrun (zonder knop en zonder
# extra vraag) leest het met een vaste lezer in plaats van het model.
cat >"$scratch/automatisch-nalezen.py" <<'PYTHON'
import json, os, sys, time, urllib.parse, urllib.request
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.contracts import FigureProposal, FigureReading

modus, security_id = sys.argv[1], UUID(sys.argv[2])
runtime = Runtime(load_settings())
now = lambda: datetime.now(UTC)
base = "http://127.0.0.1:8000/api/v1/securities/" + sys.argv[2]
def request(path, data=None, raw=None, ctype="application/json"):
    headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"]}
    body = raw if raw is not None else None if data is None else json.dumps(data).encode()
    if body is not None:
        headers["Content-Type"] = ctype
    with urllib.request.urlopen(urllib.request.Request(base + path, data=body, headers=headers),
                                timeout=180) as answer:
        return json.loads(answer.read())

def rijen():
    view = use_cases.confirmation(runtime.securities, runtime.evidence, security_id, now())
    return [r for r in view.overview.rows if r.concept == "netto_omzet" and r.required
            and r.period is not None and r.period.kind == "boekjaar" and r.calendar_label]

def rij(label):
    (gevonden,) = [r for r in rijen() if r.calendar_label == label]
    return gevonden

def bronnen(r):
    return sorted(v.value.source for v in r.values)

if modus == "kies":
    kandidaten = [r for r in rijen() if "eodhd" in bronnen(r)]
    if not kandidaten:
        raise SystemExit("Geen vereiste boekjaaromzet met EODHD: "
                         + "; ".join(f"{r.calendar_label} {r.status} {bronnen(r)}" for r in rijen()))
    gekozen = max(kandidaten, key=lambda r: r.period.end)
    (eodhd,) = [v.value for v in gekozen.values if v.value.source == "eodhd"]
    print("OMZET", gekozen.calendar_label, gekozen.period.end, eodhd.observation.value,
          "BRONNEN", *bronnen(gekozen), flush=True)
    runtime.dispose()
    sys.exit(0)

label = sys.argv[3]
if modus == "na":
    gevonden = rij(label)
    print("NA TERUGZETTEN omzet", label, "status", gevonden.status, "bronnen", *bronnen(gevonden),
          flush=True)
    # Met teruggezette documentwaarden of correcties van eerdere stappen telt weer de bronvolgorde.
    assert sys.argv[4] != "streng" or gevonden.status == "bevestigd", gevonden.status
    runtime.dispose()
    sys.exit(0)

gevonden = rij(label)
assert (gevonden.status, bronnen(gevonden)) == ("leidend", ["eodhd"]), (gevonden.status,
                                                                       bronnen(gevonden))
(eodhd,) = [v.value for v in gevonden.values]
waarde = eodhd.observation.value
documentmln = (waarde / 1_000_000 * Decimal("0.997")).quantize(Decimal(1))
afwijking = (waarde - documentmln * 1_000_000) / waarde
assert Decimal("0.0025") < afwijking < Decimal("0.005"), afwijking
getoond = f"{int(documentmln):,}"
print("OMZET", label, "ALLEEN EODHD", waarde, "· status", gevonden.status, "· document", getoond,
      f"mln ({afwijking:.4%} lager)", flush=True)

tekst = (f"Koninklijke Ahold Delhaize N.V., jaarverslag, synthetisch (automatisch nalezen).\n\n"
         f"€ million            {label}\nNet sales           {getoond}\n")
query = urllib.parse.urlencode({"filename": "Proef automatisch nalezen.txt",
                                "source_type": "presentatie"})
document = request("/documents?" + query, raw=tekst.encode(), ctype="text/plain")
for _ in range(60):
    gelezen = next(d for d in request("/documents") if d["id"] == document["id"])
    if (gelezen.get("extraction") or {}).get("status") == "gereed":
        break
    time.sleep(1)
else:
    raise SystemExit("uitlezen niet gereed")
document_id = UUID(document["id"])
use_cases.set_document_source(runtime.evidence, security_id, document_id, "jaarverslag", None)

class VasteLezer:
    provider = "claude"
    vragen = set()
    extra = ()
    def read(self, request):
        self.vragen |= {(q.concept, q.period) for q in request.questions}
        self.extra += request.extra
        for i, pagina in enumerate(request.pages):
            if any("Net sales" in regel and getoond in regel for regel in pagina.splitlines()):
                return FigureReading("vast", "vaste lezer", (FigureProposal(
                    "netto_omzet", label, request.first + i, "Net sales", label, getoond,
                    1_000_000, "EUR"),), ("agent_message",))
        return FigureReading("vast", "vaste lezer", (), ("agent_message",))

# De gewone cijferrun, zoals na het toevoegen van een jaarverslag: zonder extra vraag.
lezer = VasteLezer()
run = use_cases.start_figure_run(runtime.evidence, security_id, document_id, "claude", now())
klaar = use_cases.run_figure_run(runtime.securities, runtime.evidence, lezer, security_id,
    document_id, run.id, now, recovery=runtime.figure_run_recovery)
assert klaar is not None and klaar.status == "gereed", klaar
assert ("netto_omzet", label) in lezer.vragen and lezer.extra == (), (lezer.vragen, lezer.extra)
print("GEWONE CIJFERRUN", run.id, "· EXTRA VRAAG netto_omzet", label, "(leidend, alleen EODHD) ·",
      len(lezer.vragen), "combinaties gevraagd", flush=True)
gevonden = rij(label)
(documentwaarde,) = [v for v in gevonden.values if v.value.source == "document"
                     and v.observation is not None and v.observation.document_id == document_id]
citaat = " ".join((documentwaarde.observation.quote or "").split())
assert documentwaarde.observation.value == documentmln * 1_000_000 and getoond in citaat, (
    documentwaarde, citaat)
print("DOCUMENTWAARDE IN BEVESTIGING", documentwaarde.observation.value, "· CITAAT", citaat,
      flush=True)
assert gevonden.status == "bevestigd" and gevonden.usable, gevonden.status
print("STATUS bevestigd · omzet", label, "· bronnen", *bronnen(gevonden), flush=True)
runtime.dispose()
PYTHON
nalezen_py() { dc exec -T api python - "$@" <"$scratch/automatisch-nalezen.py"; }
must nalezen_py kies "$security_id"
read -r _ nalezenlabel nalezeneinde _ _ nalezenbronnen <<EOF_NALEZEN
$(grep '^OMZET ' "$out")
EOF_NALEZEN
# De ESEF-boekjaaromzet van Ahold rond het gekozen boekjaareinde, ook als vergelijkend cijfer.
esef_omzet() {
    printf "%s" "concept = 'netto_omzet' AND period_kind = 'boekjaar'
        AND provider_key BETWEEN DATE '$nalezeneinde' - 40 AND DATE '$nalezeneinde' + 40
        AND delivery_id IN (SELECT d.id FROM evidence.deliveries d
            JOIN securities.listings l ON l.id = d.listing_id
            WHERE d.dataset = 'esef' AND l.security_id = '$security_id')"
}
# De documentwaarden van Ahold voor deze omzet; $1 is de tabelalias.
nalezen_eigen() {
    printf "%s" "$1.concept = 'netto_omzet' AND $1.period_kind = 'boekjaar'
        AND $1.period_label = '$nalezenlabel'
        AND $1.company_id = (SELECT company_id FROM securities.securities WHERE id = '$security_id')"
}
nalezen_reden="proef automatisch nalezen: tijdelijk ingetrokken"
verborgen=
nalezen_terug() {
    [ -n "$verborgen" ] || return 0
    teruggezet=$(dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh \
        "UPDATE evidence.financial_observations SET normalization_version = normalization_version - 1000
         WHERE normalization_version >= 1000 AND $(esef_omzet);
         DELETE FROM evidence.observation_withdrawals WHERE reason = '$nalezen_reden'" 2>&1) ||
        teruggezet="mislukt: $teruggezet"
    say "Omzet $nalezenlabel teruggezet (ESEF, documentwaarden): $teruggezet"
    verborgen=
}
verborgen=ja
trap 'proefstatus=$?; set +e; nalezen_terug; (exit "$proefstatus"); cleanup' EXIT
case " $nalezenbronnen " in
*" esef "*)
    db_sql "UPDATE evidence.financial_observations SET normalization_version = normalization_version + 1000
            WHERE normalization_version < 1000 AND $(esef_omzet)"
    expect_not "UPDATE 0"
    ;;
esac
db_sql "INSERT INTO evidence.observation_withdrawals (observation_id, reason)
        SELECT o.id, '$nalezen_reden' FROM evidence.manual_observations o
        WHERE $(nalezen_eigen o) AND NOT EXISTS (
            SELECT 1 FROM evidence.observation_withdrawals w WHERE w.observation_id = o.id);
        SELECT 'TIJDELIJK INGETROKKEN ' || (SELECT count(*) FROM evidence.observation_withdrawals
            WHERE reason = '$nalezen_reden')"
nalezen_ingetrokken=$(sed -n 's/^TIJDELIJK INGETROKKEN //p' "$out")
say "Omzet $nalezenlabel: $nalezen_ingetrokken documentwaarde(n) van eerdere stappen tijdelijk ingetrokken"
must nalezen_py lezen "$security_id" "$nalezenlabel"
expect "ALLEEN EODHD"
expect "EXTRA VRAAG netto_omzet $nalezenlabel"
expect "DOCUMENTWAARDE IN BEVESTIGING"
expect "STATUS bevestigd"
nalezen_terug
trap cleanup EXIT
db_sql "SELECT 'NOG VERBORGEN ' || (SELECT count(*) FROM evidence.financial_observations
            WHERE normalization_version >= 1000 AND $(esef_omzet))
        + (SELECT count(*) FROM evidence.observation_withdrawals WHERE reason = '$nalezen_reden')"
expect "NOG VERBORGEN 0"
streng=streng
[ "${nalezen_ingetrokken:-0}" = 0 ] || streng=los
must nalezen_py na "$security_id" "$nalezenlabel" "$streng"
say "Bevestiging voor Erwin (netto-omzet $nalezenlabel, documentwaarde uit Proef automatisch nalezen.txt, ‘bevestigd’): $origin/aandelen/$security_id#bevestiging"
}

maak_profielrun() {
    python3 - "$aannames" <<'PY' >"$scratch/ahold-beslisprofiel.json"
import json, sys
with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand)
for veld in ("q", "houdgrens", "verliesbudget", "concentratiegrens"):
    aannames.pop(veld, None)
print(json.dumps(aannames))
PY
    must analyse_stdin "$scratch/ahold-beslisprofiel.json" run --effect "$security_id" --snapshot "$snapshot_id"
    profiel_run=$(awk '/^Run / {print $2}' "$out")
}

stap_profiel() {
    begin "Ahold-run met persoonlijke normen uit Beheer"
    maak_profielrun
    must call_api beslisprofiel
    cp "$out" "$scratch/beslisprofiel.json"
    must call_api "$security_id" analyse "$profiel_run"
    cp "$out" "$scratch/profiel-run.json"
    # run leest stdin uit /dev/null; de controle staat daarom in een bestand.
    cat >"$scratch/profiel-controle.py" <<'PY'
import json, sys
from decimal import Decimal
with open(sys.argv[1]) as bestand:
    profiel = json.load(bestand)
assert {veld: Decimal(waarde) for veld, waarde in profiel.items()} == {
    "q": Decimal(".10"), "houdgrens": Decimal(".05"),
    "verliesbudget": Decimal(".04"), "concentratiegrens": Decimal(".10"),
}, profiel
with open(sys.argv[2]) as bestand:
    analyse = json.load(bestand)
assert analyse["rekenversie"] == 18, analyse["rekenversie"]
assert Decimal(analyse["samenvatting"]["q"]) == Decimal(profiel["q"])
assert Decimal(analyse["houdgrens"]["waarde"]) == Decimal(profiel["houdgrens"])
for veld in ("houdgrens", "houdprijs", "modelzone"):
    maat = analyse[veld]
    assert maat["waarde"] is not None or maat["status"] and maat["redenen"], (veld, maat)
    print(veld, maat)
print("Standaardprofiel", profiel)
PY
    must python3 "$scratch/profiel-controle.py" "$scratch/beslisprofiel.json" "$scratch/profiel-run.json"
    expect "Standaardprofiel"
    run_url "Ahold met persoonlijke normen" "$security_id" "$profiel_run"
}

rapportproef_model() {
    must python_stdin "$1" '
import sys
from uuid import UUID
from aimm.analytics.api import bereken
from aimm.analytics.runs import json_tekst, json_waarde, lees_document, los_op
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.use_cases import snapshot_invoer

effect, snapshot_id = map(UUID, sys.argv[1:])
aannames = lees_document(sys.stdin.read())
runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        security = dossier.securities.get_security(effect)
        snapshot = dossier.evidence.snapshot(security.company_id, snapshot_id)
        invoer, _ = los_op(aannames, snapshot_invoer(dossier, snapshot), dossier.analytics.profiel())
    proef = bereken(invoer)
    assert proef.gewogen.koopgrens.status == "bruikbaar", proef.gewogen.koopgrens
    assert proef.gewogen.irr.status == "bruikbaar", proef.gewogen.irr
    print(json_tekst(json_waarde({
        "p0": invoer.p0,
        "irr": proef.gewogen.irr.waarde,
        "scenarios": invoer.scenarios,
        "bruggen": {s.rol: s.horizonbrug for s in proef.scenarios},
    })))
finally:
    runtime.dispose()
' "$security_id" "$snapshot_id"
    cp "$out" "$2"
}

stap_uitkering() {
    begin "Ahold-run met uitgifte, centrale zone KOPEN en twee gevoeligheden"
    # Alleen voor de rapportproef: stel in Negatief, Bescheiden tegenvaller en Basis een deel
    # van de investeringen uit. Zo blijft elk jaar ruimte boven de bestaande kasbuffer, is de
    # koopgrens niet geblokkeerd en is FCFE op H positief.
    python3 - "$aannames" <<'PY' >"$scratch/rapportproef-aannames.json"
import json, sys

with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand)
for scenario in aannames["scenarios"]:
    if scenario["rol"] not in ("negatief", "bescheiden tegenvaller", "basis"):
        continue
    for jaar in scenario["jaren"]:
        jaar["capexratio"] = {
            "waarde": ".03",
            "reden": "Proefinvoer Ahold-rapport: elk jaar gaat een deel van de investeringen "
                     "uit, zodat de kasbuffer in elk jaar blijft staan.",
        }
print(json.dumps(aannames))
PY
    rapportproef_model "$scratch/rapportproef-aannames.json" "$scratch/rapportproef-economisch.json"
    # Proefinvoer: q en houdgrens rond de centrale IRR, zodat de centrale zone KOPEN is
    # en een hogere koopnorm HOUDEN geeft. De uitkeringen zijn proefbedragen over het
    # afgesloten boekjaar 2025, zonder agentdatum en beurswaarde: AIMM dateert ze met de
    # bewezen beschikbaarheid uit het snapshot en rekent P0 maal de aandelen bij P0.
    python3 - "$scratch/rapportproef-aannames.json" "$scratch/rapportproef-economisch.json" \
        <<'PY' >"$scratch/ahold-uitkeringen.json"
import json, sys
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand)
with open(sys.argv[2]) as bestand:
    irr = json.load(bestand, parse_float=Decimal)["irr"]
q = irr.quantize(Decimal(".001"), ROUND_FLOOR) - Decimal(".001")
hoog = irr.quantize(Decimal(".001"), ROUND_CEILING) + Decimal(".01")
assert Decimal(0) < q and hoog <= 1, irr
reden = "Proefinvoer acceptatie R1-herstel."
bron = {"periode": "2025", "bron": ["Proefinvoer acceptatie R1-herstel"],
        "grondslag": "gerealiseerd", "valuta": "EUR"}
aannames |= {
    "q": {"waarde": str(q), "reden": reden + " Koopnorm net onder de centrale IRR."},
    "houdgrens": {"waarde": str(q / 2), "reden": reden},
    "uitkeringen": {"waarde": {
        # JSON-getallen: lees_document leest ze als Decimal.
        "dividend": bron | {"bedrag": 1.17},
        "inkoop": bron | {"bedrag": 1000},
        "uitgifte": bron | {"transacties": [
            {"soort": "aandelenbeloning", "aantal": 2.5, "prijs": 30},
            {"soort": "kasbeloning"}]},
    }, "reden": reden},
    "gevoeligheden": [
        {"waarde": {"naam": "Hogere koopnorm", "wijzigingen": {"q": str(hoog)}},
         "reden": reden + " Koopnorm boven de centrale IRR."},
        {"waarde": {"naam": "Financiering Tesco-overname", "wijzigingen": {
            "beslissende_lacunes": ["Financiering van de Tesco-overname niet vastgesteld."]}},
         "reden": reden + " Financiering als voorbehoud bij de berekende modelzone."},
    ],
}
print(json.dumps(aannames))
PY
    must analyse_stdin "$scratch/ahold-uitkeringen.json" run --effect "$security_id" --snapshot "$snapshot_id"
    uitkering_run=$(awk '/^Run / {print $2}' "$out")
    must call_api "$security_id" analyse "$uitkering_run"
    cp "$out" "$scratch/uitkering-run.json"
    cat >"$scratch/uitkering-controle.py" <<'PY'
import json, sys
from decimal import ROUND_HALF_UP, Decimal
with open(sys.argv[1]) as bestand:
    analyse = json.load(bestand)
assert analyse["rekenversie"] == 22, analyse["rekenversie"]
assert analyse["modelzone"]["waarde"] == "KOPEN", analyse["modelzone"]
p0 = Decimal(analyse["samenvatting"]["p0"])
koersdatum = analyse["samenvatting"]["koersdatum"]
aandelen = Decimal(analyse["opening"]["aandelen"])
uitkering = analyse["uitkeringsrendement"]
markt = uitkering["beurswaarde"]
beurswaarde = Decimal(markt["bedrag"])
def binnen(a, b):
    return abs(a - b) <= max(Decimal("1e-9"), Decimal("1e-8") * max(abs(a), abs(b)))
# AF-11: P0 maal de aandelen bij P0 uit het snapshot, op de koersdatum van P0.
assert binnen(beurswaarde, p0 * aandelen), (beurswaarde, p0, aandelen)
assert (markt["status"], markt["peildatum"]) == ("bruikbaar", koersdatum), markt
# Dividend en bruto inkoop dragen de bewezen beschikbaarheid uit het snapshot, uiterlijk op
# de koersdatum: betaald dividend en de ESEF-rapportage die de bruto aankoop eigen aandelen
# afzonderlijk tagt. Uitgifte heeft geen snapshotpost met de geleverde aandelen en hun koers
# (A.13): zij blijft ongedateerd, en daarmee het totaal niet van toepassing.
for naam in ("dividend", "inkoop"):
    rij = uitkering[naam]
    assert rij["status"] == "bruikbaar" and rij["peildatum"] <= koersdatum, (naam, rij, koersdatum)
uitgifte = uitkering["uitgifte"]
assert uitgifte["status"] == "niet van toepassing" and "peildatum" not in uitgifte, uitgifte
dividend = uitkering["dividend"]
assert binnen(Decimal(dividend["waarde"]), Decimal("1.17") / p0), dividend
inkoop = uitkering["inkoop"]
assert binnen(Decimal(inkoop["waarde"]), Decimal(1000) / beurswaarde), inkoop
totaal = uitkering["totaal"]
assert totaal["status"] == "niet van toepassing" and totaal["waarde"] is None, totaal
print("REKENVERSIE", analyse["rekenversie"], "BEURSWAARDE P0 x aandelen bij P0", p0, "x", aandelen,
      "=", beurswaarde, "op", koersdatum)
print("DIVIDENDRENDEMENT boekjaar 2025", dividend["waarde"], "bron beschikbaar op",
      dividend["peildatum"], "uiterlijk koersdatum", koersdatum)
houden, voorbehoud = analyse["gevoeligheden"]
verwacht_zone = {
    "Hogere koopnorm": {"waarde": "HOUDEN", "status": "bruikbaar", "redenen": []},
    "Financiering Tesco-overname": analyse["modelzone"],
}
assert [houden["naam"], voorbehoud["naam"]] == list(verwacht_zone), (houden, voorbehoud)
for rij in (houden, voorbehoud):
    irr = rij["irr"]
    assert irr["waarde"] is not None and irr["status"] == "bruikbaar" and irr["redenen"] == [], rij
    Decimal(irr["waarde"])
    assert rij["modelzone"] == verwacht_zone[rij["naam"]], rij
# Het voorbehoud staat bij de proefinvoer en laat de berekening en zone intact.
assert voorbehoud["wijzigingen"] == {
    "beslissende_lacunes": ["Financiering van de Tesco-overname niet vastgesteld."]
}, voorbehoud
assert voorbehoud["irr"] == analyse["samenvatting"]["irr"], voorbehoud
for rij in (houden, voorbehoud):
    print(rij["naam"], "IRR", rij["irr"], "modelzone", rij["modelzone"])
scherm = (Decimal(dividend["waarde"]) * 100).quantize(Decimal(".01"), ROUND_HALF_UP)
print("Netto uitkeringsrendement niet van toepassing:", totaal["redenen"],
      "dividendrendement op het scherm", str(scherm).replace(".", ",") + "%")
PY
    must python3 "$scratch/uitkering-controle.py" "$scratch/uitkering-run.json"
    expect "Netto uitkeringsrendement"
    run_url "Ahold met uitgifte en gevoeligheden" "$security_id" "$uitkering_run"
    say "$(grep '^Netto uitkeringsrendement' "$out")"
}

stap_r2run() {
    begin "R2: run met lagere verkoopwaardering als derde gevoeligheid en een waarderingsbasis"
    python3 - "$scratch/ahold-uitkeringen.json" "$scratch/fcfe-aannames.json" \
        <<'PY' >"$scratch/rapportproef-fcfe-aannames.json"
import json, sys

with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand)
with open(sys.argv[2]) as bestand:
    verkoop = {s["rol"]: s["verkoopaanname"] for s in json.load(bestand)["scenarios"]}
for scenario in aannames["scenarios"]:
    scenario["verkoopaanname"] = verkoop[scenario["rol"]]
aannames["core_fcfe_referentie"] = {
    "waarde": "350000000",
    "reden": "Proefinvoer Ahold R2: FCFE-referentie voor een positieve centrale IRR "
             "bij verkoop zonder herwaardering in deze kasstroomvariant.",
}
print(json.dumps(aannames))
PY
    rapportproef_model "$scratch/rapportproef-fcfe-aannames.json" "$scratch/rapportproef-fcfe.json"
    python3 - "$scratch/rapportproef-fcfe-aannames.json" "$scratch/rapportproef-fcfe.json" \
        "$scratch/r2-gevoeligheidteksten.json" <<'PY' >"$scratch/ahold-r2.json"
import copy, json, re, sys
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext
# Decimalen exact: een float zou een opgeslagen aanname (zoals de eigenvermogenskosten)
# afronden, waardoor de gevoeligheid ook die zou wijzigen.
with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand, parse_float=Decimal)
with open(sys.argv[2]) as bestand:
    fcfe = json.load(bestand, parse_float=Decimal)
scenarios = fcfe["scenarios"]
p0 = Decimal(fcfe["p0"])
irr = Decimal(fcfe["irr"])
q = irr.quantize(Decimal(".001"), ROUND_FLOOR) - Decimal(".001")
hoog = irr.quantize(Decimal(".001"), ROUND_CEILING) + Decimal(".01")
assert Decimal(0) < q and hoog <= 1, irr
aannames["q"]["waarde"] = str(q)
aannames["houdgrens"]["waarde"] = str(q / 2)
aannames["gevoeligheden"][0]["waarde"]["wijzigingen"]["q"] = str(hoog)
verkoop = str((p0 * Decimal("0.8")).quantize(Decimal("0.01")))
# Bugfix rapport-gevoeligheden-argumenten: EV/EBITDA per scenario en een ander gewicht voor
# Negatief en Basis als vierde en vijfde gevoeligheid; p. 1 noemt ze met de scenarionamen.
ROLLEN = {"negatief": "Negatief", "bescheiden tegenvaller": "Tegenvaller", "basis": "Basis",
          "positief": "Positief"}
multiples, gewichten = copy.deepcopy(scenarios), copy.deepcopy(scenarios)
for scenario in multiples:
    scenario["verkoopaanname"] = {"naam": "EV/EBITDA op H",
                                  "ev_ebitda": "5.54" if scenario["rol"] == "negatief" else "6.36"}
nieuw = {"negatief": "0.35", "basis": "0.15"}
for scenario in gewichten:
    if scenario["rol"] in nieuw:
        assert Decimal(scenario["gewicht"]) != Decimal(nieuw[scenario["rol"]]), scenario["gewicht"]
        scenario["gewicht"] = nieuw[scenario["rol"]]
overig = ", ".join(ROLLEN[r] for r in ROLLEN
                   if r != "negatief" and r in {s["rol"] for s in scenarios})
with open(sys.argv[3], "w") as bestand:
    json.dump({"EV/EBITDA per scenario": f"EV/EBITDA Negatief 5,54×; {overig} 6,36×, bij P0 ",
               "Ander scenariogewicht": "gewicht Negatief 0,35; Basis 0,15"}, bestand)
aannames["ev_posten"] = {
    begrip: {"waarde": {"snapshot": begrip, "datum": "2025-12-28"},
             "reden": "Proefinvoer acceptatie: verkoopbrug voor de EV/EBITDA-gevoeligheid."}
    for begrip in ("kortlopende_beleggingen", "minderheidsbelangen")
}
for scenario in scenarios:
    scenario["verkoopaanname"] = {"naam": "Lagere verkoopwaardering", "bedrag_per_aandeel": verkoop}
aannames["gevoeligheden"].append({
    "waarde": {"naam": "Lagere verkoopwaardering", "wijzigingen": {"scenarios": scenarios}},
    "reden": "Proefinvoer acceptatie R2: verkoop op H tegen 80% van P0 in elk scenario."})
aannames["gevoeligheden"].append({
    "waarde": {"naam": "EV/EBITDA per scenario", "wijzigingen": {"scenarios": multiples}},
    "reden": "Proefinvoer acceptatie: EV/EBITDA 5,54 voor Negatief en 6,36 voor de rest."})
aannames["gevoeligheden"].append({
    "waarde": {"naam": "Ander scenariogewicht", "wijzigingen": {"scenarios": gewichten}},
    "reden": "Proefinvoer acceptatie: een ander invoergewicht voor Negatief en Basis."})
# Gebruik de FCFE en overtollige kas per aandeel op H uit deze proefvariant.
bruggen = fcfe["bruggen"]
basis = bruggen["basis"]
with localcontext(Context(prec=34)):
    aannames["waarderingsbasis"] = {
        "waarde": {
            "maatstaf_op_h": Decimal(basis["fcfe"]) / basis["aandelen"],
            "netto_brug_op_h": {rol: Decimal(brug["overtollige_cash"]) / brug["aandelen"]
                                for rol, brug in bruggen.items()},
        },
        "reden": "Proefinvoer acceptatie R2: FCFE en overtollige kas per aandeel op H."}
# Een Decimal als JSON-getal met precies zijn cijfers.
print(re.sub(r'"@@([^"@]*)@@"', r"\1", json.dumps(aannames, default=lambda d: f"@@{d}@@")))
PY
    must analyse_stdin "$scratch/ahold-r2.json" run --effect "$security_id" --snapshot "$snapshot_id"
    r2_run=$(awk '/^Run / {print $2}' "$out")
    run_url "Ahold R2-run" "$security_id" "$r2_run"
    # Bewijs op de opgeslagen decimalen dat de derde gevoeligheid tegenover de centrale
    # invoer van de run alleen de verkoopaanname wijzigt.
    db_sql "SELECT jsonb_build_array(resolved_input->'waarden'->'scenarios',
        resolved_input->'aanvullend'->'gevoeligheden'->2)::text
        FROM analytics.runs WHERE id = '$r2_run'"
    cp "$out" "$scratch/r2-gevoeligheid.json"
    cat >"$scratch/r2-gevoeligheid.py" <<'PY'
import json, sys
from decimal import Decimal
with open(sys.argv[1]) as bestand:
    centraal, lager = json.loads(bestand.read().strip(), parse_float=Decimal)
def bladeren(waarde, pad=""):
    if isinstance(waarde, dict):
        return {k: v for s, w in waarde.items() for k, v in bladeren(w, f"{pad}.{s}").items()}
    if isinstance(waarde, list):
        return {k: v for i, w in enumerate(waarde) for k, v in bladeren(w, f"{pad}[{i}]").items()}
    return {pad: waarde}
assert lager["naam"] == "Lagere verkoopwaardering", lager["naam"]
assert list(lager["wijzigingen"]) == ["scenarios"], list(lager["wijzigingen"])
oud, nieuw = bladeren(centraal), bladeren(lager["wijzigingen"]["scenarios"])
anders = sorted(p for p in oud.keys() | nieuw.keys()
                if oud.get(p, "ontbreekt") != nieuw.get(p, "ontbreekt"))
assert anders and all(".verkoopaanname." in p for p in anders), anders
gedeeld = len(oud.keys() & nieuw.keys())
print("ALLEEN VERKOOPAANNAME", len(anders), "bladeren anders,", gedeeld, "gedeeld:", anders)
PY
    must python3 "$scratch/r2-gevoeligheid.py" "$scratch/r2-gevoeligheid.json"
    expect "ALLEEN VERKOOPAANNAME"
}

stap_r2documenten() {
    begin "R2: twee proefdocumenten, een correctie van de omzet en een later snapshot"
    later_dag=$(date -u +%F)
    cat >"$scratch/r2-voorbereiding.py" <<'PY'
import json, sys
from datetime import UTC, date, datetime
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.contracts import DocumentUpload, ObservationInput, WebPage

effect, run_snapshot, later_dag = UUID(sys.argv[1]), UUID(sys.argv[2]), date.fromisoformat(sys.argv[3])
runtime = Runtime(load_settings())
nu = lambda: datetime.now(UTC)
HTML = (b"<html><head><title>Proefpublicatie acceptatie R2</title>"
        b"<meta property='article:published_time' content='2026-11-24T08:00:00Z'></head><body>"
        b"<p>Proefpublicatie acceptatie R2: aanhoudende prijsdruk in de Amerikaanse winkels.</p>"
        b"<p>Proefpublicatie acceptatie R2: herstel pas na de integratie van Tesco.</p>"
        b"</body></html>")

class ProefWeb:
    def fetch(self, url: str) -> WebPage:
        return WebPage(url, url, "text/html", "utf-8", HTML, nu())

def uitlezen(document_id: UUID) -> str:
    start = use_cases.start_extraction(runtime.evidence, effect, document_id, nu())
    gelezen = use_cases.run_extraction(runtime.evidence, runtime.document_reader, effect,
                                       document_id, start.run_id, nu)
    assert gelezen is not None and gelezen.status == "gereed", gelezen
    return str(start.run_id)[:8]

def omzet_2025(snapshot):
    rij = next(w for w in snapshot.values if w.concept == "netto_omzet"
               and w.period is not None and w.period.label == "2025")
    return {"waarde": str(rij.value), "herkomst": rij.origin,
            "bronnen": sorted({b.source for b in rij.sources}),
            "oorsprongen": sorted({b.origin for b in rij.sources}),
            "vindplaatsen": sorted([b.source, b.origin, b.source_path] for b in rij.sources)}

def slotkoers(snapshot):
    rij = next(w for w in snapshot.values if w.concept == "slotkoers")
    return {"waarde": str(rij.value), "handelsdatum": str(rij.sources[0].on_date)}

try:
    publicatie = use_cases.add_document_from_url(
        runtime.securities, runtime.evidence, runtime.document_storage,
        runtime.document_file_lock, ProefWeb(), effect,
        "https://proef.aimm.invalid/acceptatie-r2", "overig",
        "Proefpublicatie acceptatie R2", nu()).document
    upload = use_cases.add_document(
        runtime.securities, runtime.evidence, runtime.document_storage,
        runtime.document_file_lock, effect,
        DocumentUpload("proef-r2-notitie.txt", "text/plain",
                       "Proefnotitie acceptatie R2, zonder datum.\n\n"
                       "Netto-omzet 2025 volgens de proefnotitie: 1.000.\n\n"
                       # Rapport-lacunes: een eigen vindplaats voor de deeloordelen.
                       "Proefnotitie: het Amerikaanse deel herstelt trager dan Europa.\n".encode(),
                       "overig", "Proefupload zonder URL"), nu()).document
    revisies = {str(d.id): uitlezen(d.id) for d in (publicatie, upload)}
    # Het latere snapshot: een latere peildatum (andere slotkoers) en voor de netto-omzet
    # 2025 een documentwaarde in plaats van de ESEF-waarde van het runsnapshot. Een correctie
    # op ESEF staat volgens besluit D2 op de plaats van ESEF en telt; het ingelezen Q4-bericht
    # biedt voor dezelfde combinatie een andere documentwaarde. Na het snapshot trekt de proef
    # de correctie in, zodat latere stappen weer de bronvolgorde zien; het snapshot blijft.
    waarneming = use_cases.record_observation(runtime.securities, runtime.evidence, effect,
        ObservationInput("netto_omzet", "2025", "1000", "EUR", upload.id, 2,
                         "Proefwaarneming acceptatie R2", corrects="esef"), nu(),
        marktbegrip_lock=runtime.marktbegrip_lock)
    later = use_cases.make_snapshot(runtime.securities, runtime.evidence, effect, later_dag,
                                    nu()).snapshot
    use_cases.withdraw_observation(runtime.securities, runtime.evidence, effect, waarneming.id,
                                   "Proef acceptatie R2: alleen voor het latere snapshot")
    oud = use_cases.snapshot(runtime.securities, runtime.evidence, effect, run_snapshot)
    verschil = {"run": {"id": str(oud.id), "peildatum": str(oud.reference_date),
                        "slotkoers": slotkoers(oud), "omzet": omzet_2025(oud)},
                "later": {"id": str(later.id), "peildatum": str(later.reference_date),
                          "slotkoers": slotkoers(later), "omzet": omzet_2025(later)}}
    assert verschil["later"]["id"] != verschil["run"]["id"], verschil
    assert verschil["later"]["slotkoers"]["waarde"] != verschil["run"]["slotkoers"]["waarde"], verschil
    assert verschil["later"]["omzet"]["waarde"] != verschil["run"]["omzet"]["waarde"], verschil
    assert verschil["later"]["omzet"]["bronnen"] == ["document"], verschil
    assert verschil["later"]["omzet"]["oorsprongen"] == [str(waarneming.id)], verschil
    # De concrete Evidence-herkomst verschilt. Een documentbron in het runsnapshot mag: het
    # Q4-bericht kan de ESEF-omzet daar bevestigen. De proefwaarneming bestond toen niet.
    assert str(waarneming.id) not in verschil["run"]["omzet"]["oorsprongen"], verschil
    assert verschil["later"]["omzet"]["vindplaatsen"] != verschil["run"]["omzet"]["vindplaatsen"], verschil
    print("SNAPSHOTS", json.dumps(verschil))
    print(json.dumps({"publicatie": str(publicatie.id), "upload": str(upload.id), "revisies": revisies}))
finally:
    runtime.dispose()
PY
    must dc exec -T api python -c "$(cat "$scratch/r2-voorbereiding.py")" "$security_id" "$snapshot_id" "$later_dag"
    expect "SNAPSHOTS"
    grep '^SNAPSHOTS ' "$out" | sed 's/^SNAPSHOTS //' >"$scratch/r2-snapshots.json"
    tail -n 1 "$out" >"$scratch/r2-documenten.json"
}

stap_r2advies() {
    begin "R2: twee onderbouwde adviezen op verschillende dagen"
    # Het oudere advies krijgt een vaste eerdere dag via de echte use-case; het nieuwste
    # wordt nu vastgelegd, na de publicatie van 24 november.
    cat >"$scratch/r2-advies.py" <<'PY'
import sys
from datetime import UTC, datetime
from uuid import UUID
from pydantic import TypeAdapter
from aimm.application import analysis_decisions
from aimm.equity_intelligence.api import check_onderbouwing
from aimm.equity_intelligence.contracts import Bronvermelding, Onderbouwingsregel
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.equity_intelligence.contracts import AanbevelingInput

if len(sys.argv) > 2:
    moment = datetime.fromisoformat(sys.argv[2])
    assert moment < datetime.now(UTC), moment

    class Eerder(datetime):
        @classmethod
        def now(cls, tz=None):
            return moment

    analysis_decisions.datetime = Eerder
runtime = Runtime(load_settings())
try:
    advies = TypeAdapter(AanbevelingInput).validate_json(sys.stdin.read())
    # Vooraf gevuld historisch advies: R2 leest dit, zonder de nieuwe adviesopdracht.
    with runtime.dossier() as dossier:
        run = dossier.analytics.toon(UUID(sys.argv[1]))
        now = analysis_decisions.datetime.now(UTC)
        regels = []
        for deel in check_onderbouwing(advies.onderbouwing):
            bronnen = []
            for b in deel.bronnen:
                citaat = dossier.evidence.cite(run.effect_id, b.document_id, b.positie, now)
                bronnen.append(Bronvermelding(b.document_id, b.positie, citaat.id))
            regels.append(Onderbouwingsregel(deel.veld, deel.tekst, tuple(bronnen)))
        vastgelegd = dossier.equity_intelligence.recommend(run.id, advies, now, tuple(regels))
    print("AANBEVELING", vastgelegd.id, vastgelegd.tijdstip.date().isoformat())
finally:
    runtime.dispose()
PY
    r2_advies() {
        soort=$1
        shift
        python3 - "$scratch/r2-documenten.json" "$soort" <<'PY' >"$scratch/r2-advies-$soort.json"
import json, sys
documenten = json.load(open(sys.argv[1]))
pub, upload = documenten["publicatie"], documenten["upload"]
if sys.argv[2] == "oud":
    advies = {"uitkomst": "KOPEN", "these": "Proef: kopen; de modelzone is KOPEN.",
              "onderbouwing": {"kans": {"tekst": "Proef: de proefnotitie ondersteunt de omzet.",
                  "bronnen": [{"document_id": upload, "positie": 1}]}}}
else:
    advies = {"uitkomst": "HOUDEN",
              "these": "Proef: houden; de publicatie van 24 november meldt aanhoudende prijsdruk.",
              "onderbouwing": {"risico": {
                  "tekst": "Proef: prijsdruk in de VS houdt aan tot na de Tesco-integratie.",
                  "bronnen": [{"document_id": pub, "positie": 1},
                              {"document_id": upload, "positie": 2}]}}}
if sys.argv[2] in ("grens", "ahold"):
    velden = (
        ("kwaliteitsoordeel", "De winkelomzet ondersteunt het oordeel over de marge", upload, 1, 183),
        ("risico", "De winkelmarges komen onder druk door hogere inkoopprijzen", pub, 1, 210),
        ("kans", "Een hogere winkelomzet geeft ruimte voor herstel", upload, 2, 189),
        ("volgmoment", "Volg de ontwikkeling van de winkelmarge bij de jaarcijfers", pub, 1, 186),
        # Rapport-lacunes: twee nieuwe velden, elk met een eigen vindplaats.
        ("omzetblootstelling", "Het grootste deel van de omzet komt uit de Verenigde Staten",
         pub, 2, 171),
        ("deeloordelen", "Europa blijft stabiel terwijl het Amerikaanse deel trager herstelt",
         upload, 3, 164),
    )
    advies["onderbouwing"] = {}
    for veld, zin, document, positie, lengte in velden:
        n = 300 if sys.argv[2] == "grens" else lengte
        tekst = ((zin + " ") * n)[:n - 1] + "."
        advies["onderbouwing"][veld] = {
            "tekst": tekst, "bronnen": [{"document_id": document, "positie": positie}],
        }
if sys.argv[2] == "voorpagina":
    # Rapport-voorpagina: vier onderbouwingen met een kop vóór de eerste ': ' (1-40 tekens).
    advies["onderbouwing"] = {
        veld: {"tekst": tekst, "bronnen": [{"document_id": document, "positie": positie}]}
        for veld, tekst, document, positie in (
            ("kwaliteitsoordeel", "Stabiele winkelmarge: de underlying marge blijft rond 4%.",
             upload, 1),
            ("kans", "Omzetgroei Verenigde Staten: meer winkelomzet geeft ruimte voor herstel.",
             upload, 2),
            ("risico", "Margedruk: hogere inkoopprijzen drukken de winkelmarges.", pub, 1),
            ("volgmoment", "Jaarcijfers 2026: volg de winkelmarge bij de jaarcijfers.", pub, 2),
        )
    }
advies |= {"dragende_aannames": ["Gewogen IRR uit de run boven q"],
           "tegenbewijs": "Herstel van de Amerikaanse marge ontkracht de these.",
           "auteur": "AIMM-acceptatie R2"}
print(json.dumps(advies))
PY
        dc exec -T api python -c "$(cat "$scratch/r2-advies.py")" "$r2_run" "$@" \
            <"$scratch/r2-advies-$soort.json"
    }
    must r2_advies oud 2026-11-21T09:00:00+00:00
    expect "AANBEVELING"
    oud_advies=$(awk '/^AANBEVELING / {print $3}' "$out")
    must r2_advies nieuw
    expect "AANBEVELING"
    nieuw_advies=$(awk '/^AANBEVELING / {print $3}' "$out")
    [ "$oud_advies" != "$nieuw_advies" ] || fail "beide adviezen hebben datum $oud_advies"
}

controleer_rapportdrempels() {
    pdftekst=$1
    shift
    {
        cat "$scratch/volg-run.json"
        cat "$pdftekst"
    } | dc exec -T api python -c "$(cat "$scratch/volg-controle.py")" "$@"
}

stap_r2rapport() {
    begin "R2: rapport downloaden en per pagina toetsen"
    rapport_pdf "$security_id" "$r2_run" "$scratch/r2-rapport.pdf" || fail "rapport niet gedownload"
    # -raw volgt de tekenvolgorde: een alinea blijft aaneen, ook naast een andere kolom.
    dc exec -T api pdftotext -raw - - <"$scratch/r2-rapport.pdf" >"$scratch/r2-rapport.txt" \
        || fail "pdftotext faalde"
    must call_api "$security_id" analyse "$r2_run"
    cp "$out" "$scratch/r2-run.json"
    cat >"$scratch/volg-controle.py" <<'PY'
import json, re, sys
from decimal import Context, Decimal, localcontext

from aimm.analytics.contracts import Maat
from aimm.analytics.decision import meets_return
from aimm.analytics.returns import horizonrendement

run = json.loads(sys.stdin.readline(), parse_float=Decimal, parse_int=Decimal)
invoer, uitvoer = run["invoer"], run["uitvoer"]
p0, q, houd = (Decimal(invoer[veld]) for veld in ("p0", "q", "houdgrens"))
precisie = max(2, len(format(p0, "f").partition(".")[2].rstrip("0")))
zone = uitvoer["modelzone"]["waarde"]
gewogen = uitvoer["gewogen"]
dividenden = tuple(map(Decimal, gewogen["dividenden"]))
verkoop = Maat(Decimal(gewogen["verkoop"]["waarde"]), "bruikbaar", ())
paginas = [" ".join(p.split()) for p in sys.stdin.read().split("\f")[:-1]]
paginas = [p for p in paginas if "Waar rust het advies op?" not in p and "Welke bron eerst?" not in p]
verwacht = {
    "KOPEN": [("K(q)", "boven")],
    "HOUDEN": [("K(q)", "op of onder"), ("K(houdgrens)", "boven")],
    "VERKOPEN": [("K(houdgrens)", "op of onder")],
}[zone]
naampatroon = r"K\((?:q|houdgrens)\)"
richtingpatroon = r"op of onder|boven"
bedragpatroon = r"€([\d.]+,\d+)"
gevolgpatroon = r"(KOPEN|HOUDEN|VERKOPEN) \(M\)"

def rendement(koers):
    return horizonrendement(koers, q, dividenden, verkoop)[0].irr.waarde

def drempels(nr):
    pagina = paginas[nr - 1]
    if nr == 2:
        blok = pagina.split("3 · Wat moet je volgen?", 1)[1]
        gevonden = re.findall(
            rf"elke slotkoers slotkoers tegen ({naampatroon}) \(M\) ({richtingpatroon}) {bedragpatroon} {gevolgpatroon}",
            blok,
        )
        assert blok.count("elke slotkoers") == len(gevonden), (nr, blok)
        return gevonden
    # pdftotext -raw leest p. 5 per getekende kolom: Risico en Kwaliteit, dan Volgmoment en Kans.
    begin, einde = ("VOLGMOMENT · M ", "F feit · M model · O oordeel") if nr == 1 else ("Volgmoment M ", "Kans ")
    _, aanwezig, rest = pagina.partition(begin)
    blok, afgesloten, _ = rest.partition(einde)
    assert aanwezig and afgesloten, ("Volgmoment-blok ontbreekt", nr)
    gevonden = re.findall(
        rf"slotkoers ({richtingpatroon}) {bedragpatroon} \(({naampatroon})\) → {gevolgpatroon}", blok
    )
    assert blok.count("slotkoers ") == len(gevonden), (nr, blok)
    return [(naam, richting, bedrag, gevolg) for richting, bedrag, naam, gevolg in gevonden]

eerste = None
with localcontext(Context(prec=34)):
    for nr in map(int, sys.argv[1:]):
        rijen = drempels(nr)
        assert [(naam, richting) for naam, richting, _, _ in rijen] == verwacht, (nr, rijen)
        for naam, richting, bedrag, gevolg in rijen:
            assert len(bedrag.partition(",")[2]) == precisie, (nr, bedrag, precisie)
            koers = Decimal(bedrag.replace(".", "").replace(",", "."))
            stap = Decimal(1).scaleb(-precisie)
            op_grens, erboven = rendement(koers), rendement(koers + stap)
            norm = q if naam == "K(q)" else houd
            assert meets_return(op_grens, norm) and not meets_return(erboven, norm), (nr, koers, norm)
            assert (p0 <= koers if richting == "boven" else p0 > koers), (nr, p0, koers)
            irr_dan = erboven if richting == "boven" else op_grens
            zone_dan = "KOPEN" if meets_return(irr_dan, q) else "HOUDEN" if meets_return(irr_dan, houd) else "VERKOPEN"
            assert gevolg == zone_dan, (nr, gevolg, zone_dan)
        assert eerste is None or eerste == rijen, (nr, eerste, rijen)
        eerste = rijen
        print("MODELDREMPELS GETOETST", nr, rijen)
PY
    cat >"$scratch/r2-controle.py" <<'PY'
import json, re, sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
paginas = open(sys.argv[1]).read().split("\f")[:-1]
analyse = json.load(open(sys.argv[2]))
snapshots = json.load(open(sys.argv[3]))
oud_advies, nieuw_advies = date.fromisoformat(sys.argv[4]), date.fromisoformat(sys.argv[5])
# Vijf pagina's zolang de kasbuffer op p. 4 past; anders volgen vervolgpagina's na p. 5.
paginas = [p for p in paginas if "Waar rust het advies op?" not in p and "Welke bron eerst?" not in p]
assert len(paginas) >= 5 and (len(paginas) > 5) is ("vervolg op p. 6" in " ".join(paginas[3].split())), len(paginas)
p1, p2, p3, p5 = (" ".join(paginas[i].split()) for i in (0, 1, 2, 4))
MAANDEN = ("jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec")
def dag(d):
    return f"{d.day} {MAANDEN[d.month - 1]} {d.year}"
def euro(waarde):
    tekst = f"{Decimal(waarde).quantize(Decimal('.01'), ROUND_HALF_UP):,.2f}"
    return "€" + tekst.replace(",", " ").replace(".", ",").replace(" ", ".")
def pct(waarde):
    return f"{(Decimal(waarde) * 100).quantize(Decimal('.1'), ROUND_HALF_UP)}".replace(".", ",") + "%"
s = analyse["samenvatting"]
koersdatum = date.fromisoformat(s["koersdatum"])
assert oud_advies < nieuw_advies and koersdatum < date(2026, 11, 24) <= nieuw_advies, (
    koersdatum, oud_advies, nieuw_advies)
lager = next(g for g in analyse["gevoeligheden"] if g["naam"] == "Lagere verkoopwaardering")
assert lager["modelzone"]["waarde"] not in (None, "KOPEN"), lager
verkoop = (Decimal(s["p0"]) * Decimal("0.8")).quantize(Decimal("0.01"))
# Rapport-voorpagina: advies (O) met de R2-duiding, beide datums, prijs, grenzen en rendement.
for tekst in ("feit", "model", "oordeel", "ADVIES · O Houden",
              f"slotkoers {dag(koersdatum)} [", f"· advies {dag(nieuw_advies)}",
              "Modelzone KOPEN (M) · these (O): Proef: houden; de publicatie van 24 november "
              "meldt aanhoudende prijsdruk.",
              euro(s["p0"]), euro(s["koopgrens"]["waarde"]), pct(s["irr"]["waarde"]),
              "Terug aan aandeelhouders",
              *([pct(t)] if (t := analyse["uitkeringsrendement"]["totaal"]["waarde"]) else [])):
    assert tekst in p1, ("p. 1", tekst)
assert dag(oud_advies) not in p1, ("p. 1 toont het oudere advies", dag(oud_advies))
# P. 3: een werkelijk omslagpunt dat alleen de modelzone benoemt.
assert "koers/FCFE" in p2 and "koers/FCFE" in p3, "p. 2 en 3"
assert re.search(r"Omslagpunten: modelzone (KOPEN|HOUDEN) vanaf \d+,\d×", p3), p3[:400]
assert "Nog geen curve: de analyse bevat geen bruikbare waarderingsreeks." not in p3, ("p. 3", "waarderingscurve ontbreekt")
assert re.search(r"modelzone (KOPEN|HOUDEN) ≥ koers/FCFE \d+(?:,\d+)?×", p3), (
    "p. 3", "omslagmarker ontbreekt")
assert "Geen omslagpunt" not in p3 and "advies" not in p3.lower(), "p. 3"
documenten = json.load(open(sys.argv[6]))
risico = "Proef: prijsdruk in de VS houdt aan tot na de Tesco-integratie."
# Het risico staat volledig op p. 3 (argument) en p. 5; p. 1 toont alleen zijn kop: de tekst
# vóór de eerste ': ' ('Proef', 1–40 tekens).
markers = re.search(re.escape(risico) + r" (\[\d+\]) (\[\d+\])", p3)
assert markers and markers[1] != markers[2], ("p. 3", risico)
assert "RISICO · O Proef" in p1 and "RISICO · O Oordeel" not in p1, ("p. 1", "risicokop")
assert f"{risico} {markers[1]} {markers[2]}" in p5, ("p. 5", risico)
for marker, soort, bestand, positie, datum in (
    (markers[1], "publicatie", "Proefpublicatie acceptatie R2.html", 1, "24 nov 2026"),
    (markers[2], "upload", "proef-r2-notitie.txt", 2, "publicatiedatum onbekend"),
):
    revisie = documenten["revisies"][documenten[soort]]
    bron = f"O {marker} {bestand} · passage {positie} · {datum} · revisie {revisie}"
    assert bron in p5, ("p. 5", bron)
    print("CITAAT GETOETST", bron)
# Rapport-lacunes, p. 2 'Wat moet je volgen?': de modeldrempels van de run en per zoneomslag
# van p. 1 naam, aannametekst en zone bij een nieuwe analyse; het Tesco-voorbehoud houdt
# onder v10 dezelfde zone en staat dus niet als zoneomslag in de volgtabel.
volgtabel = p2.split("3 · Wat moet je volgen?", 1)[1]
assert "Nog geen controlepunten: er is geen meetbare adviesdrempel vastgelegd." not in volgtabel, volgtabel
# De zoneomslagen volgen uit de opgeslagen gevoeligheden (p. 1 toont ze niet meer); de
# aannametekst is die van de bugfix rapport-gevoeligheden-argumenten.
aannames = json.load(open(sys.argv[7]))
for naam, aanname in list(aannames.items()):
    if aanname.endswith("bij P0 "):
        aannames[naam] = aanname + euro(s["p0"])
aannames["Lagere verkoopwaardering"] = f"verkoop {euro(verkoop)} per aandeel, bij P0 {euro(s['p0'])}"
centraal = analyse["modelzone"]["waarde"]
omslagen = 0
for g in analyse["gevoeligheden"]:
    zone = g["modelzone"]["waarde"]
    if zone is None or zone == centraal:
        assert f"bij een nieuwe analyse {g['naam']}" not in volgtabel, ("geen omslag", g["naam"])
        continue
    q = g["wijzigingen"].get("q")
    aanname = aannames.get(g["naam"]) or (q is not None and "q " + pct(q))
    assert aanname, g["naam"]
    verwacht = f"bij een nieuwe analyse {g['naam']} {aanname} {zone} (M)"
    assert verwacht in volgtabel, ("p. 2", verwacht, volgtabel)
    omslagen += 1
    print("VOLGTABEL GETOETST", verwacht)
assert omslagen >= 2, ("minstens Hogere koopnorm en Lagere verkoopwaardering", omslagen)
assert "Tesco" not in volgtabel, ("p. 2", "Tesco-voorbehoud zonder zoneomslag in de volgtabel")
print("RAPPORT GETOETST", s["id"])
print("Later snapshot", snapshots["later"]["peildatum"], "slotkoers",
      snapshots["run"]["slotkoers"]["waarde"], "→", snapshots["later"]["slotkoers"]["waarde"],
      "· netto-omzet 2025", snapshots["run"]["omzet"], "→", snapshots["later"]["omzet"])
PY
    must python3 "$scratch/r2-controle.py" "$scratch/r2-rapport.txt" "$scratch/r2-run.json" \
        "$scratch/r2-snapshots.json" "$oud_advies" "$nieuw_advies" "$scratch/r2-documenten.json" \
        "$scratch/r2-gevoeligheidteksten.json"
    expect "RAPPORT GETOETST"
    say "$(grep '^Later snapshot' "$out")"
    run_document "$r2_run" "$scratch/volg-run.json"
    must controleer_rapportdrempels "$scratch/r2-rapport.txt" 2
}

stap_koersbereik() {
    begin "Rapport-lacunes: koersbereik uit de levering en bronrevisie van P0"
    # Het bereik dat het rapport gebruikt, vóór afronding, met de P0-levering en het venster.
    cat >"$scratch/koersbereik-lees.py" <<'PY'
import json, sys
from uuid import UUID
from aimm.application import rapport
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.rapport_schema import koersvenster, p0_waarde

runtime = Runtime(load_settings())
try:
    gelezen = rapport._lees(runtime.dossier, UUID(sys.argv[1]), UUID(sys.argv[2]))
    (bron,) = p0_waarde(gelezen.run, gelezen.snapshot).sources
    begin, eind = koersvenster(gelezen.run)
    b = gelezen.koersbereik
    print("KOERSBEREIK", json.dumps({
        "levering": bron.origin, "dag": str(bron.on_date), "slot": str(bron.value),
        "begin": str(begin), "eind": str(eind),
        "bereik": None if b is None else {
            "levering": str(b.delivery_id), "laag": [str(b.low.trade_date), str(b.low.close)],
            "hoog": [str(b.high.trade_date), str(b.high.close)]}}))
finally:
    runtime.dispose()
PY
    lees_koersbereik() {
        must dc exec -T api python -c "$(cat "$scratch/koersbereik-lees.py")" "$security_id" "$r2_run"
        expect "KOERSBEREIK"
        grep '^KOERSBEREIK ' "$out" | sed 's/^KOERSBEREIK //' >"$1"
    }
    lees_koersbereik "$scratch/koersbereik.json"
    p0_levering=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["levering"])' "$scratch/koersbereik.json")
    p0_dag=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["dag"])' "$scratch/koersbereik.json")
    p0_slot=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["slot"])' "$scratch/koersbereik.json")
    venster_begin=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["begin"])' "$scratch/koersbereik.json")
    venster_eind=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["eind"])' "$scratch/koersbereik.json")
    # Elke bronrevisie van de levering die P0 bevat, rechtstreeks uit de tabel.
    revisies_sql="SELECT normalization_version FROM evidence.price_observations
        WHERE delivery_id = '$p0_levering' AND trade_date = '$p0_dag' AND close = $p0_slot"
    lees_koersrevisies() {
        db_sql "SELECT coalesce(json_agg(json_build_array(normalization_version, trade_date, close::text)), '[]')
            FROM evidence.price_observations WHERE delivery_id = '$p0_levering'
            AND close IS NOT NULL AND normalization_version IN ($revisies_sql)"
        cp "$out" "$1"
    }
    lees_koersrevisies "$scratch/koersbereik-revisies.json"
    cat >"$scratch/koersbereik-controle.py" <<'PY'
import json, re, sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
modus, rapport, revisies, pdftekst = sys.argv[1:]
gelezen = json.load(open(rapport))
rijen = json.load(open(revisies))
paginas = [" ".join(p.split()) for p in open(pdftekst).read().split("\f")[:-1]]
paginas = [p for p in paginas if "Waar rust het advies op?" not in p and "Welke bron eerst?" not in p]
MAANDEN = ("jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec")
def dag(d):
    return f"{d.day} {MAANDEN[d.month - 1]} {d.year}"
def euro(waarde):
    tekst = f"{Decimal(waarde).quantize(Decimal('.01'), ROUND_HALF_UP):,.2f}"
    return "€" + tekst.replace(",", " ").replace(".", ",").replace(" ", ".")
begin, eind = date.fromisoformat(gelezen["begin"]), date.fromisoformat(gelezen["eind"])
# Venster: na de begindag tot en met de koersdatum; bij gelijke uitersten de recentste dag.
def extrema(versie):
    venster = sorted(((date.fromisoformat(d), Decimal(c)) for v, d, c in rijen
                      if v == versie and begin < date.fromisoformat(d) <= eind), reverse=True)
    assert venster, versie
    return min(venster, key=lambda r: r[1]), max(venster, key=lambda r: r[1])

versies = {r[0] for r in rijen}
if modus == "lacune":
    assert gelezen["bereik"] is None, "bereik bij twee revisies"
    (origineel,) = versies - {32000}
    (p0,) = [Decimal(c) for v, d, c in rijen if v == 32000 and d == gelezen["dag"]]
    assert p0 == Decimal(gelezen["slot"]), p0
    oud, nieuw = extrema(origineel), extrema(32000)
    assert oud != nieuw, (oud, nieuw)
    p1 = paginas[0]
    assert "Nog geen koersbereik: de lokale koersreeks is niet eenduidig herleidbaar." in p1 and "slotbereik" not in p1, p1
    print("KOERSBEREIK LACUNE GETOETST bij dezelfde P0", p0, "en extrema", oud, "→", nieuw)
    sys.exit()

(versie,) = versies
laag, hoog = extrema(versie)
b = gelezen["bereik"]
assert b is not None, "geen koersbereik bij een eenduidige P0-revisie"
# Exact vóór afronding: bedrag als Decimal en handelsdatum.
assert b["levering"] == gelezen["levering"], b
assert (date.fromisoformat(b["laag"][0]), Decimal(b["laag"][1])) == laag, (b, laag)
assert (date.fromisoformat(b["hoog"][0]), Decimal(b["hoog"][1])) == hoog, (b, hoog)
p1, p5 = paginas[0], paginas[4]
for tekst in (f"laag {dag(laag[0])} · {euro(laag[1])}", f"hoog {dag(hoog[0])} · {euro(hoog[1])}"):
    assert tekst in p1, ("p. 1", tekst)
# Rapport-voorpagina: het venster is de 12 maanden tot en met de koersdatum.
label = re.search(r"slotbereik 12 maanden \(F\) \[(\d+)\]", p1)
assert label, ("p. 1", "slotbereik")
assert f"F [{label[1]}] EODHD · {gelezen['levering'][:8]} · " in p5, ("p. 5", label[1])
print("KOERSBEREIK GETOETST", dag(laag[0]), laag[1], "·", dag(hoog[0]), hoog[1],
      "· levering", gelezen["levering"][:8], "· markering", label[1])
PY
    must python3 "$scratch/koersbereik-controle.py" bereik "$scratch/koersbereik.json" \
        "$scratch/koersbereik-revisies.json" "$scratch/r2-rapport.txt"
    expect "KOERSBEREIK GETOETST"
    # Kies in het venster een andere handelsdag, ook als P0 zelf een uiterste is.
    db_sql "WITH origineel AS (
        SELECT * FROM evidence.price_observations WHERE delivery_id = '$p0_levering'
        AND normalization_version = ($revisies_sql)
    ), wijziging AS (
        SELECT trade_date, greatest(close, $p0_slot) + 1 AS nieuw_slot FROM origineel
        WHERE trade_date <> '$p0_dag' AND close IS NOT NULL
        AND trade_date > '$venster_begin'
        AND trade_date <= '$venster_eind'
        ORDER BY close DESC, trade_date DESC LIMIT 1
    )
    INSERT INTO evidence.price_observations
        SELECT delivery_id, 32000, listing_id, origineel.trade_date, open, high, low,
               coalesce(nieuw_slot, close), adjusted_close, volume, currency
        FROM origineel LEFT JOIN wijziging ON origineel.trade_date = wijziging.trade_date
        WHERE EXISTS (SELECT 1 FROM wijziging)" >/dev/null
    if rapport_pdf "$security_id" "$r2_run" "$scratch/koersbereik-lacune.pdf"; then status=0; else status=1; fi
    lees_koersbereik "$scratch/koersbereik-lacune.json"
    lees_koersrevisies "$scratch/koersbereik-proefrevisies.json"
    db_sql "DELETE FROM evidence.price_observations
        WHERE delivery_id = '$p0_levering' AND normalization_version = 32000"
    [ "$status" -eq 0 ] || fail "rapport met twee revisies niet gedownload"
    dc exec -T api pdftotext -raw - - <"$scratch/koersbereik-lacune.pdf" >"$scratch/koersbereik-lacune.txt" \
        || fail "pdftotext faalde"
    must python3 "$scratch/koersbereik-controle.py" lacune "$scratch/koersbereik-lacune.json" \
        "$scratch/koersbereik-proefrevisies.json" "$scratch/koersbereik-lacune.txt"
    expect "KOERSBEREIK LACUNE GETOETST"

    lees_koersbereik "$scratch/koersbereik-na.json"
    rapport_pdf "$security_id" "$r2_run" "$scratch/koersbereik-na.pdf" || fail "rapport niet gedownload"
    dc exec -T api pdftotext -raw - - <"$scratch/koersbereik-na.pdf" >"$scratch/koersbereik-na.txt" \
        || fail "pdftotext faalde"
    must python3 "$scratch/koersbereik-controle.py" bereik "$scratch/koersbereik-na.json" \
        "$scratch/koersbereik-revisies.json" "$scratch/koersbereik-na.txt"
    expect "KOERSBEREIK GETOETST"
}

stap_kasblokken() {
    begin "R2: tegels p. 3 en kasblokken p. 4 tegenover de opgeslagen run"
    # Rapport-kasblokken: alleen de gebruikte runvelden, zodat het log klein blijft.
    kasvelden() {
        db_sql "SELECT jsonb_build_object(
            'ke', output->'eigenvermogenskosten',
            'gewogen_v0', output->'waardering'->'gewogen_v0',
            'groei', output->'omgekeerde_toets'->'omzetgroei',
            'interval', output->'omgekeerde_toets'->'interval',
            'omslag_k_e', output->'omslag_k_e',
            'ev_p0', output->'historie'->'bij_p0'->'ev_ebitda',
            'ev_band', output->'historie'->'ev_band',
            'kasbrugtoets', output->'kasbrugtoets',
            'uitkeringsbasis', output->'methode'->'uitkeringsbasis',
            'basis', (SELECT jsonb_build_object(
                'v0', s->'waardering'->'v0', 'potentieel', s->'opwaarts_potentieel',
                'j1', s->'jaren'->0, 'liquiditeit', s->'liquiditeit',
                'controle', (SELECT c FROM jsonb_array_elements(s->'controles') c
                             WHERE c->>'naam' = 'jaar 1 cash'))
                FROM jsonb_array_elements(output->'scenarios') s WHERE s->>'rol' = 'basis')
            )::text FROM analytics.runs WHERE id = '$r2_run'"
        cp "$out" "$1"
    }
    # Verwachting uit de rapportinvoer, niet uit de PDF: past de volledige kasbuffertabel
    # leesbaar op p. 4? Met de tabelbreedte en rijhoogte van de renderer en de ruimte van het blok.
    cat >"$scratch/r2-kasblok.py" <<'PY'
import json, sys
from uuid import UUID
from aimm.application import rapport
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.rapport_schema import schema8

runtime = Runtime(load_settings())
try:
    data = schema8(rapport._lees(runtime.dossier, UUID(sys.argv[1]), UUID(sys.argv[2])))
    print("KASBUFFERBLOK", json.dumps(data["company_page"]["cash_buffer"], default=str))
finally:
    runtime.dispose()
PY
    cat >"$scratch/r2-kaspast.py" <<'PY'
import json, sys
from aimm.report import company
from aimm.report.canvas import Drawing
from aimm.report.fonts import register_fonts
from aimm.report.text import labelled_text, plain_text

blok = json.loads(sys.argv[1])
rijen = blok["rows"]
register_fonts()
pen = Drawing(None, prefix="Kasbuffer proef", normalizer=plain_text, glyphs=company.GLYPHS)
def hoogte(tekst, grootte, vet=False):
    return pen.text(tekst, company.BUFFER_X, 0, company.BUFFER_W, grootte, vet, maxh=1000,
                    measure=True)
# Het blok is 193 pt hoog onder zijn bovenrand; daarin staan titel, eenheid, kolomkoppen en de
# jaarrijen met minstens één regel per rij. De tabel past als één leesbare tabelvorm (breedte
# volgens buffer_layout) met al haar regels in de rest van het blok past.
ruimte = 193 - 22 - hoogte(labelled_text(blok["title"]), 11.1, True) - hoogte(blok["period"], 8.5)
past = not rijen or any(company._buffer_height(rijen, vorm, 0) <= ruimte - vorm["lead"] - 3
                        for vorm in company.buffer_layout(rijen))
print("KASBUFFER PAST OP P. 4", "ja" if past else "nee", "·", len(rijen), "rijen, ruimte",
      round(ruimte, 2), "pt")
PY
    kaspast() {
        must dc exec -T api python -c "$(cat "$scratch/r2-kasblok.py")" "$security_id" "$r2_run"
        expect "KASBUFFERBLOK"
        grep '^KASBUFFERBLOK ' "$out" | sed 's/^KASBUFFERBLOK //' >"$scratch/r2-kasblok.json"
        must dc exec -T api python -c "$(cat "$scratch/r2-kaspast.py")" "$(cat "$scratch/r2-kasblok.json")"
        expect "KASBUFFER PAST OP P. 4"
        awk '/^KASBUFFER PAST OP P\. 4 / {print $6}' "$out" >"$1"
    }
    kasvelden "$scratch/r2-kasvelden.json"
    kaspast "$scratch/r2-kaspast.txt"
    cat >"$scratch/r2-kasblokken.py" <<'PY'
import json, re, sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
paginas = open(sys.argv[1]).read().split("\f")[:-1]
run = json.loads(open(sys.argv[2]).read().strip(), parse_float=Decimal)
p3, p4 = (" ".join(paginas[i].split()) for i in (2, 3))
# Vijf pagina's zolang de volledige kasbuffer leesbaar op p. 4 past (verwachting uit de
# rapportinvoer, argument 3); anders loopt ze door na p. 5. Hieronder leest de proef de
# jaarrijen per pagina.
past = open(sys.argv[3]).read().strip()
assert past in ("ja", "nee"), past
paginas = [p for p in paginas if "Waar rust het advies op?" not in p and "Welke bron eerst?" not in p]
vervolg = [" ".join(p.split()) for p in paginas[5:]]
assert len(paginas) == 5 if past == "ja" else len(paginas) > 5, (
    "kasbuffer past op p. 4: " + past, len(paginas), "pagina's")
def vormen(waarde, decimalen, schaal=Decimal(1), groep=""):
    # Weergaveprecisie; beide afrondingen tellen, want de pagina rondt een float af. Alleen
    # eurobedragen groeperen duizendtallen; procenten en p. 4-bedragen niet.
    waarde = Decimal(str(waarde)) / schaal
    stap = Decimal(1).scaleb(-decimalen)
    return {f"{waarde.quantize(stap, modus):{groep}.{decimalen}f}".replace(",", " ")
            .replace(".", ",").replace(" ", ".").replace("-", "\N{MINUS SIGN}")
            for modus in (ROUND_HALF_UP, ROUND_HALF_EVEN)}
def euro(waarde):
    teken = "\N{MINUS SIGN}" if Decimal(str(waarde)) < 0 else ""
    return {teken + "€" + v for v in vormen(abs(Decimal(str(waarde))), 2, groep=",")}
def pct(waarde, teken=False):
    plus = "+" if teken and Decimal(str(waarde)) > 0 else ""
    return {plus + v + "%" for v in vormen(Decimal(str(waarde)) * 100, 1)}
def toont(pagina, tekst, *delen):
    """Elk deel in een van zijn vormen, in volgorde, als één aaneengesloten tekst."""
    kandidaten = [""]
    for deel in delen:
        vormen_ = [deel] if isinstance(deel, str) else deel
        kandidaten = [k + v for k in kandidaten for v in vormen_]
    gevonden = [k for k in kandidaten if k in pagina]
    assert gevonden, (tekst, sorted(kandidaten)[:2])
    print("GETOOND", tekst, "·", gevonden[0])
def maat(pagina, m, vorm):
    """Een bruikbare maat als waarde; anders de opgeslagen status, met de eerste reden
    elders op de pagina."""
    if m["status"] == "bruikbaar" and m["waarde"] is not None:
        return vorm(m["waarde"])
    for reden in m["redenen"][:1]:
        # Het rapport bundelt een reden die op meer scenariopaden terugkomt ('rol: reden').
        rol, _, tekst = reden.partition(": ")
        if rol in ("negatief", "bescheiden tegenvaller", "basis", "positief"):
            reden = tekst
        assert reden.rstrip(".") in pagina, ("reden", m)
    return [m["status"]]
# P. 3, Resultaat 1: de vier tegels uit de run.
ke = pct(run["ke"])
basis = run["basis"]
toont(p3, "Waarde bij k_e", "Waarde bij k_e M ", maat(p3, run["gewogen_v0"], euro))
# Basis-V0 en -potentieel als één aaneengesloten stuk van de tegel 'Waarde bij k_e', niet
# ergens op de pagina; twee gelijke statussen staan er één keer.
v0 = maat(p3, basis["v0"], euro)
potentieel = maat(p3, basis["potentieel"], lambda w: pct(w, teken=True))
basisdelen = [v0] if isinstance(v0, list) and v0 == potentieel else [v0, ", ", potentieel]
toont(p3, "Waarde bij k_e: k_e en Basis", "k_e ", ke, " · Basis ", *basisdelen)
toont(p3, "Ingeprijsde groei", "Ingeprijsde groei M ",
      maat(p3, run["groei"], lambda w: {v + " p.j." for v in pct(w)}))
toont(p3, "zoekinterval", "zoekinterval ", pct(run["interval"]["ondergrens"]), " tot ",
      pct(run["interval"]["bovengrens"]))
toont(p3, "Omslag-k_e", "Omslag-k_e M ", maat(p3, run["omslag_k_e"], pct))
toont(p3, "tegenover k_e", "tegenover k_e ", ke)
toont(p3, "EV/EBITDA bij P0", "Tegenover historie F/M ",
      maat(p3, run["ev_p0"], lambda w: {v + "×" for v in vormen(w, 1)}))
band = run["ev_band"]
if band.get("laag") is not None and band.get("hoog") is not None:
    toont(p3, "historische band", "band ", {v + "×" for v in vormen(band["laag"], 1)}, "–",
          {v + "×" for v in vormen(band["hoog"], 1)})
else:
    toont(p3, "bandlacune", "Nog geen historische band: " + band["reden"].rstrip(".") + ".")
# P. 4: v7-kasbrugtoets uit de opgeslagen run; de kasbuffer heeft haar eigen schaal.
toets = run["kasbrugtoets"]
assert "Kasbrugtoets" in p4
if toets["rijen"]:
    assert toets["definitie"] in p4
    assert toets["status"] in p4
    for reden in toets["redenen"]:
        assert reden in p4, ("kasbrugreden", reden)
    brug_eenheid = re.search(r"(?:(mrd|mln) )?EUR · \S+ / Basis J1 / verschil", p4)
    assert brug_eenheid, ("p. 4", "kasbrugtoets-eenheid")
    brug_schaal = Decimal({"mrd": "1e9", "mln": "1e6", None: "1"}[brug_eenheid[1]])
    def brugbedrag(waarde):
        return {v.replace("\N{MINUS SIGN}", "-") for v in vormen(waarde, 1, brug_schaal)}
    rijen = list(toets["rijen"])
    if rijen:
        rijen.append({"naam": "Vrije kasstroom", "gerealiseerd": toets["gerealiseerd"]["waarde"],
                      "basis_j1": toets["basis_j1"], "verschil": toets["verschil"]})
    for rij in rijen:
        toont(p4, rij["naam"], rij["naam"] + " ",
              brugbedrag(rij["gerealiseerd"]), " ",
              brugbedrag(rij["basis_j1"]), " ",
              brugbedrag(rij["verschil"]))
else:
    # Spec 27: zonder kasbasis alleen de reden, zonder lege tabel of haar eenheidskop.
    reden = "; ".join(toets["redenen"]) or "de historische kasbasis is niet onderbouwd"
    assert "Nog geen kasbrugtoets: " + reden.rstrip(".") + "." in p4, p4
    assert "/ Basis J1 / verschil" not in p4, p4
eenheid = re.search(r"Kasbuffer · Basispad (?:(mrd|mln) )?EUR · jaarultimo", p4)
assert eenheid, ("p. 4", "kasbuffer")
schaal = Decimal({"mrd": "1e9", "mln": "1e6", None: "1"}[eenheid[1]])
def bedrag(waarde):
    return vormen(waarde, 1, schaal)
grondslag = run["uitkeringsbasis"]
voetnoot = {"capaciteit": "economische uitkeringscapaciteit", "beleid": "dividendbeleid"}[grondslag]
toont(p4, "voetnoot", "Kasbrug: gerealiseerd uit het snapshot (F), Basis J1 uit de run (M); "
      "kasbuffer: Basispad van de run (M); grondslag dividend: "
      + voetnoot + ".")
eenheid_buffer = (eenheid[1] + " " if eenheid[1] else "") + "EUR · jaarultimo"
# Kasbuffer per pagina: p. 4 vanaf de kolomkoppen tot 'Bronnen per boekjaar', daarna elke
# pagina na p. 5. Verwijzingen: p. 4 noemt p. 6 precies als er vervolgpagina's zijn; elke
# vervolgpagina noemt de vorige en, behalve de laatste, de volgende.
koppen = "Jaar Kas Buffer Bufferruimte "
p4_buffer = p4.split("Kasbuffer · Basispad", 1)[1]
assert koppen in p4_buffer, ("p. 4", "kolomkoppen kasbuffer")
stukken = [(4, p4_buffer.split(koppen, 1)[1].split("Bronnen per boekjaar", 1)[0])]
assert p4.count("ervolg op p. ") == (1 if vervolg else 0), ("p. 4", "verwijzingen")
assert ("vervolg op p. 6" in p4) is bool(vervolg), ("p. 4", "verwijzing naar p. 6")
kop = p4.split(" · het bedrijf", 1)[0] + " · het bedrijf "
for nr, pagina in enumerate(vervolg, 6):
    assert pagina.startswith(kop), (nr, "kop")
    for deel in ("Kasbuffer · Basispad", eenheid_buffer, koppen):
        assert pagina.count(deel) == 1, (nr, deel)
    vorige = 4 if nr == 6 else nr - 1
    assert pagina.count("ervolg van p. ") == 1 and f"vervolg van p. {vorige} " in pagina, (nr, "vorige")
    laatste = nr == len(paginas)
    assert pagina.count("ervolg op p. ") == (0 if laatste else 1), (nr, "verwijzingen")
    assert laatste or f"Vervolg op p. {nr + 1}." in pagina, (nr, "volgende")
    stukken.append((nr, pagina.split(koppen, 1)[1].split("Vervolg op p. ", 1)[0]))
# Elke jaarrij van de opgeslagen liquiditeitstoets precies één keer, in volgorde, en elke pagina
# van de tabel met minstens één jaarrij; elke rij op weergaveprecisie tegenover de run.
verwacht = basis["liquiditeit"]
gelezen = []
for nr, stuk in stukken:
    labels = list(re.finditer(r"(?<!\S)(Opening|J\d+) ", stuk))
    assert labels, (nr, "kasbuffer zonder jaarrij")
    grenzen = [m.start() for m in labels[1:]] + [len(stuk)]
    gelezen += [(nr, m[1], stuk[m.start():einde].strip()) for m, einde in zip(labels, grenzen)]
jaren = ["Opening" if m["jaar"] == 0 else f"J{m['jaar']}" for m in verwacht]
assert [jaar for _, jaar, _ in gelezen] == jaren, ("kasbuffer", "ontbrekende, dubbele of verschoven rij",
    [jaar for _, jaar, _ in gelezen][:5], len(gelezen), len(jaren))
tekorten = {"buffertekort": "Buffertekort ", "financieringstekort": "Financieringstekort "}
per_pagina = {}
for (nr, jaar, rij), moment in zip(gelezen, verwacht):
    if moment["soort"] in tekorten:
        laatste = [tekorten[moment["soort"]], bedrag(moment["tekort"])]
    else:
        laatste = [bedrag(moment["ruimte"])]
    kandidaten = [""]
    for deel in [jaar + " ", bedrag(moment["cash"]), " ", bedrag(moment["buffer"]), " ", *laatste]:
        kandidaten = [k + v for k in kandidaten for v in ([deel] if isinstance(deel, str) else deel)]
    # Rijgrens: na de rij volgt het einde of een spatie (paginanummer), niet nog een cijfer.
    gevonden = [k for k in kandidaten if rij == k or rij.startswith(k + " ")]
    assert gevonden, ("kasbuffer p. " + str(nr), jaar, rij, sorted(kandidaten)[:2])
    print("GETOOND kasbuffer p.", nr, jaar, "·", gevonden[0])
    per_pagina[nr] = per_pagina.get(nr, 0) + 1
print("KASBUFFER PER PAGINA", per_pagina)
# De opgeslagen jaarbrugcontrole van het Basispad slaagt binnen haar A.13-tolerantie.
controle = basis["controle"]
assert controle["status"] == "geslaagd", controle
assert abs(Decimal(str(controle["verschil"]))) <= Decimal(str(controle["tolerantie"])), controle
print("JAARBRUG J1 CASH", controle["status"], "verschil", controle["verschil"],
      "tolerantie", controle["tolerantie"])
print("KASBLOKKEN GETOETST", grondslag)
PY
    must python3 "$scratch/r2-kasblokken.py" "$scratch/r2-rapport.txt" "$scratch/r2-kasvelden.json" \
        "$scratch/r2-kaspast.txt"
    expect "KASBLOKKEN GETOETST"
}

stap_tekstruimte() {
    begin "R2: variant met één alternatief en twee analistbronnen"
    # Rapport-bronnenlijst: de grensproef en de Ahold-proef draaien op een variant van de
    # R2-run die alleen `alternatieven` toevoegt; de rapportlink hieronder wijst naar die variant.
    python3 - "$scratch/ahold-r2.json" "$scratch/r2-run.json" <<'PY' >"$scratch/ahold-r2-alternatief.json"
import json, re, sys
from decimal import Decimal
with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand, parse_float=Decimal)
koersdatum = json.load(open(sys.argv[2]))["samenvatting"]["koersdatum"]
assert "alternatieven" not in aannames, "de R2-run heeft al alternatieven"
bronnen = [
    "Proefinvoer acceptatie rapport-bronnenlijst, bron 1: vereist rendement volgens CAPM voor "
    "een Europese aandelenindex in euro, met de risicovrije rente en de marktpremie die "
    "de proefomgeving voor deze acceptatie vastlegt.",
    "Proefinvoer acceptatie rapport-bronnenlijst, bron 2: bèta van de index ten opzichte van de "
    "markt gelijk aan één, vóór kosten en belasting, over de horizon van de run en in de "
    "beleggersvaluta euro, zonder valutarisico.",
]
assert all(180 <= len(b) <= 220 for b in bronnen), [len(b) for b in bronnen]
aannames["alternatieven"] = {
    "waarde": {"beleggersvaluta": "EUR", "rijen": [{
        "name": "Europese aandelen (CAPM)", "role": "benchmark",
        "return_kind": "capm_required", "annual_return": Decimal("0.07"), "currency": "EUR",
        "as_of": koersdatum, "source_refs": bronnen,
        "comparison": {"horizon_years": aannames["h"]["waarde"], "costs": "before", "tax": "before"},
    }]},
    "reden": "Proefinvoer acceptatie rapport-bronnenlijst: één alternatief naast de aandeelrij."}
print(re.sub(r'"@@([^"@]*)@@"', r"\1", json.dumps(aannames, default=lambda d: f"@@{d}@@")))
PY
    must analyse_stdin "$scratch/ahold-r2-alternatief.json" variant "$r2_run"
    r2_run=$(awk '/^Run / {print $2}' "$out")
    [ -n "$r2_run" ] || fail "geen variant met alternatief"
    db_sql "SELECT output->'alternatieven'->'rijen'->0->>'status' FROM analytics.runs WHERE id = '$r2_run'"
    [ "$(cat "$out")" = bruikbaar ] || fail "alternatief niet bruikbaar: $(cat "$out")"
    # De herkomsten (bronsoort en oorsprong) van het runsnapshot, zoals p. 5 ze noemt.
    cat >"$scratch/r2-herkomsten.py" <<'PY'
import json, sys
from uuid import UUID
from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings

runtime = Runtime(load_settings())
try:
    snapshot = use_cases.snapshot(runtime.securities, runtime.evidence, UUID(sys.argv[1]),
                                  UUID(sys.argv[2]))
    soort = {"esef": "ESEF", "eodhd": "EODHD", "document": "Document"}
    herkomsten = {f"{soort[b.source]} · {b.origin if b.source == 'esef' else b.origin[:8]}"
                  for w in snapshot.values for b in w.sources}
    print("HERKOMSTEN", json.dumps(sorted(herkomsten)))
finally:
    runtime.dispose()
PY
    must dc exec -T api python -c "$(cat "$scratch/r2-herkomsten.py")" "$security_id" "$snapshot_id"
    expect "HERKOMSTEN"
    grep '^HERKOMSTEN ' "$out" | sed 's/^HERKOMSTEN //' >"$scratch/r2-herkomsten.json"
    cat >"$scratch/r2-tekstruimte.py" <<'PY'
import json, re, sys

proef, naam, pdftekst, advies, documenten, herkomsten = sys.argv[1:]
paginas = [" ".join(p.split()) for p in open(pdftekst).read().split("\f")[:-1]]
paginas = [p for p in paginas if "Waar rust het advies op?" not in p and "Welke bron eerst?" not in p]
if proef == "grens":
    assert len(paginas) == 5, len(paginas)
else:
    assert len(paginas) >= 5 and (len(paginas) > 5) is ("vervolg op p. 6" in paginas[3]), len(paginas)
assert "Europese aandelen (CAPM)" in paginas[4], "alternatiefrij op p. 5"
for nr, pagina in enumerate(paginas, 1):
    assert pagina.startswith(naam + " "), (nr, naam)
assert paginas[4].count(naam) == 2, ("aandeelrij", naam)
bronnen = paginas[4].split("Bronnen en vindplaatsen", 1)[1].split(" Begrippen ", 1)[0]
# Geen XBRL-concept of EODHD-veldpad; één F-markering per herkomst die p. 1-4 gebruiken, uit
# het runsnapshot; elke markering van p. 1-4 staat op p. 5.
assert not any("ifrs-full:" in p or "Financials." in p for p in paginas), "ruwe vindplaats"
herkomsten = set(json.load(open(herkomsten)))
regels = re.findall(r"F (\[\d+\]) ((?:ESEF|EODHD|Document) · \S+) · ", bronnen)
labels = [label for _, label in regels]
gebruikt = {m for p in paginas[:4] for m in re.findall(r"\[\d+\]", p)}
assert len(labels) == len(set(labels)) and set(labels) <= herkomsten, (labels, herkomsten)
assert {marker for marker, _ in regels} <= gebruikt, ("ongebruikte herkomst op p. 5", regels)
for marker in sorted(gebruikt):
    assert marker in bronnen, ("markering van p. 1-4 ontbreekt op p. 5", marker)
print("HERKOMSTEN OP P. 5", naam, len(labels), "van", len(herkomsten), sorted(labels))
documenten = json.load(open(documenten))
bestanden = {
    documenten["upload"]: ("proef-r2-notitie.txt", "publicatiedatum onbekend"),
    documenten["publicatie"]: ("Proefpublicatie acceptatie R2.html", "24 nov 2026"),
}
# Rapport-voorpagina: p. 1 toont van kans en risico alleen de kop, niet de volledige tekst.
weergaven = {"kans": (3, 5), "risico": (3, 5), "kwaliteitsoordeel": (4, 5),
             "omzetblootstelling": (4,), "deeloordelen": (4,)}
onderbouwing = json.load(open(advies))["onderbouwing"]
# Rapport-lacunes: alle zes velden, en de twee nieuwe elk met een eigen vindplaats.
assert len(onderbouwing) == 6, sorted(onderbouwing)
if proef == "grens":
    assert all(len(v["tekst"]) == 300 for v in onderbouwing.values())
vindplaatsen = [(b["document_id"], b["positie"]) for v in onderbouwing.values() for b in v["bronnen"]]
for veld in ("omzetblootstelling", "deeloordelen"):
    (eigen,) = [(b["document_id"], b["positie"]) for b in onderbouwing[veld]["bronnen"]]
    assert vindplaatsen.count(eigen) == 1, (veld, eigen)
for veld, inhoud in onderbouwing.items():
    if veld == "volgmoment":
        continue
    (vindplaats,) = inhoud["bronnen"]
    document, positie = vindplaats["document_id"], vindplaats["positie"]
    bestand, datum = bestanden[document]
    revisie = documenten["revisies"][document]
    # P. 5 toont de vier bestaande oordelen; de twee nieuwe staan volledig op p. 4.
    bronpagina = weergaven[veld][-1]
    markering = re.search(re.escape(inhoud["tekst"]) + r" (\[\d+\])", paginas[bronpagina - 1])
    assert markering, (bronpagina, veld)
    citaat = f"O {markering[1]} {bestand} · passage {positie} · {datum} · revisie {revisie}"
    assert citaat in bronnen, (5, veld, citaat)
    for nr in weergaven[veld]:
        assert markering[0] in paginas[nr - 1], (nr, veld, markering[0])
    if veld in ("omzetblootstelling", "deeloordelen"):
        print("VINDPLAATS GETOETST", veld, "p. 4 → p. 5", citaat)
# P. 3: beide argumentkolommen gevuld (risico en kans), dus geen beperkingsregel.
assert {"risico", "kans"} <= json.load(open(advies))["onderbouwing"].keys()
assert "Beperking" not in paginas[2], (3, "beperkingsregel bij twee gevulde kolommen")
print("TEKSTRUIMTE GETOETST", naam, "·", len(paginas), "pagina's")
PY
    for proef in grens ahold; do
        begin "R2: tekstruimte $proef"
        case "$proef" in
            grens) naam="Koninklijke Proefmaatschappij voor Voedingsmiddelen en Supermarkten Nederland NV" ;;
            ahold) naam="Koninklijke Ahold Delhaize NV" ;;
        esac
        db_sql "UPDATE securities.securities SET name = '$naam' WHERE id = '$security_id'"
        must r2_advies "$proef"
        expect "AANBEVELING"
        rapport_pdf "$security_id" "$r2_run" "$scratch/r2-$proef.pdf" || fail "rapport niet gedownload"
        dc exec -T api pdftotext -raw - - <"$scratch/r2-$proef.pdf" >"$scratch/r2-$proef.txt" \
            || fail "pdftotext faalde"
        must python3 "$scratch/r2-tekstruimte.py" "$proef" "$naam" "$scratch/r2-$proef.txt" \
            "$scratch/r2-advies-$proef.json" "$scratch/r2-documenten.json" \
            "$scratch/r2-herkomsten.json"
        expect "TEKSTRUIMTE GETOETST"
        # Kasbuffer per pagina, ook met de lange naam in elke paginakop.
        kasvelden "$scratch/r2-kasvelden-$proef.json"
        kaspast "$scratch/r2-kaspast-$proef.txt"
        must python3 "$scratch/r2-kasblokken.py" "$scratch/r2-$proef.txt" "$scratch/r2-kasvelden-$proef.json" \
            "$scratch/r2-kaspast-$proef.txt"
        expect "KASBLOKKEN GETOETST"
    done
    run_url "Rapport R2 (klik Rapport maken)" "$security_id" "$r2_run"
    if [ "${taak:-}" = 27-rapport-zonder-placeholders ]; then
        begin "Rapport zonder placeholders: vaste invoer zonder aanbeveling, maatstaf of kasbasis"
        python3 - "$scratch/ahold-r2-alternatief.json" "$scratch/r2-run.json" <<'PYPROEF' >"$scratch/rapport-zonder-placeholders.json"
import json, re, sys
from decimal import Decimal
with open(sys.argv[1]) as bestand:
    aannames = json.load(bestand, parse_float=Decimal)
p0 = Decimal(json.load(open(sys.argv[2]))["samenvatting"]["p0"])
aannames.pop("historische_kasbasis", None)
for scenario in aannames["scenarios"]:
    waarde = scenario.get("waarde", scenario)
    waarde["verkoopaanname"] = {
        "waarde": {"naam": "Vaste verkoopprijs in de proef", "bedrag_per_aandeel": str(p0)},
        "reden": "Proefinvoer rapport zonder placeholders: vaste verkoopprijs op P0, zonder verkoopmultiple.",
    }
    for jaar in waarde["jaren"]:
        jaar.pop("kasbasis", None)
aannames["beslissende_lacunes"] = {"waarde": [
    f"Voorbehoud bij {onderdeel}: de beschikbare informatie geeft nog geen zekerheid voor de hele "
    "horizon. Een ongunstige ontwikkeling kan de kasstroom en het verwachte rendement verlagen. "
    "De belegger moet dit bij nieuwe bedrijfsinformatie opnieuw beoordelen."
    for onderdeel in ("herfinanciering", "dividendbeleid", "werkkapitaal", "leaseverplichtingen",
                       "valutakoersen", "investeringen", "belastingdruk", "aandeleninkoop")
], "reden": "Vaste proefinvoer met acht lange voorbehouden zoals bij Ahold-run 74e843ff."}
print(re.sub(r'"@@([^"@]*)@@"', r"\1", json.dumps(aannames, default=lambda d: f"@@{d}@@")))
PYPROEF
        must analyse_stdin "$scratch/rapport-zonder-placeholders.json" variant "$r2_run"
        zonder_run=$(awk '/^Run / {print $2}' "$out")
        [ -n "$zonder_run" ] || fail "geen opgeslagen proefrun zonder placeholders"
        rapport_pdf "$security_id" "$zonder_run" "$scratch/rapport-zonder-placeholders.pdf" \
            || fail "rapport zonder placeholders niet gedownload"
        dc exec -T api pdftotext -layout - - <"$scratch/rapport-zonder-placeholders.pdf" \
            >"$scratch/rapport-zonder-placeholders.txt" || fail "pdftotext faalde"
        run_url "Rapport zonder placeholders (klik Rapport maken)" "$security_id" "$zonder_run"
    fi
}

stap_voorpagina() {
    begin "Rapport-voorpagina: v6-run met vier onderbouwingskoppen, p. 1 tegenover de run"
    must r2_advies voorpagina
    expect "AANBEVELING"
    voorpagina_advies=$(awk '/^AANBEVELING / {print $3}' "$out")
    rapport_pdf "$security_id" "$r2_run" "$scratch/voorpagina.pdf" || fail "rapport niet gedownload"
    dc exec -T api pdftotext -raw - - <"$scratch/voorpagina.pdf" >"$scratch/voorpagina.txt" \
        || fail "pdftotext faalde"
    dc exec -T api pdftotext -f 1 -l 1 -bbox - - <"$scratch/voorpagina.pdf" \
        >"$scratch/voorpagina-bbox.html" || fail "pdftotext -bbox faalde"
    # Alleen de runvelden die p. 1 toont, zodat het log klein blijft.
    db_sql "SELECT jsonb_build_object(
        'versie', calculation_version, 'koersdatum', resolved_input->'waarden'->'peildatum',
        'p0', resolved_input->'waarden'->'p0', 'q', resolved_input->'waarden'->'q',
        'houdgrens', resolved_input->'waarden'->'houdgrens', 'h', resolved_input->'waarden'->'h',
        'irr', output->'gewogen'->'irr', 'koopgrens', output->'gewogen'->'koopgrens',
        'houdprijs', output->'houdprijs', 'afstanden', output->'grensafstanden',
        'ke', output->'eigenvermogenskosten', 'v0', output->'waardering'->'gewogen_v0',
        'omslag_k_e', output->'omslag_k_e', 'stress', output->'stress',
        'positielimiet', output->'positielimiet', 'kas', output->'kasrendement_j1',
        'ankers', output->'waardering'->'curve'->'ankers',
        'modelzone', output->'modelzone', 'gewogen_irr', output->'gewogen'->'irr',
        'jaren', (SELECT jsonb_agg(jsonb_build_object('jaar', b->'jaar', 'm', b->'maatstaven'))
                  FROM jsonb_array_elements(output->'historie'->'boekjaren') b),
        'omzet', (SELECT jsonb_agg(v) FROM evidence.snapshots sn,
                      jsonb_array_elements(sn.snapshot_values) v
                  WHERE sn.id = runs.snapshot_id AND v->>'concept' = 'netto_omzet'
                      AND v->'period'->>'kind' = 'boekjaar'),
        'scenarios', (SELECT jsonb_agg(jsonb_build_object('rol', s->'rol', 'gewicht', s->'gewicht',
                          'irr', s->'horizonrendement'->'irr'))
                      FROM jsonb_array_elements(output->'scenarios') s)
        )::text FROM analytics.runs WHERE id = '$r2_run'"
    cp "$out" "$scratch/voorpagina-run.json"
    dc exec -T api python - "$security_id" >"$scratch/volgmoment-kalender.json" <<'PYKALENDER' || fail "boekjaren niet gelezen"
import json, sys
from uuid import UUID
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.actualiteit import quarters
runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        jaren = dossier.evidence.fiscal_years(UUID(sys.argv[1]))
        kalender = [p for jaar in jaren for p in (jaar, *quarters(jaar))]
        print(json.dumps([{"kind": p.kind, "label": p.label, "start": str(p.start),
                           "end": str(p.end)} for p in kalender]))
finally:
    runtime.dispose()
PYKALENDER
    cat >"$scratch/voorpagina-controle.py" <<'PY'
import base64, html, json, re, sys, zlib
from decimal import ROUND_HALF_UP, Decimal
pdfpad, pdftekst, runpad, naam, bboxpad, kalenderpad = sys.argv[1:]
bbox = open(bboxpad).read()
run = json.loads(open(runpad).read().strip(), parse_float=Decimal)
paginas = [" ".join(p.split()) for p in open(pdftekst).read().split("\f")[:-1]]
paginas = [p for p in paginas if "Waar rust het advies op?" not in p and "Welke bron eerst?" not in p]
p1, p2, p3 = paginas[:3]
bronnen = " ".join(paginas[3:])  # p. 4 en het bronregister (p. 5)
D = Decimal
def pct(w, n=1):
    return f"{(D(w) * 100).quantize(D(1).scaleb(-n), ROUND_HALF_UP)}".replace(".", ",").replace("-", "−") + "%"
def kort(w):  # q en houdgrens: 10% in plaats van 10,0%
    return pct(w).replace(",0%", "%")
def euro(w):
    tekst = f"{D(w).quantize(D('.01'), ROUND_HALF_UP):,.2f}"
    return "€" + tekst.replace(",", " ").replace(".", ",").replace(" ", ".")
def keer(w):
    return f"{D(w).quantize(D('.1'), ROUND_HALF_UP)}".replace(".", ",").replace("-", "−") + "×"
def bruikbaar(m):
    return isinstance(m, dict) and m.get("status") == "bruikbaar" and m.get("waarde") is not None
def staat(tekst, waar=p1, wat="p. 1"):
    assert tekst in waar, (wat, tekst, waar[:3000])
    print("P1 GETOETST" if waar is p1 else "GETOETST", tekst)

assert run["versie"] == 18, ("rekenversie", run["versie"])
# Spec 1 en Ahold: de opgeslagen underlying marge 2025 is 4,0% ± 0,1 pp (Q4 2025 Summary Report, p. 3).
jaren = {j["jaar"]: j["m"] for j in run["jaren"]}
marge = jaren["2025"]["underlying_marge"]
assert bruikbaar(marge) and abs(D(marge["waarde"]) - D("0.040")) <= D("0.001"), marge
print("UNDERLYING MARGE 2025", marge["waarde"])

# Kop (#1–#4) en advies met vier koppen (spec 3).
assert re.match(re.escape(naam) + r" · \S+ ", p1), ("p. 1 naam en ticker", p1[:200])
staat(euro(run["p0"]))
hg = "uit" if run["houdgrens"] is None else kort(run["houdgrens"])
staat(f"horizon {run['h']} jaar · eis {kort(run['q'])} · houdgrens {hg}")
staat("· advies ")
staat("ADVIES · O Houden")
zone = run["modelzone"]["waarde"]
if zone != "HOUDEN":
    staat(f"Modelzone {zone} (M) · these (O): ")
grens = [veld for veld in ("koopgrens", "houdprijs")
         if bruikbaar(run["afstanden"][veld]) and abs(D(run["afstanden"][veld]["waarde"])) <= D("0.01")]
label = {("koopgrens",): "op de grens met Kopen", ("houdprijs",): "op de grens met Verkopen",
         ("koopgrens", "houdprijs"): "Op beide modelgrenzen"}.get(tuple(grens))
for tekst in ("op de grens met Kopen", "op de grens met Verkopen", "Op beide modelgrenzen"):
    assert (tekst in p1) is (tekst == label), ("grenslabel", tekst, run["afstanden"])
staat("Kwaliteit O Stabiele winkelmarge")
for kop in ("KANS · O Omzetgroei Verenigde Staten", "RISICO · O Margedruk"):
    staat(kop)
# Volgmoment: de boekjaren uit ESEF bepalen de periode; de modelzone kiest de uitgangen.
from datetime import date, timedelta
kalender = json.load(open(kalenderpad))
jaar = max((p for p in kalender if p["kind"] == "boekjaar"), key=lambda p: p["end"])
begin, einde = date.fromisoformat(jaar["start"]), date.fromisoformat(jaar["end"])
lengte = einde - begin + timedelta(days=1)
assert lengte.days == 364, ("Ahold-proefkalender 52 weken", jaar)
koers = run["koersdatum"]
koers = date(*(int(koers[k]) for k in ("jaar", "maand", "dag")))
kandidaten = []
for p in kalender:
    # De proefkalender eindigt in 2025; hetzelfde 52-wekenpatroon in 2026 en 2027.
    for offset in (0, 1, 2) if begin <= date.fromisoformat(p["start"]) else (0,):
        grens = date.fromisoformat(p["end"]) + lengte * offset
        grens += timedelta(days=60 if p["kind"] == "kwartaal" else 120)
        if grens > koers:
            label = str(int(p["label"][:4]) + offset) + p["label"][4:]
            kandidaten.append((grens, p["kind"] != "kwartaal", label))
dag, _, periode = min(kandidaten)
maanden = ("jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec")
kop = f"{periode}-bericht · uiterlijk {dag.day} {maanden[dag.month - 1]} {dag.year}"
staat("VOLGMOMENT · M " + kop)
staat("Volgmoment M " + kop, paginas[4], "p. 5")
# Rendement, prijs en koersladder (#7–#15).
if bruikbaar(run["irr"]):
    staat(pct(run["irr"]["waarde"]) + " p.j.")
staat(f"eis {kort(run['q'])}")
if bruikbaar(run["v0"]):
    boven = "Boven" if D(run["p0"]) > D(run["v0"]["waarde"]) else "Onder"
    staat(f"{boven} waarde bij kₑ {pct(run['ke'])}")
    staat("V0 " + euro(run["v0"]["waarde"]))
if bruikbaar(run["omslag_k_e"]):
    staat("omslag-kₑ " + pct(run["omslag_k_e"]["waarde"]))
if bruikbaar(run["koopgrens"]):
    staat(euro(run["koopgrens"]["waarde"]))
    staat("Kopen t/m " + euro(run["koopgrens"]["waarde"]))
if bruikbaar(run["houdprijs"]):
    staat("Verkopen boven " + euro(run["houdprijs"]["waarde"]))
staat("nu " + euro(run["p0"]))
assert re.search(r"slotbereik 12 maanden \(F\) \[\d+\]", p1) or \
    "Nog geen koersbereik: de lokale koersreeks is niet eenduidig herleidbaar." in p1, "slotbereik"
# Kaarten (#16–#17): verkoopmaatstaf, uitkering, marges, groei en de twee kerncijfers.
staat("Prijs: wat betaal je?")
staat("koers/FCFE · ")
staat("Terug aan aandeelhouders")
laatste = sorted(jaren)[-3:]
waarden = []
for j in laatste:
    for veld in ("underlying_marge", "ebitmarge"):
        m = jaren[j][veld]
        waarden.append(f"{(D(m['waarde']) * 100).quantize(D('.1'), ROUND_HALF_UP)}".replace(".", ",")
                       if bruikbaar(m) else "—")
staat(" ".join(waarden) + " " + " ".join(laatste))
print("MARGES", dict(zip(laatste, zip(waarden[::2], waarden[1::2]))))
for j in laatste:
    g = jaren[j]["omzetgroei"]
    if bruikbaar(g):
        staat(f"{j} " + ("+" if D(g["waarde"]) > 0 else "") + pct(g["waarde"]))
# #17b: netto-omzet van dezelfde drie afgesloten boekjaren uit het runsnapshot, op weergaveprecisie
# (1 decimaal in de gemeenschappelijke eenheid), met de bronmarkeringen van die waarde, per kolom: elk
# woord van #17b hoort bij de kolom van het dichtstbijzijnde jaarlabel (woordposities uit pdftotext -bbox).
omzet = {w["period"]["label"]: w for w in run["omzet"] or []}
getoond = [float(omzet[j]["value"]) for j in laatste if j in omzet]
deler, eenheid = next(((d, n) for d, n in ((1e9, "mrd"), (1e6, "mln"))
                       if max(map(abs, getoond), default=0) >= d), (1.0, ""))
if getoond:
    staat(f"Netto-omzet · {eenheid} ".replace("  ", " "))
SOORT = {"esef": "ESEF", "eodhd": "EODHD", "document": "Document"}
eenheid_pt = float(re.search(r'<page width="([\d.]+)"', bbox)[1]) / 900  # pt per pagina-eenheid
woorden = [(float(a) / eenheid_pt, float(b) / eenheid_pt, float(c) / eenheid_pt, html.unescape(t))
           for a, b, c, t in re.findall(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">([^<]*)</word>', bbox)]
vak = [w for w in woorden if w[0] >= 658 and w[2] <= 846]  # #17b: x 660–844
# Jaren op y 569, of op y 599 als #17b geen notities heeft (bugfix voorpagina-opmaak).
jaarrij = min(b for a, b, c, t in vak if 562 < b < 612 and t in laatste)
kolommen = {t: (a + c) / 2 for a, b, c, t in vak if abs(b - jaarrij) < 4 and t in laatste}
assert sorted(kolommen) == laatste and sorted(kolommen, key=kolommen.get) == laatste, ("jaren", kolommen)
per_jaar = {j: [] for j in laatste}
for a, b, c, t in sorted(w for w in vak if 495 < w[1] < jaarrij - 3):  # staaflabels: y 501 tot de jaren
    per_jaar[min(laatste, key=lambda j: abs(kolommen[j] - (a + c) / 2))].append((round(b), a, t))
for j in laatste:
    kolom = " ".join(t for _, _, t in sorted(per_jaar[j]))
    if j not in omzet:
        assert kolom == "Nog geen omzet: dit onderdeel is niet vastgelegd in de analyse.", ("omzetlacune", j, kolom)
        print("OMZET", j, "lacune")
        continue
    bedrag = f"{float(omzet[j]['value']) / deler:.1f}".replace(".", ",")
    gevonden = re.fullmatch(re.escape(bedrag) + r"((?: \[\d+\])+)", kolom)
    assert gevonden, ("omzetlabel in kolom", j, bedrag, kolom)
    nummers = re.findall(r"\d+", gevonden[1])
    herkomsten = {(b["source"], b["origin"]) for b in omzet[j]["sources"]}
    assert len(nummers) == len(herkomsten), ("bronmarkeringen", j, nummers, herkomsten)
    for bron, oorsprong in herkomsten:
        label = oorsprong if bron == "esef" else oorsprong[:8]
        assert any(f"[{n}] {SOORT[bron]} · {label}" in bronnen for n in nummers), (
            "bronregel", j, bron, label, nummers)
    print("OMZET", j, bedrag, nummers, sorted(herkomsten))
kas = run["kas"]
staat((pct(kas["waarde"]) if bruikbaar(kas) else kas["status"])
      + " kasrendement J1 · FCFE Basis op beurswaarde (M)")
schuld = jaren[laatste[-1]]["nettoschuld_ebitda"]
staat((keer(schuld["waarde"]) if bruikbaar(schuld) else schuld["status"])
      + f" nettoschuld incl. leases / EBITDA {laatste[-1]} (M)")
# Scenario's en stresspad (#18).
ROLLEN = {"negatief": "Negatief", "bescheiden tegenvaller": "Tegenvaller", "basis": "Basis",
          "positief": "Positief"}
for sc in run["scenarios"]:
    rij = f"{ROLLEN[sc['rol']]} · {pct(sc['gewicht'], 0)} "
    staat(rij + (pct(sc["irr"]["waarde"]) if bruikbaar(sc["irr"]) else sc["irr"]["status"]))
verlies = run["stress"]["verlies_p0"]
pad = f"Stresspad {ROLLEN[run['stress']['rol']]}: "
if not bruikbaar(verlies):
    stresstekst = pad + verlies["status"]
elif D(verlies["waarde"]) > 0:
    stresstekst = pad + "verlies " + pct(verlies["waarde"])
elif D(verlies["waarde"]) < 0:
    stresstekst = pad + "winst " + pct(-D(verlies["waarde"]))
else:
    stresstekst = pad + "0%"
staat(stresstekst)
limiet = run["positielimiet"]
staat("positielimiet " + (pct(limiet["waarde"], 0) if bruikbaar(limiet) else limiet["status"]))
# Bugfix voorpagina-opmaak: de stresspadtekst staat op één regel (gelijke yMin ± 1 pt).
# Elk woord van de volledige tekst moet, in volgorde, op één regel staan: per beginwoord de woorden
# met dezelfde yMin, op x gesorteerd, en daarin de tekst als aaneengesloten reeks.
vlak = sorted(w for w in woorden if 960 < w[1] < 1000 and 56 <= w[0] and w[2] <= 426)
delen = stresstekst.split()
pad_woorden = None
for begin in vlak:
    regel = [w for w in vlak if abs(w[1] - begin[1]) <= 1 / eenheid_pt]
    teksten = [t for *_, t in regel]
    for i in range(len(regel) - len(delen) + 1):
        if teksten[i:i + len(delen)] == delen:
            pad_woorden = regel[i:i + len(delen)]
    if pad_woorden:
        break
assert pad_woorden, ("stresspad niet op één regel", stresstekst, vlak)
assert max(b for _, b, _, _ in pad_woorden) - min(b for _, b, _, _ in pad_woorden) <= 1 / eenheid_pt, (
    "stresspad op meer regels", pad_woorden)
print("STRESSPAD OP EEN REGEL", " ".join(t for *_, t in pad_woorden))
# De legenda van #16b toont dividend en netto inkoop allebei met één decimaal.
legenda = " ".join(t for a, b, c, t in sorted(woorden, key=lambda w: (round(w[1]), w[0]))
                   if 630 < b < 680 and 56 <= a and c <= 426)
for deel in ("dividend", "netto inkoop"):
    assert re.search(re.escape(deel) + r" [+−]\d+,\d%", legenda), ("legenda #16b", deel, legenda)
print("LEGENDA #16b", legenda)
# Omslag (#19): p. 1 en p. 3 noemen dezelfde verkoopmaatstaf en omslagmultiples, of dezelfde lacune.
staat("Wat laat het advies omslaan?")
if "Nog geen curve: de analyse bevat geen bruikbare waarderingsreeks." in p3:
    staat("Nog geen curve: de analyse bevat geen bruikbare waarderingsreeks.")
    assert "Kopen vanaf" not in p1 and "Verkopen onder" not in p1, "ankers zonder curve"
    print("OMSLAG: dezelfde curvelacune op p. 1 en p. 3")
else:
    staat(f"koers/FCFE over {run['h']} jaar")
    model = re.search(r"model koers/FCFE ([\d.,]+×)", p3)
    kopen = re.search(r"modelzone KOPEN ≥ koers/FCFE ([\d.,]+×)", p3)
    houden = re.search(r"modelzone HOUDEN ≥ koers/FCFE ([\d.,]+×)", p3)
    assert model, ("p. 3 model", p3[:1500])
    # Een onbruikbaar anker toont op p. 1 zijn opgeslagen status, zonder waarde en tick.
    ankers = run["ankers"] or {}
    for sleutel, tekst, gevonden in (("model", "model", model), ("q", "Kopen vanaf", kopen),
                                     ("houdgrens", "Verkopen onder", houden)):
        anker = ankers.get(sleutel)
        if anker is not None and not bruikbaar(anker):
            staat(f"{tekst}: {anker['status']}")
            assert not gevonden or f"{tekst} {gevonden[1]}" not in p1, ("anker", sleutel)
        elif gevonden:
            staat(f"{tekst} {gevonden[1]}")
    print("OMSLAG GETOETST", model[1], kopen and kopen[1], houden and houden[1])
staat("F feit · M model · O oordeel · verdieping en bronnen p. 2–5")
# Voetnoten p. 2 en p. 3: de rekenversie van de run.
staat(f"M = run (rekenversie {run['versie']})", p2, "p. 2")
staat(f"uit de run (rekenversie {run['versie']})", p3, "p. 3")

# Spec 5 en palet: lettergrootte van p. 1 en de Negatief-kleur, uit de paginastromen.
pdf = open(pdfpad, "rb").read()
objecten = {int(n): body for n, body in re.findall(rb"(\d+) 0 obj\r?\n(.*?)endobj", pdf, re.DOTALL)}
kids = [int(k) for k in re.findall(rb"(\d+) 0 R", re.search(rb"/Kids \[([^\]]*)\]", pdf)[1])]
def stroom(pagina):
    inhoud = int(re.search(rb"/Contents (\d+) 0 R", objecten[kids[pagina]])[1])
    ruw = re.search(rb"stream\r?\n(.*?)endstream", objecten[inhoud], re.DOTALL)[1].strip()
    if ruw.endswith(b"~>"):
        ruw = base64.a85decode(ruw[:-2])
    return zlib.decompress(ruw).decode("latin-1")
def kleuren(tekst):
    return {"#" + "".join(f"{round(float(v) * 255):02x}" for v in m)
            for m in re.findall(r"([\d.]+) ([\d.]+) ([\d.]+) rg", tekst)}
eerste = stroom(0)
# De voorpagina schaalt 900 pagina-eenheden naar A4; alle tekst van p. 1 staat na die schaal.
schaal = next(m for m in re.finditer(r"([\d.]+) 0 0 ([\d.]+) 0 0 cm", eerste) if float(m[1]) != 1)
groottes = [float(g) for g in re.findall(r"/F\d+(?:\+\d+)? ([\d.]+) Tf", eerste[schaal.end():])]
schaal = float(schaal[1])
kleinste = min(groottes) * schaal
assert kleinste >= 7.5, ("lettergrootte p. 1", kleinste)
print("KLEINSTE LETTER P. 1", round(kleinste, 2), "pt over", len(groottes), "tekstblokken")
# Elke Negatief-markering in #5c2f0e. P. 1 (scenariostaaf en -label, #18a) en p. 2 (stippen en
# labels) dragen ze; p. 3 tekent geen scenario's en p. 4 alleen het Basispad. Een vroegere
# Negatief-kleur is daarom nergens een markering. Twee ervan hebben een eigen rol: #a3470d is de
# normlijn op p. 2 en #a44e0d is STRESS (verplichtingen en tekorten) op p. 4; daar telt de
# markering zelf, niet de kleur alleen.
VROEGER = {"#a3470d", "#a44e0d", "#b4561a"}
for nr, eigen_rol in ((0, set()), (1, {"#a3470d"}), (2, set()), (3, {"#a44e0d"})):
    gebruikt = kleuren(stroom(nr))
    if nr < 2:
        assert "#5c2f0e" in gebruikt, ("Negatief-markering ontbreekt", nr + 1)
    assert not (gebruikt & VROEGER) - eigen_rol, ("vroegere Negatief-kleur", nr + 1, gebruikt & VROEGER)
print("PALET GETOETST: Negatief #5c2f0e op p. 1 en p. 2; geen vroegere Negatief-markering op p. 1–4")
# Bugfix voorpagina-opmaak, uit de tekenstroom van p. 1 (pagina-eenheden, y omhoog: 1273 − y).
# De eislijn van #18a (2 breed, #3b755f, vanaf y 796) snijdt de bbox van geen scenariowaardelabel.
eis = [float(m[4]) for m in re.finditer(
    r"([\d.]+) ([\d.]+) ([\d.]+) RG\n2 w\n\[\] 0 d\nn ([\d.]+) 477 m ([\d.]+) [\d.]+ l S", eerste)
    if kleuren(f"{m[1]} {m[2]} {m[3]} rg") == {"#3b755f"} and m[4] == m[5]]
assert len(eis) == 1, ("eislijn #18a", eis)
waardelabels = [w for w in woorden if 795 < w[1] < 910 and 164 <= w[0] and w[2] <= 426
                and re.fullmatch(r"[−-]?\d+,\d%", w[3])]
assert waardelabels, "scenariowaardelabels"
for a, b, c, t in waardelabels:
    assert c < eis[0] - 1 or a > eis[0] + 1, ("eislijn door scenariolabel", t, a, c, eis[0])
print("EISLIJN VRIJ", round(eis[0], 1), [t for *_, t in waardelabels])
# De hoogste staaf van #17a (b 16) en van #17b (b 24) is minstens 40 eenheden.
staven = [(float(x), float(x2) - float(x), abs(float(y1) - float(y0))) for x, y0, x2, y1 in re.findall(
    r"n\n([\d.]+) ([\d.]+) m\n([\d.]+) \2 l\n[^\n]* c\n\3 ([\d.]+) l", eerste)]
for kaart, links, rechts, breed in (("#17a", 474, 650, 16), ("#17b", 660, 844, 24)):
    hoogte = max(h for x, b, h in staven if links <= x <= rechts and abs(b - breed) < 0.01)
    assert hoogte >= 40, ("hoogste staaf", kaart, hoogte)
    print("HOOGSTE STAAF", kaart, round(hoogte, 1))
print("VOORPAGINA GETOETST")
PY
    db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
    naam=$(tr -d '\r\n' <"$out")
    must python3 "$scratch/voorpagina-controle.py" "$scratch/voorpagina.pdf" "$scratch/voorpagina.txt" \
        "$scratch/voorpagina-run.json" "$naam" "$scratch/voorpagina-bbox.html" \
        "$scratch/volgmoment-kalender.json"
    expect "VOORPAGINA GETOETST"
    run_document "$r2_run" "$scratch/volg-run.json"
    must controleer_rapportdrempels "$scratch/voorpagina.txt" 1 2 5
    rapport_pdf "$security_id" "$ev_id" "$scratch/eindmultiple.pdf" || fail "EV/EBITDA-rapport niet gedownload"
    dc exec -T api pdftotext -f 1 -l 1 -raw - - <"$scratch/eindmultiple.pdf" >"$scratch/eindmultiple-p1.txt" \
        || fail "pdftotext eindmultiple faalde"
    cat >"$scratch/eindmultiple-p1-controle.py" <<'PY'
import json, sys
from decimal import Decimal

def decimaal(waarde):
    return f"{Decimal(waarde):.1f}".replace(".", ",")

analyse = json.load(open(sys.argv[1]))
basis = next(s for s in analyse["scenarios"] if s["rol"] == "basis")
band = analyse["multiples"]["ev_band"]
eind = basis["eindmultiple"]
status = "" if eind["status"] == "bruikbaar" else f" ({eind['status']})"
tekst = (f"Impliciete economische multiple op H · Basis {decimaal(eind['waarde'])}×{status}"
         f" · historie {decimaal(band['laag'])}–{decimaal(band['hoog'])}×")
p1 = " ".join(open(sys.argv[2]).read().split())
assert tekst in p1, (tekst, p1)
print("EINDMULTIPLE EN BAND OP P. 1 GETOETST", tekst)
PY
    must python3 "$scratch/eindmultiple-p1-controle.py" "$scratch/api-$ev_id.json" "$scratch/eindmultiple-p1.txt"
    say "Advies met vier koppen vastgelegd op $voorpagina_advies"
    run_url "Rapport-voorpagina (klik Rapport maken)" "$security_id" "$r2_run"
}

stap_advies() {
begin "Advies bij de Ahold-ouderrun en margevariant"
must proefadvies "$run_id" "Aanhouden op basis van het margepad." "EBIT-marge 3,8% in het eerste Basisjaar" \
    "De Basis-marge loopt op naar 4,0%; een structurele marge onder 3,4% ontkracht de these."
must proefadvies "$variant_id" "Aanhouden ondanks een lager margepad." "EBIT-marge 3,4% in elk Basisjaar" \
    "De variant houdt rekening met vier jaar prijsinvesteringen; een blijvend lagere marge ontkracht de these."
}

# Overzicht (spec 05-overzicht-kwaliteit-prijs). Ahold krijgt na de twee analyses een nieuwer
# toegelaten snapshot met 3% hogere omzet in het nieuwste boekjaar (proefkopie via de
# opslagroute van Evidence); de browser vergelijkt op 1280 en 375 px met GET …/analyses/{id}.
# Het tweede dossier krijgt synthetische slotkoersen en jaarcijfers 2021-2025 (nep-EODHD via de
# gewone import en normalisatie, geen netwerk) en een toegelaten snapshot, zonder run: openen
# start niets en het dossier blijft voor de eigenaar vóór de eerste analyse.
overzicht_klaar='
import sys
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.evidence.adapters.postgres import PostgresEvidenceStore

settings = load_settings()
runtime = Runtime(settings)
effect = UUID(sys.argv[1])
try:
    with runtime.dossier() as dossier:
        company = dossier.securities.get_security(effect).company_id
        bron = max(dossier.evidence.snapshots(company), key=lambda s: s.recorded_at)
    jaar = max(v.period.label for v in bron.values if v.concept == "netto_omzet"
               and v.period is not None and v.period.kind == "boekjaar")
    nieuw = (Decimal("1.03") * next(v.value for v in bron.values if v.concept == "netto_omzet"
             and v.period is not None and v.period.label == jaar)).quantize(Decimal(1))
    waarden = tuple(replace(v, value=nieuw) if v.concept == "netto_omzet" and v.period is not None
                    and v.period.label == jaar else v for v in bron.values)
    engine = create_engine(settings.database_url)
    try:
        with Session(engine) as session, session.begin():
            kopie = PostgresEvidenceStore(session).add_snapshot(replace(
                bron, id=uuid4(), values=waarden, recorded_at=datetime.now(UTC))).snapshot
    finally:
        engine.dispose()
    print("NIEUWER SNAPSHOT", kopie.id, "OMZET", jaar, nieuw, "BRON", bron.id)
finally:
    runtime.dispose()
'
overzicht_tweede='
import sys
from datetime import UTC, datetime
from uuid import UUID
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.use_cases import import_eodhd
from aimm.evidence.adapters.eodhd import EodhdClient

import json

payload = (b"[" + b",".join(
    b"{\"date\":\"2026-10-%02d\",\"open\":20,\"close\":\"%d.50\",\"adjusted_close\":%d.5,\"volume\":10}"
    % (dag, 20 + dag % 3, 20 + dag % 3) for dag in (27, 28, 29, 30))
    + b",{\"date\":\"2026-11-02\",\"open\":20,\"close\":\"21.40\",\"adjusted_close\":21.4,\"volume\":10}]")
runtime = Runtime(load_settings())
try:
    result = import_eodhd(runtime.securities, runtime.evidence, runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", lambda _: (200, payload)),
        security_id=UUID(sys.argv[1]), dataset="eod", force=True,
        now=datetime(2026, 11, 3, 12, tzinfo=UTC))
    assert result.record and result.record.outcome == "published", result
    # Een lege splitsingslevering: geen splitsing, dus een bewezen aandelenbasis.
    splits = import_eodhd(runtime.securities, runtime.evidence, runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", lambda _: (200, b"[]")),
        security_id=UUID(sys.argv[1]), dataset="splits", force=True,
        now=datetime(2026, 11, 3, 12, tzinfo=UTC))
    print("SPLITSINGSLEVERING", splits.record.outcome if splits.record else "geen")
    # Jaarcijfers 2021-2025 in EUR (mln): omzet groeit 5% per jaar, vaste verhoudingen;
    # balanstotaal en jaarresultaat geven de rekenvaluta (besluit valuta).
    def jaar(i):
        omzet = round(20000 * 1.05 ** i)
        delen = {"totalRevenue": 1, "grossProfit": .4, "operatingIncome": .14,
            "depreciationAndAmortization": .04, "interestExpense": .01, "interestIncome": .002,
            "incomeTaxExpense": .03, "netIncome": .09, "discontinuedOperations": 0,
            "stockBasedCompensation": .003, "totalCashFromOperatingActivities": .15,
            "capitalExpenditures": .05, "changeInWorkingCapital": .005, "dividendsPaid": .04,
            "salePurchaseOfStock": -.01, "cash": .1, "shortTermInvestments": .01,
            "capitalLeaseObligations": .15, "shortLongTermDebtTotal": .4, "inventory": .08,
            "netReceivables": .06, "accountsPayable": .1, "totalStockholderEquity": .5, "totalAssets": 1.2}
        return {veld: f"{round(omzet * deel)}000000.00" for veld, deel in delen.items()}
    einden = [f"{2021 + i}-12-31" for i in range(5)]
    secties = {"Income_Statement": ("totalRevenue", "grossProfit", "operatingIncome",
        "depreciationAndAmortization", "interestExpense", "interestIncome", "incomeTaxExpense",
        "netIncome", "discontinuedOperations"),
        "Cash_Flow": ("stockBasedCompensation", "totalCashFromOperatingActivities",
        "capitalExpenditures", "changeInWorkingCapital", "dividendsPaid", "salePurchaseOfStock"),
        "Balance_Sheet": ("cash", "shortTermInvestments", "capitalLeaseObligations",
        "shortLongTermDebtTotal", "inventory", "netReceivables", "accountsPayable",
        "totalStockholderEquity", "totalAssets")}
    fundamentals = {"General": {"Code": "OVZ", "CurrencyCode": "EUR"},
        "Financials": {sectie: {"currency_symbol": "EUR", "quarterly": {}, "yearly": {
            einde: {"date": einde, "currency_symbol": "EUR"}
            | {veld: jaar(i)[veld] for veld in velden} for i, einde in enumerate(einden)}}
            for sectie, velden in secties.items()},
        "outstandingShares": {"annual": {str(i): {"date": einde[:4], "dateFormatted": einde,
            "shares": 500000000} for i, einde in enumerate(einden)}, "quarterly": {}}}
    cijfers = import_eodhd(runtime.securities, runtime.evidence, runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api",
                    lambda _: (200, json.dumps(fundamentals).encode())),
        security_id=UUID(sys.argv[1]), dataset="fundamentals", force=True,
        now=datetime(2026, 11, 3, 12, tzinfo=UTC))
    assert cijfers.record and cijfers.record.outcome == "published", cijfers
    print("SYNTHETISCHE JAARCIJFERS GELADEN 2021-2025")
    print("SYNTHETISCHE SLOTKOERSEN GELADEN")
finally:
    runtime.dispose()
'
overzicht_browser() {
    say "\$ dc run --rm -T e2e node --input-type=module - < scripts/overzicht-acceptatie.mjs ($1)"
    # Onder set -e stopt een falende opdracht in een accolade het script vóór de exitstatus;
    # `if` vangt haar, zodat log en schermbeelden er ook bij een afwijking komen.
    if OVERZICHT=$2 dc run --rm -T -e OVERZICHT e2e node --input-type=module - \
        <"$root/scripts/overzicht-acceptatie.mjs" >"$out" 2>&1; then rc=0; else rc=$?; fi
    mkdir -p "$root/artifacts/acceptatie"
    sed -n 's/^PNG \([a-z0-9-]*\) .*/\1/p' "$out" | while read -r naam; do
        sed -n "s/^PNG $naam //p" "$out" | base64 -d >"$root/artifacts/acceptatie/$naam.png"
        say "  schermbeeld artifacts/acceptatie/$naam.png"
    done
    sed -i '/^PNG /d' "$out"
    stamp <"$out"
    say "  exit $rc"
    [ "$rc" -eq 0 ] || fail "Overzicht in de browser ($1) mislukt"
}
overzicht_tellingen='SELECT (SELECT count(*) FROM application.eerste_analyses) || '"'"'/'"'"' ||
    (SELECT count(*) FROM application.aanbevelingsopdrachten) || '"'"'/'"'"' ||
    (SELECT count(*) FROM analytics.runs) || '"'"'/'"'"' || (SELECT count(*) FROM evidence.imports) ||
    '"'"'/'"'"' || (SELECT count(*) FROM evidence.snapshots)'
# Een dossier zonder run met synthetische slotkoersen en een snapshot; zet overzicht_dossier_id.
overzicht_dossier() {
    begin "$1: dossier zonder run, met synthetische slotkoers, jaarcijfers en snapshot"
    must dc exec -T api python -c '
import json, os, sys, urllib.request
naam, isin, symbool = sys.argv[1:4]
req = urllib.request.Request("http://127.0.0.1:8000/api/v1/securities", method="POST",
    data=json.dumps({"company_name": naam, "name": naam,
        "isin": isin, "share_class": "Gewoon", "listings": [{
            "exchange": "XAMS", "symbol": symbool, "currency": "EUR", "quote_unit": "1",
            "provider_identifiers": [{"provider": "eodhd", "code": symbool + ".AS",
                                      "valid_from": "2020-01-01"}]}]}).encode(),
    headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"],
             "Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=60) as answer:
    print(json.load(answer)["id"])
' "$1" "$2" "$3"
    overzicht_dossier_id=$(tail -n 1 "$out")
    must dc exec -T api python -c "$overzicht_tweede" "$overzicht_dossier_id"
    expect "SYNTHETISCHE JAARCIJFERS GELADEN 2021-2025"
    expect "SYNTHETISCHE SLOTKOERSEN GELADEN"
    must call_api "$overzicht_dossier_id" usd-snapshot
    overzicht_dossier_snapshot=$(tail -n 1 "$out")
}
stap_overzicht() {
    begin "Overzicht: dividend en splitsingen van Ahold, zoals Bedrijfsdata ze importeert"
    # Zonder splitsingslevering is de aandelenbasis onbewezen en toont Overzicht geen
    # koersreeks of grenssignaal (spec 05); EODHD alleen voor deze twee leveringen.
    EODHD_API_KEY=$eodhd_key
    export EODHD_API_KEY
    for dataset in div splits; do
        must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset"
    done
    unset EODHD_API_KEY

    begin "Overzicht: nieuwer snapshot met afwijkende omzet na twee Ahold-analyses"
    must dc exec -T api python -c "$overzicht_klaar" "$security_id"
    expect "NIEUWER SNAPSHOT"
    overzicht_snapshot=$(awk '/^NIEUWER SNAPSHOT/ {print $3}' "$out")
    overzicht_jaar=$(awk '/^NIEUWER SNAPSHOT/ {print $5}' "$out")
    overzicht_omzet=$(awk '/^NIEUWER SNAPSHOT/ {print $6}' "$out")

    # Het tweede dossier blijft zonder analyse staan voor de eigenaar. De start met de
    # testprovider draait in de testomgeving (test_overzicht_integration.py en invoerbehoud),
    # niet hier: de productconfiguratie kent geen testprovider.
    overzicht_dossier "Overzicht-proefdossier" NL0000009165 OVZ
    overzicht_tweede_id=$overzicht_dossier_id

    begin "Overzicht in de browser op 1280 en 375 px"
    must dc --profile tools build e2e
    must dc up -d --wait web
    db_sql "$overzicht_tellingen"
    voor=$(cat "$out")
    overzicht_browser feiten "{\"modus\":\"feiten\",\"effect\":\"$security_id\",\"snapshot\":\"$overzicht_snapshot\",\"omzet\":{\"jaar\":\"$overzicht_jaar\",\"waarde\":\"$overzicht_omzet\"}}"
    expect "OVERZICHT feiten GESLAAGD"
    overzicht_browser open "{\"modus\":\"open\",\"effect\":\"$overzicht_tweede_id\",\"snapshot\":\"$overzicht_dossier_snapshot\"}"
    expect "OVERZICHT open GESLAAGD"
    db_sql "$overzicht_tellingen"
    [ "$(cat "$out")" = "$voor" ] || fail "Openen van Overzicht veranderde opdrachten, runs, imports of snapshots: $voor -> $(cat "$out")"
    say "  lezen startte niets: eerste analyses/adviezen/runs/imports/snapshots $voor"

    # Het tweede dossier is na afloop nog zonder analyse en opdracht.
    db_sql "SELECT (SELECT count(*) FROM application.eerste_analyses WHERE effect_id = '$overzicht_tweede_id') || '/' || (SELECT count(*) FROM analytics.runs WHERE security_id = '$overzicht_tweede_id')"
    expect "0/0"
    say "Overzicht Ahold: $origin/aandelen/$security_id · zonder run vooraf: $origin/aandelen/$overzicht_tweede_id"
}

# GOOGL zoals Erwin het dossier opbouwt: EODHD (koersen, dividend, splitsingen, fundamentals),
# SEC Company Facts en een snapshot van vandaag, zonder documenten of waarnemingen. De run
# toont waar de TTM-grondslag uitkomt; de eigenaar opent haar in Analyse.
googl_api='
import json, os, sys, urllib.request
from datetime import UTC, datetime
base = "http://127.0.0.1:8000/api/v1/securities"
def post(path, data=None):
    req = urllib.request.Request(base + path, method="POST", data=json.dumps(data or {}).encode(),
        headers={"Authorization": "Bearer " + os.environ["AIMM_API_KEY"],
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as answer:
        return json.load(answer)
if sys.argv[1] == "effect":
    effect = post("", {
        "company_name": "Alphabet Inc.", "name": "GOOGL", "isin": "US02079K3059",
        "share_class": "Gewoon", "listings": [{
            "exchange": "XNAS", "symbol": "GOOGL", "currency": "USD", "quote_unit": "1",
            "provider_identifiers": [
                {"provider": "eodhd", "code": "GOOGL.US", "valid_from": "2020-01-01"}],
        }],
    })["id"]
    post(f"/{effect}/reporting-identity/without-esef")
    print(effect)
else:
    effect = sys.argv[2]
    sec = post(f"/{effect}/imports/sec")
    assert sec["message"] is None and (sec["status"] or {}).get("last_success"), sec
    snapshot = post(f"/{effect}/snapshots", {"reference_date": str(datetime.now(UTC).date())})
    print(snapshot["reference_date"], snapshot["id"])
'
stap_googl() {
    begin "GOOGL: snapshot van vandaag en een run zonder handmatige waarnemingen"
    must dc exec -T api python -c "$googl_api" effect
    googl=$(tail -n 1 "$out")
    EODHD_API_KEY=$eodhd_key
    export EODHD_API_KEY
    for dataset in eod div splits fundamentals; do
        must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$googl" --dataset "$dataset"
    done
    unset EODHD_API_KEY
    must dc exec -T api python -c "$googl_api" snapshot "$googl"
    googl_dag=$(tail -n 1 "$out" | cut -d' ' -f1)
    googl_snapshot=$(tail -n 1 "$out" | cut -d' ' -f2)
    must python_stdin "$root/backend/tests/fixtures/analytics-aannamebestand.json" '
import json, sys
data = json.load(sys.stdin)
data["opening"].pop("omzet")
data["opening"]["aandelen"] = {"snapshot": "aandelen_uitstaand", "datum": sys.argv[1]}
data["p0"] = {"snapshot": "slotkoers", "datum": sys.argv[1]}
json.dump(data, sys.stdout)
' "$googl_dag"
    cp "$out" "$scratch/googl-aannames.json"
    must analyse_stdin "$scratch/googl-aannames.json" run --effect "$googl" --snapshot "$googl_snapshot"
    googl_run=$(awk '/^Run / {print $2}' "$out")
    must call_api "$googl" analyse "$googl_run"
    cp "$out" "$scratch/api-googl.json"
    must python_stdin "$scratch/api-googl.json" '
import json, sys
from decimal import Decimal
analyse = json.load(sys.stdin)
omzet = analyse["openingsherkomst"]["omzet"]
ev = analyse["multiples"]["bij_p0"]["ev_ebitda"]
print("GOOGL OMZET", omzet["periode"], analyse["opening"]["omzet"], omzet.get("voorbehoud", ""))
print("GOOGL EV/EBITDA bij P0", ev["periode"], ev.get("waarde"))
# Verwacht: EODHD-kwartaalsom 31-12-2025 t/m 30-09-2026 op aimm-dev, 471.098 mln USD (±0,5%).
assert omzet["periode"] == {"kind": "ttm", "end": "2026-09-30"}, omzet
assert ev["periode"] == {"kind": "ttm", "end": "2026-09-30"}, ev
verwacht = Decimal(471098000000)
assert abs(Decimal(analyse["opening"]["omzet"]) - verwacht) <= Decimal(".005") * verwacht
print("GOOGL TTM ZONDER WAARNEMINGEN GETOETST")
'
    run_url "GOOGL-proefrun zonder waarnemingen" "$googl" "$googl_run"
    say "GOOGL-PROEFRUN: $origin/aandelen/$googl#analyse/$googl_run"
}

stap_usd() {
    begin "USD-proefdossier voor oudere, geblokkeerde en conditionele analyses"
    must call_api usd
    usd_security=$(cat "$out")
    must call_api "$usd_security" usd-snapshot
    usd_snapshot=$(cat "$out")
    usd_inputs() {
        dc exec -T api python -c '
import json, sys
data = json.load(sys.stdin)
data["opening"]["cash"]["waarde"] = "25"
for scenario in data["scenarios"]:
    scenario["bufferpad"] = ["25", "30", "30", "30"]
    scenario["jaren"][0]["cashcorrectie"] = "35"
match sys.argv[1]:
    case "krediet":
        data["beslissende_lacunes"] = {
            "waarde": ["Kredietvoorwaarden ontbreken"], "reden": "Convenanten opvragen",
        }
    case "buffer":
        for scenario in data["scenarios"]:
            scenario["bufferpad"][0] = {
                "waarde": "30", "reden": "Openingsbuffer verhogen; herstel in jaar 1.",
            }
    case "koers":
        data["p0"] = {
            "waarde": {"snapshot": "slotkoers", "datum": "2026-11-03"},
            "reden": "USD-slotkoers uit het nieuwe snapshot gebruiken.",
        }
json.dump(data, sys.stdout)
' "$1" <"$root/backend/tests/fixtures/analytics-aannamebestand.json" >"$scratch/usd-$1.json"
    }
    for proef in ouder krediet buffer koers; do
        must usd_inputs "$proef"
    done
    must analyse_stdin "$scratch/usd-ouder.json" run --effect "$usd_security" --snapshot "$usd_snapshot"
    usd_ouder=$(awk '/^Run / {print $2}' "$out")
    must analyse_stdin "$scratch/usd-krediet.json" variant "$usd_ouder"
    usd_krediet=$(awk '/^Run / {print $2}' "$out")
    must analyse_stdin "$scratch/usd-buffer.json" variant "$usd_ouder"
    usd_buffer=$(awk '/^Run / {print $2}' "$out")

    laad_slotkoers() {
        python3 - "$root/backend/tests/test_evidence_integration.py" <<'PY' |
import ast
import pathlib
import sys

fixture = ast.parse(pathlib.Path(sys.argv[1]).read_text())
for node in fixture.body:
    if isinstance(node, ast.Assign) and any(
        isinstance(target, ast.Name) and target.id == "_EOD" for target in node.targets
    ):
        sys.stdout.buffer.write(ast.literal_eval(node.value))
        break
else:
    sys.exit("FakeEodhd-slotkoers ontbreekt")
PY
        dc exec -T api python -c '
import sys
from datetime import UTC, datetime
from uuid import UUID
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.use_cases import import_eodhd
from aimm.evidence.adapters.eodhd import EodhdClient

payload = sys.stdin.buffer.read()
runtime = Runtime(load_settings())
try:
    result = import_eodhd(runtime.securities, runtime.evidence, runtime.import_lock,
        EodhdClient("synthetisch", "http://eodhd.test/api", lambda _: (200, payload)),
        security_id=UUID(sys.argv[1]), dataset="eod", force=True,
        now=datetime(2026, 11, 3, 12, tzinfo=UTC))
    assert result.record and result.record.outcome == "published", result
finally:
    runtime.dispose()
' "$usd_security"
    }
    must laad_slotkoers
    must call_api "$usd_security" usd-snapshot
    usd_nieuw_snapshot=$(cat "$out")
    [ "$usd_snapshot" != "$usd_nieuw_snapshot" ] || fail "USD-snapshot bevat geen nieuwe koers"
    must analyse_stdin "$scratch/usd-koers.json" variant "$usd_ouder" --snapshot "$usd_nieuw_snapshot"
    usd_koers=$(awk '/^Run / {print $2}' "$out")
    run_url "USD-ouderrun" "$usd_security" "$usd_ouder"
    run_url "USD-kredietlacune" "$usd_security" "$usd_krediet"
    run_url "USD-buffertekort" "$usd_security" "$usd_buffer"
    run_url "USD-koersvariant" "$usd_security" "$usd_koers"
    say "USD-proefruns: ouder versie 2/2.0 $usd_ouder, kredietlacune $usd_krediet, buffertekort $usd_buffer, USD-koers $usd_koers"
    db_sql "UPDATE analytics.runs SET calculation_version = 2, contract_version = '2.0',
        output = jsonb_set(output - 'gewogen_omslagmultiple' - 'omslag_k_e',
            '{scenarios}', (SELECT jsonb_agg(scenario - 'omslagmultiple' - 'horizonbrug'
            ORDER BY positie) FROM jsonb_array_elements(output->'scenarios')
            WITH ORDINALITY AS s(scenario, positie)))
        WHERE id = '$usd_ouder' AND security_id = '$usd_security'"
    expect "UPDATE 1"
    for id in "$usd_ouder" "$usd_krediet" "$usd_buffer" "$usd_koers"; do
        must dc exec -T api aimm analyse toon "$id"
    done
}

stap_usdadvies() {
    begin "Advies bij USD-ouderrun en koersvariant"
    must proefadvies "$usd_ouder" "Aanhouden bij de handmatige koers." "Handmatige P0 van 50" \
        "De handmatige koers is 50; een nieuwe koers boven de berekende koopgrens maakt herbeoordeling nodig."
    must proefadvies "$usd_koers" "Aanhouden na toets aan de slotkoers." "Slotkoers 12,34 USD" \
        "De slotkoers uit de proeflevering is 12,34 USD; een structurele daling van de kasstroom ontkracht de these."
}

stap_web() {
    begin "Dossiers serveren met web"
    must dc up -d --wait web
    for id in "$security_id" "$usd_security"; do
        must dc exec -T web node -e "fetch('http://127.0.0.1:3000/aandelen/$id').then(r => process.exit(r.ok ? 0 : 1), () => process.exit(1))"
    done
}

# Duur in milliseconden als seconden met één decimaal.
sec() { awk -v ms="$1" 'BEGIN { printf "%.1f", ms / 1000 }'; }
stappen_ms=0
for stap in $selectie; do
    t0=$(date +%s%3N)
    "stap_$stap"
    duur=$(($(date +%s%3N) - t0))
    stappen_ms=$((stappen_ms + duur))
    say "Stapduur $stap: $(sec "$duur") s"
done

source_commit end
say "VERIFICATIE GESLAAGD"
if [ "$mode" = keep ]; then
    printf '%s' "$run_urls" | while IFS= read -r regel; do say "Run-URL $regel"; done
    keep_project
fi
if [ -n "$acceptatie" ]; then
    duur=$(($(date +%s%3N) - t_start))
    say "ACCEPTATIESTART $basis_bron · scriptduur $(sec "$duur") s · benodigde stappen $(sec "$stappen_ms") s · voorbereidingstijd $(sec $((duur - stappen_ms))) s"
fi
