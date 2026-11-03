#!/bin/sh
# Ruimt resten op van verify-runs die hard zijn gestopt (kill -9, afgebroken sessie):
# dan draait `cleanup` uit verify-lib.sh niet. Raakt alleen wegwerpprojecten
# `aimm-verify-<utc>-<hex>` die aantoonbaar verlaten zijn:
#   - het log artifacts/<script>-<UTC>.log van het project heeft geen afsluitende
#     `Log:`-regel, of ontbreekt (gezocht in de artifacts/ van alle worktrees van deze
#     repository), en
#   - het project is ouder dan twee uur, volgens de naam én de aanmaaktijd van de
#     claimcontainer <project>-claim.
# Nooit aimm-dev, een worktreeproject (pm…) of een lopende run: andere namen vallen
# buiten het patroon, en een run met een open log is jonger dan twee uur of heeft een
# afgesloten log. Opruimen gebeurt met remove_project uit verify-lib.sh, dezelfde
# logica en labels als `cleanup`.
#
# Gebruik vanuit de repository-root of een worktree:
#   sh scripts/verify-cleanup.sh           toont alleen wat het zou opruimen
#   sh scripts/verify-cleanup.sh --apply   ruimt de verlaten projecten op
# Exitstatus 0, ook als er resten zijn; 1 als opruimen onvolledig bleef.
# Log: artifacts/verify-cleanup-<UTC>.log.
set -u
case ${1:-} in
    "") apply= ;;
    --apply) apply=1 ;;
    *) echo 'Gebruik: sh scripts/verify-cleanup.sh [--apply]' >&2; exit 2 ;;
esac
[ $# -le 1 ] || { echo 'Gebruik: sh scripts/verify-cleanup.sh [--apply]' >&2; exit 2; }
verify_name=verify-cleanup
. "$(dirname "$0")/verify-lib.sh"

max_age=7200
now=$(date -u +%s)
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
age_of() { t=$(date -u -d "$1" +%s 2>/dev/null) && echo $((now - t)); }

work_project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env 2>/dev/null | tail -n 1)
begin "Wegwerpprojecten op deze Engine${apply:+ (opruimen)}"
found=0
abandoned=
for p in $(projects); do
    [ "$p" != "$project" ] || continue
    found=$((found + 1))
    reason=
    if [ "$p" = "$work_project" ]; then
        reason="naam van de werkinstantie in .env"
    else
        logs=$(logs_for "$p")
        log_state=ontbreekt
        for file in $logs; do
            if tail -n 1 "$file" | grep -qE '^[0-9TZ:-]+ Log: '; then
                log_state="afgesloten ($file)"
            elif [ "$log_state" = ontbreekt ]; then
                log_state="open ($file)"
            fi
        done
        name_time=$(printf '%s' "$p" | sed 's/^aimm-verify-\([0-9]\{4\}\)\([0-9]\{2\}\)\([0-9]\{2\}\)t\([0-9]\{2\}\)\([0-9]\{2\}\)\([0-9]\{2\}\)z-.*/\1-\2-\3T\4:\5:\6Z/')
        name_age=$(age_of "$name_time")
        claim_created=$(docker inspect -f '{{.Created}}' "$p-claim" 2>/dev/null)
        claim_age=
        [ -z "$claim_created" ] || claim_age=$(age_of "$claim_created")
        case $log_state in
            afgesloten*) reason="log $log_state: de run heeft zelf opgeruimd; resten handmatig bekijken" ;;
        esac
        if [ -z "$reason" ] && [ -z "$claim_age" ]; then
            reason="geen claimcontainer $p-claim; aanmaaktijd onbekend"
        fi
        if [ -z "$reason" ] && { [ -z "$name_age" ] || [ "$name_age" -lt "$max_age" ] || [ "$claim_age" -lt "$max_age" ]; }; then
            reason="jonger dan twee uur (naam ${name_age:-?} s, claim $claim_age s); log $log_state"
        fi
    fi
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
    remove_project "$p" "" || incomplete=1
done
exit "$incomplete"
