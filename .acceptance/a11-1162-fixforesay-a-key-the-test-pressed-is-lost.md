# A key the test pressed is not lost without a word (A11-1162)

The corpus walk opens no page before Foresay listens, so its key guard cannot keep `Control+Home` and the first Tab from it. A named key that a test pressed and no page told of is a `lostEvents` entry of cause `unheard`, and the measure reads such a page again.

`test_a11_1162_first_page.py` needs a Chromium and the pinned NVDA (`EMU_DOWNLOADS`), and skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1162_first_page.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_heard_events.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_merge_shards.py' && (cd middleware && pnpm exec rstest run src/silence.test.ts src/format.test.ts src/reporter.test.ts src/corpus-open.test.ts agreement/replay_report.test.ts)
```
