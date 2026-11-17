# Uitbreiding voor scripts/verify-*-live.sh; laad dit bestand in plaats van verify-lib.sh.
# De gedeelde kern beheert project, log, bronversie en opruimen. Alleen live-proeven
# mogen na succes met --keep het draaiende project en zijn env-bestand bewaren.
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

# Laat het wegwerpproject en zijn env-bestand (met AIMM_API_KEY) staan; alleen na een
# geslaagde proef, aan het eind van een live-script met --keep.
keep_project() {
    owned=
    kept=1
    say "BEWAARD: wegwerpproject $project; env-bestand $env_file"
    say "Opruimen: sh scripts/verify-cleanup.sh --apply --max-age 0"
}
