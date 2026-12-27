# A replay reads only the pages asked for

`compare_replays.py` cuts each page asked for out of its recording (`middleware/runtime/page_rows.py`), replays it alone and keeps the answer by page, so a page already answered is never replayed. `replay.py --page <n>` replays one. A page alone says what it says in its whole recording: `middleware/results/dev-loop/a11-1047/page-alone.md` has 33 of 33 pages the same.

`test_a11_1047_page_alone.Alone` needs NVDA's source and is run by the `runtime-nvda` job; without it it skips.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_replays.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_changed_pages.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1047_page_alone.py'
```
