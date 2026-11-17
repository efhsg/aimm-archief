#!/bin/sh
# Ruimt resten op van verify-runs die hard zijn gestopt (kill -9, afgebroken sessie):
# dan draait `cleanup` uit verify-lib.sh niet. Raakt alleen wegwerpprojecten
# `aimm-verify-<utc>-<hex>` die aantoonbaar verlaten zijn:
#   - het log artifacts/<script>-<UTC>.log van het project (gezocht in de artifacts/
#     van alle worktrees van deze repository) heeft geen afsluitende `Log:`-regel en
#     niemand houdt er de lock op die een lopende run zet (verify-lib.sh, flock), of
#     het log ontbreekt, en
#   - het project is ouder dan de grens (standaard twee uur), volgens de naam én de
#     aanmaaktijd van de claimcontainer <project>-claim.
#   - of het project is bewaard met --keep van een live-script: het afgesloten log
#     bevat `BEWAARD: wegwerpproject <project>;` (keep_project in verify-live-lib.sh). Dan
#     verwijdert --apply ook het bewaarde env-bestand naast dat log, maar pas als het
#     project volledig weg is.
# Nooit aimm-dev, een worktreeproject (pm…) of een lopende run: andere namen vallen
# buiten het patroon, en een lopende run houdt de lock op zijn log, ongeacht zijn
# leeftijd. Vlak vóór het verwijderen beoordeelt --apply elk project opnieuw.
# Beperking: een run waarvan het log niet in een worktree van deze repository staat
# (bijvoorbeeld in een losse clone), is niet als lopend te herkennen; daarvoor geldt
# alleen de leeftijdsgrens. Opruimen gebeurt met remove_project uit verify-lib.sh,
# dezelfde logica en labels als `cleanup`.
#
# Gebruik vanuit de repository-root of een worktree:
#   sh scripts/verify-cleanup.sh [--max-age <s>]           toont alleen wat het zou opruimen
#   sh scripts/verify-cleanup.sh --apply [--max-age <s>]   ruimt de verlaten projecten op
# --max-age: leeftijdsgrens in seconden, standaard 7200 (twee uur).
# Exitstatus 0, ook als er resten zijn; 1 als opruimen onvolledig bleef.
# Log: artifacts/verify-cleanup-<UTC>.log.
set -u
usage='Gebruik: sh scripts/verify-cleanup.sh [--apply] [--max-age <seconden>]'
apply=
max_age=7200
while [ $# -gt 0 ]; do
    case $1 in
        --apply) apply=1 ;;
        --max-age)
            [ $# -ge 2 ] || { echo "$usage" >&2; exit 2; }
            case $2 in '' | *[!0-9]*) echo "$usage" >&2; exit 2 ;; esac
            max_age=$2
            shift
            ;;
        *) echo "$usage" >&2; exit 2 ;;
    esac
    shift
done
verify_name=verify-cleanup
. "$(dirname "$0")/verify-lib.sh"

name_regex='aimm-verify-[0-9]{8}t[0-9]{6}z-[0-9a-f]{6}'

# Alle wegwerpprojecten met resten op deze Engine: uit labels en namen van containers,
# volumes, netwerken en images.
projects() {
    {
        docker ps -a --format '{{.Label "nl.aimm.verify"}}'
        docker ps -a --format '{{.Label "com.docker.compose.project"}}'
        docker volume ls --format '{{.Label "com.docker.compose.project"}}'
        docker network ls --format '{{.Label "com.docker.compose.project"}}'
        docker images --format '{{.Repository}}'
    } 2>/dev/null | grep -oE "^$name_regex" | sort -u
}

