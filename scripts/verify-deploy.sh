#!/bin/sh
# Laag-2-verificatie van scripts/deploy.sh in een eigen wegwerpproject
# (scripts/verify-lib.sh), nooit op aimm-dev. Het script draait in een wegwerp-hoofdmap:
# een clone op branch main van de gecommitte HEAD van deze worktree, met een lokale
# bare repository als origin en het env-bestand van het wegwerpproject als .env.
# Doorloop: weigering bij AIMM_BACKUP_DIR zonder databasevolume (verkeerde Engine);
# eerste deploy op een leeg project; testdata; tweede deploy zonder nieuwe
# commits, met gewijzigde en niet-gevolgde Markdown buiten de buildcontext (de
# voorcontrole --check wijzigt niets; data intact, één back-up erbij, schema op head,
# containers en images ongewijzigd, de Markdown onaangeroerd); weigeringen (vuile
# werkboom, niet-gevolgd bestand, Markdown in de buildcontext, ook met --check,
# andere branch, afwijking van origin/main, gekoppelde worktree) zonder enige wijziging; een deploy
# na een nieuwe commit (oude image weg, geen resten); een mislukte migratie (stopt
# met het pad van de back-up, geen herstel, de draaiende stack blijft); geen geheimen
# in de deploylogs.
# Stopt bij de eerste afwijking (exit 1); log: artifacts/verify-deploy-<UTC>.log, de
# logs van de deploys als …-deploy-<n>.log.
#
# Gebruik vanuit de repository-root: sh scripts/verify-deploy.sh
set -u

[ $# -eq 0 ] || {
    echo "Gebruik: sh scripts/verify-deploy.sh" >&2
    exit 2
}

verify_name=verify-deploy
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

origin_repo="$root/artifacts/.verify-deploy-$started.origin.git"
repo="$root/artifacts/.verify-deploy-$started.repo"
linked="$root/artifacts/.verify-deploy-$started.worktree"
scratch="$origin_repo $repo $linked"
deploys=0

# Een deploy in de wegwerp-hoofdmap; het log van de deploy komt naast dat van verify.
deploy() { # map [optie...]
    dir=$1
    shift
    run sh "$dir/scripts/deploy.sh" "$@"
    deploy_rc=$rc
    newest=$(ls -t "$repo"/artifacts/deploy-*.log 2>/dev/null | head -n 1)
    if [ -n "$newest" ] && [ "$newest" != "${last_deploy_log:-}" ]; then
        deploys=$((deploys + 1))
        cp "$newest" "$root/artifacts/verify-deploy-$started-deploy-$deploys.log"
        say "Deploylog: artifacts/verify-deploy-$started-deploy-$deploys.log"
        last_deploy_log=$newest
    fi
}

db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }

value() { tr -d '\r\n' <"$out"; }

image_id() { docker image inspect -f '{{.Id}}' "$project-$1"; }

container_id() { docker ps -q --no-trunc --filter "label=com.docker.compose.project=$project" \
    --filter "label=com.docker.compose.service=$1"; }

backups() { must dc exec -T backup ls -1A /backups; }

# Alles wat een deploy kan wijzigen: containers, images, back-ups, aanvragen, schema,
# data, deploylogs en de Git-stand van de wegwerp-hoofdmap.
state() {
    {
        docker ps -a --no-trunc --filter "label=com.docker.compose.project=$project" \
            --format '{{.ID}} {{.Label "com.docker.compose.service"}} {{.State}}' | sort
        docker images --no-trunc --filter "label=com.docker.compose.project=$project" \
            --format '{{.Repository}}:{{.Tag}} {{.ID}}' | sort
        dc exec -T backup ls -1A /backups
        dc exec -T db sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT count(*) FROM backup.jobs; SELECT version_num FROM public.alembic_version; SELECT name FROM securities.securities ORDER BY id"'
        ls -1 "$repo/artifacts" "$linked/artifacts"
        git -C "$repo" rev-parse HEAD refs/remotes/origin/main
    } 2>&1
}

