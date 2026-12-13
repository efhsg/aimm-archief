#!/bin/sh
# Acceptatiehook van PromptManager-loops (.promptmanager/acceptance-start.sh) in een
# wegwerpclone met een tijdelijke worktree onder artifacts/. Een nagebootste `docker`
# vooraan in PATH legt elke aanroep vast; er draait geen echte container en deze
# werkboom, zijn .env en aimm-dev blijven onaangeraakt. Een proefscript
# scripts/verify-proef-live.sh (alleen in de clone) laadt de echte verify-live-lib.sh,
# legt zijn argumenten en omgeving vast en gedraagt zich volgens een stuurbestand.
# Toetst: één aanroep met losse argumenten en alleen EODHD_API_KEY en
# CLAUDE_CODE_OAUTH_TOKEN erbij (feature en bugfix), herstart leegt de omgeving, de seed
# zonder commando of taakpad, alleen het exacte commando draait (andere tekst telt niet),
# een ontbrekend script weigert vóór de eerste Docker-actie, falen en
# geen geheimen in uitvoer, logs of de .out van run (ook niet tijdens de aanroep), en
# de weigeringen van live_project vóór elke Compose-actie; een nieuwe omgeving start.
# De hook start de proef op de achtergrond en eindigt meteen; het log eindigt met PROEF
# EINDE, na een afgekeurde proef pas na migrate en een herstart van api en web, en een
# tweede aanroep stopt de lopende proef.
# De geheimen zijn synthetisch.
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-acceptance-start.sh' >&2; exit 2; }
verify_name=verify-acceptance-start
. "$(dirname "$0")/verify-lib.sh"

name=$project-a
base="$root/artifacts/.$verify_name-$started"
clone="$base/clone"
tree="$base/worktree"
fakebin="$base/bin"
state="$base/state"
ctl="$base/ctl"
hook_log=artifacts/acceptatie/verify-proef-live.log
url="ACCEPTANCE_URL=http://$name.localhost:8999"
fake_key=synthetisch-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
fake_token=synthetisch-token-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
fake_api=synthetisch-api-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
fake_contact=synthetisch-contact-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')@example.org

# Draait de hook in map $dir met naam $hook_name; argumenten: extra omgeving (VAR=waarde).
dir=$tree
hook_name=$name
hook() {
    : >"$state/calls"
    rm -f "$ctl/calls" "$ctl/env" "$ctl/args" "$ctl/run.out"
    say "\$ (cd ${dir#"$base"/} && env -i PATH HOME DOCKER_HOST $* sh .promptmanager/acceptance-start.sh $hook_name)"
    t0=$(date +%s)
    { (cd "$dir" && env -i PATH="$fakebin:$PATH" HOME="$HOME" DOCKER_HOST=unix:///nagebootst "$@" \
        sh .promptmanager/acceptance-start.sh "$hook_name" 9>&-) 2>&1; echo $? >"$rc_file"; } </dev/null | tee "$out" | stamp
    rc=$(cat "$rc_file")
    elapsed=$(($(date +%s) - t0))
    say "  exit $rc na $elapsed s"
    [ "$elapsed" -lt 60 ] || fail "de hook eindigde pas na $elapsed s"
    # Het proefscript maakt per seconde één eigen log.
    sleep 1
}

# Wacht hooguit 60 s op de regel PROEF EINDE van de achtergrondproef.
wait_end() {
    i=0
    until grep -q '^PROEF EINDE exit ' "$tree/$hook_log" 2>/dev/null; do
        [ "$i" -lt 60 ] || fail "geen PROEF EINDE in $hook_log na 60 s"
        sleep 1
        i=$((i + 1))
    done
    say "  $(tail -n 1 "$tree/$hook_log")"
}
# Na PROEF EINDE: één proef in het log, met exit $1 als laatste regel.
expect_end() {
    wait_end
    [ "$(grep -c '^PROEF LOOPT sinds ' "$tree/$hook_log")" -eq 1 ] && [ "$(grep -c '^PROEF EINDE ' "$tree/$hook_log")" -eq 1 ] ||
        fail "$hook_log heeft niet precies één PROEF LOOPT en één PROEF EINDE"
    [ "$(tail -n 1 "$tree/$hook_log")" = "PROEF EINDE exit $1" ] || fail "laatste logregel is niet PROEF EINDE exit $1"
}
expect_log() { grep -qF -- "$1" "$tree/$hook_log" || fail "$hook_log mist: $1"; }

