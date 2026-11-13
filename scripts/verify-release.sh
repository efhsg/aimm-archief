#!/bin/sh
# Laag-2-verificatie van scripts/release.sh en `deploy.sh --require-backup` in een
# eigen wegwerpproject (scripts/verify-lib.sh), nooit op aimm-dev. Zoals
# scripts/verify-deploy.sh in een wegwerp-hoofdmap: een clone op branch main van de
# gecommitte HEAD van deze worktree, met een lokale bare repository als origin, het
# env-bestand van het wegwerpproject als .env en de hooks van .githooks actief.
# Doorloop: --require-backup zonder databasevolume weigert; eerste deploy; een
# geslaagde release (merge, check.sh, push, deploy met back-up in de succesregel), ook
# met een gelijknamige tag op een andere commit en met gewijzigde en niet-gevolgde
# Markdown buiten de buildcontext; een
# herhaalde aanroep daarna (geen merge, geen deploy); een nieuwer ongeldig deploylog
# weigert vóór wijzigingen, waarna verwijderen van alleen dat log hervatten toelaat;
# een herhaalde aanroep na een
# merge zonder push (voorcontrole, check.sh, push en deploy); een andere niet-gepushte
# commit naast die merge (exit 2); niet-gevolgde Markdown in de buildcontext (de
# voorcontrole van de deploy weigert vóór de merge, exit 2); check.sh rood (lokale merge
# ongedaan, exit 1); een verschoven basis (exit 3, niets gewijzigd); een revert en een
# herhaalde revert; de weigering van een revert van een merge met een migratie (exit 2);
# geen geheimen in de logs.
# Stopt bij de eerste afwijking (exit 1); log: artifacts/verify-release-<UTC>.log, de
# logs van de releases als …-release-<n>.log.
#
# Gebruik vanuit de repository-root: sh scripts/verify-release.sh
set -u

[ $# -eq 0 ] || {
    echo "Gebruik: sh scripts/verify-release.sh" >&2
    exit 2
}

verify_name=verify-release
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

origin_repo="$root/artifacts/.verify-release-$started.origin.git"
repo="$root/artifacts/.verify-release-$started.repo"
scratch="$origin_repo $repo"
releases=0

g() { git -C "$repo" "$@"; }

# Een release in de wegwerp-hoofdmap; het log komt naast dat van verify. Eén seconde
# wachten: release.sh weigert een tweede start in dezelfde seconde (zelfde lognaam).
release() {
    sleep 1
    run sh "$repo/scripts/release.sh" "$@"
    release_rc=$rc
    releases=$((releases + 1))
    newest=$(ls -t "$repo"/artifacts/release-*.log 2>/dev/null | head -n 1)
    [ -n "$newest" ] || fail "release.sh schreef geen log"
    cp "$newest" "$root/artifacts/verify-release-$started-release-$releases.log"
    say "Releaselog: artifacts/verify-release-$started-release-$releases.log"
}

deploy_logs() { ls "$repo"/artifacts/deploy-*.log 2>/dev/null | wc -l | tr -d ' '; }

# Alles wat een geweigerde of herhaalde release niet mag wijzigen.
state() {
    {
        g rev-parse HEAD
        git -C "$origin_repo" rev-parse main
        g status --porcelain --untracked-files=all
        deploy_logs
    } 2>&1
}

# Een nieuwe commit op een nieuwe branch vanaf main; de hoofdmap blijft op main.
branch_commit() { # branch bestand regel
    must g switch --quiet -c "$1" main
    printf '%s\n' "$3" >>"$repo/$2"
    must g commit --quiet -am "verify-release: $1"
    must g switch --quiet main
}

expect_success_line() { # korte-sha
    expect_regex "DEPLOY GESLAAGD: $project op $1; back-up: aimm-[0-9T]+Z-manual\.dump in het volume ${project}_backups"
}

say "AIMM verificatie release; log: $log"

source_commit start

begin "Omgeving vastleggen"
must docker version --format 'Docker Engine {{.Server.Version}}'
must docker compose version
must git --version

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project