# Weigering: exit 2, de melding, en geen enkele wijziging.
refused() { # omschrijving verwachte-melding deploy-map [optie...]
    what=$1
    message=$2
    shift 2
    before=$(state)
    deploy "$@"
    [ "$deploy_rc" -eq 2 ] || fail "verwacht exit 2 (geweigerd) bij: $what; kreeg $deploy_rc"
    expect "Geweigerd:"
    expect "$message"
    expect "Er is niets gewijzigd."
    unchanged "weigering ($what)"
    say "Geweigerd zonder wijziging: $what"
}

# Vergelijkt de toestand met $before.
unchanged() { # omschrijving
    after=$(state)
    if [ "$before" != "$after" ]; then
        say "Toestand vóór en na:"
        printf '%s\n--- na\n%s\n' "$before" "$after" | stamp
        fail "$1 wijzigde de toestand"
    fi
}

say "AIMM verificatie deploy; log: $log"

source_commit start

begin "Omgeving vastleggen"
must docker version --format 'Docker Engine {{.Server.Version}}'
must docker compose version

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project

begin "Wegwerp-hoofdmap: clone van HEAD op main, met een lokale origin"
must git init --quiet --bare "$origin_repo"
must git -C "$origin_repo" fetch --quiet "$root" HEAD:refs/heads/main
must git clone --quiet --branch main "$origin_repo" "$repo"
must git -C "$repo" config user.name verify-deploy
must git -C "$repo" config user.email verify-deploy@aimm.invalid
[ "$(git -C "$repo" rev-parse HEAD)" = "$(git rev-parse HEAD)" ] || fail "de clone staat niet op HEAD van deze worktree"
must cp "$env_file" "$repo/.env"
must git -C "$repo" status --short --branch

begin "Weigering: AIMM_BACKUP_DIR zonder databasevolume (verkeerde Engine)"
# Alleen als waarde in .env: de weigering komt vóór elke Compose-aanroep, er wordt niets gemount.
compose_resources() {
    {
        docker ps -aq --filter "label=com.docker.compose.project=$project"
        docker volume ls -q --filter "label=com.docker.compose.project=$project"
        docker volume ls -q --filter "name=^${project}_"
        docker network ls -q --filter "label=com.docker.compose.project=$project"
        docker images -q --filter "reference=$project-*"
        docker images -q --filter "label=com.docker.compose.project=$project"
    } 2>&1
}
[ -z "$(compose_resources)" ] || fail "het wegwerpproject heeft al Docker-resources"
printf 'AIMM_BACKUP_DIR=/srv/aimm-backups\n' >>"$repo/.env"
deploy "$repo"
[ "$deploy_rc" -eq 2 ] || fail "verwacht exit 2 (geweigerd) bij AIMM_BACKUP_DIR zonder volume; kreeg $deploy_rc"
expect "Geweigerd: .env zet AIMM_BACKUP_DIR (de echte instantie), maar het volume ${project}_db-data bestaat niet"
expect "DOCKER_HOST="
expect "PromptManager-runner"
expect "Er is niets gewijzigd."
rest=$(compose_resources)
[ -z "$rest" ] || fail "weigering liet Docker-resources achter: $rest"
[ ! -e "$repo/artifacts" ] || fail "weigering schreef in artifacts/"
must cp "$env_file" "$repo/.env"
say "Geweigerd: geen container, volume, netwerk of image van $project en geen log"

# Een ongeldige override bewijst dat deploy alleen compose.yaml inleest.
printf 'ongeldige lokale Compose override\n' >"$repo/compose.override.yaml"
override_before=$(cksum <"$repo/compose.override.yaml")

