#!/bin/sh
# Laag-2-verificatie van scripts/release.sh, met `deploy.sh --require-backup`, in een
# eigen wegwerpproject (scripts/verify-lib.sh), nooit op aimm-dev. Zoals
# scripts/verify-deploy.sh in een wegwerp-hoofdmap: een clone op branch main van de
# gecommitte HEAD van deze worktree, met een lokale bare repository als origin, het
# env-bestand van het wegwerpproject als .env en de hooks van .githooks actief.
# Doorloop: zonder databasevolume weigeren `deploy.sh --require-backup` en de release van
# een branch (ook met een lokale deploy.sh met exit 0); eerste deploy; een geslaagde release (merge, check.sh, push, deploy met
# back-up), ook met een gelijknamige tag op een andere commit, zonder lokaal werk buiten
# de deploy-invoer te raken; een herhaalde aanroep daarna (geen merge, geen deploy); een
# mislukt nieuwste deploylog weigert vóór wijzigingen, waarna verwijderen van alleen dat
# log hervatten toelaat; een herhaalde aanroep na een merge zonder push (check.sh, push en
# deploy); een andere niet-gepushte commit naast die merge (exit 2); ongecommitte
# deploy-invoer (exit 2 vóór de merge); een merge over een lokale wijziging (exit 2);
# check.sh rood (lokale merge ongedaan, exit 1, met de gecommitte check.sh); een
# verschoven basis (exit 3); een revert en een herhaalde revert; de weigering van een
# revert van een merge met een migratie (exit 2); geen geheimen in de logs. Elke
# weigering laat Git, origin en de deploylogs ongewijzigd. Een deploy blijkt uit een nieuwe
# geslaagde back-up en de code in de draaiende api. De overige weigeringen van deploy.sh
# toetst scripts/verify-deploy.sh.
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

