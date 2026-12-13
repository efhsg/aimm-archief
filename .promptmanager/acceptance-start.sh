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
#   verify-script, negeert de hook. Alleen dat exacte commando kan draaien. De hook start
#   dat script eenmaal in een eigen sessie op de achtergrond en wacht er niet op; het leegt,
#   vult en toetst de omgeving. Een nog lopende proef van dezelfde worktree stopt vóór elke
#   Compose-actie, ook bij een seed.
#   Het log artifacts/acceptatie/verify-<naam>-live.log begint met "PROEF LOOPT sinds <tijd>",
#   bevat de uitvoer zonder bekende sleutelwaarden en eindigt met "PROEF EINDE exit <n>":
#   0 bij exit 0 plus een regel ACCEPTATIEOMGEVING en een geslaagde herstart. Na de proef
#   migreert het achtergrondproces na een afkeuring en start het api en web opnieuw
#   (--no-recreate). Een genoemd script dat niet bestaat, weigert vóór elke Docker-actie.
#   Daarna, vóór elke Compose-actie, de weigeringen van live_project
#   (scripts/acceptatie-project.sh); een project zonder containers start.
# - Anders: de herhaalbare seed met fictieve testdata; bestaande data blijft staan.
# De laatste regel van de uitvoer is bij exit 0
#   ACCEPTANCE_URL=http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>
# De omgeving krijgt geen geheimen van aimm-dev,
# behalve de EODHD-sleutel, de Claude-login en het contactadres AIMM_CONTACT van de
# webbron (compose-setup.sh); de api leest dat adres uit de .env, de hook toont het nooit.
# Weigert altijd in de hoofdmap: daar draait aimm-dev.
#
# Exit: 0 gestart, 1 omgevingsfout of weigering, 2 ongeldige aanroep.
set -eu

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

# Een nog lopende proef van deze worktree stopt vóór elke wijziging aan de omgeving: zij leegt
# en bouwt dezelfde containers. Eén proef per worktree, dus één pidbestand.
pid_file=artifacts/acceptatie/proef.pid
if [ -f "$pid_file" ]; then
    old=$(cat "$pid_file")
    if kill -TERM -"$old" 2>/dev/null; then
        i=0
        while [ "$i" -lt 10 ] && kill -0 -"$old" 2>/dev/null; do sleep 1; i=$((i + 1)); done
        kill -KILL -"$old" 2>/dev/null || true
        echo "Vorige proef gestopt (sessie $old)."
    fi
    rm -f "$pid_file"
fi

docker compose build db api web
docker compose up -d --wait db
docker compose run --rm migrate
if [ -z "$script" ]; then
    docker compose run --rm api aimm seed
fi
docker compose up -d --wait api web

if [ -n "$script" ]; then
    log_dir=artifacts/acceptatie
    base=$(basename "$script" .sh)
    log=$log_dir/$base.log
    mkdir -p "$log_dir"
    rm -f "$log"
    # Alleen deze twee waarden komen erbij, en alleen als ze in de .env staan.
    secret() { sed -n "s/^$1=\(..*\)\$/\1/p" .env | tail -n 1; }
    eodhd=$(secret EODHD_API_KEY)
    claude=$(secret CLAUDE_CODE_OAUTH_TOKEN)
    if [ -n "$eodhd" ]; then EODHD_API_KEY=$eodhd && export EODHD_API_KEY; fi
    if [ -n "$claude" ]; then CLAUDE_CODE_OAUTH_TOKEN=$claude && export CLAUDE_CODE_OAUTH_TOKEN; fi
    # De proef in een eigen sessie, los van stdin, stdout en stderr van de hook: PromptManager
    # leest de hook tot einde-bestand en timeout signaleert alleen de procesgroep van de hook.
    # Argumenten: script, log en pidbestand; AIMM_API_KEY en AIMM_CONTACT alleen voor de redactie,
    # niet voor het script. Het script schrijft dit log niet zelf.
    # shellcheck disable=SC2016 # de tekst draait in de achtergrondshell
    proef='
        script=$1 log=$2 pid_file=$3 api_key=$AIMM_ACCEPTATIE_REDACTIE contact=$AIMM_ACCEPTATIE_CONTACT
        unset AIMM_ACCEPTATIE_REDACTIE AIMM_ACCEPTATIE_CONTACT
        # Vervangt bekende sleutelwaarden letterlijk door *** via de awk-omgeving. Het
        # eigen log van het script filtert verify-lib.sh al bij het schrijven (say, stamp).
        # mawk leest een pijp anders per blok; dan loopt het log van een lopende proef achter.
        case $(awk -W version 2>&1) in *mawk*) regels="-W interactive" ;; *) regels= ;; esac
        redact() {
            # shellcheck disable=SC2086 # regels is leeg of twee woorden
            AIMM_API_KEY=$api_key AIMM_CONTACT=$contact awk $regels '"'"'BEGIN { split("EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_API_KEY AIMM_CONTACT", k, " ") }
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
            }'"'"'
        }
        echo $$ >"$pid_file"
        echo "PROEF LOOPT sinds $(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$log"
        rc_file=$(mktemp)
        { if sh "$script" --acceptatie 2>&1; then echo 0 >"$rc_file"; else echo $? >"$rc_file"; fi; } | redact >>"$log" ||
            echo "Redactie mislukt; uitvoer onvolledig" >>"$log"
        rc=$(cat "$rc_file")
        : >"$rc_file"
        if [ "$rc" -eq 0 ] && ! grep -q ACCEPTATIEOMGEVING "$log"; then
            echo "Voorbereiding gaf exit 0 zonder regel ACCEPTATIEOMGEVING" >>"$log"
            rc=1
        fi
        # Het script leegt de omgeving eerst en start web pas na de basisimport; ook na een
        # afgekeurde proef draait de omgeving weer, anders telt de afkeuring niet. --no-recreate
        # houdt de containers van de proef, met de leverancierstoegang die zij sloot.
        {
            { [ "$rc" -eq 0 ] || { echo "Herstart: docker compose run --rm migrate" && docker compose run --rm migrate; }; } &&
                echo "Herstart: docker compose up -d --wait --no-recreate api web" &&
                docker compose up -d --wait --wait-timeout 60 --no-recreate api web ||
                { echo "Omgeving kwam na de proef niet op (api, web)"; echo 1 >"$rc_file"; }
        } 2>&1 | redact >>"$log"
        if [ -s "$rc_file" ] && [ "$rc" -eq 0 ]; then rc=1; fi
        rm -f "$rc_file"
        rm -f "$pid_file"
        echo "PROEF EINDE exit $rc" >>"$log"
    '
    AIMM_ACCEPTATIE_REDACTIE=$(value AIMM_API_KEY) AIMM_ACCEPTATIE_CONTACT=$(value AIMM_CONTACT) setsid sh -c "$proef" aimm-acceptatieproef "$script" "$log" "$pid_file" \
        </dev/null >/dev/null 2>&1 &
    echo "Proef gestart op de achtergrond: sh $script --acceptatie; log: $log (eindigt met PROEF EINDE)"
fi

echo "ACCEPTANCE_URL=http://$host:$port"
exit 0
