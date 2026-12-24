# A11-937, step 1 (part): 18513's scroll cause, and how far the landmark search got

Measurement only: no Foresay or package code changes. `middleware/results/dev-loop/a11-937/closing.md` gives each of the four pages' state with its fleet job IDs; 18513's cause is confirmed, the other three are not explained. The scripts beside it serve and cut the saved pages, which stay on the agents host.

The block runs the tests of the saved-pages server (inline scripts are removed whatever their end tag holds, and only a known report kind writes a file) and imports the other scripts.

Acceptance:

```bash
cd middleware/results/dev-loop/a11-937 && python3 -B -m unittest test_cut_pages && python3 -B -c "import round, tail" && test -s closing.md
```
