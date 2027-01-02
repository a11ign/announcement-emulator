# A11-1234 step 1: a stop's reading ends when NVDA+Tab is asked, and a held thread is not a still page

In a paced agreement run whose pages file says when the box asked NVDA+Tab (`asks`) and where its walk began (`starts`), each stop's reading ends at that age, matched to the box's press by where the walk lands, and the focus announcement is still told as of the page's first stillness. In every run that reads a stop's reading (NVDA+Tab: `--report-focus`), time in which the page's thread was held is no longer counted as stillness. A run that does not report NVDA+Tab drops the reading, and says what it did. No pages file holds the two fields yet.

The tests that need NVDA's source are run by the `runtime-nvda` job; without it they skip.

Acceptance:

```bash
(cd middleware/runtime && python3 -B -m unittest test_a11_1234_asked test_a11_1030_off_screen test_a11_1142_after_the_turn)
(cd middleware/agreement && python3 -B -m unittest test_a11_1234_press_shift test_step_ages)
(cd middleware/sample-suite && ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=fixtures a11-1234-asked a11-1230-moments)
```
