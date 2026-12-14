#!/bin/sh
# Release voor de lus van PromptManager (`release_command` in .ai/loop.json) en voor
# /merge-deploy (.claude/skills/merge-deploy.md): merget een afgeronde branch in main,
# pusht en brengt de instantie van de hoofdmap (aimm-dev) naar die stand.
#   1. de hoofdmap staat op main, gelijk aan of voor op origin/main (na fetch), het
#      nieuwste deploylog is geslaagd en `deploy.sh --check --require-backup` slaagt;
#   2. git merge --no-ff; Git weigert zelf bij een conflict of als de merge lokaal werk
#      zou overschrijven, dit script als ze een genegeerd lokaal bestand zou overschrijven;
#   3. sh scripts/check.sh, alleen als het mergeresultaat buiten *.md afwijkt van de
#      branch (dan is het een nog niet gecontroleerde combinatie);
#   4. git push origin main;
#   5. sh scripts/deploy.sh --require-backup uit het gepushte resultaat; daarna noemt
#      `aimm cijfers verouderd` per aandeel het aantal verouderde documenten. Geen AI-beurt:
#      lezen gebeurt op afroep (Activiteit of `aimm cijfers bijwerken`).
# Faalt stap 3 of 4, dan gaat main terug naar de stand van vóór de release. Nooit force-push.
# Herhaalbaar: zit de branch al in main, dan volgt geen nieuwe merge; een niet-gepushte
# main wordt gepusht, en de deploy volgt als het nieuwste deploylog de branch nog niet
# bevat.
#
# Exitcodes: 0 geslaagd (met de succesregel van deploy.sh); 1 fout na een wijziging
# (check.sh rood, push of deploy mislukt; een lokale merge is ongedaan gemaakt, een
# push niet); 2 geweigerd, niets gewijzigd; 3 mergeconflict, niets gewijzigd: werk de
# branch bij met main.
# Log: artifacts/release-<UTC>.log; de deploy schrijft daarnaast zijn eigen log.
#
# Gebruik vanuit de hoofdmap: sh scripts/release.sh <branch>
set -u

[ $# -eq 1 ] && [ -n "$1" ] || {
    echo "Gebruik: sh scripts/release.sh <branch>" >&2
    exit 2
}
branch=$1

root=$(cd "$(dirname "$0")/.." && pwd -P) || exit 2
cd "$root" || exit 2
mkdir -p artifacts || exit 2
started=$(date -u +%Y%m%dT%H%M%SZ)
log="$root/artifacts/release-$started.log"
(set -C && : >"$log") 2>/dev/null || {
    echo "Geweigerd: log $log bestaat al: er is in dezelfde seconde een andere release gestart." >&2
    exit 2
}
out="$root/artifacts/.release-$started.out"
rc_file="$root/artifacts/.release-$started.rc"
check_tree=
trap 'rm -rf "$out" "$rc_file" $check_tree' EXIT
trap 'fail "afgebroken"' HUP INT TERM

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
say() { printf '%s %s\n' "$(ts)" "$*" | tee -a "$log"; }
stamp() {
    while IFS= read -r line || [ -n "$line" ]; do
        printf '%s   %s\n' "$(ts)" "$line"
    done | tee -a "$log"
}
end() { # exitcode melding
    say "$2"
    say "Log: $log"
    exit "$1"
}
refuse() { end 2 "Geweigerd, er is niets gewijzigd: $*"; }
fail() { end 1 "RELEASE MISLUKT: $*"; }

# Voert een commando uit; uitvoer naar terminal en log, en ruw naar $out.
run() {
    say "\$ $*"
    { "$@" 2>&1; echo $? >"$rc_file"; } </dev/null | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    return "$rc"
}

short() { git rev-parse --short "$1"; }

# deploy.sh uit HEAD, niet de lokale kopie; $0 blijft het pad in de hoofdmap, zodat
# deploy.sh daar .env en de deploy-invoer leest.
committed_deploy() {
    deploy_source=$(git show HEAD:scripts/deploy.sh) || return 2
    sh -c "$deploy_source" "$root/scripts/deploy.sh" "$@"
}

# Commit uit de succesregel van het nieuwste deploylog; leeg zonder log.
# Exit 1 als dat log geen succesregel heeft: dan is de toestand van de instantie onbekend.
latest_deploy() {
    deploy_log=$(ls artifacts/deploy-*.log 2>/dev/null | LC_ALL=C sort | tail -n 1)
    deployed_commit=
    [ -n "$deploy_log" ] || return 0
    deployed_commit=$(sed -n 's/^.* DEPLOY GESLAAGD: [^ ]* op \([0-9a-f]*\); back-up: .*$/\1/p' "$deploy_log" | tail -n 1)
    [ -n "$deployed_commit" ]
}

