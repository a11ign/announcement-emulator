# A11-937, step 1 (part): what the extra line of 18120 and 18124 is not, and 18140 in current captures

Measurement only: no Foresay or package code changes. `middleware/results/dev-loop/a11-937/closing.md` gives each of the four pages' state with its fleet job IDs; 18513's cause is confirmed (an earlier pull request), the other three are not explained. The server beside it can now name a page's empty elements, mark the end of an element, or add and remove a paragraph in one.

The block runs the tests of the saved-pages server (inline scripts are removed whatever their end tag holds, only a known report kind writes a file, and each new entry adds its own script) and imports the other scripts.

Acceptance:

```bash
cd middleware/results/dev-loop/a11-937 && python3 -B -m unittest test_cut_pages && python3 -B -c "import round, tail" && test -s closing.md
```
