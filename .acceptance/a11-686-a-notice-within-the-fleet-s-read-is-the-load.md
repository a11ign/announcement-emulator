# A11-686: a notice that opens before the fleet's NVDA reads the page is the `load`

A modal dialog alone that opens within `NOTICE_BEFORE_THE_READ_MS` (10 s, below the fleet's earliest structure sweep of 12.3 s over rounds 2 and 4) of a state's start replaces the page as the state's tree, so its `load` sweep is of the notice, in `keep_in_state` and in `late_tree`. One that opens later leaves the page (A11-606). The record carries `noticeAfterMs`, and the report note says how long after the page the notice opened.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_empty_load_sweep test_form_fields_links test_aria_hidden
cd .. && pnpm exec rstest run src/format.test.ts && pnpm run typecheck
```
