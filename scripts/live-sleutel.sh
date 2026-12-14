# Voor de sleutelcontrole vóór het laden van verify-live-lib.sh.
live_sleutel() {
    [ -n "$acceptatie" ] || return 0
    sed -n "s/^$1=\\(..*\\)\$/\\1/p" "$(dirname "$0")/../.env" 2>/dev/null | tail -n 1
}