begin "Eerste deploy op een leeg project"
deploy "$repo"
[ "$deploy_rc" -eq 0 ] || fail "eerste deploy faalde (exit $deploy_rc)"
expect "nieuw project, geen back-up nodig"
expect "DEPLOY GESLAAGD"
must dc run --rm -T migrate alembic current
expect "(head)"

[ "$(cksum <"$repo/compose.override.yaml")" = "$override_before" ] || fail "deploy wijzigde compose.override.yaml"
must rm "$repo/compose.override.yaml"
say "Lokale compose.override.yaml niet ingelezen en ongewijzigd"

begin "Testdata toevoegen"
must dc run --rm -T api aimm seed
security_id=$(sed -n "s/.*(id \(.*\))$/\1/p" "$out")
[ -n "$security_id" ] || fail "geen effect-ID uit de seed"
db_sql "UPDATE securities.securities SET name = 'Testdata van verify-deploy' WHERE id = '$security_id'"
backups
backups_before=$(cat "$out")
before_ids=
for service in db api web backup; do
    before_ids="$before_ids $service=$(container_id "$service")"
done
before_images=
for image in db backend web backup; do
    before_images="$before_images $image=$(image_id "$image")"
done

begin "Tweede deploy zonder nieuwe commits, met Markdown buiten de buildcontext"
# Gewijzigde en niet-gevolgde Markdown die nooit in een image komt (.dockerignore).
printf '\nverify-deploy: lokale wijziging\n' >>"$repo/README.md"
must mkdir -p "$repo/.ai/features/proef"
printf '# verify-deploy: niet-gevolgde spec\n' >"$repo/.ai/features/proef/spec.md"
# Met een spatie in de naam: Git zet zo'n pad in de gewone status tussen aanhalingstekens.
printf '# verify-deploy: notities\n' >"$repo/.ai/features/proef/losse notities.md"
markdown() { cat "$repo/README.md" "$repo/.ai/features/proef/spec.md" "$repo/.ai/features/proef/losse notities.md" | cksum; }
markdown_before=$(markdown)
# Ook niet-Markdown buiten de deploy-invoer mag blijven staan.
printf '# lokale proef\n' >"$repo/scripts/proef.sh"
probe_before=$(cksum <"$repo/scripts/proef.sh")
before=$(state)
deploy "$repo" --check
[ "$deploy_rc" -eq 0 ] || fail "voorcontrole met Markdown buiten de buildcontext faalde (exit $deploy_rc)"
expect "Voorcontrole geslaagd"
expect_not "Back-up"
unchanged "de voorcontrole"
say "Voorcontrole geslaagd zonder build, start, migratie, back-up of log"
deploy "$repo"
[ "$deploy_rc" -eq 0 ] || fail "tweede deploy faalde (exit $deploy_rc)"
expect "DEPLOY GESLAAGD"
made=$(sed -n 's/.*Back-up gemaakt: \(aimm-[0-9T]*Z-manual\.dump\) .*/\1/p' "$out" | head -n 1)
[ -n "$made" ] || fail "de deploy meldt geen gemaakte back-up"
backups
new=$(printf '%s\n' "$backups_before" | grep -vxF -f - "$out")
[ "$new" = "$made" ] || fail "verwacht precies één nieuwe back-up ($made), nieuw: $new"
must dc exec -T backup sh -c "pg_restore --data-only --table=securities -f - /backups/$made | grep -c 'Testdata van verify-deploy'"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Testdata van verify-deploy" ] || fail "testdata niet intact na de deploy"
must dc run --rm -T migrate alembic current
expect "(head)"
after_ids=
for service in db api web backup; do
    after_ids="$after_ids $service=$(container_id "$service")"
done
after_images=
for image in db backend web backup; do
    after_images="$after_images $image=$(image_id "$image")"
