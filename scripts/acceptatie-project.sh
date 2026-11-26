# Weigeringen voor een acceptatieomgeving, gedeeld door live_project
# (scripts/verify-live-lib.sh) en .promptmanager/acceptance-start.sh, dat ze vóór elke
# Compose-actie toetst. Wordt ingelezen, niet los uitgevoerd; de aanroeper staat in de
# worktreeroot $root en levert fail. Zet project, host en port uit de .env.
# acceptatie_project [nieuw]: met `nieuw` mag het project nog geen containers hebben.
acceptatie_project() {
    [ "$(git rev-parse --path-format=absolute --git-dir)" != "$(git rev-parse --path-format=absolute --git-common-dir)" ] ||
        fail "--acceptatie weigert in de hoofdmap: daar draait aimm-dev"
    [ -f .env ] || fail "--acceptatie: geen .env in $root"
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
    if [ -z "$ids" ]; then
        [ "${1:-}" = nieuw ] || fail "--acceptatie: project $project heeft geen containers; start eerst de acceptatieomgeving"
        return 0
    fi
    # shellcheck disable=SC2086 # container-ID's zonder spaties
    dirs=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' $ids) ||
        fail "--acceptatie: kan niet alle containers van $project inspecteren"
    here=$(printf '%s' "$root" | sed 's#^/opt/dev/#/projects/#')
    other=$(printf '%s\n' "$dirs" | sort -u | while IFS= read -r dir; do
        [ "$(printf '%s' "$dir" | sed 's#^/opt/dev/#/projects/#')" = "$here" ] || printf '%s ' "${dir:-<geen label>}"
    done)
    [ -z "$other" ] || fail "--acceptatie: project $project is gestart vanuit ${other% }, niet vanuit $root"
}
