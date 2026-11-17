#!/bin/sh
# Release voor de lus van PromptManager (`release_command` in .ai/loop.json) en voor
# /merge-deploy (.claude/skills/merge-deploy.md): merget een afgeronde branch in main en
# brengt de instantie van de hoofdmap (aimm-dev) naar die stand, of zet een eerdere
# merge terug. Wacht niet op CI (CI draait alleen check.sh, dat dit script zelf op het
# mergeresultaat draait):
#   1. de hoofdmap staat op main; origin/main wordt zonder conflict ingevoegd;
#      lokale bestanden die de merge/revert niet schrijft blijven;
#      `deploy.sh --check --require-backup` slaagt, zodat een release die niet kan
#      deployen weigert vóór de merge en de push;
#   2. `git merge-tree` meldt geen conflict met de doelbranch;
#   3. git merge --no-ff;
#   4. sh scripts/check.sh op het mergeresultaat;
#   5. de gecontroleerde SHA pushen; nieuwe remote commits zonder conflict invoegen;
#   6. sh scripts/deploy.sh --require-backup.
# Faalt stap 4 of 5, dan maakt het script de lokale merge ongedaan
# alleen als main nog op de eigen merge staat; latere commits blijven behouden.
# Nooit force-push.
#
# --revert <merge-sha> maakt zonder checkout een revert-commit van die merge (de
# inhoud van `git revert -m 1`) bovenop main en merget die langs dezelfde weg, zodat
# ook de pre-commit-hook geldt als bij elke merge. Een merge met een migratie
# (backend/migrations/versions/) weigert het: databaseherstel blijft handmatig
# (README: Back-up en herstel).
#
# Herhaalbaar, ook na een crash. Zit de branch (of een revert van de merge) al in
# main, dan volgt geen nieuwe merge of revert; is main dan nog niet gepusht, dan eerst
# stap 4 en 5. Alleen het nieuwste artifacts/deploy-*.log bewijst de deploytoestand.
# Zonder geldige succesregel weigert de voorcontrole. Met een back-up voor een commit
# die de wijziging bevat volgt geen nieuwe deploy; anders stap 6.
#
# Exitcodes:
#   0  geslaagd; de uitvoer bevat de succesregel van deploy.sh:
#      DEPLOY GESLAAGD: <project> op <korte-sha>; back-up: <notitie>
#   1  fout tijdens de uitvoering (check.sh rood, push geweigerd, deploy mislukt);
#      een lokale merge is ongedaan gemaakt, een push niet
#   2  geweigerd, er is niets gewijzigd (gebruik, voorwaarden, een merge met een
#      migratie, een conflict bij het terugzetten)
#   3  de merge geeft een conflict; werk de conflicten op de branch weg.
# Log: artifacts/release-<UTC>.log; de deploy schrijft daarnaast zijn eigen log.
#
# Gebruik vanuit de hoofdmap: sh scripts/release.sh <branch>
#                             sh scripts/release.sh --revert <merge-sha>
set -u

usage() {
    echo "Gebruik: sh scripts/release.sh <branch> | --revert <merge-sha>" >&2
    exit 2
}
mode=branch
case "$#:${1:-}" in
    1:-* | 1:) usage ;;
    1:*) arg=$1 ;;
    2:--revert) mode=revert arg=$2 ;;
    *) usage ;;
esac
[ -n "$arg" ] || usage

root=$(cd "$(dirname "$0")/.." && pwd -P) || exit 2
cd "$root" || exit 2
mkdir -p artifacts || exit 2
started=$(date -u +%Y%m%dT%H%M%SZ)
log="$root/artifacts/release-$started.log"
if ! (set -C && : >"$log") 2>/dev/null; then
    echo "Geweigerd: log $log bestaat al: er is in dezelfde seconde een andere release gestart." >&2
    exit 2
fi
out="$root/artifacts/.release-$started.out"
rc_file="$root/artifacts/.release-$started.rc"

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }

