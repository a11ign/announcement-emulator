# A11-727: the frozen-pages server answers consent-management scripts with an empty 204

`frozen_pages.py` `serve` answers a request for a listed consent-management script (`CONSENT_MANAGEMENT`) with a `204` and no body, so no pass shows a consent banner. Pages and other files are unchanged.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py'
H="$(mktemp -d)"; mkdir -p "$H"; ln -s "$HOME/.local/share/a11ign/frozen-pages/snapshots" "$H/snapshots"
trap 'FROZEN_HOME="$H" sh middleware/agreement/frozen_pages.sh serve-stop --own; rm -rf "${H:?}"' EXIT
FROZEN_HOME="$H" sh middleware/agreement/frozen_pages.sh serve-start --own 127.0.0.1 18500
# read the trello port from "$H/serve.json" (base + 21); a blocked script must be 204 and the page 200
```
