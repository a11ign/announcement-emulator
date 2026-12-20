# A11-769: the replay server answers the AnyClip player with an empty 204

`middleware/agreement/frozen_pages.py`: `VIDEO_PLAYERS` (host `anyclip.com`) and `is_blocked_player`; `SnapshotHandler.answer` answers a listed host, or a subdomain of one, with the empty 204 a consent script gets. Tests in `test_frozen_pages.py` (`VideoPlayers`, `Serve`), a bullet in `results/frozen-pages/README.md`.

no-release: the middleware is not a published package; the server runs from a clone of main.

Acceptance:
```bash
set -euo pipefail
(cd middleware && python3 -m unittest discover -s agreement -t agreement -p 'test_frozen_pages.py')
grep -q 'VIDEO_PLAYERS' middleware/agreement/frozen_pages.py
grep -q 'A11-769' middleware/results/frozen-pages/README.md
```
