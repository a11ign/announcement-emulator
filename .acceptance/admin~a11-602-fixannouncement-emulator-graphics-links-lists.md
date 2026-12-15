# A11-602: a walk left open sets aside every channel the fleet read after its sweep's first press

A11-595 set aside only the `stops` of a page whose `leftOpen` list is not empty. The fleet's sweep presses disclosures while it reads the form fields, and reads the graphics, links, lists and frames after that, then the Tab walk and the typed field. `measure.py` now keeps all eight of those channels (`formFields`, `graphics`, `links`, `lists`, `frames`, `stops`, `field`, `typed`) as `page-state`, in no figure. `title`, `headings` and `landmarks` are read before the press and are compared as before. An empty or absent list changes no row.

The block needs NVDA's source (`setup.sh`, or `EMU_DOWNLOADS`), because `test_measure.py` skips without it. Its second command fails unless all eight `LeftOpen` tests ran, none skipped, and passed. CI's runner has no NVDA source, so CI skips those eight.

The last command checks that both of `round.py`'s docstrings that state the rule no longer say only the Tab stops are out.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -c "import sys, unittest; sys.path.insert(0, 'middleware/agreement'); r = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromName('test_measure.LeftOpen')); sys.exit(not (r.wasSuccessful() and r.testsRun == 8 and not r.skipped))"
python3 -c 'import sys; sys.path.insert(0, "middleware/agreement"); import round as r; m, f = (" ".join(d.split()) for d in (r.__doc__, r.page_state_misses.__doc__)); assert "title, headings and landmarks in the figure" in m and "what was read after the first press" in f and "`stops` out" not in m and "only the `stops`" not in f, "round.py still says only the stops are out"'
```