begin "Wegwerp-hoofdmap: clone van HEAD op main, met een lokale origin en de hooks"
must git init --quiet --bare "$origin_repo"
must git -C "$origin_repo" fetch --quiet "$root" HEAD:refs/heads/main
must git clone --quiet --branch main "$origin_repo" "$repo"
must g config user.name verify-release
must g config user.email verify-release@aimm.invalid
must g config core.hooksPath .githooks
[ "$(g rev-parse HEAD)" = "$(git rev-parse HEAD)" ] || fail "de clone staat niet op HEAD van deze worktree"
must cp "$env_file" "$repo/.env"
must g status --short --branch

begin "deploy.sh --require-backup zonder databasevolume weigert"
run sh "$repo/scripts/deploy.sh" --require-backup
[ "$rc" -eq 2 ] || fail "verwacht exit 2 (geweigerd); kreeg $rc"
expect "Geweigerd: --require-backup, maar het volume ${project}_db-data bestaat niet"
expect "Er is niets gewijzigd."
rest=$(docker volume ls -q --filter "name=^${project}_")
[ -z "$rest" ] || fail "weigering liet volumes achter: $rest"
[ ! -e "$repo/artifacts" ] || fail "weigering schreef in artifacts/"
say "Geweigerd zonder volume of log"

begin "Lokale deploy.sh met exit 0 omzeilt de back-upvoorwaarde niet"
printf 'exit 0\n' >"$repo/scripts/deploy.sh"
before=$(state)
release main
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 zonder databasevolume; kreeg $release_rc"
expect "Geweigerd: --require-backup, maar het volume ${project}_db-data bestaat niet"
[ "$(state)" = "$before" ] || fail "weigering wijzigde de toestand"
must g checkout --quiet -- scripts/deploy.sh

begin "Eerste deploy (zonder vlag): database met schema"
must sh "$repo/scripts/deploy.sh"
expect "nieuw project, geen back-up nodig"
expect "DEPLOY GESLAAGD: $project op "

begin "Geslaagde release: merge, check.sh, push en deploy met back-up"
branch_commit feature/proef-1 backend/src/aimm/__init__.py "# verify-release: wijziging 1"
tip1=$(g rev-parse feature/proef-1)
# Een gelijknamige tag op een andere commit: release.sh merget de gecontroleerde branch.
branch_commit tag-bron backend/src/aimm/__init__.py "# verify-release: commit van de tag"
must g tag feature/proef-1 tag-bron
# Main heeft eigen Markdown; de merge schrijft dit pad niet, hoewel de branchtip
# een andere inhoud heeft. Een lokale wijziging daarop mag dus blijven staan.
printf '\nverify-release: Markdown alleen op main\n' >>"$repo/README.md"
must g commit --quiet -am "verify-release: Markdown op main"
must g push --quiet origin main
# Markdown buiten de buildcontext houdt de release niet tegen en blijft staan.
printf '\nverify-release: lokale wijziging\n' >>"$repo/README.md"
must mkdir -p "$repo/.ai/features/proef"
printf '# verify-release: niet-gevolgde spec\n' >"$repo/.ai/features/proef/spec.md"
# Met een spatie in de naam: Git zet zo'n pad in de gewone status tussen aanhalingstekens.
printf '# verify-release: notities\n' >"$repo/.ai/features/proef/losse notities.md"
markdown() { cat "$repo/README.md" "$repo/.ai/features/proef/spec.md" "$repo/.ai/features/proef/losse notities.md" | cksum; }
markdown_before=$(markdown)
begin "Ongevolgd scripts/proef.sh buiten deploy-invoer laat branchrelease toe"
printf '# lokale proef zonder Markdown-extensie\n' >"$repo/scripts/proef.sh"
probe_before=$(cksum <"$repo/scripts/proef.sh")
# Een staged wijziging mag niet in de mergecommit belanden en blijft staged.
printf '\n# verify-release: lokale staged wijziging\n' >>"$repo/.gitignore"
must g add .gitignore
staged_before=$(g diff --cached --binary -- .gitignore)
# Lokale scripts mogen de gecommitte controleketen niet vervangen.
printf 'exit 87\n' >"$repo/scripts/check.sh"
printf 'exit 88\n' >"$repo/scripts/api-types.sh"
printf 'exit 89\n' >"$repo/scripts/deploy.sh"
local_checks_before=$(cat "$repo/scripts/check.sh" "$repo/scripts/api-types.sh" "$repo/scripts/deploy.sh" | cksum)
release feature/proef-1
[ "$(cat "$repo/scripts/check.sh" "$repo/scripts/api-types.sh" "$repo/scripts/deploy.sh" | cksum)" = "$local_checks_before" ] || fail "release wijzigde lokale controlescripts"
[ "$release_rc" -eq 0 ] || fail "release faalde (exit $release_rc)"
expect "Voorcontrole geslaagd"
merge1=$(g rev-parse HEAD)
[ "$(g rev-parse HEAD^2)" = "$tip1" ] || fail "HEAD is geen merge van feature/proef-1"
[ "$(git -C "$origin_repo" rev-parse main)" = "$merge1" ] || fail "origin/main is niet de merge"
expect "LAAG 1 GESLAAGD"
expect_success_line "$(g rev-parse --short "$merge1")"
expect "RELEASE GESLAAGD: merge $merge1"
must g checkout --quiet -- scripts/check.sh scripts/api-types.sh scripts/deploy.sh
[ "$(markdown)" = "$markdown_before" ] ||
    fail "de release wijzigde README.md of de niet-gevolgde spec"