# Logs met de UTC-tijd uit de projectnaam, in de artifacts/ van alle worktrees.
logs_for() {
    utc=$(printf '%s' "$1" | sed 's/^aimm-verify-\([0-9]\{8\}\)t\([0-9]\{6\}\)z-.*/\1T\2Z/')
    git worktree list --porcelain | sed -n 's/^worktree //p' | while IFS= read -r tree; do
        for file in "$tree"/artifacts/*-"$utc".log; do
            [ -f "$file" ] && grep -qF -- "$1" "$file" && printf '%s\n' "$file"
        done
    done
}

# Leeftijd in seconden van een UTC-tijd die `date -d` leest; leeg als dat niet lukt.
age_of() { t=$(date -u -d "$1" +%s 2>/dev/null) && echo $(($(date -u +%s) - t)); }

# Beoordeelt project $1; zet reason (leeg = verlaten), log_state, name_age, claim_age en
# kept_env (het env-bestand van een bewaard project).
assess() {
    reason=
    name_age=
    claim_age=
    kept_env=
    log_state=ontbreekt
    if [ "$1" = "$work_project" ]; then
        reason="naam van de werkinstantie in .env"
        return
    fi
    for file in $(logs_for "$1"); do
        if ! flock -n "$file" true 2>/dev/null; then
            log_state="lopend ($file: lock bezet)"
            break
        elif grep -qF -- "BEWAARD: wegwerpproject $1;" "$file"; then
            log_state="bewaard met --keep ($file)"
            kept_env="$(dirname "$file")/.$(basename "$file" .log).env"
        elif tail -n 1 "$file" | grep -qE '^[0-9TZ:-]+ Log: '; then
            log_state="afgesloten ($file)"
        elif [ "$log_state" = ontbreekt ]; then
            log_state="open zonder lock ($file)"
        fi
    done
    name_time=$(printf '%s' "$1" | sed 's/^aimm-verify-\([0-9]\{4\}\)\([0-9]\{2\}\)\([0-9]\{2\}\)t\([0-9]\{2\}\)\([0-9]\{2\}\)\([0-9]\{2\}\)z-.*/\1-\2-\3T\4:\5:\6Z/')
    name_age=$(age_of "$name_time")
    claim_created=$(docker inspect -f '{{.Created}}' "$1-claim" 2>/dev/null)
    [ -z "$claim_created" ] || claim_age=$(age_of "$claim_created")
    case $log_state in
        lopend*) reason="run loopt nog: log $log_state" ;;
        afgesloten*) reason="log $log_state: de run heeft zelf opgeruimd; resten handmatig bekijken" ;;
    esac
    if [ -z "$reason" ] && [ -z "$claim_age" ]; then
        reason="geen claimcontainer $1-claim; aanmaaktijd onbekend"
    fi
    if [ -z "$reason" ] && { [ -z "$name_age" ] || [ "$name_age" -lt "$max_age" ] || [ "$claim_age" -lt "$max_age" ]; }; then
        reason="jonger dan $max_age s (naam ${name_age:-?} s, claim $claim_age s); log $log_state"
    fi
}

work_project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env 2>/dev/null | tail -n 1)
begin "Wegwerpprojecten op deze Engine${apply:+ (opruimen)}, grens $max_age s"
found=0
abandoned=
for p in $(projects); do
    [ "$p" != "$project" ] || continue
    found=$((found + 1))
    assess "$p"
    if [ -n "$reason" ]; then
        say "BLIJFT $p: $reason"
    else
        say "VERLATEN $p: log $log_state; naam $name_age s, claim $claim_age s oud"
        abandoned="$abandoned $p"
    fi
done
say "Wegwerpprojecten: $found; verlaten:${abandoned:- geen}"

if [ -z "$abandoned" ]; then
    say "Niets op te ruimen"
    exit 0
fi
if [ -z "$apply" ]; then
    say "Alleen getoond; ruim op met: sh scripts/verify-cleanup.sh --apply"
    exit 0
fi
incomplete=0
for p in $abandoned; do
    begin "Opruimen: verlaten wegwerpproject $p"
    # Opnieuw beoordelen: een run kan intussen zijn log hebben afgesloten of gestart.
    assess "$p"
    if [ -n "$reason" ]; then
        say "BLIJFT $p bij herbeoordeling: $reason"
        continue
    fi
    if ! remove_project "$p" ""; then
        incomplete=1
        # Het env-bestand blijft zolang er iets van het project bestaat.
        [ -z "$kept_env" ] || say "Env-bestand $kept_env blijft: het project is niet volledig weg"
    elif [ -n "$kept_env" ]; then
        rm -f -- "$kept_env"
        if [ -e "$kept_env" ]; then
            say "OPRUIMEN ONVOLLEDIG: env-bestand $kept_env bestaat nog"
            incomplete=1
        else
            say "Env-bestand $kept_env verwijderd"
        fi
    fi
done
exit "$incomplete"