feature() {
    task=$1
    shift
    hook PROMPTMANAGER_TASK_PATH=.ai/features/"$task" "$@"
}

expect_rc() { [ "$rc" -eq "$1" ] || fail "verwacht exit $1, kreeg $rc"; }
expect_url() { [ "$(tail -n 1 "$out")" = "$url" ] || fail "laatste regel is niet $url"; }
expect_no_url() { expect_not ACCEPTANCE_URL; }
calls() { if [ -f "$ctl/calls" ]; then wc -l <"$ctl/calls" | tr -d ' '; else echo 0; fi; }
expect_calls() { [ "$(calls)" -eq "$1" ] || fail "verwacht $1 aanroep(en) van het proefscript, kreeg $(calls)"; }
expect_no_docker() { [ ! -s "$state/calls" ] || fail "Docker aangeroepen vóór de weigering: $(head -n 1 "$state/calls")"; }
expect_no_compose() { if grep -q '^compose ' "$state/calls"; then fail "Compose aangeroepen vóór de weigering: $(grep -m 1 '^compose ' "$state/calls")"; fi; }
expect_log_ref() { expect "log: $hook_log"; }
mode() { echo "$1" >"$ctl/mode"; }

# Argumenten precies `--acceptatie` en de omgeving van de hook plus alleen de twee
# geheimen uit de .env; vergelijkt zonder waarden te tonen. $1: het taakpad.
expect_call() {
    expect_calls 1
    printf '1\n--acceptatie\n' | cmp -s - "$ctl/args" || fail "argumenten van het proefscript: $(tr '\n' ' ' <"$ctl/args")"
    {
        echo "CLAUDE_CODE_OAUTH_TOKEN=$fake_token"
        echo "DOCKER_HOST=unix:///nagebootst"
        echo "EODHD_API_KEY=$fake_key"
        echo "HOME=$HOME"
        echo "PATH=$fakebin:$PATH"
        echo "PROMPTMANAGER_TASK_PATH=$1"
    } | sort >"$ctl/expected"
    grep -vE '^(PWD|OLDPWD|SHLVL|_)=' "$ctl/env" | sort >"$ctl/actual"
    cmp -s "$ctl/expected" "$ctl/actual" ||
        fail "omgeving van het proefscript wijkt af; namen: $(sed 's/=.*//' "$ctl/actual" | tr '\n' ' ')"
    say "  één aanroep met --acceptatie; omgeving: hook plus EODHD_API_KEY en CLAUDE_CODE_OAUTH_TOKEN"
}

expect_success() {
    expect_rc 0
    expect_url
    expect_end 0
    [ "$(grep -c ACCEPTATIEOMGEVING "$tree/$hook_log")" -eq 1 ] || fail "$hook_log heeft niet precies één regel ACCEPTATIEOMGEVING"
}

expect_no_secrets() {
    for secret in "$fake_key" "$fake_token" "$fake_contact"; do
        for file in "$out" "$tree/$hook_log" "$tree"/artifacts/verify-proef-live-*.log; do
            if [ -f "$file" ] && grep -qF -- "$secret" "$file"; then fail "geheim in ${file#"$base"/}"; fi
        done
    done
    say "  geen geheimen in hookuitvoer, $hook_log en de logs van het proefscript"
}

worktree_env() {
    {
        echo "COMPOSE_PROJECT_NAME=$1"
        echo "AIMM_HOSTNAME=$1.localhost"
        echo "AIMM_WEB_PORT=8999"
        echo "AIMM_API_KEY=$fake_api"
        echo "AIMM_CONTACT=$fake_contact"
        echo "EODHD_API_KEY=$fake_key"
        echo 'EODHD_API_KEY='
        echo "CLAUDE_CODE_OAUTH_TOKEN=$fake_token"
    } >"$tree/.env"
}

spec_with() {
    mkdir -p "$clone/.ai/features/$1"
    printf '# Proef\n\n## Resultaat\n\n`sh scripts/verify-proef-live.sh --acceptatie`\n\n## Acceptatietest eigenaar\n\n%s\nErwin kijkt.\n\n## Buiten deze opdracht\n\n`sh scripts/verify-proef-live.sh --acceptatie`\n' "$2" >"$clone/.ai/features/$1/spec.md"
}

source_commit start

