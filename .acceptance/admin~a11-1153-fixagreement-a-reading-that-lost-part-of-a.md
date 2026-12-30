# A11-1153: a reading that lost part of its page is taken again, never scored as whole

A reading whose own signals say it lost part of its page (a Tab the runtime did not hear, a page that went away before the walk's last Tab, a second reading of the lists ended by a closed page, and for older reports more than 11 lost key presses) is taken again once. Lost twice, the page is `not read, it lost part of its page`, named in the pass's summary and not scored. `lostEvents` now counts lost key presses by name. The cause of the reading that prompted it is in `middleware/results/dev-loop/a11-1153/report.md`.

`test_measure.py` skips without NVDA's source: set `EMU_DOWNLOADS` where the checkout's default does not hold it.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page_repeat.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_lost_pages.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_lost_events.py'
sh -n middleware/agreement/dev_loop.sh
sh -n middleware/agreement/production_exam.sh
```
