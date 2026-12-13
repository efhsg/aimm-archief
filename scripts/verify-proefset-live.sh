#!/bin/sh
# Ketenproef over de proefset (spec ketenproef-proefset): per aandeel uit scripts/proefset.tsv de
# route van de UI via de API, met EODHD op abonnement, ESEF of SEC, Rapportages zoeken, de eerste
# analyse door Claude en het rapport. Een weigering, fout of tijdsoverschrijding beëindigt alleen
# dat aandeel (scripts/proefset-proef.py). Daarna staat het verslag in
# artifacts/proefset/<datum>/dekking.md. Exit 0 zodra elk aandeel een eindstand heeft.
# Gebruik: sh scripts/verify-proefset-live.sh [--alleen CODE,…] [--acceptatie]
# --alleen beperkt de set tot deze EODHD-codes; een code buiten proefset.tsv draait mee onder
# haar code. PROEFSET_PARALLEL (standaard 4): aandelen naast elkaar; imports wachten op elkaars
# importslot, zoals de UI.
set -eu
gebruik='Gebruik: sh scripts/verify-proefset-live.sh [--alleen CODE,…] [--acceptatie]'
acceptatie=
alleen=
while [ $# -gt 0 ]; do
    case $1 in
        --alleen) [ $# -ge 2 ] || { echo "$gebruik" >&2; exit 2; }; alleen=$2; shift 2 ;;
        --alleen=*) alleen=${1#--alleen=}; shift ;;
        --acceptatie) acceptatie=1; shift ;;
        *) echo "$gebruik" >&2; exit 2 ;;
    esac
done
case $alleen in
    *[!A-Za-z0-9.,_-]*) echo "--alleen: alleen EODHD-codes, gescheiden door komma's" >&2; exit 2 ;;
esac
parallel=${PROEFSET_PARALLEL:-4}
case $parallel in
    '' | *[!0-9]* | 0) echo 'PROEFSET_PARALLEL: een geheel getal vanaf 1' >&2; exit 2 ;;
esac
worktree_env=$(dirname "$0")/../.env
uit_env() { sed -n "s/^$1=//p" "$worktree_env" 2>/dev/null | tail -n 1; }
eodhd_key=${EODHD_API_KEY:-$(uit_env EODHD_API_KEY)}
claude_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(uit_env CLAUDE_CODE_OAUTH_TOKEN)}
# Het contactadres van de webbron (SEC EDGAR vraagt erom); het komt nooit in het log.
contact=${AIMM_CONTACT:-$(uit_env AIMM_CONTACT)}
[ -n "$eodhd_key" ] || { echo 'EODHD_API_KEY ontbreekt (omgeving of worktree-.env).' >&2; exit 2; }
[ -n "$claude_token" ] || { echo 'CLAUDE_CODE_OAUTH_TOKEN ontbreekt (omgeving of worktree-.env).' >&2; exit 2; }
case $contact in
    '' | '""' | "''") echo 'AIMM_CONTACT ontbreekt (omgeving of worktree-.env).' >&2; exit 2 ;;
esac

verify_name=verify-proefset-live
# shellcheck source=scripts/verify-live-lib.sh
. "$(dirname "$0")/verify-live-lib.sh"
# Na verify-lib.sh, dat de leverancierssleutel uit de omgeving haalt; Compose geeft de shell
# voorrang boven het env-bestand.
EODHD_API_KEY=$eodhd_key
CLAUDE_CODE_OAUTH_TOKEN=$claude_token
AIMM_AI_PROVIDER=claude
AIMM_CONTACT=$contact
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER AIMM_CONTACT
datum=$(date -u +%F)

# Met --acceptatie bewaart de proef haar log zelf op het acceptatiepad: de acceptatiestap draait
# haar buiten de opstart-hook. Na het opruimen, ook bij een afwijking, en zonder sleutels, token,
# API-sleutel of contactadres (say en stamp verbergen de eerste twee al).
acceptatie_log=$root/artifacts/acceptatie/verify-proefset-live.log
bewaar_acceptatielog() {
    # cleanup leest de exitstatus van de proef uit $?; onder set -e zou haar exit ≠ 0 dit trap
    # hier beëindigen.
    status=$?
    (set +e; (exit "$status"); cleanup) || status=$?
    mkdir -p "$(dirname "$acceptatie_log")"
    G1=$eodhd_key G2=$claude_token G3=${AIMM_KEY:-} G4=$contact awk '
    {
        line = $0
        for (i = 1; i <= 4; i++) {
            v = ENVIRON["G" i]
            if (v == "") continue
            out = ""
            while ((p = index(line, v)) > 0) {
                out = out substr(line, 1, p - 1) "***"
                line = substr(line, p + length(v))
            }
            line = out line
        }
        print line
    }' "$log" >"$acceptatie_log.tmp" && mv "$acceptatie_log.tmp" "$acceptatie_log"
    echo "Acceptatielog: ${acceptatie_log#"$root"/}"
    exit "$status"
}
[ -z "$acceptatie" ] || trap bewaar_acceptatielog EXIT
verslag_map=$root/artifacts/proefset/$datum

source_commit start
begin "Database en API met EODHD, Claude en het SEC-contactadres"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
must dc exec -T api python -c '
import os
from aimm.application.config import load_ai_settings
ai = load_ai_settings()
assert ai.provider == "claude" and ai.claude_token, "geen Claude-login in de API"
assert os.environ.get("EODHD_API_KEY"), "geen EODHD-sleutel in de API"
assert os.environ.get("AIMM_CONTACT"), "geen SEC-contactadres in de API"
print("API MET EODHD, CLAUDE EN CONTACTADRES")
'
expect "API MET EODHD, CLAUDE EN CONTACTADRES"

begin "Proefset doorlopen${alleen:+ ($alleen)}, $parallel naast elkaar"
must dc exec -T api python -c "$(cat "$root/scripts/proefset-proef.py")" \
    "$(cat "$root/scripts/proefset.tsv")" "$alleen" "$datum" "$source_sha" "$parallel"
expect "PROEFSET KLAAR"
dossiers=$(sed -n 's/^DOSSIER \([^ ]*\) \([0-9a-f-]*\)$/\1 \2/p' "$out")

begin "Verslag schrijven"
mkdir -p "$verslag_map"
sed -n 's/^DEKKING //p' "$out" >"$verslag_map/dekking.md"
grep -q '^## Oorzaken' "$verslag_map/dekking.md" || fail "dekking.md zonder oorzaken"
for geheim in "$eodhd_key" "$claude_token" "$contact" "$(env_value AIMM_API_KEY)"; do
    [ -z "$geheim" ] || ! grep -qF -e "$geheim" "$verslag_map/dekking.md" ||
        { rm -f "$verslag_map/dekking.md"; fail_without_logs "dekking.md bevat een geheim; verwijderd"; }
done
say "VERSLAG: ${verslag_map#"$root"/}/dekking.md"
sed -n '/^## Per aandeel/,/^## Dekking/p' "$verslag_map/dekking.md" | stamp

if [ -n "$acceptatie" ]; then
    begin "Web voor de eigenaar"
    must dc up -d --wait --no-deps web
    printf '%s\n' "$dossiers" | while read -r code id; do
        [ -z "$id" ] || say "$code: $origin/aandelen/$id"
    done
    say "Open ${verslag_map#"$root"/}/dekking.md: per aandeel de eindstand, de dekking per analysedoel en de oorzaken op gewicht."
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: elk aandeel van de proefset heeft een eindstand; verslag ${verslag_map#"$root"/}/dekking.md"