begin "Wegwerpclone met proefscript en opdrachten, worktree op branch variant-liquiditeit"
scratch=$base
mkdir -p "$base" "$fakebin" "$state/volume" "$ctl" || fail "kan $base niet aanmaken"
must git clone --quiet --no-checkout "$root" "$clone"
must git -C "$clone" checkout --quiet --detach "$source_sha"
cat >"$fakebin/docker" <<FAKE
#!/bin/sh
printf '%s\n' "\$*" >>"$state/calls"
case "\$*" in
    "compose up -d --wait --wait-timeout 60 --no-recreate api web") [ ! -f "$state/up_fail" ] || exit 1 ;;
    "compose build db api web") echo "Compose-build (nagebootst)" ;;
    "compose up -d --wait db") : >"$state/running" ;;
    "compose run --rm api aimm seed") echo "Seed gereed (nagebootst)" ;;
    "ps -aq --filter label=com.docker.compose.project="*) [ ! -f "$state/running" ] || echo nagebootst1 ;;
    "inspect -f "*) cat "$state/working_dir" ;;
    *" down --volumes"*) rm -rf "$state/volume" && mkdir "$state/volume" ;;
esac
FAKE
chmod +x "$fakebin/docker" || fail "kan $fakebin/docker niet uitvoerbaar maken"
[ "$(PATH="$fakebin:$PATH" command -v docker)" = "$fakebin/docker" ] || fail "de nagebootste docker staat niet vooraan in PATH"
cat >"$clone/scripts/verify-proef-live.sh" <<STUB
#!/bin/sh
# Proefscript van verify-acceptance-start.sh; alleen in de wegwerpclone.
set -eu
env >"$ctl/env"
printf '%s\n' "\$#" "\$@" >"$ctl/args"
echo aanroep >>"$ctl/calls"
key=\${EODHD_API_KEY:-}
token=\${CLAUDE_CODE_OAUTH_TOKEN:-}
acceptatie=
[ "\$*" = --acceptatie ] || exit 2
acceptatie=1
verify_name=verify-proef-live
. "\$(dirname "\$0")/verify-live-lib.sh"
source_commit start
begin "Proef"
case \$(cat "$ctl/mode") in
    reserve | reserve-zonder-uitvoer)
        # Alleen deze proef bootst de Docker-aanroepen van create_project na.
        docker() {
            case "\$*" in
                "create --name aimm-verify-poort-"*)
                    printf 'Docker-reservering geweigerd: %s %s\\n' "\$key" "\$token" >&2
                    echo 'daemon niet bereikbaar' >&2
                    return 1
                    ;;
                "compose "*)
                    i=0
                    while [ "\$i" -lt 15 ]; do echo containerdiagnostiek; i=\$((i + 1)); done
                    ;;
            esac
            return 0
        }
        remove_project() {
            cp "\$out" "$ctl/run.out"
            say "OPRUIMEN ONVOLLEDIG; resten van \$1:"
            say "\$1-claim"
            return 1
        }
        if [ "\$(cat "$ctl/mode")" = reserve ]; then
            run printf '%s\\n' 'oude stapuitvoer'
        else
            rm -f "\$out"
        fi
        create_project
        ;;
    *) live_project ;;
esac
case \$(cat "$ctl/mode") in
    ok) keep_project ;;
    fail)
        # Diagnostiek via run; de aanroep kopieert \$out terwijl run nog loopt.
        run sh -c 'printf "diagnose via run: %s %s\\n" "\$1" "\$2"; sleep 1; cp "\$3" "\$4"' _ "\$key" "\$token" "\$out" "$ctl/run.out"
        say "diagnose: EODHD_API_KEY=\$key CLAUDE_CODE_OAUTH_TOKEN=\$token"
        echo "diagnose op stderr: \$key \$token \$(sed -n 's/^AIMM_CONTACT=//p' .env)" >&2
        fail "nagebootste fout"
        ;;
    noline) say "klaar zonder succesregel" ;;
    sleep)
        say "slaapt \$(cat "$ctl/sleep") s als \$(cat "$ctl/naam") proef"
        sleep "\$(cat "$ctl/sleep")"
        keep_project
        ;;
