# A key the test pressed is not lost without a word (A11-1162)

The corpus walk opens no page before Foresay listens, so its key guard cannot keep `Control+Home` and the first Tab from it. A named key that a test pressed and no page told of is a `lostEvents` entry of cause `unheard`, and the measure reads such a page again.

`test_a11_1162_first_page.py` needs a Chromium and the pinned NVDA (`EMU_DOWNLOADS`), and skips without them.

## Exceptions

Done-when 2, as the ticket's Decision words it, is met where Foresay can know that a key was lost: a named key (Tab, Enter, Escape, Home, End, PageUp, PageDown, the arrows, F1 to F12, with modifiers) pressed with `press`, that no test of the same worker heard more often than it pressed it.

**Not claimed:**

* typed characters (`type`, `fill`);
* a press that failed;
* a key of a page that several tests share;
* the same rule also holds back a key heard from a page that falls in no test's window.

Nothing is said either where nothing was said of silence before: a browser Foresay never reached, a runtime that failed, or a runtime bundle of before with no `byKey`.

The measure reads a page again for a lost Tab, Shift+Tab or Control+Home only.

The five readings of 18164 could not prove the fix by themselves: the base lost a press in about 1 walk in 70 to 100. The test on the generated page (`middleware/runtime/test_a11_1162_first_page.py`) does: without the wait it loses both presses every time.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1162_first_page.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_heard_events.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_merge_shards.py' && (cd middleware && pnpm exec rstest run src/silence.test.ts src/format.test.ts src/reporter.test.ts src/corpus-open.test.ts agreement/replay_report.test.ts)
```