[ "$(cksum <"$repo/scripts/proef.sh")" = "$probe_before" ] || fail "release wijzigde scripts/proef.sh"
must rm "$repo/scripts/proef.sh"
[ "$(g diff --cached --binary -- .gitignore)" = "$staged_before" ] || fail "release wijzigde de staged inhoud"
run g show HEAD:.gitignore
expect_not "verify-release: lokale staged wijziging"
must g reset --quiet HEAD -- .gitignore
must g checkout --quiet -- .gitignore
say "Ongevolgd scripts/proef.sh en staged .gitignore: branchrelease geslaagd, inhoud ongewijzigd"
must g checkout --quiet -- README.md
must rm -r "$repo/.ai/features/proef"
must g show HEAD:backend/src/aimm/__init__.py
expect_not "commit van de tag"
say "Merge $merge1 gepusht en gedeployd met back-up"

begin "Herhaalde aanroep na de geslaagde release: geen merge, geen deploy"
before=$(state)
release feature/proef-1
[ "$release_rc" -eq 0 ] || fail "herhaalde release faalde (exit $release_rc)"
expect "Al gemerged"
expect "Al gedeployd"
expect_success_line "$(g rev-parse --short "$merge1")"
expect_not "LAAG 1 GESLAAGD"
[ "$(state)" = "$before" ] || fail "herhaalde release wijzigde de toestand"
say "Geen nieuwe merge, push of deploy"

# Ook met een nog niet gemergede branch mag onbekend deploybewijs niets wijzigen.
branch_commit feature/proef-2 backend/src/aimm/securities/__init__.py "# verify-release: wijziging 2"
synthetic="$repo/artifacts/deploy-99991231T235959Z.log"
for invalid in leeg mislukt symlink map onbekende-commit; do
    begin "Nieuwste deploylog $invalid: exit 2 vóór merge, push of deploy"
    case $invalid in
        leeg) : >"$synthetic" ;;
        mislukt) printf 'DEPLOY MISLUKT: onderbroken proef\n' >"$synthetic" ;;
        symlink)
            valid_log=$(ls -1r "$repo"/artifacts/deploy-*.log | head -n 1)
            must ln -s "$valid_log" "$synthetic"
            ;;
        map) must mkdir "$synthetic" ;;
        onbekende-commit)
            printf '2026-11-13T00:00:00Z DEPLOY GESLAAGD: %s op 0000000000000000000000000000000000000000; back-up: proef.dump\n' "$project" >"$synthetic"
            ;;
    esac
    for branch in feature/proef-1 feature/proef-2; do
        before=$(state)
        release "$branch"
        [ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij nieuwste deploylog $invalid; kreeg $release_rc"
        expect "actuele deploytoestand onbekend; controleer de instantie vóór hervatting"
        expect_not "RELEASE GESLAAGD"
        expect_not "=== Merge"
        expect_not "=== Push"
        expect_not "=== Deploy"
        [ "$(state)" = "$before" ] || fail "weigering bij $invalid wijzigde de toestand"
    done
    case $invalid in
        map) must rmdir "$synthetic" ;;
        *) must rm "$synthetic" ;;
    esac

    begin "Na verwijderen van alleen het synthetische log $invalid: Al gedeployd"
    before=$(state)
    release feature/proef-1
    [ "$release_rc" -eq 0 ] || fail "hervatting na $invalid faalde (exit $release_rc)"
    expect "Al gedeployd"
    expect_success_line "$(g rev-parse --short "$merge1")"
    expect_not "=== Merge"
    expect_not "=== Push"
    expect_not "=== Deploy"
    [ "$(state)" = "$before" ] || fail "hervatting na $invalid wijzigde de toestand"
    say "Nieuwste log $invalid geweigerd; ouder bewijs pas na verwijderen weer bruikbaar"