esac
STUB
rule='`sh scripts/verify-proef-live.sh --acceptatie`'
spec_with proef "$rule"
spec_with toelichting "$rule toelichting; met puntkomma && pijp |"
spec_with zonder-regel 'Erwin opent de seed.'
spec_with twee-regels "$rule
$rule"
spec_with onbekend-script '`sh scripts/verify-bestaat-niet-live.sh --acceptatie`'
spec_with keep '`sh scripts/verify-proef-live.sh --keep`'
spec_with keep-zonder-live '`sh scripts/verify-proef.sh --keep`'
spec_with extra-argument '`sh scripts/verify-proef-live.sh --acceptatie --keep`'
spec_with puntkomma '`sh scripts/verify-proef-live.sh --acceptatie; true`'
spec_with en '`sh scripts/verify-proef-live.sh --acceptatie && true`'
spec_with pijp '`sh scripts/verify-proef-live.sh --acceptatie | cat`'
spec_with bash '`bash scripts/verify-proef-live.sh --acceptatie`'
spec_with pijp-zonder-live '`sh scripts/verify-proef.sh | cat`'
# Run 222: een opsomming loopt door op een regel die met een verify-script in proza begint.
spec_with proza "- De bestaande toets in
  \`scripts/verify-proef-live.sh\` (regel 12) slaagt ongewijzigd.

$rule"
mkdir -p "$clone/.ai/bugfix/proef-bugfix"
printf '# Bugfix\n\n## Acceptatie\n\n%s met toelichting.\n\n## Reparatie\n\nNiets.\n' "$rule" >"$clone/.ai/bugfix/proef-bugfix/report.md"
mkdir -p "$clone/.ai/bugfix/keep-bugfix"
printf '# Bugfix\n\n## Acceptatie\n\n%s\n\n## Reparatie\n\nNiets.\n' '`sh scripts/verify-proef.sh --keep`' >"$clone/.ai/bugfix/keep-bugfix/report.md"
mkdir -p "$clone/.ai/bugfix/pijp-bugfix"
printf '# Bugfix\n\n## Acceptatie\n\n%s\n\n## Reparatie\n\nNiets.\n' '`sh scripts/verify-proef.sh | cat`' >"$clone/.ai/bugfix/pijp-bugfix/report.md"
must git -C "$clone" add -A
must git -C "$clone" -c user.name=verify -c user.email=verify@localhost commit --quiet -m proef
must git -C "$clone" worktree add --quiet -b delivery/run-1-variant-liquiditeit "$tree" HEAD
worktree_env "$name"
printf '%s' "$tree" >"$state/working_dir"

begin "Zonder taakpad op branch variant-liquiditeit: standaardseed"
hook
expect_rc 0
expect_url
grep -qx 'compose run --rm api aimm seed' "$state/calls" || fail "geen aimm seed"
expect_calls 0
cp "$out" "$base/seed-variant.out"
must git -C "$tree" switch --quiet -c delivery/run-1-iets-anders
hook
expect_rc 0
cmp -s "$out" "$base/seed-variant.out" || fail "uitvoer wijkt af van die op branch variant-liquiditeit"
say "  zelfde uitvoer en exit op een andere branch"

begin "Feature zonder voorbereidingsregel: standaardseed"
feature zonder-regel
expect_rc 0
cmp -s "$out" "$base/seed-variant.out" || fail "uitvoer wijkt af van het standaardpad"
expect_calls 0

begin "Feature met regel, nieuwe omgeving zonder containers: één aanroep, succes"
rm -f "$state/running"
mode ok
feature proef
expect_success
expect_call .ai/features/proef
if grep -qx 'compose run --rm api aimm seed' "$state/calls"; then fail "seed naast de voorbereiding"; fi
expect_no_secrets

begin "Herstart: een vooraf geplaatst gegeven verdwijnt, de eigenaarstest slaagt opnieuw"
echo proef >"$state/volume/herkenbaar"
feature proef
expect_success
[ ! -e "$state/volume/herkenbaar" ] || fail "het herkenbare gegeven staat er nog"
say "  herkenbaar gegeven verdwenen"

begin "Bugfix met regel in Acceptatie: één aanroep, succes"
hook PROMPTMANAGER_TASK_PATH=.ai/bugfix/proef-bugfix
expect_success
expect_call .ai/bugfix/proef-bugfix

begin "Regel met toelichting die ; bevat: aanvaard"
feature toelichting
expect_success
expect_calls 1

# Alleen het exacte commando draait, met alleen --acceptatie; andere tekst telt niet.
for case in twee-regels extra-argument puntkomma en pijp proza; do
    begin "Exact commando, rest genegeerd: $case"
    feature "$case"
    expect_success
    expect_call .ai/features/"$case"
done

for case in keep keep-zonder-live bash pijp-zonder-live bugfix/keep-bugfix bugfix/pijp-bugfix; do
    begin "Zonder exact commando: standaardseed ($case)"
    case $case in
        bugfix/*) hook PROMPTMANAGER_TASK_PATH=.ai/"$case" ;;
        *) feature "$case" ;;
    esac
    expect_rc 0
    expect_url
    grep -qx 'compose run --rm api aimm seed' "$state/calls" || fail "geen aimm seed"
    expect_calls 0
done

begin "Weigering vóór Docker: onbekend-script"
feature onbekend-script
expect_rc 1
expect Geweigerd
expect_no_url
expect_no_docker
expect_calls 0

begin "Scriptfalen met diagnostiek: migrate en herstart vóór PROEF EINDE exit 1, geen geheimen"
mode fail
feature proef
expect_rc 0
expect_log_ref
expect_url
expect_end 1
expect_log 'AFWIJKING in stap '
expect_log 'nagebootste fout'
[ "$(tail -n 2 "$state/calls" | tr '\n' ';')" = 'compose run --rm migrate;compose up -d --wait --wait-timeout 60 --no-recreate api web;' ] ||
    fail "geen migratie en herstart van api en web na de afgekeurde proef"
[ "$(tail -n 3 "$tree/$hook_log" | sed 's/:.*//' | tr '\n' ';')" = 'Herstart;Herstart;PROEF EINDE exit 1;' ] ||
    fail "migrate en up api web staan niet vlak vóór PROEF EINDE in $hook_log"
grep -qF 'diagnose: EODHD_API_KEY=***' "$tree/$hook_log" || fail "geen diagnostiek in $hook_log"
grep -qF 'diagnose op stderr: *** *** ***' "$tree/$hook_log" || fail "sleutels en contactadres in stderr niet als *** in $hook_log"
own=$(ls -t "$tree"/artifacts/verify-proef-live-*.log | head -n 1)
tail -n 3 "$own" >"$base/failure-tail"
grep -qF 'AFWIJKING in stap ' "$base/failure-tail" || fail "geen afwijking onderaan het proeflog"
grep -qF 'diagnose via run: *** ***' "$base/failure-tail" || fail "geen verklarende stapuitvoer onderaan het proeflog"
tail -n 1 "$own" | grep -qE '^[0-9TZ:-]+ Log: ' || fail "proeflog niet als afgesloten herkenbaar"
grep -qF 'diagnose: EODHD_API_KEY=*** CLAUDE_CODE_OAUTH_TOKEN=***' "$own" || fail "geen gefilterde diagnostiek in ${own#"$base"/}"
grep -qF 'diagnose via run: *** ***' "$ctl/run.out" || fail "geen gefilterde diagnostiek in de .out van run tijdens de aanroep"
for secret in "$fake_key" "$fake_token"; do
    if grep -qF -- "$secret" "$ctl/run.out"; then fail "geheim in de .out van run tijdens de aanroep"; fi
done
say "  .out van run tijdens de aanroep zonder geheimen"
expect_no_secrets

for case in reserve reserve-zonder-uitvoer; do
    begin "Docker-reserveringsfout met onvolledig opruimen: $case"
    mode "$case"
    feature proef
    expect_rc 0
    expect_url
    expect_end 1
    expect_log 'kan poort 8600 niet reserveren via Docker'
    expect_log 'Docker-reservering geweigerd: *** ***'
    expect_log 'daemon niet bereikbaar'
    own=$(ls -t "$tree"/artifacts/verify-proef-live-*.log | head -n 1)
    grep -qF 'containerdiagnostiek' "$own" || fail "containerdiagnostiek ontbreekt"
    grep -qF 'OPRUIMEN ONVOLLEDIG' "$own" || fail "onvolledige opruimpoging ontbreekt"
    tail -n 4 "$own" >"$base/failure-tail"
    grep -qF 'AFWIJKING in stap ' "$base/failure-tail" || fail "geen afwijking onderaan het proeflog"
    grep -qF 'Docker-reservering geweigerd: *** ***' "$base/failure-tail" || fail "verkeerde stapuitvoer onderaan het proeflog"
    grep -qF 'daemon niet bereikbaar' "$base/failure-tail" || fail "meerregelige reserveringsreden ontbreekt"
    grep -qFx 'Docker-reservering geweigerd: *** ***' "$ctl/run.out" || fail "reserveringsuitvoer niet gefilterd vóór opslag"
    tail -n 1 "$own" | grep -qE '^[0-9TZ:-]+ Log: ' || fail "proeflog niet als afgesloten herkenbaar"
    expect_no_secrets
done

begin "Herstart na een geslaagde proef faalt: PROEF EINDE exit 1"
mode ok
: >"$state/up_fail"
feature proef
expect_rc 0
expect_url
expect_end 1
rm -f "$state/up_fail"
expect_log 'Omgeving kwam na de proef niet op'

begin "Exit 0 zonder ACCEPTATIEOMGEVING: PROEF EINDE exit 1"
mode noline
feature proef
expect_rc 0
expect_end 1
expect_log 'zonder regel ACCEPTATIEOMGEVING'

# Levend, niet-zombieproces in sessie $1.
session_alive() {
    for stat in /proc/[0-9]*/stat; do
        fields=$(sed 's/^.*) //' "$stat" 2>/dev/null) || continue
        set -- "$1" $fields
        [ "$5" != "$1" ] || [ "$2" = Z ] || return 0
    done
    return 1
}

# Wacht tot de proef met naam $1 slaapt; zet first op haar sessie.
wait_sleep() {
    i=0
    until grep -q "slaapt 600 s als $1 proef" "$tree/$hook_log" 2>/dev/null; do
        [ "$i" -lt 30 ] || fail "de $1 proef slaapt niet"
        sleep 1
        i=$((i + 1))
    done
    session=$(cat "$tree/artifacts/acceptatie/proef.pid")
    session_alive "$session" || fail "de $1 proef loopt niet meer"
    say "  $1 proef slaapt in sessie $session"
}

begin "Proef van 600 s: de hook eindigt meteen; een tweede aanroep stopt haar vóór Compose"
mode sleep
echo 600 >"$ctl/sleep"
echo eerste >"$ctl/naam"
feature proef
expect_rc 0
expect_url
wait_sleep eerste
first=$session
echo tweede >"$ctl/naam"
feature proef
expect_rc 0
expect_url
expect 'Vorige proef gestopt'
[ "$(grep -n -e 'Vorige proef gestopt' -e 'Compose-build' "$out" | head -n 1 | sed 's/^[0-9]*://')" = "Vorige proef gestopt (sessie $first)." ] ||
    fail "de hook bouwde vóór het stoppen van de vorige proef"
! session_alive "$first" || fail "de eerste proef loopt nog"
wait_sleep tweede
long=$session
long_started=$(date +%s)
say "  eerste proef gestopt vóór de Compose-build; de tweede slaapt 600 s tot het eind van deze verificatie"

begin "Hoofdmap van de clone: weigering zonder Docker"
mode ok
dir=$clone
feature proef
expect_rc 1
expect Geweigerd
expect_no_docker
dir=$tree

begin "Projectmetadata van aimm-dev in de gekoppelde worktree: weigering zonder reset"
worktree_env aimm-dev
echo proef >"$state/volume/herkenbaar"
hook_name=aimm-dev
feature proef
expect_rc 1
expect 'weigert project aimm-dev'
expect_no_url
expect_no_compose
expect_calls 0
[ -e "$state/volume/herkenbaar" ] || fail "het gegeven is verdwenen"
hook_name=$name
worktree_env "$name"

begin "Project gestart vanuit een andere working_dir: weigering zonder reset"
printf '%s' /elders/worktree >"$state/working_dir"
feature proef
expect_rc 1
expect 'is gestart vanuit /elders/worktree'
expect_no_url
expect_no_compose
expect_calls 0
[ -e "$state/volume/herkenbaar" ] || fail "het gegeven is verdwenen"

begin "De proef van 600 s loopt door de weigeringen heen en eindigt met PROEF EINDE exit 0"
session_alive "$long" || fail "de proef van 600 s loopt niet meer"
until grep -q '^PROEF EINDE exit ' "$tree/$hook_log"; do
    [ $(($(date +%s) - long_started)) -lt 660 ] || fail "geen PROEF EINDE binnen 660 s"
    sleep 5
done
expect_end 0
grep -q 'slaapt 600 s als tweede proef' "$tree/$hook_log" || fail "het log is niet van de tweede proef"
if grep -q 'als eerste proef' "$tree/$hook_log"; then fail "uitvoer van de eerste proef in het log"; fi
say "  na $(($(date +%s) - long_started)) s: één PROEF LOOPT en één PROEF EINDE, van de tweede proef"

source_commit end
say "VERIFICATIE GESLAAGD"
