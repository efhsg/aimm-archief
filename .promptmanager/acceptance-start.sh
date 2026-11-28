#!/bin/sh
# Acceptatieomgeving van een PromptManager-loop (stack compose). PromptManager roept het
# aan als `timeout 1800 sh .promptmanager/acceptance-start.sh <naam>` met de worktreeroot
# als werkmap en een minimale omgeving (PATH, HOME, DOCKER_HOST en eventueel
# PROMPTMANAGER_TASK_PATH, de opdrachtmap .ai/features/<x> of .ai/bugfix/<x>), nadat
# compose-setup.sh de .env met COMPOSE_PROJECT_NAME=<naam> heeft gemaakt.
# Contract: docs/techdoc/worktree-details.md (compose runner) in PromptManager.
#
# Het script bouwt de images, start db, migreert en start api en web met --wait. De dienst
# backup start het niet. Daarna, vóór de laatste regel:
# - Opdracht met voorbereidingscommando: in 'Acceptatietest eigenaar' (spec.md) of
#   'Acceptatie' (report.md) staat `sh scripts/verify-<naam>-live.sh --acceptatie` als
#   codefragment. De eerste treffer telt; andere tekst, ook een vermelding van een
#   verify-script, negeert de hook. Alleen dat exacte commando kan draaien. De hook draait
#   dat script eenmaal; het leegt, vult en toetst de omgeving. De hook filtert bekende
#   sleutelwaarden uit artifacts/acceptatie/verify-<naam>-live.log. Succes is
#   exit 0 plus een regel met ACCEPTATIEOMGEVING. Een genoemd script dat niet bestaat,
#   weigert vóór elke Docker-actie. Daarna, vóór elke Compose-actie, de
#   weigeringen van live_project (scripts/acceptatie-project.sh); een project zonder
#   containers start. Na een afgekeurde proef migreert de hook en start hij api en web
#   opnieuw; na een geslaagde proef blijven haar containers staan (--no-recreate).
# - Anders: de herhaalbare seed met fictieve testdata; bestaande data blijft staan.
# De laatste regel van de uitvoer is bij exit 0 of 3
#   ACCEPTANCE_URL=http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>
# Bij exit 3 meldt de hook daarvoor de mislukte stap, foutregels en het logpad.
# Stopt het script met 75 (een echte bron viel weg), dan is dat exit 1 met de bronregel:
# geen afkeuring van de code; een nieuwe poging toetst dezelfde versie opnieuw.
# De omgeving krijgt geen geheimen van aimm-dev,
# behalve de EODHD-sleutel en de Claude-login (compose-setup.sh).
# Weigert altijd in de hoofdmap: daar draait aimm-dev.
#
# Tijd: de hook blijft binnen de 1800 s van PromptManager. Het script krijgt hooguit
# 1500 s en hooguit de resterende hooktijd min 90 s reserve voor herstarten, afbreken en melden.
# Alleen voor scripts/verify-acceptance-start.sh mogen AIMM_ACCEPTATIE_HOOKTIJD en
# AIMM_ACCEPTATIE_SCRIPTTIJD (seconden) die grenzen verkorten, nooit verlengen.
#
# Exit: 0 geslaagd, 1 omgevingsfout, 2 ongeldige aanroep, 3 proef afgekeurd.
set -eu
started=$(date +%s)

usage() {
    echo "Gebruik: sh .promptmanager/acceptance-start.sh <naam>   (Compose-projectnaam: a-z, 0-9, _ en -)" >&2
    exit 2
}

[ $# -eq 1 ] || usage
name=$1
case $name in
    '' | *[!a-z0-9_-]* | [_-]*) usage ;;
esac

root=$(git rev-parse --show-toplevel)
cd "$root"
git_dir=$(git rev-parse --path-format=absolute --git-dir)
common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
if [ "$git_dir" = "$common_dir" ]; then
    echo "Geweigerd: $root is de hoofdmap (daar draait aimm-dev), geen gekoppelde worktree." >&2
    exit 1
