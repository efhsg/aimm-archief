# Uitbreiding voor scripts/verify-*-live.sh; laad dit bestand in plaats van verify-lib.sh.
# De gedeelde kern beheert project, log, bronversie en opruimen. Alleen live-proeven
# mogen na succes met --keep het draaiende project en zijn env-bestand bewaren.
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"
# shellcheck source=scripts/acceptatie-project.sh
. "$(dirname "$0")/acceptatie-project.sh"

# Valt een echte bron weg (Claude CLI, EODHD, register), dan keurt dat de code niet af:
# exit 75, zodat de acceptatiehook een omgevingsfout meldt en een nieuwe poging dezelfde
# versie opnieuw toetst. Herkend aan de uitvoer van de laatste aanroep.
externe_bron='fout van de Claude CLI|Claude-login verlopen|niet bereikbaar'
fail_without_logs() {
    say "AFWIJKING in stap $step: $*"
    if [ -s "${out:-}" ] && grep -qE "$externe_bron" "$out"; then
        say "EXTERNE BRON NIET BESCHIKBAAR: $(grep -E "$externe_bron" "$out" | tail -n 1)"
        say "VERIFICATIE MISLUKT; log: $log"
        exit 75
    fi
    say "VERIFICATIE MISLUKT; log: $log"
    exit 1
}

# Gezet door een live-script bij --acceptatie: zoals --keep, maar de proefdata komen in de
# draaiende acceptatieomgeving van de PromptManager-lus in plaats van een wegwerpproject.
# Het script zet acceptatie vóór het parsen leeg, zodat een geëxporteerde waarde niet telt.

# Het project van de proef: een wegwerpproject (create_project) of, met --acceptatie, het
# Compose-project uit de .env van deze worktree. Dat leegt de proef eerst (down --volumes;
# een extern volume blijft), zodat ze net als in een wegwerpproject van een lege database
# uitgaat. De omgeving blijft daarna draaien en de lus ruimt haar op. De weigeringen
# (hoofdmap, aimm-dev, project uit een andere worktree) staan in acceptatie_project.
live_project() {
    if [ -z "${acceptatie:-}" ]; then
        create_project
        return
    fi
    acceptatie_project
    # Buiten artifacts/ (geen geheimen daar, rules/security.md); cleanup verwijdert de kopie.
    env_file=$(mktemp) || fail "--acceptatie: geen tijdelijk bestand"
    # Zonder de leverancierssleutels die compose-setup.sh toevoegt, zoals het env-bestand
    # van een wegwerpproject; het script geeft ze alleen via de omgeving mee.
    (umask 077 && grep -v -E '^[[:space:]]*(export[[:space:]]+)?(EODHD_API_KEY|CLAUDE_CODE_OAUTH_TOKEN)[[:space:]]*=' .env >"$env_file") ||
        fail "--acceptatie: kan .env niet kopiëren"
    AIMM_KEY=$(env_value AIMM_API_KEY)
    export AIMM_KEY
    AIMM_COOKIE=
    export AIMM_COOKIE
    origin="http://$host:$port"
    # shellcheck disable=SC2034 # voor de verify-scripts: web via de servicenaam
    web=http://web:3000
    say "Acceptatieomgeving $project, web-origin $origin; de proef leegt haar eerst"
    must dc down --volumes --remove-orphans
}

# Laat het wegwerpproject en zijn env-bestand (met AIMM_API_KEY) staan; alleen na een
# geslaagde proef, aan het eind van een live-script met --keep. Met --acceptatie blijft
# alleen de acceptatieomgeving staan, niet de kopie van haar .env.
keep_project() {
    owned=
    if [ -n "${acceptatie:-}" ]; then
        say "ACCEPTATIEOMGEVING: proefdata staan in $project ($origin); de lus ruimt haar op"
        return
    fi
    kept=1
    say "BEWAARD: wegwerpproject $project; env-bestand $env_file"
    say "Opruimen: sh scripts/verify-cleanup.sh --apply --project $project"
}