done

begin "Herhaalde aanroep na een merge zonder push: check.sh, push en deploy"
must g merge --no-ff --no-edit feature/proef-2
merge2=$(g rev-parse HEAD)
logs=$(deploy_logs)
release feature/proef-2
[ "$release_rc" -eq 0 ] || fail "release na een merge zonder push faalde (exit $release_rc)"
expect "Al gemerged"
expect "De merge is nog niet gepusht"
expect "Voorcontrole geslaagd"
expect "LAAG 1 GESLAAGD"
expect_success_line "$(g rev-parse --short "$merge2")"
[ "$(g rev-parse HEAD)" = "$merge2" ] || fail "release maakte een tweede merge"
[ "$(git -C "$origin_repo" rev-parse main)" = "$merge2" ] || fail "origin/main is niet de merge"
[ "$(deploy_logs)" -eq $((logs + 1)) ] || fail "verwacht precies één nieuwe deploy"

begin "Andere niet-gepushte commit naast een merge zonder push: exit 2"
branch_commit feature/proef-3 backend/src/aimm/securities/__init__.py "# verify-release: wijziging 3"
must g merge --no-ff --no-edit feature/proef-3
printf '\nverify-release: niet-gepushte commit\n' >>"$repo/README.md"
must g commit --quiet -am "verify-release: andere niet-gepushte commit"
before=$(state)
release feature/proef-3
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij een andere niet-gepushte commit; kreeg $release_rc"
expect "andere niet-gepushte commits"
expect "Er is niets gewijzigd."
[ "$(state)" = "$before" ] || fail "weigering wijzigde de toestand"
must g reset --quiet --hard origin/main

begin "Niet-gevolgde Markdown in de buildcontext: de voorcontrole weigert vóór de merge"
branch_commit feature/notities backend/src/aimm/securities/__init__.py "# verify-release: notities"
: >"$repo/backend/notes.md"
before=$(state)
release feature/notities
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij backend/notes.md; kreeg $release_rc"
expect "Geweigerd: de deploy zou weigeren: niet-gecommitte of niet-gevolgde bestanden"
expect "backend/notes.md"
expect "Er is niets gewijzigd."
expect_not "=== Merge"
[ "$(state)" = "$before" ] || fail "weigering wijzigde de toestand"
must rm "$repo/backend/notes.md"

begin "Ongecommitte backend-wijziging: geweigerd vóór de merge, ook met lokale exit 0"
printf 'exit 0\n' >"$repo/scripts/deploy.sh"
printf '# lokale backend-wijziging\n' >>"$repo/backend/src/aimm/__init__.py"
before=$(state)
content_before=$(cksum <"$repo/backend/src/aimm/__init__.py")
release feature/notities
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij backend-wijziging; kreeg $release_rc"
expect "backend/src/aimm/__init__.py"
expect "deploy-invoer"
expect_not "=== Merge"
[ "$(state)" = "$before" ] || fail "weigering wijzigde de toestand"
[ "$(cksum <"$repo/backend/src/aimm/__init__.py")" = "$content_before" ] || fail "weigering wijzigde lokale inhoud"
must g checkout --quiet -- backend/src/aimm/__init__.py scripts/deploy.sh
say "Ongecommitte backend-wijziging geweigerd, inhoud ongewijzigd"