# SQL als migratierol in de db-container van het wegwerpproject; uitvoer zonder opmaak.
db_sql() { dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1" | tr -d '\r'; }

# Aantal geslaagde handmatige back-ups (de deploy maakt er een vóór het bouwen).
manual_backups() { db_sql "SELECT count(*) FROM backup.jobs WHERE kind = 'manual' AND status = 'succeeded'"; }

# Deploy met back-up uit de toestand: precies één nieuwe geslaagde back-up ($2: het aantal
# ervoor) waarvan het bestand bestaat, en de draaiende api bevat de code van commit $1
# (de bestanden die deze doorloop wijzigt).
deployed_at() { # commit back-ups-ervoor
    [ "$(manual_backups)" = $(($2 + 1)) ] || fail "verwacht precies één nieuwe back-up bij de deploy van $1"
    file=$(db_sql "SELECT file FROM backup.jobs WHERE kind = 'manual' AND status = 'succeeded' ORDER BY id DESC LIMIT 1")
    dc exec -T backup test -s "/backups/$file" || fail "back-upbestand van de deploy van $1 ontbreekt"
    for path in aimm/__init__.py aimm/securities/__init__.py aimm/evidence/__init__.py; do
        [ "$(dc exec -T api cat "/app/src/$path" | cksum)" = "$(g show "$1:backend/src/$path" | cksum)" ] ||
            fail "de draaiende api heeft niet de code van $1 ($path)"
    done
}

# Exit 2 en de toestand van vóór de release ($before) ongewijzigd.
refused() { # omschrijving
    [ "$release_rc" -eq 2 ] || fail "verwacht exit 2 bij $1; kreeg $release_rc"
    [ "$(state)" = "$before" ] || fail "weigering bij $1 wijzigde de toestand"
}

say "AIMM verificatie release; log: $log"

source_commit start

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project

begin "Wegwerp-hoofdmap: clone van HEAD op main, met een lokale origin en de hooks"
must git init --quiet --bare "$origin_repo"
must git -C "$origin_repo" fetch --quiet "$root" HEAD:refs/heads/main
must git clone --quiet --branch main "$origin_repo" "$repo"
must g config user.name verify-release
must g config user.email verify-release@aimm.invalid
must g config core.hooksPath .githooks
# Deze instelling mag release.sh en deploy.sh geen lokaal werk laten missen.
must g config status.showUntrackedFiles no
[ "$(g rev-parse HEAD)" = "$(git rev-parse HEAD)" ] || fail "de clone staat niet op HEAD van deze worktree"
must cp "$env_file" "$repo/.env"

begin "deploy.sh --require-backup zonder databasevolume weigert (exit 2), zonder volume of log"
run sh "$repo/scripts/deploy.sh" --require-backup
[ "$rc" -eq 2 ] || fail "verwacht exit 2 (geweigerd); kreeg $rc"
rest=$(docker volume ls -q --filter "name=^${project}_")
[ -z "$rest" ] || fail "weigering liet volumes achter: $rest"
[ ! -e "$repo/artifacts" ] || fail "weigering schreef in artifacts/"

begin "Zonder databasevolume weigert de release van een branch; een lokale deploy.sh met exit 0 omzeilt dat niet"
branch_commit feature/zonder-volume backend/src/aimm/__init__.py "# verify-release: zonder volume"
printf 'exit 0\n' >"$repo/scripts/deploy.sh"
before=$(state)
release feature/zonder-volume
refused "een ontbrekend databasevolume"
rest=$(docker volume ls -q --filter "name=^${project}_")
[ -z "$rest" ] || fail "weigering liet volumes achter: $rest"
must g checkout --quiet -- scripts/deploy.sh
must g branch --quiet -D feature/zonder-volume

begin "Eerste deploy (zonder vlag): database met schema"
must sh "$repo/scripts/deploy.sh"

begin "Geslaagde release: merge, check.sh, push en deploy met back-up; lokaal werk blijft staan"
branch_commit feature/proef-1 backend/src/aimm/__init__.py "# verify-release: wijziging 1"
# Ook een nieuw bestand naast lokaal niet-gevolgd werk in dezelfde map: geen botsing.
must g switch --quiet feature/proef-1
must mkdir -p "$repo/.ai/features/proef"
printf '# verify-release: spec\n' >"$repo/.ai/features/proef/spec.md"
must g add .ai/features/proef/spec.md
must g commit --quiet -m "verify-release: spec naast lokaal werk"
must g switch --quiet main
tip1=$(g rev-parse feature/proef-1)
# Een gelijknamige tag op een andere commit: release.sh merget de gecontroleerde branch.
branch_commit tag-bron backend/src/aimm/__init__.py "# verify-release: commit van de tag"
must g tag feature/proef-1 tag-bron
# Lokaal werk buiten de deploy-invoer houdt de release niet tegen en blijft staan:
# gewijzigde Markdown, een niet-gevolgd bestand (met een spatie in de naam: Git zet zo'n
# pad tussen aanhalingstekens) en een staged wijziging, die niet in de merge mag komen.
printf '\nverify-release: lokale wijziging\n' >>"$repo/README.md"
must mkdir -p "$repo/.ai/features/proef"
printf '# verify-release: notities\n' >"$repo/.ai/features/proef/losse notities.md"
local_before=$(cat "$repo/README.md" "$repo/.ai/features/proef/losse notities.md" | cksum)
printf '\n# verify-release: lokale staged wijziging\n' >>"$repo/.gitignore"
must g add .gitignore
staged_before=$(g diff --cached --binary -- .gitignore)
logs=$(deploy_logs)
backups_before=$(manual_backups)
release feature/proef-1
[ "$release_rc" -eq 0 ] || fail "release faalde (exit $release_rc)"
merge1=$(g rev-parse HEAD)
[ "$(g rev-parse HEAD^2)" = "$tip1" ] || fail "HEAD is geen merge van feature/proef-1"
[ "$(git -C "$origin_repo" rev-parse main)" = "$merge1" ] || fail "origin/main is niet de merge"
[ "$(deploy_logs)" -eq $((logs + 1)) ] || fail "verwacht precies één nieuwe deploy"
deployed_at "$merge1" "$backups_before"
[ "$(cat "$repo/README.md" "$repo/.ai/features/proef/losse notities.md" | cksum)" = "$local_before" ] ||
    fail "de release wijzigde README.md of het niet-gevolgde bestand"
[ "$(g diff --cached --binary -- .gitignore)" = "$staged_before" ] || fail "release wijzigde de staged inhoud"
must g show HEAD:.gitignore
expect_not "verify-release: lokale staged wijziging"
must g show HEAD:backend/src/aimm/__init__.py
expect_not "commit van de tag"
must g show HEAD:.ai/features/proef/spec.md
must g reset --quiet HEAD -- .gitignore
must g checkout --quiet -- .gitignore README.md
must rm "$repo/.ai/features/proef/losse notities.md"
say "Merge $merge1 gepusht en gedeployd met back-up"

begin "Herhaalde aanroep na de geslaagde release: geen merge, geen deploy"
before=$(state)
release feature/proef-1
[ "$release_rc" -eq 0 ] || fail "herhaalde release faalde (exit $release_rc)"
[ "$(state)" = "$before" ] || fail "herhaalde release wijzigde de toestand"

begin "Nieuwste deploylog mislukt: exit 2 vóór merge, push of deploy; daarna hervatten"
branch_commit feature/proef-2 backend/src/aimm/securities/__init__.py "# verify-release: wijziging 2"
synthetic="$repo/artifacts/deploy-99991231T235959Z.log"
printf 'DEPLOY MISLUKT: onderbroken proef\n' >"$synthetic"
before=$(state)
release feature/proef-2
refused "een mislukt nieuwste deploylog"
must rm "$synthetic"
before=$(state)
release feature/proef-1
[ "$release_rc" -eq 0 ] || fail "hervatting na het verwijderen van het log faalde (exit $release_rc)"
[ "$(state)" = "$before" ] || fail "hervatting wijzigde de toestand"

begin "Herhaalde aanroep na een merge zonder push: check.sh, push en deploy"
# De echte Laag 1 is hierboven bewezen; hier telt alleen hervatten met een groene check.sh.
must g switch --quiet feature/proef-2
cat >"$repo/scripts/check.sh" <<'CHECK'
#!/bin/sh
cd "$(dirname "$0")/.." && [ ! -e backend/src/aimm/verify_release_rood.py ]
CHECK
must g add scripts/check.sh
must g commit --quiet -m "verify-release: check.sh op broninhoud"
must g switch --quiet main
must g merge --no-ff --no-edit feature/proef-2
merge2=$(g rev-parse HEAD)
logs=$(deploy_logs)
backups_before=$(manual_backups)
release feature/proef-2
[ "$release_rc" -eq 0 ] || fail "release na een merge zonder push faalde (exit $release_rc)"
[ "$(g rev-parse HEAD)" = "$merge2" ] || fail "release maakte een tweede merge"
[ "$(git -C "$origin_repo" rev-parse main)" = "$merge2" ] || fail "origin/main is niet de merge"
[ "$(deploy_logs)" -eq $((logs + 1)) ] || fail "verwacht precies één nieuwe deploy"
deployed_at "$merge2" "$backups_before"

begin "Andere niet-gepushte commit naast een merge zonder push: exit 2"
branch_commit feature/proef-3 backend/src/aimm/securities/__init__.py "# verify-release: wijziging 3"
must g merge --no-ff --no-edit feature/proef-3
printf '\nverify-release: niet-gepushte commit\n' >>"$repo/README.md"
must g commit --quiet -am "verify-release: andere niet-gepushte commit"
before=$(state)
release feature/proef-3
refused "een andere niet-gepushte commit"
must g reset --quiet --hard origin/main

begin "Ongecommitte deploy-invoer: geweigerd vóór de merge, ook met een lokale deploy.sh met exit 0"
branch_commit feature/notities backend/src/aimm/securities/__init__.py "# verify-release: notities"
printf 'exit 0\n' >"$repo/scripts/deploy.sh"
printf '# lokale backend-wijziging\n' >>"$repo/backend/src/aimm/__init__.py"
content_before=$(cksum <"$repo/backend/src/aimm/__init__.py")
before=$(state)
release feature/notities
refused "ongecommitte deploy-invoer"
[ "$(cksum <"$repo/backend/src/aimm/__init__.py")" = "$content_before" ] || fail "weigering wijzigde lokale inhoud"
must g checkout --quiet -- backend/src/aimm/__init__.py scripts/deploy.sh

begin "Merge schrijft een lokaal gewijzigd pad buiten de deploy-invoer: geweigerd"
branch_commit feature/lokale-readme README.md "verify-release: branchwijziging"
printf 'verify-release: lokaal\n' >>"$repo/README.md"
readme_before=$(cksum <"$repo/README.md")
before=$(state)
release feature/lokale-readme
refused "een merge over een lokale wijziging"
[ "$(cksum <"$repo/README.md")" = "$readme_before" ] || fail "merge-overlap wijzigde README.md"
must g checkout --quiet -- README.md

begin "Merge schrijft een pad dat lokaal al in een niet-gevolgde map staat: geweigerd"
must g switch --quiet -c feature/lokale-spec main
must mkdir -p "$repo/.ai/features/botsing"
printf '# verify-release: branchspec\n' >"$repo/.ai/features/botsing/spec.md"
must g add .ai/features/botsing/spec.md
must g commit --quiet -m "verify-release: feature/lokale-spec"
must g switch --quiet main
must mkdir -p "$repo/.ai/features/botsing"
printf '# verify-release: lokale spec\n' >"$repo/.ai/features/botsing/spec.md"
spec_before=$(cksum <"$repo/.ai/features/botsing/spec.md")
before=$(state)
release feature/lokale-spec
refused "een merge over een niet-gevolgd bestand"
[ "$(cksum <"$repo/.ai/features/botsing/spec.md")" = "$spec_before" ] || fail "merge-overlap wijzigde de lokale spec"
must rm -r "$repo/.ai/features/botsing"

begin "check.sh rood: lokale merge ongedaan, exit 1, geen push of deploy; de gecommitte check.sh telt"
# De stub toetst de geëxporteerde bronboom: alleen het mergeresultaat is rood, zonder echte Laag 1.
must g switch --quiet -c feature/rood main
printf 'x  =  1\n' >"$repo/backend/src/aimm/verify_release_rood.py"
must g add backend/src/aimm/verify_release_rood.py
must g commit --quiet -m "verify-release: opmaakfout"
must g switch --quiet main
# Een lokale check.sh met exit 0 mag de gecommitte niet vervangen.
printf 'exit 0\n' >"$repo/scripts/check.sh"
local_check_before=$(cksum <"$repo/scripts/check.sh")
before=$(state)
release feature/rood
[ "$release_rc" -eq 1 ] || fail "verwacht exit 1 bij rode check.sh; kreeg $release_rc"
[ "$(state)" = "$before" ] || fail "rode check.sh liet een wijziging achter"
[ "$(cksum <"$repo/scripts/check.sh")" = "$local_check_before" ] || fail "rollback wijzigde lokale check.sh"
must g checkout --quiet -- scripts/check.sh

begin "Verschoven basis: exit 3, niets gewijzigd"
branch_commit feature/verschoven backend/src/aimm/securities/__init__.py "# verify-release: wijziging 4"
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
[ "$(state)" = "$before" ] || fail "verschoven basis wijzigde de toestand"

begin "Revert van de eerste merge, langs dezelfde weg"
# De groene stub volstaat: dit scenario toetst de revert, Laag 1 is al bewezen.
main_before=$(g rev-parse HEAD)
logs=$(deploy_logs)
backups_before=$(manual_backups)
release --revert "$merge1"
[ "$release_rc" -eq 0 ] || fail "revert faalde (exit $release_rc)"
revert_merge=$(g rev-parse HEAD)
revert=$(g rev-parse HEAD^2)
[ "$(g rev-parse HEAD^1)" = "$main_before" ] || fail "HEAD is geen merge bovenop de vorige main"
[ "$(g rev-parse "$revert^")" = "$main_before" ] || fail "de revert-commit staat niet direct op de vorige main"
[ "$(g diff "$merge1^1" "$revert_merge" -- backend/src/aimm/__init__.py)" = "" ] ||
    fail "de revert zette de wijziging van $merge1 niet terug"
must g show HEAD:backend/src/aimm/securities/__init__.py
expect "wijziging 2"
[ "$(git -C "$origin_repo" rev-parse main)" = "$revert_merge" ] || fail "origin/main is niet de revert-merge"
[ "$(deploy_logs)" -eq $((logs + 1)) ] || fail "verwacht precies één nieuwe deploy"
deployed_at "$revert_merge" "$backups_before"
say "Revert $revert via merge $revert_merge gepusht en gedeployd"

begin "Herhaalde revert: geen nieuwe revert, geen deploy"
before=$(state)
release --revert "$merge1"
[ "$release_rc" -eq 0 ] || fail "herhaalde revert faalde (exit $release_rc)"
[ "$(state)" = "$before" ] || fail "herhaalde revert wijzigde de toestand"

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
refused "de revert van een migratie"

begin "Geen geheimen in de logs"
for name in POSTGRES_PASSWORD AIMM_API_KEY AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD; do
    secret_value=$(env_value "$name")
    [ -n "$secret_value" ] || fail "geen waarde voor $name in het env-bestand"
    if grep -qF -- "$secret_value" "$root"/artifacts/verify-release-"$started"-release-*.log "$repo"/artifacts/deploy-*.log "$log"; then
        fail_without_logs "de waarde van $name staat in een log"
    fi
done
say "Geen van de vier geheimen in $releases releaselogs, de deploylogs of dit log"

source_commit end
say "ALLE CONTROLES GESLAAGD"
