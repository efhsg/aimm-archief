#!/bin/sh
# Welke controles een wijziging nodig heeft. Leidt uit de gewijzigde paden af welke
# controles nodig zijn en drukt ze af als commando's, één per regel, altijd beginnend
# met `sh scripts/check.sh`. Dit script is de enige koppeling tussen paden en
# controles; .claude/rules/testing.md verwijst hierheen.
#
# Gebruik vanuit de repository-root of een worktree:
#   sh scripts/verify-select.sh [<base>]   paden uit `git diff --name-only <base>...HEAD`
#                                          (standaard main), plus ongecommitte en nieuwe
#                                          bestanden in de werkboom
#   sh scripts/verify-select.sh --check    faalt als een scripts/verify-*.sh niet in de
#                                          koppeling staat; scripts/check.sh draait dit
#
# Twee browserproeven: verify-1b (volledige fase-1-proef) bevat dezelfde browsercontroles
# als verify-browser (kleine browserproef). Zijn beide geselecteerd, dan volstaat
# verify-1b en vervalt verify-browser. Uitzondering: wijzigt scripts/verify-browser.sh
# of scripts/verify-lib.sh, dan draait verify-browser ook, zodat zijn eigen aansturing
# wordt gecontroleerd.
set -eu
cd "$(dirname "$0")/.."

# Koppeling: padpatroon (shellpatroon zoals in `case`; * omvat ook /) en controle.
# `test` is de integratiesuite, de andere zijn scripts/<naam>.sh. De volgorde van de
# eerste vermelding is de volgorde van de uitvoer. Daarnaast (zie select_path): een
# gewijzigd verify-script selecteert zichzelf, scripts/verify-lib.sh alle verify-scripts
# en een ander bestand onder scripts/ elk verify-script dat het bij naam noemt.
rules='
backend/*                                 test
compose.yaml                              verify-1b
docker/*                                  verify-1b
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
frontend/src/app/beheer/*                 verify-backup
frontend/src/components/backups-view.tsx  verify-backup
scripts/backup-menu.mjs                   verify-backup
.promptmanager/*                          verify-compose-setup
docker/setup-env.sh                       verify-compose-setup
backend/src/aimm/securities/*             verify-f2.1
frontend/src/app/aandelen/*               verify-f2.1
frontend/src/components/security-*       verify-f2.1
backend/src/aimm/evidence/adapters/eodhd.py     verify-f2.6
backend/src/aimm/evidence/adapters/postgres.py  verify-f2.6
backend/src/aimm/evidence/api.py                verify-f2.6
backend/src/aimm/evidence/normalization.py      verify-f2.6
backend/src/aimm/evidence/contracts.py          verify-f2.6
frontend/src/components/company-data.tsx  verify-f2.6
frontend/src/components/fiscal-calendar.tsx  verify-f2.6
backend/src/aimm/application/http.py      verify-browser
frontend/src/lib/api-client.ts            verify-browser
frontend/tests/*                          verify-browser
frontend/src/app/layout.tsx               verify-browser
frontend/src/app/globals.css              verify-browser
frontend/src/components/ui.tsx            verify-browser
frontend/src/components/lock-state.tsx    verify-browser
frontend/src/components/site-header.tsx   verify-browser
frontend/src/components/unlock-form.tsx   verify-browser
frontend/src/components/securities-view.tsx  verify-browser
frontend/src/components/dossier-*.tsx     verify-browser
frontend/src/components/reporting-identity.tsx  verify-browser
frontend/src/components/note-editor.tsx   verify-browser
frontend/src/components/document-reader.tsx  verify-browser
scripts/browser-state.mjs                 verify-browser
'

# Buiten --check (geen controle van productcode; vastgelegd in .claude/rules/testing.md):
# de gedeelde bibliotheek, dit script zelf (check.sh draait --check bij elke commit) en
# de opruimer van verlaten wegwerpprojecten. Die laatste wordt wel geselecteerd, zonder
# --apply (alleen tonen), als hij zelf of verify-lib.sh wijzigt. Naamregel: een
# verify-*-live.sh spreekt een echte bron aan, draait alleen op aanvraag en wordt nooit
# geselecteerd (zie excluded_name).
excluded=' verify-lib verify-cleanup verify-select '

excluded_name() {
    case $1 in verify-*-live) return 0 ;; esac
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
# Gezet als scripts/verify-browser.sh of scripts/verify-lib.sh wijzigt (zie de kop).
browser_itself=
add() { case $selected in *" $1 "*) ;; *) selected="$selected$1 " ;; esac; }

select_path() {
    case $1 in scripts/verify-browser.sh | scripts/verify-lib.sh) browser_itself=1 ;; esac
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
        echo "docker compose run --build --rm test"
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

while IFS= read -r path; do
    [ -z "$path" ] || select_path "$path"
done <<EOF
$paths
EOF

# Beide browserproeven geselecteerd: verify-1b volstaat, tenzij verify-browser zelf of
# verify-lib.sh wijzigt.
case $selected in
    *" verify-1b "*) [ -n "$browser_itself" ] || selected=$(printf '%s' "$selected" | sed 's/ verify-browser / /') ;;
esac

echo "sh scripts/check.sh"
printed=' '
for target in $(targets) $(verify_scripts) verify-cleanup; do
    case $printed in *" $target "*) continue ;; esac
    case $selected in *" $target "*) command_for "$target" ;; esac
    printed="$printed$target "
done