begin "Ongecommitte Markdown in frontend-buildcontext: geweigerd"
# Eerst gevolgd maken, zodat dit een ongecommitte wijziging is.
must g switch --quiet -c feature/lees-mij main
printf '# frontend\n' >"$repo/frontend/LEESMIJ.md"
must g add frontend/LEESMIJ.md
must g commit --quiet -m "verify-release: frontend Markdown"
must g switch --quiet main
must g merge --no-ff --no-edit feature/lees-mij
must g push --quiet origin main
printf '# lokale wijziging\n' >>"$repo/frontend/LEESMIJ.md"
before=$(state)
release feature/notities
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij frontend/LEESMIJ.md; kreeg $release_rc"
expect "frontend/LEESMIJ.md"
expect "deploy-invoer"
expect_not "=== Merge"
[ "$(state)" = "$before" ] || fail "weigering wijzigde de toestand"
must g checkout --quiet -- frontend/LEESMIJ.md
say "Ongecommitte Markdown in frontend-buildcontext geweigerd"

begin "Merge schrijft een lokaal pad buiten deploy-invoer: geweigerd"
branch_commit feature/lokale-readme README.md "verify-release: branchwijziging"
printf 'verify-release: lokaal\n' >>"$repo/README.md"
before=$(state)
readme_before=$(cksum <"$repo/README.md")
release feature/lokale-readme
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij merge-overlap; kreeg $release_rc"
expect "README.md"
expect "de merge raakt ongecommitte bestanden"
expect_not "=== Merge"
[ "$(state)" = "$before" ] || fail "merge-overlap wijzigde de toestand"
[ "$(cksum <"$repo/README.md")" = "$readme_before" ] || fail "merge-overlap wijzigde README.md"
must g checkout --quiet -- README.md

begin "check.sh rood: lokale merge ongedaan, exit 1, geen push of deploy"
must g switch --quiet -c feature/rood main
printf 'x  =  1\n' >"$repo/backend/src/aimm/verify_release_rood.py"
must g add backend/src/aimm/verify_release_rood.py
must g commit --quiet -m "verify-release: opmaakfout"
must g switch --quiet main
printf '\n# verify-release: lokale staged wijziging\n' >>"$repo/.gitignore"
must g add .gitignore
staged_before=$(g diff --cached --binary -- .gitignore)
printf 'exit 0\n' >"$repo/scripts/check.sh"
local_check_before=$(cksum <"$repo/scripts/check.sh")
before=$(state)
release feature/rood
[ "$release_rc" -eq 1 ] || fail "verwacht exit 1 bij rode check.sh; kreeg $release_rc"
expect "RELEASE MISLUKT: check.sh rood"
expect "Lokale merge ongedaan; main is gelijk aan origin/main"
[ "$(state)" = "$before" ] || fail "rode check.sh liet een wijziging achter"
[ "$(g diff --cached --binary -- .gitignore)" = "$staged_before" ] || fail "rollback wijzigde staged inhoud"
must g reset --quiet HEAD -- .gitignore
must g checkout --quiet -- .gitignore

[ "$(cksum <"$repo/scripts/check.sh")" = "$local_check_before" ] || fail "rollback wijzigde lokale check.sh"
must g checkout --quiet -- scripts/check.sh

begin "Verschoven basis: exit 3, niets gewijzigd"
branch_commit feature/verschoven backend/src/aimm/securities/__init__.py "# verify-release: wijziging 3"
# Een codewijziging op main via de remote, zoals een andere merge dat doet.
must g switch --quiet -c tijdelijk main
printf '# verify-release: wijziging op main\n' >>"$repo/backend/src/aimm/evidence/__init__.py"
must g commit --quiet -am "verify-release: codewijziging op main"
must g push --quiet origin tijdelijk:main
must g switch --quiet main
must g merge --quiet --ff-only origin/main
must g branch --quiet -D tijdelijk
before=$(state)
release feature/verschoven
[ "$release_rc" -eq 3 ] || fail "verwacht exit 3 (verschoven basis); kreeg $release_rc"
expect "BASIS VERSCHOVEN"
expect "backend/src/aimm/evidence/__init__.py"
expect "Er is niets gewijzigd."
[ "$(state)" = "$before" ] || fail "verschoven basis wijzigde de toestand"