undo() {
    git reset --quiet --keep "$before" 2>&1 | stamp
    fail "$* main staat weer op de stand van vóór de release ($(short HEAD))."
}

say "AIMM release van $branch; log: $log"

# --- 1. Voorwaarden: alleen lezen (en git fetch).
[ "$(git rev-parse --path-format=absolute --git-dir)" = "$(git rev-parse --path-format=absolute --git-common-dir)" ] ||
    refuse "$root is een gekoppelde worktree; draai het script in de hoofdmap"
[ "$(git symbolic-ref -q --short HEAD)" = main ] || refuse "de hoofdmap staat niet op main"
target=$(git rev-parse --verify -q "refs/heads/$branch^{commit}") || refuse "geen lokale branch $branch"
git fetch --quiet origin main || refuse "origin/main is niet op te halen"
remote=$(git rev-parse refs/remotes/origin/main)
git merge-base --is-ancestor "$remote" HEAD || refuse "main loopt achter op origin/main; pull eerst"
latest_deploy || refuse "het nieuwste deploylog ($deploy_log) is niet geslaagd; controleer de instantie eerst"
run committed_deploy --check --require-backup ||
    refuse "de deploy zou weigeren: $(sed -n 's/^Geweigerd: //p' "$out" | head -n 1)"
before=$(git rev-parse HEAD)

# --- 2. Merge, tenzij de branch al in main zit.
if git merge-base --is-ancestor "$target" HEAD; then
    say "$branch zit al in main"
else
    # Git overschrijft een genegeerd bestand zonder melding (ook met
    # --no-overwrite-ignore, Git 2.50); weiger als de branch zo'n pad schrijft.
    ignored=$(git diff -z --name-only HEAD..."$target" | xargs -0 -r git ls-files -o -i --exclude-standard --)
    [ -z "$ignored" ] || refuse "de merge zou genegeerde lokale bestanden overschrijven: $ignored"
    say "=== Merge"
    if ! run git merge --no-ff -m "Merge branch '$branch'" "$target"; then
        conflicts=$(git diff --name-only --diff-filter=U)
        git merge --abort >/dev/null 2>&1
        [ -z "$conflicts" ] || end 3 "MERGECONFLICT, er is niets gewijzigd: werk $branch bij met main."
        refuse "git merge weigerde (hierboven), bijvoorbeeld omdat lokaal werk zou worden overschreven"
    fi
fi

# --- 3 en 4. Controle van een nieuwe combinatie, en push.
if [ "$(git rev-parse HEAD)" != "$remote" ]; then
    if [ -n "$(git diff --name-only "$target" HEAD -- . ':(exclude,glob)**/*.md')" ]; then
        say "=== check.sh: main bevat code die de branch niet had"
        # Op een kopie van de mergecommit, zodat lokale bestanden niet meetellen.
        check_tree=$(mktemp -d "$root/artifacts/.release-check.XXXXXX") || undo "kan de controlemap niet maken."
        git archive HEAD | tar -x -C "$check_tree" || undo "kan het mergeresultaat niet uitpakken."
        run sh "$check_tree/scripts/check.sh" || undo "check.sh rood (exit $rc)."
    fi
    say "=== Push"
    run git push origin main || undo "push geweigerd (exit $rc)."
fi

# --- 5. Deploy, tenzij het nieuwste deploylog de branch al bevat.
latest_deploy
if [ -n "$deployed_commit" ] && git merge-base --is-ancestor "$target" "$deployed_commit" 2>/dev/null; then
    say "Al gedeployd volgens $deploy_log:"
    say "$(grep -h 'DEPLOY GESLAAGD' "$deploy_log" | tail -n 1 | sed 's/^.*DEPLOY GESLAAGD/DEPLOY GESLAAGD/')"
else
    say "=== Deploy"
    run committed_deploy --require-backup || fail "deploy mislukt (exit $rc); zie het deploylog hierboven"
    # Een release start geen AI-beurt: na een nieuwe catalogus- of leesversie noemt ze alleen
    # per aandeel het aantal verouderde documenten (alleen lezen). Lezen gebeurt op afroep, in
    # Activiteit of met `aimm cijfers bijwerken`; dat gebruikt de standaardprovider codex als
    # AIMM_AI_PROVIDER ontbreekt.
    project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env | tail -n 1)
    say "=== Verouderde documenten"
    run docker compose -f "$root/compose.yaml" --project-directory "$root" -p "$project" \
        --env-file "$root/.env" exec -T api aimm cijfers verouderd ||
        say "Verouderde documenten niet geteld (exit $rc); de deploy is wel geslaagd"
fi
end 0 "RELEASE GESLAAGD: $(short HEAD) staat live"
