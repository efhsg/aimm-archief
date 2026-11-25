# Uitbreiding voor scripts/verify-*-live.sh; laad dit bestand in plaats van verify-lib.sh.
# De gedeelde kern beheert project, log, bronversie en opruimen. Alleen live-proeven
# mogen na succes met --keep het draaiende project en zijn env-bestand bewaren.
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

# Gezet door een live-script bij --acceptatie: zoals --keep, maar de proefdata komen in de
# draaiende acceptatieomgeving van de PromptManager-lus in plaats van een wegwerpproject.
# Het script zet acceptatie vóór het parsen leeg, zodat een geëxporteerde waarde niet telt.

# Het project van de proef: een wegwerpproject (create_project) of, met --acceptatie, het
# Compose-project uit de .env van deze worktree. Dat leegt de proef eerst (down --volumes;
# een extern volume blijft), zodat ze net als in een wegwerpproject van een lege database
# uitgaat. De omgeving blijft daarna draaien en de lus ruimt haar op. Weigert in de
# hoofdmap (daar draait aimm-dev) en bij een .env die geen acceptatieomgeving beschrijft.
live_project() {
    if [ -z "${acceptatie:-}" ]; then
        create_project
        return
    fi
    [ "$(git rev-parse --path-format=absolute --git-dir)" != "$(git rev-parse --path-format=absolute --git-common-dir)" ] ||
        fail "--acceptatie weigert in de hoofdmap: daar draait aimm-dev"
    [ -f .env ] || fail "--acceptatie: geen .env in $root"
    # Eerst het doel vaststellen; pas daarna komt er een kopie van de .env.
    project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env | tail -n 1)
    host=$(sed -n 's/^AIMM_HOSTNAME=//p' .env | tail -n 1)
    port=$(sed -n 's/^AIMM_WEB_PORT=//p' .env | tail -n 1)
    [ -n "$project" ] && [ "$host" = "$project.localhost" ] && [ -n "$port" ] ||
        fail "--acceptatie: .env heeft geen COMPOSE_PROJECT_NAME met AIMM_HOSTNAME <project>.localhost en AIMM_WEB_PORT"
    # Ook een naar de worktree gekopieerde .env van de hoofdmap mag aimm-dev nooit legen.
    main_project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/.env" 2>/dev/null | tail -n 1)
    case $project in
        aimm-dev | "${main_project:-aimm-dev}") fail "--acceptatie weigert project $project: dat is de werkinstantie van de hoofdmap" ;;
    esac
    # Alleen een project waarvan elke container uit deze worktree is gestart, zodat een
    # gekopieerde .env van een andere worktree die niet leegt. Vergelijkt het volledige pad in
    # het Compose-label working_dir; in de runner staat /opt/dev op /projects
    # (implementatieplan hoofdstuk 3), en PromptManager start de hook mogelijk daar.
    ids=$(docker ps -aq --filter "label=com.docker.compose.project=$project") ||
        fail "--acceptatie: kan de containers van $project niet opvragen"
    [ -n "$ids" ] || fail "--acceptatie: project $project heeft geen containers; start eerst de acceptatieomgeving"
    # shellcheck disable=SC2086 # container-ID's zonder spaties
    dirs=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' $ids) ||
        fail "--acceptatie: kan niet alle containers van $project inspecteren"
    here=$(printf '%s' "$root" | sed 's#^/opt/dev/#/projects/#')
    other=$(printf '%s\n' "$dirs" | sort -u | while IFS= read -r dir; do
        [ "$(printf '%s' "$dir" | sed 's#^/opt/dev/#/projects/#')" = "$here" ] || printf '%s ' "${dir:-<geen label>}"
    done)
    [ -z "$other" ] || fail "--acceptatie: project $project is gestart vanuit ${other% }, niet vanuit $root"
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
