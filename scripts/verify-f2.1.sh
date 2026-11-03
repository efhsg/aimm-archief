#!/bin/sh
# Identiteit en dossierbasis F2.1; eigen wegwerpproject, nooit aimm-dev.
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-f2.1.sh' >&2; exit 2; }
verify_name=verify-f2.1
. "$(dirname "$0")/verify-lib.sh"

begin "Gecommitte bronversie vastleggen"
must git rev-parse HEAD
source_sha=$(cat "$out")
must git status --porcelain=v1
[ ! -s "$out" ] || fail "commit eerst de werkboom; deze proef vereist een schone bronversie"

begin "Wegwerpproject en images"
create_project
must dc --profile tools build db api web test e2e
begin "Migratie, API en web"
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api web
begin "Integratie: API, rollback, gelijktijdige duplicaten en migratie met bestaande data"
must dc run --rm -T test pytest -m integration -p no:cacheprovider -W error -v
begin "Twee echte aandelen via API/UI, dossierisolatie en verklaarbare weigeringen"
say '$ dc run --rm -T --no-deps e2e node --input-type=module - < scripts/identity-dossier.mjs'
{ dc run --rm -T --no-deps e2e node --input-type=module - < "$root/scripts/identity-dossier.mjs" 2>&1; echo $? > "$rc_file"; } | tee "$out" | stamp
rc=$(cat "$rc_file")
[ "$rc" -eq 0 ] || fail "browsercontrole exit $rc"
expect 'F2.1 IDENTITEIT GESLAAGD'
begin "Bronversie na de controles"
must git rev-parse HEAD
[ "$(cat "$out")" = "$source_sha" ] || fail "HEAD is tijdens de proef gewijzigd"
must git status --porcelain=v1
[ ! -s "$out" ] || fail "werkboom is tijdens de proef gewijzigd"
say 'F2.1 VERIFICATIE GESLAAGD'
