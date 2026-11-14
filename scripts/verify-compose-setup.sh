#!/bin/sh
# Compose-setup voor PromptManager-worktrees (.promptmanager/compose-setup.sh) in een
# wegwerpclone met een tijdelijke worktree onder artifacts/; deze werkboom, zijn .env
# en aimm-dev blijven onaangeraakt. Na elke geslaagde run: `docker compose config`
# geeft de juiste naam en er zijn geen containers met het projectlabel. De EODHD-sleutel
# komt uit een .env in de hoofdmap van de clone met een synthetische waarde, nooit een
# echte sleutel; die waarde mag in geen uitvoer of log staan.
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-compose-setup.sh' >&2; exit 2; }
verify_name=verify-compose-setup
. "$(dirname "$0")/verify-lib.sh"

# Drie projectnamen die alleen deze run gebruikt.
name_a=$project-a
name_b=$project-b
name_c=$project-c
base="$root/artifacts/.$verify_name-$started"
clone="$base/clone"
tree="$base/worktree"

# Draait het setupscript in map $1 met naam $2 (en eventueel meer argumenten).
setup_in() {
    dir=$1
    shift
    say "\$ (cd $dir && sh .promptmanager/compose-setup.sh $*)"
    { (cd "$dir" && sh .promptmanager/compose-setup.sh "$@") 2>&1; echo $? >"$rc_file"; } </dev/null | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
}

expect_rc() { [ "$rc" -eq "$1" ] || fail "verwacht exit $1, kreeg $rc"; }

tree_env() { sed -n "s/^$1=//p" "$tree/.env" | tail -n 1; }

checksum() { sha256sum "$1" | cut -d ' ' -f 1; }

# Synthetische EODHD-sleutel voor de hoofdmap van de clone; alleen deze run kent hem.
fake_key=synthetisch-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')

eodhd_lines() { grep -c '^EODHD_API_KEY=' "$tree/.env"; }

expect_no_eodhd() {
    [ "$(eodhd_lines)" -eq 0 ] || fail ".env van de worktree heeft een regel EODHD_API_KEY"
    expect 'Geen EODHD-sleutel in de hoofdmap'
}

# Precies één regel met de synthetische sleutel, niet in de uitvoer.
expect_fake_key() {
    [ "$(eodhd_lines)" -eq 1 ] || fail ".env van de worktree heeft niet precies één regel EODHD_API_KEY"
    [ "$(tree_env EODHD_API_KEY)" = "$fake_key" ] || fail "EODHD_API_KEY in de worktree is niet die van de hoofdmap"
    if grep -qF -- "$fake_key" "$out"; then fail "uitvoer van de setup bevat de EODHD-sleutel"; fi
}

# Het contract dat PromptManager na de setup controleert, plus geen geheimen in de uitvoer.
expect_contract() {
    for secret in AIMM_API_KEY AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD POSTGRES_PASSWORD; do
        value=$(tree_env "$secret")
        [ -n "$value" ] || fail "$secret ontbreekt in de .env van de worktree"
        if grep -qF -- "$value" "$out"; then fail "uitvoer van de setup bevat $secret"; fi
    done
    say "\$ (cd worktree && docker compose config)"
    (cd "$tree" && docker compose config) >"$out" 2>&1 </dev/null ||
        fail "docker compose config faalt in de worktree"
    # De projectnaam is de enige YAML-sleutel `name` op het hoogste niveau (kolom 0).
    [ "$(sed -n 's/^name: //p' "$out")" = "$1" ] || fail "docker compose config geeft niet de naam $1"
    containers=$(docker ps -aq --filter "label=com.docker.compose.project=$1")
    [ -z "$containers" ] || fail "containers van project $1 na de setup: $containers"
    say "  docker compose config: $1; geen containers met het projectlabel"
}

source_commit start

begin "Wegwerpclone en tijdelijke worktree op $source_sha"
scratch=$base
mkdir "$base" || fail "kan $base niet aanmaken"
must git clone --quiet --no-checkout "$root" "$clone"
must git -C "$clone" checkout --quiet --detach "$source_sha"
must git -C "$clone" worktree add --quiet --detach "$tree" "$source_sha"

begin "Ongeldige aanroep: exit 2 zonder .env"
setup_in "$tree"
expect_rc 2
expect 'Gebruik:'
setup_in "$tree" Fout-Naam
expect_rc 2
setup_in "$tree" "$name_a" extra
expect_rc 2
[ ! -e "$tree/.env" ] || fail "ongeldige aanroep maakte een .env"

begin "Weigering in de hoofdmap van de clone"
setup_in "$clone" "$name_a"
expect_rc 1
expect 'Geweigerd:'
[ ! -e "$clone/.env" ] || fail "weigering in de hoofdmap maakte een .env"