done
say "Containers:$after_ids"
say "Images:$after_images"
[ "$before_ids" = "$after_ids" ] || fail "containers vervangen zonder nieuwe commit; vóór:$before_ids"
[ "$before_images" = "$after_images" ] || fail "images gewijzigd zonder nieuwe commit; vóór:$before_images"
[ "$(markdown)" = "$markdown_before" ] || fail "de deploy wijzigde README.md of de niet-gevolgde spec"
must git -C "$repo" status --porcelain --untracked-files=all
expect " M README.md"
expect "?? .ai/features/proef/spec.md"
[ "$(cksum <"$repo/scripts/proef.sh")" = "$probe_before" ] || fail "deploy wijzigde scripts/proef.sh"
must rm "$repo/scripts/proef.sh"
must git -C "$repo" checkout --quiet -- README.md
must rm -r "$repo/.ai/features/proef"
say "Zonder nieuwe commit: zelfde containers en images; alleen back-up $made erbij; Markdown onaangeroerd"

begin "Weigeringen wijzigen niets"
for path in compose.yaml docker/frontend.Dockerfile; do
    printf '\n# lokale deploy-invoer\n' >>"$repo/$path"
    refused "deploy-invoer $path" "$path" "$repo" --check
    must git -C "$repo" checkout --quiet -- "$path"
done
printf '\n' >>"$repo/backend/src/aimm/__init__.py"
refused "gewijzigd bestand" "niet-gecommitte of niet-gevolgde bestanden" "$repo"
must git -C "$repo" checkout --quiet -- backend/src/aimm/__init__.py
: >"$repo/backend/niet-gevolgd.py"
refused "niet-gevolgd bestand" "niet-gecommitte of niet-gevolgde bestanden" "$repo"
must rm "$repo/backend/niet-gevolgd.py"
: >"$repo/backend/notes.md"
refused "Markdown in de buildcontext" "backend/notes.md" "$repo"
refused "voorcontrole, Markdown in de buildcontext" "backend/notes.md" "$repo" --check
must rm "$repo/backend/notes.md"
begin "Genegeerde bestanden: alleen deploy-invoer weigert"
for path in backend/src/aimm/local.py frontend/lokaal/map/notes.md; do
    printf '%s\n' "$path" >>"$repo/.gitignore"
    must mkdir -p "$(dirname "$repo/$path")"
    printf 'lokale inhoud\n' >"$repo/$path"
    content_before=$(cksum <"$repo/$path")
    for option in --check ''; do
        refused "genegeerd $path $option" "$path" "$repo" $option
        [ "$(cksum <"$repo/$path")" = "$content_before" ] || fail "weigering wijzigde $path"
    done
    must rm "$repo/$path"
done
must git -C "$repo" checkout --quiet -- .gitignore

must git -C "$repo" switch --quiet -c andere-branch
refused "andere branch" "de hoofdmap staat op andere-branch, niet op main" "$repo"
must git -C "$repo" switch --quiet main
must git -C "$repo" branch --quiet -D andere-branch
must git -C "$repo" commit --quiet --allow-empty -m "Lokale commit, niet gepusht"
refused "afwijking van origin/main" "wijkt af van origin/main" "$repo"
must git -C "$repo" reset --quiet --hard origin/main
must git -C "$repo" worktree add --quiet -f "$linked" main
refused "gekoppelde worktree" "een gekoppelde worktree, niet de hoofdmap" "$linked"
must git -C "$repo" worktree remove --force "$linked"

