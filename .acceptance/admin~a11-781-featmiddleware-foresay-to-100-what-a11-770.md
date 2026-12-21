# A11-781 step 2 of 5: a field in an empty label is named by its title (18117's label order)

`axtree.py` names a field inside an empty wrapping `<label>` by the first later source with a value (the title, else the placeholder), with that source's own `nameFrom`, as the plan says (the title case was read live on Chrome 155), and drops a description that repeats it.

Changeset: `.changeset/a-field-in-an-empty-label-is-named-by-its-title.md`.

Acceptance:
```bash
set -euo pipefail
cd middleware/runtime
python3 -m unittest -q test_a11_781_empty_label test_axtree
test -f ../results/dev-loop/a11-781/step-2-empty-label.md
```
