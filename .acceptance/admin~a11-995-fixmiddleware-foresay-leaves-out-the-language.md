# Foresay names a language where the boxes do (A11-995)

A document with no `lang` and no content language has the browser's first language (`axtree.py` `document_language`), and the runtime walks the lists in the fleet worker's order (`q3/sweep.py` `WORKER_ORDER`).

The pages read before and after are in `middleware/results/dev-loop/a11-995/closing.md`. They need the agents host and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_995_language.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_809_page_words.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_incremental.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_under_a_plan.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_from_the_end.py' -k TheOldWalkIsTheDefault
```