begin "Geen .env: nieuwe .env met $name_a"
setup_in "$tree" "$name_a"
expect_rc 0
[ "$(tree_env COMPOSE_PROJECT_NAME)" = "$name_a" ] || fail ".env heeft niet de naam $name_a"
expect_no_eodhd
expect_contract "$name_a"
sum_a=$(checksum "$tree/.env")

begin "Dezelfde naam opnieuw: .env ongewijzigd"
setup_in "$tree" "$name_a"
expect_rc 0
expect 'blijft ongewijzigd'
[ "$(checksum "$tree/.env")" = "$sum_a" ] || fail ".env is gewijzigd bij een herhaalde setup"
expect_contract "$name_a"

begin "Hoofdmap met EODHD-sleutel; andere naam: .env hernoemd, nieuwe met $name_b en alleen die sleutel"
main_secrets="AIMM_API_KEY AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD POSTGRES_PASSWORD"
{
    echo 'COMPOSE_PROJECT_NAME=aimm-dev'
    for secret in $main_secrets; do echo "$secret=hoofdmap-$secret"; done
    echo 'EODHD_API_KEY=oud-synthetisch'
    echo "EODHD_API_KEY=$fake_key"
    echo 'EODHD_API_KEY='
} >"$clone/.env"
say "Hoofdmap van de clone: .env met een synthetische EODHD-sleutel en eigen geheimen"
setup_in "$tree" "$name_b"
expect_rc 0
expect 'EODHD-sleutel overgenomen uit de hoofdmap.'
[ "$(checksum "$tree/.env.voor-compose-setup")" = "$sum_a" ] || fail ".env.voor-compose-setup is niet de vorige .env"
[ "$(tree_env COMPOSE_PROJECT_NAME)" = "$name_b" ] || fail ".env heeft niet de naam $name_b"
expect_fake_key
for secret in $main_secrets; do
    [ "$(tree_env "$secret")" != "hoofdmap-$secret" ] || fail "$secret is overgenomen uit de hoofdmap"
done
expect_contract "$name_b"
sum_b=$(checksum "$tree/.env")

begin "Dezelfde naam opnieuw met sleutel: .env byte voor byte gelijk"
setup_in "$tree" "$name_b"
expect_rc 0
expect 'EODHD-sleutel stond al in .env.'
[ "$(checksum "$tree/.env")" = "$sum_b" ] || fail ".env is gewijzigd bij een herhaalde setup"
expect_fake_key

begin "Nog een andere naam terwijl .env.voor-compose-setup bestaat: niets gewijzigd"
setup_in "$tree" "$name_c"
expect_rc 1
[ "$(checksum "$tree/.env")" = "$sum_b" ] || fail ".env is gewijzigd"
[ "$(checksum "$tree/.env.voor-compose-setup")" = "$sum_a" ] || fail ".env.voor-compose-setup is gewijzigd"

begin "Hoofdmap met lege EODHD_API_KEY: nieuwe .env met $name_c zonder sleutel"
must rm "$tree/.env" "$tree/.env.voor-compose-setup"
printf 'COMPOSE_PROJECT_NAME=aimm-dev\nEODHD_API_KEY=\n' >"$clone/.env"
say "Hoofdmap van de clone: .env met een lege EODHD_API_KEY"
setup_in "$tree" "$name_c"
expect_rc 0
[ "$(tree_env COMPOSE_PROJECT_NAME)" = "$name_c" ] || fail ".env heeft niet de naam $name_c"
expect_no_eodhd
expect_contract "$name_c"

begin "Geen Docker-resten van de gebruikte namen"
for name in "$name_a" "$name_b" "$name_c"; do
    rest=$({
        docker ps -aq --filter "label=com.docker.compose.project=$name"
        docker volume ls -q --filter "label=com.docker.compose.project=$name"
        docker network ls -q --filter "label=com.docker.compose.project=$name"
        docker images -q --filter "label=com.docker.compose.project=$name"
    } 2>&1)
    [ -z "$rest" ] || fail "resten van project $name: $rest"
done
say "Geen containers, volumes, netwerken of images van $name_a, $name_b en $name_c"

begin "De synthetische EODHD-sleutel staat in geen log of uitvoer"
found=$(grep -rlF --exclude-dir="$(basename "$base")" -- "$fake_key" "$root/artifacts" 2>/dev/null)
[ -z "$found" ] || fail "synthetische EODHD-sleutel gevonden in: $found"
say "Niet gevonden onder artifacts/ (buiten de wegwerpclone)"

source_commit end
say 'COMPOSE-SETUP VERIFICATIE GESLAAGD'
