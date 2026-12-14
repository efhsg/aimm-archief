#!/bin/sh
# Acceptatiehook van PromptManager-loops (.promptmanager/acceptance-start.sh) in een
# wegwerpclone met een tijdelijke worktree onder artifacts/. Een nagebootste `docker`
# vooraan in PATH legt elke aanroep vast; er draait geen echte container en deze
# werkboom, zijn .env en aimm-dev blijven onaangeraakt. De hook levert alleen de
# omgeving, met fictieve testdata.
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
url="ACCEPTANCE_URL=http://$name.localhost:8999"

# Draait de hook in map $dir met naam $name.
dir=$tree
hook() {
    : >"$state/calls"
    say "\$ (cd ${dir#"$base"/} && env -i PATH HOME DOCKER_HOST sh .promptmanager/acceptance-start.sh $name)"
    { (cd "$dir" && env -i PATH="$fakebin:$PATH" HOME="$HOME" DOCKER_HOST=unix:///nagebootst \
        sh .promptmanager/acceptance-start.sh "$name" 9>&-) 2>&1; echo $? >"$rc_file"; } </dev/null | tee "$out" | stamp
    rc=$(cat "$rc_file")
}

expect_rc() { [ "$rc" -eq "$1" ] || fail "verwacht exit $1, kreeg $rc"; }

source_commit start

begin "Wegwerpclone met worktree"
scratch=$base
mkdir -p "$base" "$fakebin" "$state" || fail "kan $base niet aanmaken"
must git clone --quiet --no-checkout "$root" "$clone"
must git -C "$clone" checkout --quiet --detach "$source_sha"
cat >"$fakebin/docker" <<FAKE
#!/bin/sh
printf '%s\n' "\$*" >>"$state/calls"
FAKE
chmod +x "$fakebin/docker" || fail "kan $fakebin/docker niet uitvoerbaar maken"
[ "$(PATH="$fakebin:$PATH" command -v docker)" = "$fakebin/docker" ] || fail "de nagebootste docker staat niet vooraan in PATH"
must git -C "$clone" worktree add --quiet -b delivery/run-1-proef "$tree" HEAD
printf 'COMPOSE_PROJECT_NAME=%s\nAIMM_HOSTNAME=%s.localhost\nAIMM_WEB_PORT=8999\n' "$name" "$name" >"$tree/.env"

begin "Gekoppelde worktree: bouwen, seed, starten en de URL als laatste regel"
hook
expect_rc 0
[ "$(tail -n 1 "$out")" = "$url" ] || fail "laatste regel is niet $url"
grep -qx 'compose run --rm api aimm seed' "$state/calls" || fail "geen aimm seed"
[ "$(tail -n 1 "$state/calls")" = "compose up -d --wait api web" ] || fail "api en web niet gestart"

begin "Projectnaam aimm-dev in de gekoppelde worktree: weigering zonder Docker"
printf 'COMPOSE_PROJECT_NAME=aimm-dev\nAIMM_HOSTNAME=aimm-dev.localhost\nAIMM_WEB_PORT=8999\n' >"$tree/.env"
name_eigen=$name
name=aimm-dev
hook
expect_rc 1
expect 'Geweigerd: project aimm-dev'
[ ! -s "$state/calls" ] || fail "Docker aangeroepen vóór de weigering: $(head -n 1 "$state/calls")"
name=$name_eigen

begin "Hoofdmap van de clone: weigering zonder Docker"
dir=$clone
hook
expect_rc 1
expect Geweigerd
[ ! -s "$state/calls" ] || fail "Docker aangeroepen vóór de weigering: $(head -n 1 "$state/calls")"

source_commit end
say "VERIFICATIE GESLAAGD"
