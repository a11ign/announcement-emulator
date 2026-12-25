#!/bin/sh
# A11-963: serves the saved data.census.gov home page alone on loopback with this checkout's server and runs search_field.mjs on it. The saved page is on the agents host only: without it this fails and says so.
#   sh search_field.sh [<checkout whose frozen_pages.py serves; this one>]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
checkout=${1:-$here/../../../..}
saved=$HOME/.local/share/a11ign/frozen-pages/snapshots/page-083
port=19763
[ -d "$saved" ] || { echo "search_field: $saved is absent (the saved pages are on the agents host only): NOT checked" >&2; exit 2; }
work=$(mktemp -d)
ln -s "$saved" "$work/page-083"
python3 "$checkout/middleware/agreement/frozen_pages.py" serve "$work" --bind 127.0.0.1 --base-port "$port" --out "$work/serve.json" >"$work/serve.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null; rm -rf "${work:?}"' EXIT
for _ in $(seq 1 50); do
    [ -s "$work/serve.json" ] && break
    kill -0 "$server" 2>/dev/null || { cat "$work/serve.log" >&2; exit 1; }
    sleep 0.2
done
node "$here/search_field.mjs" "http://127.0.0.1:$port/"
