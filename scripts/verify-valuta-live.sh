#!/bin/sh
# Proef valuta als gegeven (spec 11) met echte Shell-data: EODHD op abonnement, ESEF en Claude.
# Start vanuit de runworktree met sh scripts/verify-valuta-live.sh [--keep | --acceptatie].
# Maakt Shell (XAMS, EUR) aan met de rapportage-identiteit die de API voorselecteert,
# importeert koersen, dividenden, splitsingen, fundamentals en ESEF, draait de stap
# Marktgegevens (met de wisselkoers EUR → USD) en maakt een snapshot op vandaag. Toetst:
# netto-omzet 2024 uit ESEF 284 312 mln USD (0,5%), geen valuta-afkeuring in Bevestiging,
# rekenvaluta USD en P0 met exact de opgeslagen EODHD-close van EURUSD.FOREX op de
# handelsdag van de slotkoers (scripts/valuta-proef.py). Met --keep of --acceptatie blijven
# de proefdata staan, zonder leverancierstoegang in de API.
set -eu
acceptatie=
case "${1:-}" in
    "") mode=run ;;
    --keep) mode=keep; shift ;;
    --acceptatie) mode=keep; acceptatie=1; shift ;;
    *) exit 2 ;;
esac
[ "$#" -eq 0 ] || exit 2
# De acceptatiehook geeft de sleutels via de omgeving; anders komen ze uit de worktree-.env.
worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
claude_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$worktree_env" 2>/dev/null | tail -n 1)}
[ -n "$eodhd_key" ] && [ -n "$claude_token" ] || {
    echo "EODHD_API_KEY of CLAUDE_CODE_OAUTH_TOKEN ontbreekt (omgeving of worktree-.env)." >&2
    exit 2
}
verify_name=verify-valuta-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
CLAUDE_CODE_OAUTH_TOKEN=$claude_token
AIMM_AI_PROVIDER=claude
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER

proef() { dc exec -T api python -c "$(cat "$root/scripts/valuta-proef.py")" "$@"; }

source_commit start
begin "Lege database en API met EODHD en Claude"
live_project
if [ "$mode" = keep ]; then
    must dc build db api web
else
    must dc build db api
fi
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Shell (XAMS, EUR) met EODHD-identifier en voorgeselecteerde rapportage-identiteit"
must proef aanmaken
expect "RAPPORTAGE-IDENTITEIT esef "
security_id=$(tail -n 1 "$out")

begin "Alle bedrijfsdata importeren: EODHD en ESEF"
for dataset in eod div splits fundamentals; do
    must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset "$dataset"
done
must dc run --rm -T api aimm import esef "$security_id"

begin "Marktgegevens met wisselkoers EUR → USD"
must proef markt "$security_id"
expect "MARKTGEGEVENS "

begin "Bevestiging, snapshot op vandaag, rekenvaluta en P0 met de EODHD-wisselkoers"
must proef controle "$security_id"
expect "VALUTA GETOETST"

if [ "$mode" = keep ]; then
    begin "Leverancierstoegang sluiten; API en web voor de eigenaar"
    unset EODHD_API_KEY
    CLAUDE_CODE_OAUTH_TOKEN=
    AIMM_AI_PROVIDER=
    export CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER
    must dc up -d --wait --no-deps --force-recreate api web
    say "SHELL: $origin/aandelen/$security_id#bevestiging"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD"
