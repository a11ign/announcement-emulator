# A11-937, step 1 (part): 18513's scroll cause, and how far the landmark search got

Measurement only: no Foresay or package code changes. `middleware/results/dev-loop/a11-937/closing.md` gives each of the four pages' state with its fleet job IDs; 18513's cause is confirmed, the other three are not explained. The scripts beside it serve and cut the saved pages, which stay on the agents host.

The block checks that the saved-pages server of this folder imports beside `frozen_pages.py` and fills its two page scripts.

Acceptance:

```bash
cd middleware/results/dev-loop/a11-937 && python3 -B -c "import cut_pages as c; assert '%' not in c.report_script(True).split('function send')[0]; assert c.INLINE_SCRIPT.findall('<script src=a></script><script>x</script>') == ['x']" && python3 -B -c "import round, tail" && test -s closing.md
```
