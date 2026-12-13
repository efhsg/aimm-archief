#!/bin/sh
# Bugfix dataset-voor-elk-aandeel: Novo Nordisk ingericht op de tweede notering 0QIU.IL, via de
# stappen van de ketenproef (scripts/proefset-proef.py: aanmaken uit /securities/search,
# rapportage-identiteit, EODHD, SEC en ESEF importeren, Rapportages zoeken en cijfers lezen,
# Bevestiging en snapshot), met EODHD op abonnement en Claude. Daarna toetst de proef dat de
# fundamentals van de hoofdnotering NOVO-B.CO komen, dat Bevestiging voor 2025 de vier begrippen
# niet als ontbrekend meldt, dat er minstens vijf afgesloten boekjaren zijn en dat het snapshot
# alle verplichte begrippen heeft.
# Gebruik: sh scripts/verify-dataset-voor-elk-aandeel-live.sh [--acceptatie]
set -eu
naam=verify-dataset-voor-elk-aandeel-live
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo "Gebruik: sh scripts/$naam.sh [--acceptatie]" >&2; exit 2 ;;
esac
worktree_env=$(dirname "$0")/../.env
uit_env() { sed -n "s/^$1=//p" "$worktree_env" 2>/dev/null | tail -n 1; }
eodhd_key=${EODHD_API_KEY:-$(uit_env EODHD_API_KEY)}
claude_token=${CLAUDE_CODE_OAUTH_TOKEN:-$(uit_env CLAUDE_CODE_OAUTH_TOKEN)}
# Het contactadres van de webbron; het komt nooit in het log.
contact=${AIMM_CONTACT:-$(uit_env AIMM_CONTACT)}
[ -n "$eodhd_key" ] || { echo 'EODHD_API_KEY ontbreekt (omgeving of worktree-.env).' >&2; exit 2; }
[ -n "$claude_token" ] || { echo 'CLAUDE_CODE_OAUTH_TOKEN ontbreekt (omgeving of worktree-.env).' >&2; exit 2; }
case $contact in
    '' | '""' | "''") echo 'AIMM_CONTACT ontbreekt (omgeving of worktree-.env).' >&2; exit 2 ;;
esac

verify_name=$naam
# shellcheck source=scripts/verify-live-lib.sh
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
CLAUDE_CODE_OAUTH_TOKEN=$claude_token
AIMM_AI_PROVIDER=claude
AIMM_CONTACT=$contact
export EODHD_API_KEY CLAUDE_CODE_OAUTH_TOKEN AIMM_AI_PROVIDER AIMM_CONTACT
datum=$(date -u +%F)

# Met --acceptatie bewaart de proef haar log zelf op het acceptatiepad, zoals de ketenproef:
# na het opruimen, ook bij een afwijking, en zonder sleutels, token, API-sleutel of contactadres.
acceptatie_log=$root/artifacts/acceptatie/$naam.log
bewaar_acceptatielog() {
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

# De controles na de stappen van de ketenproef; draait na proefset-proef.py zonder haar main().
controle='
import datetime

VIER = ("afschrijvingen_amortisatie", "aandelengebaseerde_beloning", "leasebetalingen",
        "bruto_schuld_totaal")
a = Aandeel("Novo Nordisk", "0QIU.IL", "U8 (tweede notering)")
try:
    for stap in (aanmaken, identiteit, importeren, rapportages, bevestiging):
        stap(a)
    snapshot(a, sys.argv[1])
except Stop as stop:
    raise SystemExit(f"AFWIJKING in {stop.stap}: {stop.melding}") from None

datasets = call("GET", a.pad("/company-data"))["datasets"]
(fundamentals,) = [d for d in datasets if d["dataset"] == "fundamentals"]
code = (fundamentals["last_success"] or {}).get("provider_code")
assert code == "NOVO-B.CO", f"fundamentals van {code}, verwacht NOVO-B.CO"
log(f"OK fundamentals-import legt {code} vast (gekozen notering {a.code})")

bevestiging_ = call("GET", a.pad("/confirmation"))
assert bevestiging_.get("primary_listing") == "NOVO-B.CO", bevestiging_.get("primary_listing")
vandaag = datetime.date.fromisoformat(sys.argv[1])
jaren = [p for p in bevestiging_["calendar"]
         if p["kind"] == "boekjaar" and datetime.date.fromisoformat(p["end"]) < vandaag]
assert len(jaren) >= 5, f"{len(jaren)} afgesloten boekjaren, nodig 5"
assert not bevestiging_["gaps"], bevestiging_["gaps"]
log(f"OK {len(jaren)} afgesloten boekjaren: {", ".join(p["label"] for p in jaren)}")
for begrip in VIER:
    rijen = [r for r in bevestiging_["rows"] if r["concept"] == begrip and r["required"]
             and (r.get("period_label") == "2025" or (r.get("on_date") or "").startswith("2025-"))]
    assert rijen, f"{begrip}: geen verplichte regel voor 2025"
    for r in rijen:
        assert r["status"] != "ontbrekend" and r["usable"], (begrip, r["status"], r.get("attention"))
    bronnen = sorted({v["source"] for r in rijen for v in r["values"]})
    log(f"OK Bevestiging 2025 {begrip}: {rijen[0]["status"]} ({", ".join(bronnen) or "afgeleid"})")

ontbreekt = [b for b, (_, status, _, reden, beschikbaar) in dekking(a).items() if not beschikbaar]
assert a.snapshot["model_scope_reason"] is None, a.snapshot["model_scope_reason"]
assert not ontbreekt, f"snapshot mist verplichte begrippen: {ontbreekt}"
log(f"OK snapshot {a.snapshot["id"]} heeft alle verplichte begrippen")
print("DATASET VOOR ELK AANDEEL GESLAAGD", flush=True)
'

source_commit start
begin "Database en API met EODHD, Claude en het contactadres"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Novo Nordisk op 0QIU.IL: inrichten, importeren, jaarverslag lezen, Bevestiging en snapshot"
must dc exec -T api python -c "$(sed '$d' "$root/scripts/proefset-proef.py")
$controle" "$datum"
expect "DATASET VOOR ELK AANDEEL GESLAAGD"
security_id=$(sed -n 's/^DOSSIER 0QIU\.IL \([0-9a-f-]\{36\}\)$/\1/p' "$out")

if [ -n "$acceptatie" ]; then
    begin "Web voor de eigenaar"
    must dc up -d --wait --no-deps web
    say "Dossier: $origin/aandelen/$security_id#bevestiging"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: Novo Nordisk op 0QIU.IL heeft de fundamentals van NOVO-B.CO en een volledig snapshot"
