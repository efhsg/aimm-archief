#!/bin/sh
# Webproef F2.1 zoeken in een eigen wegwerpproject, nooit aimm-dev of de echte leverancier.
# Gebruikt scripts/verify-lib.sh ongewijzigd (verify-scripts zijn beschermd; dit is bewijs
# bij de feature, geen nieuwe projectcontrole). Vanuit de worktree-root, met een schone,
# gecommitte werkboom:
#   sh -c '. .ai/features/.archive/f2-1-zoeken/implementation/web-proof.sh' scripts/web-proof
# ($0 = scripts/web-proof, zodat verify-lib.sh de repository-root vindt.)
# Log: artifacts/web-proof-f2.1-zoeken-<UTC>.log
set -u
verify_name=web-proof-f2.1-zoeken
. "$(dirname "$0")/verify-lib.sh"
here=$root/.ai/features/.archive/f2-1-zoeken/implementation

# Synthetische sleutel voor de nepleverancier; alleen via de omgeving, nooit in het log.
fake_key=synthetisch-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
FAKE_EODHD_KEY=$fake_key
FAKE_EODHD_SCRIPT=$(cat "$root/scripts/eodhd-fake.mjs")
export FAKE_EODHD_KEY FAKE_EODHD_SCRIPT

db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }
sql_is() { db_sql "$1"; [ "$(tr -d '\r' <"$out")" = "$2" ] || fail "verwacht '$2' voor: $1"; }

# EODHD-regels in de containerconfiguratie van een dienst (zoals verify-f2.6.sh telt), en of
# EODHD_API_KEY een waarde heeft; nooit de waarde zelf.
key_vars() {
    docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$(container "$1")" |
        awk '/^EODHD_/ { n++ } /^EODHD_API_KEY=./ { k++ } END { printf "%d regels, sleutel %s", n, (k ? "ja" : "nee") }'
}

browser() {
    say "\$ dc run --rm -T --no-deps -e FAKE_URL -e FAKE_EODHD_KEY e2e node --input-type=module - $1 < search-web.mjs"
    { dc run --rm -T --no-deps -e FAKE_URL -e FAKE_EODHD_KEY e2e node --input-type=module - "$1" \
        <"$here/search-web.mjs" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    [ "$rc" -eq 0 ] || fail "webproef $1 exit $rc"
    expect "F2.1 ZOEKEN WEB $1 GESLAAGD"
}

source_commit start

begin "Wegwerpproject, images, migratie en nepleverancier"
create_project
fake_container="$project-eodhd"
FAKE_URL="http://$fake_container:8080"
export FAKE_URL
must dc --profile tools build db api web e2e backup
must dc up -d --wait db
must dc run --rm -T migrate
# cleanup in verify-lib.sh ruimt deze `run -d`-container op via het projectlabel.
must dc run -d --no-deps --name "$fake_container" -e FAKE_EODHD_KEY -e FAKE_EODHD_SCRIPT e2e \
    sh -c 'exec node --input-type=module -e "$FAKE_EODHD_SCRIPT"'
deadline=$(($(date +%s) + 30))
until docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then(() => process.exit(0), () => process.exit(1))" 2>/dev/null; do
    [ "$(date +%s)" -lt "$deadline" ] || fail "nepleverancier start niet"
    sleep 1
done

begin "1. Sleutel in api, niet in web, db of backup"
EODHD_API_KEY=$fake_key
EODHD_BASE_URL="$FAKE_URL/api"
export EODHD_API_KEY EODHD_BASE_URL
must dc up -d --wait api web backup
for service in api web db backup; do
    found=$(key_vars "$service")
    say "EODHD in de omgeving van $service: $found"
    case $service in
        api) [ "$found" = "2 regels, sleutel ja" ] || fail "api hoort sleutel en basis-URL te hebben" ;;
        *) [ "$found" = "0 regels, sleutel nee" ] || fail "$service mag geen EODHD-variabele hebben" ;;
    esac
done
# De sleutelwaarde gaat via de omgeving (`-e NAAM` zonder waarde), niet via de opdrachtregel.
must docker exec -e FAKE_EODHD_KEY "$(container web)" sh -c 'grep -rlF -e EODHD_API_KEY -e "$FAKE_EODHD_KEY" /app/.next /app/public 2>/dev/null | head -n 5; true'
[ ! -s "$out" ] || fail "de sleutel of zijn naam staat in de webbuild"
say "Webbuild zonder sleutel of variabelenaam"

begin "2. Zoeken, kiezen, aanmaken en lezen via de web-ingang"
browser key
sql_is "SELECT (SELECT count(*) FROM securities.securities) || ' ' || (SELECT count(*) FROM evidence.imports) || ' ' || (SELECT count(*) FROM evidence.deliveries) || ' ' || (SELECT count(*) FROM evidence.documents)" "1 0 0 1"
say "Eén aandeel (alleen na bevestigen), geen import of levering, één document"

begin "3. Zonder sleutel: melding in het zoekvak, handmatig aanmaken werkt"
unset EODHD_API_KEY EODHD_BASE_URL
must dc up -d --wait api
found=$(key_vars api)
say "EODHD in de omgeving van api: $found"
[ "$found" = "0 regels, sleutel nee" ] || fail "api zonder sleutel hoort geen EODHD-variabele te hebben"
browser nokey
sql_is "SELECT count(*) FROM securities.securities" 2

begin "Sleutel nergens in logs"
dc logs --no-color api web backup db >"$out" 2>&1
docker logs "$fake_container" >>"$out" 2>&1
grep -qF -- "$fake_key" "$out" && fail "de sleutel staat in een containerlog"
grep -qF -- "$fake_key" "$log" && fail "de sleutel staat in het proeflog"
grep -E 'GET /api/v1/securities/search ' "$out" | sed 's/^.*\] //' | sort | uniq -c | stamp
say "Geen sleutel in de logs van api, web, backup, db en de nepleverancier"

source_commit end
say 'F2.1 ZOEKEN WEBPROEF GESLAAGD'
