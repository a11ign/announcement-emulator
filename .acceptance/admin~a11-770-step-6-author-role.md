# A11-770: a landmark's xml-roles are the words the page wrote in its role attribute (18174)

`middleware/runtime/axtree.py` (`authorRole`), `emu/standin.py` (`ia2_attrs`). Test `test_a11_770_author_role.py` (2 of 4 fail on the base). Note `a11-770/pass-6.md`.

no-release: the emulator's tree source and stand-in; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
(cd middleware/runtime && python3 -m unittest test_a11_770_author_role test_axtree test_incremental)
test -f middleware/results/dev-loop/a11-770/pass-6.md
grep -q '| A11-770 6 |' middleware/results/dev-loop/README.md
```
