#!/bin/sh
# Welke controles een wijziging nodig heeft. Leidt uit de gewijzigde paden af welke
# controles nodig zijn en drukt ze af als commando's, één per regel, beginnend met
# `sh scripts/check.sh`. Raakt de wijziging alleen *.md, dan volgt niets: syntax- en
# linkcontroles volstaan (.claude/rules/testing.md). Dit script is de enige koppeling tussen paden en
# controles; .claude/rules/testing.md verwijst hierheen.
#
# Gebruik vanuit de repository-root of een worktree:
#   sh scripts/verify-select.sh [<base>]   paden uit `git diff --name-only <base>...HEAD`
#                                          (standaard main), plus ongecommitte en nieuwe
#                                          bestanden in de werkboom
#   sh scripts/verify-select.sh --check    faalt als een scripts/verify-*.sh niet in de
#                                          koppeling staat; scripts/check.sh draait dit
set -eu
cd "$(dirname "$0")/.."

# Koppeling: padpatroon (shellpatroon zoals in `case`; * omvat ook /) en controle.
# `test` is de integratiesuite, de andere zijn scripts/<naam>.sh. De volgorde van de
# eerste vermelding is de volgorde van de uitvoer. Daarnaast (zie select_path): een
# gewijzigd verify-script selecteert zichzelf, scripts/verify-lib.sh alle verify-scripts
# en een ander bestand onder scripts/ elk verify-script dat het bij naam noemt.
rules='
backend/*                                 test
compose.yaml                              test
docker/*.Dockerfile                       test
docker/db-init.sh                         test
compose.yaml                              verify-1b
docker/*.Dockerfile                       verify-1b
docker/db-init.sh                         verify-1b
docker/db-init.sh                         verify-test-databases
backend/tests/conftest.py                 verify-test-databases
compose.yaml                              verify-test-databases
docker/test-project/*                     verify-test-databases
docker/setup-env.sh                       verify-1b
frontend/next.config.ts                   verify-1b
backend/src/aimm/application/auth.py      verify-1b
scripts/deploy.sh                         verify-deploy
scripts/release.sh                        verify-release
scripts/deploy.sh                         verify-release
.githooks/*                               verify-release
compose.yaml                              verify-deploy
docker/*.Dockerfile                       verify-deploy
backend/src/aimm/backups/*                verify-backup
docker/backup.sh                          verify-backup
docker/db.Dockerfile                      verify-backup
frontend/next.config.ts                   verify-backup
.promptmanager/*                          verify-compose-setup
.promptmanager/acceptance-start.sh        verify-acceptance-start
docker/setup-env.sh                       verify-compose-setup
backend/src/aimm/sources/adapters/eodhd.py      verify-f2.6
backend/src/aimm/application/cli.py             verify-f2.6
scripts/eodhd-fake.mjs                          verify-f2.6
frontend/src/components/note-editor.tsx      verify-invoerbehoud
frontend/src/components/document-reader.tsx  verify-invoerbehoud
frontend/src/components/lock-state.tsx       verify-invoerbehoud
frontend/src/components/unlock-form.tsx      verify-invoerbehoud
frontend/src/components/security-confirmation.tsx    verify-invoerbehoud
frontend/src/components/security-dossier.tsx         verify-invoerbehoud
frontend/src/components/security-notes.tsx           verify-invoerbehoud
frontend/src/components/security-documents.tsx       verify-invoerbehoud
frontend/src/components/company-data.tsx             verify-invoerbehoud
frontend/src/components/security-create.tsx          verify-invoerbehoud
frontend/src/lib/api-client.ts               verify-invoerbehoud
'

# Buiten --check (vastgelegd in .claude/rules/testing.md): de gedeelde kern, dit script
# zelf (check.sh draait --check bij elke commit) en de opruimer van verlaten
# wegwerpprojecten. Die laatste wordt wel geselecteerd, zonder --apply (alleen tonen),
# als hij zelf of verify-lib.sh wijzigt.
excluded=' verify-lib verify-cleanup verify-select '

excluded_name() {
    case $excluded in *" $1 "*) return 0 ;; esac
    return 1
}

# Verify-scripts die in de koppeling horen, zonder pad en .sh.
verify_scripts() {
    for file in scripts/verify-*.sh; do
        name=${file#scripts/}
        name=${name%.sh}
        excluded_name "$name" || printf '%s\n' "$name"
    done
}

targets() { printf '%s\n' "$rules" | awk 'NF == 2 && !seen[$2]++ { print $2 }'; }

check_rules() {
    problems=0
    # Een verplaatst bestand kan ongemerkt zijn controle verliezen.
    while read -r path target; do
        case $path in ''|*'*'*|*'?'*|*'['*) continue ;; esac
        if [ ! -f "$path" ]; then
            echo "Het pad $path voor $target bestaat niet meer in de werkboom" >&2
            problems=$((problems + 1))
        fi
    done <<EOF
$rules
EOF
    for name in $(verify_scripts); do
        # Een eigen regel buiten scripts/: de code die het script controleert.
        if ! printf '%s\n' "$rules" | awk -v n="$name" 'NF == 2 && $2 == n && $1 !~ /^scripts\// { found = 1 } END { exit !found }'; then
            echo "scripts/$name.sh staat niet in de koppeling van scripts/verify-select.sh (rules): voeg een regel toe met de paden die het controleert" >&2
            problems=$((problems + 1))
        fi
    done
    for target in $(targets); do
        [ "$target" = test ] || [ -f "scripts/$target.sh" ] || {
            echo "scripts/verify-select.sh noemt $target, maar scripts/$target.sh bestaat niet" >&2
            problems=$((problems + 1))
        }
    done
    [ "$problems" -eq 0 ] || exit 1
    echo "Koppeling volledig: $(verify_scripts | wc -l | tr -d ' ') verify-scripts in scripts/verify-select.sh"
}

selected=' '
add() { case $selected in *" $1 "*) ;; *) selected="$selected$1 " ;; esac; }

select_path() {
    case $1 in
        scripts/verify-lib.sh)
            for name in $(verify_scripts); do add "$name"; done
            add verify-cleanup
            ;;
        scripts/verify-cleanup.sh)
            [ ! -f "$1" ] || add verify-cleanup
            ;;
        scripts/verify-*.sh)
            name=${1#scripts/}
            name=${name%.sh}
            excluded_name "$name" || [ ! -f "$1" ] || add "$name"
            ;;
        scripts/*)
            for name in $(verify_scripts); do
                ! grep -qF -- "$1" "scripts/$name.sh" || add "$name"
            done
            ;;
    esac
    while read -r pattern target; do
        [ -n "$pattern" ] || continue
        # shellcheck disable=SC2254 # het patroon komt bewust ongequote uit de koppeling
        case $1 in $pattern) add "$target" ;; esac
    done <<EOF
$rules
EOF
}

command_for() {
    if [ "$1" = test ]; then
        # Alleen de integratietests die de wijziging raakt (scripts/relevante-tests.py).
        tests=$(uv run --quiet --locked --project backend python -I scripts/relevante-tests.py integratie "$base" 2>/dev/null) \
            || tests=ALLE
        case $tests in
            ALLE) echo "docker compose run --build --rm test" ;;
            "") ;;
            *) echo "docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider" $tests ;;
        esac
    else
        echo "sh scripts/$1.sh"
    fi
}

case ${1:-main} in
    --check)
        [ $# -eq 1 ] || { echo 'Gebruik: sh scripts/verify-select.sh --check' >&2; exit 2; }
        check_rules
        exit 0
        ;;
    -*)
        echo 'Gebruik: sh scripts/verify-select.sh [<base>] | --check' >&2
        exit 2
        ;;
esac
[ $# -le 1 ] || { echo 'Gebruik: sh scripts/verify-select.sh [<base>] | --check' >&2; exit 2; }
base=${1:-main}
paths=$(git diff --name-only "$base"...HEAD) || { echo "git diff $base...HEAD mislukt" >&2; exit 1; }
# Ook wat nog niet gecommit is, zodat de selectie vóór en na een commit gelijk is.
local_paths=$(git diff --name-only HEAD && git ls-files --others --exclude-standard) \
    || { echo "git diff HEAD mislukt" >&2; exit 1; }
paths="$paths
$local_paths"

# Een pad waarvan alleen lege regels of commentaarregels veranderden, selecteert niets
# extra (scripts/verify-select-comments.py); bij twijfel selecteert het zoals voorheen.
merge_base=$(git merge-base "$base" HEAD) || { echo "git merge-base $base HEAD mislukt" >&2; exit 1; }
comment_only() {
    command -v python3 >/dev/null 2>&1 &&
        python3 -I scripts/verify-select-comments.py "$merge_base" "$1"
}

code=
while IFS= read -r path; do
    case $path in '' | *.md) ;; *) code=1 ;; esac
    [ -z "$path" ] || comment_only "$path" || select_path "$path"
done <<EOF
$paths
EOF

[ -n "$code" ] || exit 0
echo "sh scripts/check.sh"
printed=' '
for target in $(targets) $(verify_scripts) verify-cleanup; do
    case $printed in *" $target "*) continue ;; esac
    case $selected in *" $target "*) command_for "$target" ;; esac
    printed="$printed$target "
done