fi

value() { sed -n "s/^$1=//p" .env | tail -n 1; }

if [ ! -f .env ]; then
    echo "Geen .env in $root; draai eerst .promptmanager/compose-setup.sh $name." >&2
    exit 1
fi
if [ "$(value COMPOSE_PROJECT_NAME)" != "$name" ]; then
    echo ".env hoort bij project '$(value COMPOSE_PROJECT_NAME)', niet bij '$name'." >&2
    exit 1
fi
host=$(value AIMM_HOSTNAME)
port=$(value AIMM_WEB_PORT)
if [ "$host" != "$name.localhost" ] || [ -z "$port" ]; then
    echo ".env heeft geen AIMM_HOSTNAME $name.localhost of geen AIMM_WEB_PORT." >&2
    exit 1
fi

refuse() {
    echo "Geweigerd: $*" >&2
    exit 1
}

# Tijdgrenzen; een override verkort alleen.
limit() {
    case ${2:-} in
        '' | *[!0-9]*) echo "$1" ;;
        *) if [ "$2" -lt "$1" ]; then echo "$2"; else echo "$1"; fi ;;
    esac
}
hook_time=$(limit 1800 "${AIMM_ACCEPTATIE_HOOKTIJD:-}")
script_time=$(limit 1500 "${AIMM_ACCEPTATIE_SCRIPTTIJD:-}")
reserve=90

# De voorbereidingsregel van de opdracht, vóór elke Docker-actie.
task_file=
section=
case ${PROMPTMANAGER_TASK_PATH:-} in
    .ai/features/?*) task_file=$PROMPTMANAGER_TASK_PATH/spec.md section='Acceptatietest eigenaar' ;;
    .ai/bugfix/?*) task_file=$PROMPTMANAGER_TASK_PATH/report.md section='Acceptatie' ;;