say() { printf '%s %s\n' "$(ts)" "$*" | tee -a "$log"; }

stamp() {
    while IFS= read -r line || [ -n "$line" ]; do
        printf '%s   %s\n' "$(ts)" "$line"
    done | tee -a "$log"
}

refuse() {
    say "Geweigerd: $*"
    say "Log: $log"
    exit 2
}

moved() {
    say "MERGECONFLICT: $*"
    say "Werk de conflicten op de branch weg."
    say "Log: $log"
    exit 3
}

fail() {
    say "RELEASE MISLUKT: $*"
    say "Log: $log"
    exit 1
}
# Een aparte index houdt lokale staged wijzigingen buiten de mergecommit. Bij
# afloop schuift alleen de oorspronkelijke index mee met de uiteindelijke HEAD;
# read-tree -i raakt de werkbestanden niet en bewaart ongerelateerde staged inhoud.
merge_index= original_index= check_tree= index_base=
merge_sha= rollback_base= release_commit=
cleanup() {
    result=$?
    if [ -n "$merge_index" ]; then
        if ! GIT_INDEX_FILE="$original_index" git read-tree -i -m "$index_base" HEAD; then
            say "RELEASE MISLUKT: oorspronkelijke index kon niet worden bijgewerkt; bewaard in $original_index"
            result=1
        fi
        rm -f "$merge_index" "$merge_index.lock"
    fi
    [ -z "$check_tree" ] || rm -rf -- "$check_tree"
    rm -f "$out" "$rc_file"
    exit "$result"
}
trap cleanup EXIT
trap 'fail "afgebroken"' HUP INT TERM

# Voert een commando uit; uitvoer naar terminal en log, en ruw naar $out.
run() {
    say "\$ $*"
    { "$@" 2>&1; echo $? >"$rc_file"; } </dev/null | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    return "$rc"
}

short() { git rev-parse --short "$1"; }

# De voorcontrole gebruikt main vóór de merge; de deploy gebruikt het gepushte
# mergeresultaat. Lokale deploy.sh mag afwijken, maar bepaalt nooit de uitvoering.
# $0 blijft het scriptpad in de hoofdmap, zodat deploy.sh daar .env en invoer leest.
committed_deploy() {
    deploy_source=$(git show "${release_commit:-HEAD}:scripts/deploy.sh") || return 2
    sh -c "$deploy_source" "$root/scripts/deploy.sh" "$@"
}

# Eén leespunt voor voorcontrole en deploycontrole. De UTC-lognamen bepalen de
# volgorde; kijk nooit terug naar ouder bewijs, ook niet bij een onleesbaar log.
# Geen log is toegestaan; een bestaand log moet een leesbare commit bewijzen.
read_latest_deploy() {
    deploy_log=$(printf '%s\n' artifacts/deploy-*.log | LC_ALL=C sort -r | head -n 1)
    deploy_line= deploy_full= deploy_note=
    if [ "$deploy_log" = 'artifacts/deploy-*.log' ] &&
        [ ! -e "$deploy_log" ] && [ ! -L "$deploy_log" ]; then
        deploy_log=
        return 0
    fi
    [ -f "$deploy_log" ] && [ -r "$deploy_log" ] && [ ! -L "$deploy_log" ] || return 1
    lines=$(grep -F " DEPLOY GESLAAGD: $project op " "$deploy_log") || return 1
    line=$(printf '%s\n' "$lines" | tail -n 1)
    deploy_line="DEPLOY GESLAAGD: ${line#* DEPLOY GESLAAGD: }"
    sha=$(printf '%s\n' "$deploy_line" | sed -n 's/^DEPLOY GESLAAGD: [^ ]* op \([0-9a-f][0-9a-f]*\); back-up: .*$/\1/p')
    [ -n "$sha" ] || return 1
    deploy_full=$(git rev-parse --verify -q "$sha^{commit}") || return 1
    deploy_note=${deploy_line#*; back-up: }
}

# Alleen actueel bewijs met back-up voor een commit die het doel bevat volstaat.
deployed() {
    read_latest_deploy || return 1
    [ -n "$deploy_log" ] || return 1
    case $deploy_note in "" | geen* | "niet gemaakt"*) return 1 ;; esac
    git merge-base --is-ancestor "$target" "$deploy_full"
}