begin "Genegeerde deploy-invoer weigert voor branch en revert, ook met lokale exit 0"
printf 'exit 0\n' >"$repo/scripts/deploy.sh"
for path in backend/src/aimm/local.py frontend/lokaal/map/notes.md; do
    printf '%s\n' "$path" >>"$repo/.gitignore"
    must mkdir -p "$(dirname "$repo/$path")"
    printf 'lokale inhoud\n' >"$repo/$path"
    content_before=$(cksum <"$repo/$path")
    for mode in branch revert; do
        before=$(state)
        case $mode in
            branch) release feature/notities ;;
            revert) release --revert "$merge1" ;;
        esac
        [ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij genegeerd $path ($mode)"
        expect "$path"
        expect "deploy-invoer"
        expect_not "=== Merge"
        [ "$(state)" = "$before" ] || fail "weigering wijzigde toestand"
        [ "$(cksum <"$repo/$path")" = "$content_before" ] || fail "weigering wijzigde $path"
    done
    must rm "$repo/$path"
done
must g checkout --quiet -- .gitignore scripts/deploy.sh

begin "Merge schrijft een genegeerd pad buiten deploy-invoer: geweigerd"
must g switch --quiet -c feature/genegeerd main
must mkdir -p "$repo/scripts/lokaal"
printf 'branchinhoud\n' >"$repo/scripts/lokaal/proef.sh"
must g add scripts/lokaal/proef.sh
must g commit --quiet -m "verify-release: genegeerd pad"
must g switch --quiet main
printf 'scripts/lokaal/\n' >>"$repo/.git/info/exclude"
must mkdir -p "$repo/scripts/lokaal"
printf 'lokale inhoud\n' >"$repo/scripts/lokaal/proef.sh"
content_before=$(cksum <"$repo/scripts/lokaal/proef.sh")
before=$(state)
release feature/genegeerd
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij genegeerde merge-overlap"
expect "scripts/lokaal/proef.sh"
expect "de merge raakt ongecommitte bestanden"
expect_not "=== Merge"
[ "$(state)" = "$before" ] || fail "weigering wijzigde toestand"
[ "$(cksum <"$repo/scripts/lokaal/proef.sh")" = "$content_before" ] || fail "weigering wijzigde genegeerde inhoud"
must rm "$repo/scripts/lokaal/proef.sh"

begin "Revert van de eerste merge, langs dezelfde weg"
printf '# lokale proef bij revert\n' >"$repo/scripts/proef.sh"
probe_before=$(cksum <"$repo/scripts/proef.sh")
printf '\n# verify-release: lokale staged wijziging\n' >>"$repo/.gitignore"
must g add .gitignore
staged_before=$(g diff --cached --binary -- .gitignore)
main_before=$(g rev-parse HEAD)
printf 'exit 89\n' >"$repo/scripts/deploy.sh"
local_deploy_before=$(cksum <"$repo/scripts/deploy.sh")
release --revert "$merge1"
[ "$release_rc" -eq 0 ] || fail "revert faalde (exit $release_rc)"
[ "$(cksum <"$repo/scripts/deploy.sh")" = "$local_deploy_before" ] || fail "revert wijzigde lokale deploy.sh"
must g checkout --quiet -- scripts/deploy.sh
revert_merge=$(g rev-parse HEAD)
revert=$(g rev-parse HEAD^2)
[ "$(g rev-parse HEAD^1)" = "$main_before" ] || fail "HEAD is geen merge bovenop de vorige main"
[ "$(g rev-parse "$revert^")" = "$main_before" ] || fail "de revert-commit staat niet direct op de vorige main"
must g log -1 --format=%B "$revert"
expect "This reverts commit $merge1"
must g show HEAD:backend/src/aimm/__init__.py
expect_not "wijziging 1"
must g show HEAD:backend/src/aimm/securities/__init__.py
expect "wijziging 2"
[ "$(git -C "$origin_repo" rev-parse main)" = "$revert_merge" ] || fail "origin/main is niet de revert-merge"
must cat "$root/artifacts/verify-release-$started-release-$releases.log"
expect "LAAG 1 GESLAAGD"
expect_success_line "$(g rev-parse --short "$revert_merge")"
[ "$(cksum <"$repo/scripts/proef.sh")" = "$probe_before" ] || fail "revert wijzigde scripts/proef.sh"
must rm "$repo/scripts/proef.sh"
[ "$(g diff --cached --binary -- .gitignore)" = "$staged_before" ] || fail "revert wijzigde staged inhoud"
run g show HEAD:.gitignore
expect_not "verify-release: lokale staged wijziging"
must g reset --quiet HEAD -- .gitignore
must g checkout --quiet -- .gitignore
say "Ongevolgd scripts/proef.sh en staged .gitignore: revert geslaagd, inhoud ongewijzigd"
say "Revert $revert via merge $revert_merge gepusht en gedeployd"

begin "Herhaalde revert: geen nieuwe revert, geen deploy"
before=$(state)
release --revert "$merge1"
[ "$release_rc" -eq 0 ] || fail "herhaalde revert faalde (exit $release_rc)"
expect "main bevat al revert $(g rev-parse --short "$revert")"
expect "Al gedeployd"
expect_success_line "$(g rev-parse --short "$revert_merge")"
[ "$(state)" = "$before" ] || fail "herhaalde revert wijzigde de toestand"

begin "Revert schrijft een lokaal pad buiten deploy-invoer: geweigerd"
branch_commit feature/revert-overlap README.md "verify-release: terug te zetten tekst"
must g merge --no-ff --no-edit feature/revert-overlap
must g push --quiet origin main
conflict_merge=$(g rev-parse HEAD)
printf 'verify-release: lokale tekst\n' >>"$repo/README.md"
before=$(state)
readme_before=$(cksum <"$repo/README.md")
release --revert "$conflict_merge"
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij revert-overlap; kreeg $release_rc"
expect "README.md"
expect "de merge raakt ongecommitte bestanden"
expect_not "=== Merge"
[ "$(state)" = "$before" ] || fail "revert-overlap wijzigde de toestand"
[ "$(cksum <"$repo/README.md")" = "$readme_before" ] || fail "revert-overlap wijzigde README.md"
must g checkout --quiet -- README.md

begin "Revert van een merge met een migratie: geweigerd (exit 2)"
must g switch --quiet -c feature/migratie main
must cp "$repo/backend/migrations/versions/0005_evidence.py" "$repo/backend/migrations/versions/9999_verify_release.py"
must g add backend/migrations/versions/9999_verify_release.py
must g commit --quiet -m "verify-release: migratie"
must g switch --quiet main
must g merge --no-ff --no-edit feature/migratie
must g push --quiet origin main
merge4=$(g rev-parse HEAD)
before=$(state)
release --revert "$merge4"
[ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij een migratie; kreeg $release_rc"
expect "bevat een migratie"
expect "backend/migrations/versions/9999_verify_release.py"
expect "Er is niets gewijzigd."
[ "$(state)" = "$before" ] || fail "weigering wijzigde de toestand"

begin "Geen geheimen in de logs"
for name in POSTGRES_PASSWORD AIMM_API_KEY AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD; do
    secret_value=$(env_value "$name")
    [ -n "$secret_value" ] || fail "geen waarde voor $name in het env-bestand"
    if grep -qF -- "$secret_value" "$root"/artifacts/verify-release-"$started"-release-*.log "$repo"/artifacts/deploy-*.log "$log"; then
        fail "de waarde van $name staat in een log"
    fi
done
say "Geen van de vier geheimen in $releases releaselogs, de deploylogs of dit log"

source_commit end
say "ALLE CONTROLES GESLAAGD"
