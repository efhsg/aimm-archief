#!/bin/sh
# Git-regressies van release.sh met echte lokale repositories, zonder build of deploy.
# De kleine deployadapter levert alleen een succesbewijs voor de gekozen SHA;
# verify-release.sh en verify-deploy.sh bewaken de echte Compose-keten.
set -u
[ $# -eq 0 ] || exit 2
verify_name=verify-release-git
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"
scratch="$root/artifacts/.verify-release-git-$started"
source_commit start
must python3 scripts/verify-release-git.py "$root" "$scratch"
source_commit end
say "ALLE CONTROLES GESLAAGD"