esac
script=
if [ -n "$task_file" ] && [ -f "$task_file" ]; then
    # Alleen het exacte commando als codefragment telt; de eerste treffer in de sectie wint.
    command=$(awk -v kop="$section" '
        /^#+[[:space:]]/ { kop_regel = $0; sub(/^#+[[:space:]]+/, "", kop_regel); sub(/[[:space:]]+$/, "", kop_regel); binnen = (kop_regel == kop); next }
        binnen { print }
    ' "$task_file" | grep -Eo '`sh scripts/verify-[a-z0-9-]+-live\.sh --acceptatie' | head -n 1 | sed 's/^`//')
    if [ -n "$command" ]; then
        script=${command#sh }
        script=${script% --acceptatie}
        [ -f "$script" ] || refuse "$script uit $task_file bestaat niet"
    fi
fi

# Vóór elke Compose-actie: een vreemd project zou Compose anders kunnen vervangen.
if [ -n "$script" ]; then
    fail() { refuse "$*"; }
    # shellcheck source=scripts/acceptatie-project.sh
    . scripts/acceptatie-project.sh
    acceptatie_project nieuw
fi

docker compose build db api web
docker compose up -d --wait db
docker compose run --rm migrate
if [ -z "$script" ]; then
    docker compose run --rm api aimm seed
fi
docker compose up -d --wait api web

hook_exit=0
if [ -n "$script" ]; then
    log_dir=artifacts/acceptatie
    base=$(basename "$script" .sh)
    log=$log_dir/$base.log
    mkdir -p "$log_dir"
    rm -f "$log"
    available=$((hook_time - ($(date +%s) - started) - reserve))
    [ "$available" -lt "$script_time" ] || available=$script_time
    if [ "$available" -le 0 ]; then
        echo "Voorbereiding niet gestart: geen scripttijd over binnen de hooktijd van $hook_time s." >&2
        exit 1
    fi
    # Alleen deze twee waarden komen erbij, en alleen als ze in de .env staan.
    secret() { sed -n "s/^$1=\(..*\)\$/\1/p" .env | tail -n 1; }
    eodhd=$(secret EODHD_API_KEY)
    claude=$(secret CLAUDE_CODE_OAUTH_TOKEN)
    if [ -n "$eodhd" ]; then EODHD_API_KEY=$eodhd && export EODHD_API_KEY; fi
    if [ -n "$claude" ]; then CLAUDE_CODE_OAUTH_TOKEN=$claude && export CLAUDE_CODE_OAUTH_TOKEN; fi
    # Vervangt bekende sleutelwaarden letterlijk door *** via de awk-omgeving. Het
    # eigen log van het script filtert verify-lib.sh al bij het schrijven (say, stamp).
    redact() {
        AIMM_API_KEY=$(value AIMM_API_KEY) awk 'BEGIN { split("EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_API_KEY", k, " ") }
        {
            line = $0
            for (i in k) {
                v = ENVIRON[k[i]]
                if (v == "") continue
                out = ""
                while ((p = index(line, v)) > 0) {
                    out = out substr(line, 1, p - 1) "***"
                    line = substr(line, p + length(v))
                }
                line = out line
            }
            print line
            fflush()
        }'
    }
    rc_file=$(mktemp)
    echo "Voorbereiding: sh $script --acceptatie (hooguit $available s); log: $log"
    # set -e zou de subshell bij een exit ≠ 0 vóór de echo beëindigen.
    redaction_failed=0
    {
        if timeout -k 10 "$available" sh "$script" --acceptatie 2>&1; then rc=0; else rc=$?; fi
        echo "$rc" >"$rc_file"
    } </dev/null | redact >"$log" || redaction_failed=1
    rc=$(cat "$rc_file")
    rm -f "$rc_file"
    if [ "$redaction_failed" -eq 1 ]; then
        rm -f "$log"
    fi
    case $rc in
        124 | 137)
            echo "Voorbereiding afgebroken: time-out na $available s; log: $log" >&2
            exit 1
            ;;
        75)
            bron=
            [ "$redaction_failed" -eq 1 ] || bron=$(sed -n 's/^.*EXTERNE BRON NIET BESCHIKBAAR: //p' "$log" | tail -n 1)
            echo "Voorbereiding gestopt: externe bron niet beschikbaar${bron:+ ($bron)}; probeer later opnieuw; log: $log" >&2
            exit 1
            ;;
        0)
            [ "$redaction_failed" -eq 0 ] ||
                { echo "Voorbereiding afgebroken: redactie mislukt; log: $log" >&2; exit 1; }
            grep -q 'ACCEPTATIEOMGEVING' "$log" ||
                { echo "Voorbereiding gaf exit 0 zonder regel ACCEPTATIEOMGEVING; log: $log" >&2; exit 1; }
            echo "Voorbereiding geslaagd; log: $log"
            ;;
        *)
            echo "Voorbereiding mislukt (exit $rc); log: $log"
            echo "ACCEPTANCE_LOG=$log"
            step=$script
            if [ "$redaction_failed" -eq 0 ]; then
                logged_step=$(sed -n 's/^.*=== \(Stap [0-9][0-9]*:.*\)$/\1/p' "$log" | tail -n 1)
                step=${logged_step:-$step}
            fi
            printf 'ACCEPTANCE_STEP=%s\n' "$step"
            if [ "$redaction_failed" -eq 0 ]; then
                tail -n 12 "$log"
            fi
            hook_exit=3
            ;;
    esac
fi

# Het script leegt de omgeving eerst en start web pas na de basisimport; ook na een
# afgekeurde proef draait de omgeving weer, anders telt de afkeuring niet. --no-recreate
# houdt de containers van de proef, met de leverancierstoegang die zij sloot.
if [ -n "$script" ]; then
    { [ "$hook_exit" -ne 3 ] || docker compose run --rm migrate; } &&
        docker compose up -d --wait --wait-timeout 60 --no-recreate api web ||
        { echo "Omgeving kwam na de voorbereiding niet op (api, web); log: $log" >&2; exit 1; }
fi

echo "ACCEPTANCE_URL=http://$host:$port"
exit "$hook_exit"
