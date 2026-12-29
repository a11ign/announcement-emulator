# A11-1127: Foresay's lists are read as NVDA's jumps scroll the page

The option `scrollAsNvda` and the call `readListsAsNvda(page)` read the lists from the live page, scrolled as NVDA's quick-navigation keys scroll it. A run of the development loop or of an exam gives the list figure with and without the option.

The readings of the saved pages and the fleet capture need the agents host and the fleet and are not part of the block. `ListsAsScrolled` skips where NVDA's source or a browser is not there.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1127_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1127_scrolled_lists.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweeper.py'
pnpm --dir middleware exec rstest run src/lists-as-nvda.test.ts src/config.test.ts src/runtime.test.ts src/reporter.test.ts
```
