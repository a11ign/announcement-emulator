# `unexplained, stops` on macOS (live): over 2%, not judged unit by unit (A11-739)

Both macOS readings have one class over 2%: `unexplained, stops`, 118 of 2066 units (5.7%, Chromium 160) and 116 (5.6%, 159). By pages: allbirds.com 91 (89 on 159), languagetool.org 9, dallasobserver.com 7, mo.gov 5, coloradocollege.edu 5, parachutehome.com 1.

The rule asks for each unit to be judged with the fleet's records and an untouched frozen copy walked with Tab. **That was not done**: the exam had a 3 hour budget and the verdict is fixed by the Linux frozen readings, which have no class over 2% (the macOS bar is reported beside it). So `production_exam.py verdict` says "Foresay's" for these units only because none of them is on a page the fleet was unsteady on; that is a default, not a judgement.

What the figures say, for the next reader:

* allbirds.com is 94.8% / 97.4% on the Linux frozen copy and 47.4% / 59.1% on macOS live: 91 of the 118 units are one page, and the frozen copy of it agrees. The macOS reading is of the live page (a runner cannot reach the copies), so this is a difference between the live page and its copy, or between macOS and Linux, and this exam cannot tell which.
* The other five pages hold 27 units between them and read 88.8% to 100% on the Linux frozen copies.
* Without allbirds.com, 27 of the 118 units remain.

This is the open question the macOS verdict leaves: **macOS (live) not met**, with this class and the figure (79.8% / 82.6%) both short.

## Update (A11-741): how the 118 units split

[`macos-gap/`](macos-gap/README.md) followed each unit along a chain of Linux frozen, Linux frozen at the default viewport, Linux live and macOS live (Chromium 160; 159 in brackets). The 118 (116) units of `unexplained, stops` are: **page drift 83 (89)**, all but a few on allbirds.com, whose live page opens a signup dialog that traps the Tab walk; **platform or the 70 minutes between the readings 14 (12)** (languagetool.org 5, dallasobserver.com 7, allbirds.com 2 on 160); **already missed on the Linux frozen copy 16 (13)** (mo.gov 5, coloradocollege.edu 5, languagetool.org 4, allbirds.com 2); flip-flop 4 (1); not in the figure of an earlier reading 1 (1). So the class is mostly the page, as the frozen copy of allbirds.com suggested; the first paragraph above that says this exam could not tell is now answered. The units were still not judged one by one.