begin "Deploy na een nieuwe commit: nieuwe image, oude weg, geen resten"
printf '# verify-deploy: nieuwe commit\n' >>"$repo/backend/src/aimm/__init__.py"
must git -C "$repo" commit --quiet -am "verify-deploy: nieuwe commit"
must git -C "$repo" push --quiet origin main
old_backend=$(image_id backend)
old_api=$(container_id api)
deploy "$repo"
[ "$deploy_rc" -eq 0 ] || fail "deploy na een nieuwe commit faalde (exit $deploy_rc)"
expect "DEPLOY GESLAAGD"
expect "Back-up gemaakt: aimm-"
new_backend=$(image_id backend)
[ "$new_backend" != "$old_backend" ] || fail "backend-image niet vernieuwd"
[ "$(container_id api)" != "$old_api" ] || fail "api-container niet vervangen"
run docker image inspect "$old_backend" && fail "oude backend-image $old_backend bestaat nog"
say "Oude backend-image $old_backend verwijderd; nieuw: $new_backend"
must docker ps -a --filter "label=com.docker.compose.project=$project" --format '{{.Label "com.docker.compose.service"}} {{.State}}'
[ "$(sort "$out" | tr '\n' ' ')" = "api running backup running db running web running " ] ||
    fail "andere containers dan de vier draaiende diensten"
must docker images -q --filter dangling=true --filter "label=com.docker.compose.project=$project"
[ ! -s "$out" ] || fail "dangling images van het project"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Testdata van verify-deploy" ] || fail "testdata niet intact na de deploy"

begin "Mislukte migratie: stopt met het pad van de back-up, geen herstel, stack blijft"
db_sql "SELECT version_num FROM public.alembic_version"
head=$(value)
cat >"$repo/backend/migrations/versions/verify_deploy_fout.py" <<PY
"""verify-deploy: bewust falende migratie"""

revision = "verify_deploy_fout"
down_revision = "$head"
branch_labels = None
depends_on = None


def upgrade() -> None:
    raise RuntimeError("verify-deploy: bewust falende migratie")


def downgrade() -> None:
    pass
PY
must git -C "$repo" add backend/migrations/versions/verify_deploy_fout.py
must git -C "$repo" commit --quiet -m "verify-deploy: falende migratie"
must git -C "$repo" push --quiet origin main
running_api=$(container_id api)
deploy "$repo"
[ "$deploy_rc" -eq 1 ] || fail "verwacht exit 1 bij een falende migratie; kreeg $deploy_rc"
expect "DEPLOY MISLUKT in stap 3: exitstatus 1 voor: dc run --rm -T migrate"
expect "verify-deploy: bewust falende migratie"
expect "Er volgt geen automatisch herstel"
failed_backup=$(sed -n 's/.*Back-up: \(aimm-[0-9T]*Z-manual\.dump\) in het volume .*/\1/p' "$out" | head -n 1)
[ -n "$failed_backup" ] || fail "de foutmelding noemt geen back-up"
backups
grep -qx "$failed_backup" "$out" || fail "back-up $failed_backup uit de foutmelding bestaat niet"
db_sql "SELECT version_num FROM public.alembic_version"
[ "$(value)" = "$head" ] || fail "schemaversie gewijzigd door de mislukte migratie"
[ "$(container_id api)" = "$running_api" ] || fail "api-container vervangen ondanks de mislukte migratie"
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Testdata van verify-deploy" ] || fail "testdata niet intact na de mislukte deploy"
must dc exec -T web node -e "fetch('http://api:8000/health/ready').then(async (r) => { console.log(r.status, await r.text()); process.exit(r.ok ? 0 : 1); })"
say "Gestopt na de back-up $failed_backup; schema $head, api en data ongewijzigd"

begin "Geen geheimen in de deploylogs"
[ "$deploys" -eq 4 ] || fail "verwacht vier deploylogs, gevonden: $deploys"
for name in POSTGRES_PASSWORD AIMM_API_KEY AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD; do
    secret_value=$(env_value "$name")
    [ -n "$secret_value" ] || fail "geen waarde voor $name in het env-bestand"
    if grep -qF -- "$secret_value" "$root"/artifacts/verify-deploy-"$started"-deploy-*.log "$log"; then
        fail "de waarde van $name staat in een log"
    fi
done
say "Geen van de vier geheimen in de vier deploylogs of dit log"

source_commit end
say "ALLE CONTROLES GESLAAGD"