say "AIMM release ($mode $arg); log: $log"

# --- 1. Voorwaarden: alleen lezen (en git fetch).
top=$(git rev-parse --show-toplevel 2>/dev/null) || refuse "$root is geen Git-werkmap"
[ "$top" = "$root" ] || refuse "het script hoort bij $top, niet bij $root"
[ "$(git rev-parse --path-format=absolute --git-dir)" = "$(git rev-parse --path-format=absolute --git-common-dir)" ] ||
    refuse "$root is een gekoppelde worktree, niet de hoofdmap; draai het script in de hoofdmap"
current=$(git symbolic-ref -q --short HEAD)
[ "$current" = main ] || refuse "de hoofdmap staat op ${current:-een losse HEAD}, niet op main"

# Controleer het berekende resultaat, niet het verschil met de branchtip: main
# kan eigen Markdown hebben die de merge niet schrijft. Ook bestand/map-botsingen
# tellen mee; een weigering vindt plaats vóór merge of revert-commit.
check_written_paths() { # boom van het merge- of revertresultaat
    dirty_paths=$(git status --porcelain -z --untracked-files=all --ignored=traditional --no-renames |
        tr '\n\0' '\001\n' | sed 's/^...//')
    written=$(git diff --name-only --no-renames -z "$head" "$1" | tr '\n\0' '\001\n') ||
        refuse "geschreven paden zijn niet te bepalen"
    overlap=$(while IFS= read -r dirty; do
        [ -n "$dirty" ] || continue
        while IFS= read -r path; do
            [ -n "$path" ] || continue
            case $dirty in "$path" | "$path"/*) printf '%s\n' "$dirty"; break ;; esac
            case $path in "$dirty"/*) printf '%s\n' "$dirty"; break ;; esac
        done <<EOF
$written
EOF
    done <<EOF
$dirty_paths
EOF
    )
    if [ -n "$overlap" ]; then
        printf '%s\n' "$overlap" | head -n 20 | stamp
        refuse "de merge raakt ongecommitte bestanden (ook bij --revert, hierboven); commit of verplaats ze eerst"
    fi
}
project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env 2>/dev/null | tail -n 1)
[ -n "$project" ] || refuse "geen COMPOSE_PROJECT_NAME in $root/.env"
read_latest_deploy ||
    refuse "actuele deploytoestand onbekend; controleer de instantie vóór hervatting ($deploy_log)"
git fetch --quiet origin main || refuse "origin/main is niet op te halen (git fetch origin main)"
remote=$(git rev-parse --verify -q refs/remotes/origin/main) || refuse "geen origin/main na git fetch"
head=$(git rev-parse HEAD)
# Dezelfde voorwaarden als de deploy na de push, behalve main = origin/main.
run committed_deploy --check --require-backup ||
    refuse "de deploy zou weigeren: $(sed -n 's/^Geweigerd: //p' "$out" | head -n 1)"

# Houd staged werk buiten onze merges. De oorspronkelijke index wordt pas bij
# afsluiten naar de uiteindelijke main bijgewerkt, met behoud van lokale wijzigingen.
prepare_index() {
    [ -z "$merge_index" ] || return 0
    if ! git diff --cached --quiet; then
        index_base=$(git rev-parse HEAD)
        original_index=$(git rev-parse --path-format=absolute --git-path index)
        merge_index="$out.index"
        (set -C && cat "$original_index" >"$merge_index") || refuse "kan de merge-index niet maken"
        GIT_INDEX_FILE=$merge_index
        export GIT_INDEX_FILE
        git read-tree "$index_base" || refuse "kan de merge-index niet initialiseren"
    fi
}

merge_main() { # vaste commit, bericht
    head=$(git rev-parse HEAD)
    git merge-base --is-ancestor "$1" "$head" && return 0
    run git merge-tree --write-tree --name-only "$head" "$1"
    case $rc in
        0) ;;
        1) moved "de merge in main geeft een conflict (hierboven)" ;;
        *) fail "git merge-tree faalde (exit $rc)" ;;
    esac
    check_written_paths "$(head -n 1 "$out")"
    prepare_index
    rollback_base=$head
    run git merge --no-ff -m "$2" "$1"
    if [ "$rc" -ne 0 ]; then
        git merge --abort >/dev/null 2>&1
        fail "merge faalde (exit $rc); lokale wijzigingen blijven behouden"
    fi
    merge_sha=$(git rev-parse HEAD)
    head=$merge_sha
    say "Merge-commit $merge_sha"
}

# Doel: de commit die in main moet zitten en live moet staan.
target=
if [ "$mode" = branch ]; then
    [ "$arg" != main ] || refuse "main kan niet in zichzelf worden gemerged"
    target=$(git rev-parse --verify -q "refs/heads/$arg^{commit}") || refuse "geen lokale branch $arg"
    if git log --format=%B "$head..$target" | grep -qiE '^[[:space:]]*co-authored-by:'; then
        refuse "een commit op $arg heeft een regel Co-Authored-By: (.claude/rules/commits.md)"
    fi
else
    merge=$(git rev-parse --verify -q "$arg^{commit}") || refuse "onbekende commit $arg"
    git rev-parse --verify -q "$merge^2" >/dev/null || refuse "$(short "$merge") is geen merge"
    git merge-base --is-ancestor "$merge" "$head" ||
        git merge-base --is-ancestor "$merge" "$remote" || refuse "merge $(short "$merge") zit niet in main"
    migrations=$(git diff --name-only "$merge^1" "$merge" -- backend/migrations/versions/)
    if [ -n "$migrations" ]; then
        printf '%s\n' "$migrations" | stamp
        refuse "merge $(short "$merge") bevat een migratie (hierboven); terugzetten is handmatig, met databaseherstel via het beheermenu (README: Back-up en herstel)"
    fi
    target=$(git log -1 --format=%H --grep="This reverts commit $merge" "$merge..$head")
    [ -z "$target" ] || say "main bevat al revert $(short "$target") van merge $(short "$merge")"
fi

# Eerst argument en eventuele migratiebeperking valideren, pas dan main bijwerken.
merge_main "$remote" "Voeg origin/main in voor de release"
head=$(git rev-parse HEAD)
if [ "$mode" = revert ]; then
    target=$(git log -1 --format=%H --grep="This reverts commit $merge" "$merge..$head")
fi

# Alleen onze eigen, nog actuele merge terugzetten. Een gelijktijdige commit
# mag bij een rode controle of geweigerde push nooit worden verwijderd.
undo() {
    if [ -n "$merge_sha" ] && [ -n "$rollback_base" ] &&
        git fetch --quiet origin main &&
        ! git merge-base --is-ancestor "$merge_sha" refs/remotes/origin/main &&
        git update-ref refs/heads/main "$rollback_base" "$merge_sha" 2>/dev/null; then
        git read-tree -u -m "$merge_sha" "$rollback_base" || fail "$* index niet teruggezet"
        fail "$* Eigen lokale merge ongedaan; eerder werk behouden."
    fi
    fail "$* main is gewijzigd of de merge is al gepusht; commits en lokaal werk blijven behouden."
}

check_and_push() {
    checked=
    while :; do
        candidate=$(git rev-parse HEAD)
        # Markdown na de controle maakt de gecontroleerde code niet ongeldig.
        if [ -z "$checked" ] || ! git diff --quiet "$checked" "$candidate" -- . ':(exclude,glob)**/*.md'; then
            say "=== Laag 1 op commit $(short "$candidate")"
            check_tree=$(mktemp -d "$root/artifacts/.release-check.XXXXXX") || undo "kan de controlemap niet maken."
            run git archive --format=tar --output="$check_tree/source.tar" "$candidate" || undo "kan de commit niet exporteren."
            run tar -xf "$check_tree/source.tar" -C "$check_tree" || undo "kan de commit niet uitpakken."
            rm -f "$check_tree/source.tar"
            run sh "$check_tree/scripts/check.sh" || undo "check.sh rood (exit $rc)."
            rm -rf -- "$check_tree"
            check_tree=
        fi
        checked=$candidate
        say "=== Push van gecontroleerde commit $(short "$candidate")"
        run git push origin "$candidate:refs/heads/main"
        push_rc=$rc
        previous_remote=$remote
        git fetch --quiet origin main || fail "origin/main is na de push niet op te halen"
        remote=$(git rev-parse refs/remotes/origin/main)
        if git merge-base --is-ancestor "$candidate" "$remote"; then
            release_commit=$candidate
            say "Gepusht op origin/main: $candidate"
            return 0
        fi
        [ "$push_rc" -eq 0 ] || [ "$remote" != "$previous_remote" ] || undo "push geweigerd (exit $push_rc)."
        # Een andere push schoof main op. Git bepaalt of er een conflict is;
        # anders opnieuw de gecombineerde bron controleren en pushen.
        merge_main "$remote" "Voeg origin/main in tijdens de release"
    done
}

if [ -n "$target" ] && git merge-base --is-ancestor "$target" "$head"; then
    # --- Al gemerged: geen nieuwe merge; zo nodig alleen nog controleren en pushen.
    merge_sha=
    for commit in $(git rev-list --first-parent --reverse "$target..$head"); do
        if git merge-base --is-ancestor "$target" "$commit"; then
            merge_sha=$commit
            break
        fi
    done
    say "Al gemerged: $(short "$target") zit in main (merge ${merge_sha:-onbekend})"
    if [ "$head" != "$remote" ]; then
        say "De merge is nog niet gepusht"
        check_and_push
    fi
else
    if [ "$mode" = revert ]; then
        # --- Revert-commit zonder checkout: de wijzigingen van de merge terug, bovenop main.
        say "=== Revert-commit van merge $(short "$merge")"
        run git merge-tree --write-tree --no-messages --merge-base="$merge" "$head" "$merge^1"
        case $rc in
            0) ;;
            1) refuse "terugzetten van $(short "$merge") geeft een conflict met latere wijzigingen (hierboven); zet handmatig terug" ;;
            *) refuse "git merge-tree faalde (exit $rc)" ;;
        esac
        tree=$(head -n 1 "$out")
        check_written_paths "$tree"
        target=$(printf 'Revert "%s"\n\nThis reverts commit %s, reversing\nchanges made to %s.\n' \
            "$(git log -1 --format=%s "$merge")" "$merge" "$(git rev-parse "$merge^1")" |
            git commit-tree "$tree" -p "$head") || refuse "kan de revert-commit niet maken"
        say "Revert-commit $target (nog niet in main)"
    fi

    if [ "$mode" = branch ]; then
        merge_main "$target" "Merge branch '$arg'"
    else
        merge_main "$target" "Zet merge $(short "$merge") terug"
    fi
    check_and_push
fi

release_commit=${release_commit:-$head}

# --- Deploycontrole na merge en push: alleen het nieuwste log telt.
if deployed; then
    say "Al gedeployd; succesregel uit $deploy_log:"
    say "$deploy_line"
else
    say "=== Deploy"
    run committed_deploy --require-backup --commit "$release_commit" || fail "deploy mislukt (exit $rc); zie het deploylog hierboven"
    deployed || fail "geen succesregel met back-up in het deploylog voor een commit met $(short "$target")"
fi
say "RELEASE GESLAAGD: merge ${merge_sha:-onbekend} staat live op $project"
say "Log: $log"
