#!/bin/sh
# Proef notering kiezen (spec 42, 45 en 47) met echte EODHD-data, op abonnement.
# Start vanuit de runworktree met sh scripts/verify-notering-kiezen-live.sh [--keep | --acceptatie].
# Zoekt via de API één keer op "ASML" en eist de ondernemingen NL0010273215 en USN070592100;
# bij NL0010273215 de primaire notering ASML.AS met beursnaam Euronext Amsterdam,
# close_currency EUR, een slotkoers binnen 0,5% van previousClose van ASML.AS uit een eigen
# EODHD-zoekrequest direct erna, en een slotdatum hoogstens 7 dagen voor vandaag. Het log
# noemt per eis de uitkomst, ook voor SHEL.LSE, NOVO-B.CO en de MIC-opvraag voor MSFT.US.
# Zoekt ook "shell" op Euronext Amsterdam en controleert SHELL.AS en de beurzenlijst.
# Met --keep of --acceptatie blijven API (met zoeksleutel) en web
# staan, zodat de eigenaar bij Nieuw aandeel zelf kan zoeken; er wordt niets aangemaakt.
set -eu
acceptatie=
case "${1:-}" in
    "") mode=run ;;
    --keep) mode=keep; shift ;;
    --acceptatie) mode=keep; acceptatie=1; shift ;;
    *) exit 2 ;;
esac
[ "$#" -eq 0 ] || exit 2
# De acceptatiehook geeft de sleutel via de omgeving; anders komt hij uit de worktree-.env.
worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] || { echo "EODHD_API_KEY ontbreekt (omgeving of worktree-.env)." >&2; exit 2; }
verify_name=verify-notering-kiezen-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

source_commit start
begin "Lege database en API met EODHD-zoeksleutel"
live_project
if [ "$mode" = keep ]; then
    must dc build db api web
else
    must dc build db api
fi
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin 'Noteringen voor ASML, Shell en Novo Nordisk, "shell" op Euronext Amsterdam en de MIC van Microsoft'
run dc exec -T api python -c "$(cat "$root/scripts/notering-kiezen-proef.py")" || fail "eisen niet gehaald; zie de EIS-regels hierboven"
expect "NOTERING KIEZEN GETOETST"
grep -qF -- "$EODHD_API_KEY" "$log" && fail "de sleutel staat in het verify-log"

if [ "$mode" = keep ]; then
    begin "Web voor de eigenaar; API houdt de zoeksleutel voor Nieuw aandeel"
    must dc up -d --wait --no-deps web
    say "NIEUW AANDEEL: $origin/aandelen/nieuw (kies Euronext Amsterdam, zoek \"shell\" en kies SHELL.AS. Kies daarna Alle beurzen voor SHEL.LSE, NOVO-B.CO en MSFT.US en maak Microsoft aan.)"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD"
