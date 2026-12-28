# Readings that are read again (A11-1064)

`dev-loop/README.md` is to link to this.

A reading is checked against its own page (`agreement/own_page.py`), never against the fleet's records or a score. It is not valid where:

* its load was swept from a dialog that no tree from before the first key had the focus in (`tree.rooted`), and a kind the page holds outside the dialog is not listed;
* a list is empty, the census of its tree counts that kind (headings, links, graphics, landmarks), and the walk of that kind did not finish (`cutShort`);
* next to nothing was found on a page with content (`nearlyEmpty`);
* its load was never swept.

An empty list from a finished walk is a reading: an element NVDA's walk never stops at is not in the order it reads (18171 has one such landmark).

`dev_loop.sh` and `production_exam.sh read` read a failing page once more, in one batch with one worker, a new browser and a new runtime. The second reading takes the first's place, in a replay too. A page that fails again, and one in a reading that makes no repeat (macOS, a replay of an older recording), has the status `not read, its lists contradict its own page`: its units are neither agreed nor missed, and count against coverage. A repeat that cannot be trusted (no report, a runtime that was killed, another Chromium build) is dropped, and its pages keep their first reading.

`dev-figure.txt` or `only-pages.txt` says for each build `Readings repeated: N (ports)`, also when N is 0, and `Not read, by name: ...` where there are any. `repeated.json` beside a reading lists each page's address, the reasons and whether the second reading was valid.
