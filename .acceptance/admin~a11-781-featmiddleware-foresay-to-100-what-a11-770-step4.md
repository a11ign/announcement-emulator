# A11-781 step 4 of 5: a native `<article>` has no xml-roles (18135 part a)

`ia2_attrs` (`emu/standin.py`) no longer makes up `xml-roles: article` for an article node with no `role` attribute of its own; `role="article"` keeps it. No unit moves while the fleet's records say `N of 30` (see the note).

Changeset: `.changeset/a-native-article-has-no-xml-roles.md`.

Acceptance:
```bash
set -euo pipefail
cd middleware/runtime
python3 -m unittest -q test_a11_781_article_role test_a11_770_author_role
test -f ../results/dev-loop/a11-781/step-4-article-role.md
```
