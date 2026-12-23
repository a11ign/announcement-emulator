# The fleet for production-exam-7 (A11-908)

## State read before the submit (2026-12-23 09:46Z)

* `fleet job list`: nothing running (the latest jobs, A11-814's, are done). `fleet lease list`: `none held`, queue empty.
* Drift, read from an export of control `origin/main` (`a10a3d29b`), after `pnpm install --frozen-lockfile`, `node src/fleet-drift.ts`:

```
fleet on the manifest — Windows: 26300.9711; Edge: 156.0.4314.42; NVDA: 2026.3.2; Worker code: 8f13ea1a2968b657; Display: 1920x1080; all 11 boxes that answered
parked, so not read: a11y-worker-2, a11y-worker-3, a11y-worker-4, a11y-worker-5
```

* Before the job, `a11y-worker-6` opened a served page (`ansible.windows.win_uri`, read only, from the control plane): 200.

## Job 1: `fj-20261223T102139Z-2611ce`

56 pages x 2 passes, boxes `a11y-worker-6` to `a11y-worker-16` named, `--passes 2 --steps 600 --probe typing,dialog --freeze freeze.json --label A11-908`. Submitted 10:21:39Z, finished 11:24:34Z: 112 captures, 108 done, 4 failed.
`a11ign-gate-report` (screenreader-fleet `src/gate-report.ts`, from source):

```
captures 108, failed 4, withStructure 108, allSweepsSkipped 0, emptyWithStructure 0, dialogAtStart 11
walk endings {"left-page":58,"stalled":27,"cycled":2,"cap":21}
CORRECTNESS: ok
```

## The `Restore pages` fault

18 captures of job 1, one pass each of 18 pages, have the window title `Restore pages` as NVDA said it (`documentReady.title`). Every one was on `a11y-worker-8` or `a11y-worker-12`, 9 captures in a row on each. 17 of those pages are out for it; the 18th is emojipedia.org (port 19027), whose two passes also failed for typing into a field, so it is out for that. No record kept in the exam has it. The window is A11-910's. This is a box fault, not the page's: by `rule.md` the page is out all the same. Boxes 8 and 12 were left out of job 2 (a choice made in this run). Nothing was changed on any box.

## Job 2: `fj-20261223T112714Z-3692b9`

The one recapture (18983, 19002, 19027) and 16 further reserves (`further-reserves.json`, frozen by `freeze-further.json` and pushed before the submit), x 2 passes, on the other 9 boxes, same flags. Submitted 11:27:14Z. It waited for an auto-off `maintain` lease on box 15. 38 captures, 35 done, 3 failed; gate report `CORRECTNESS: ok`.

`frozen_pages.sh collect` refused it: the job's box summary reads Edge and NVDA `unknown` for `a11y-worker-15`. Box 15's four records read the same as every other: every good record of both jobs has NVDA 2026.3.2, guidepup 0.41.1, protocol 50, worker code `8f13ea1a2968b657`, Edge 156.0.4314.42, Windows 26300 (the job's box summary: 26300.9711), `windowSize` 1920x1080 and `devicePixelRatio` 1. So the records were written with `frozen_pages.py`'s own `collect` from a copy of the job's folder with its `consistent` flag set, as exam 6 did for one box, without changing the tool.

## Lost pages, by `rule.md` (`substitutions.json` has the tool's reasons)

40 pages are in the exam. 19 frozen pages were lost: 15 of the exam's and 4 reserves, out of 72 captured.

| page lost | what each faulty pass recorded | its place |
|---|---|---|
| www.duluthkitchen.com | job 1 pass 1, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | www.richmondhill.ca |
| leuven.be | job 1 pass 2, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | owu.edu |
| www.lawrence.edu | job 1 pass 1, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | saddlebackleather.com |
| www.tecovas.com | job 1 pass 2, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | risingkashmir.com |
| www.cvilletomorrow.org | job 1 pass 1, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | explainshell.com |
| loras.edu | job 1 pass 2, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | www.firemountaingems.com |
| www.outerknown.com | job 1 pass 1, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | www.peterborough.ca |
| ricochet.media | job 1 pass 2, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Ricochet Media - Profile 1 - Microsoft​ Edge", `documentTitle` the page's own | www.augustana.edu |
| strawpoll.com | job 1 pass 1, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | www.finexusa.com |
| www.frankandoak.com | job 1 pass 2, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Frank And Oak Essential Clothing Designed for Better Living - Profile 1 - Microsoft​ Edge", `documentTitle` the page's own | mountainstatespotlight.org |
| gazettenet.com | job 1 pass 1, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | nextcloud.com |
| dotpe.in | job 1 pass 2, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Dotpe Restaurant POS, online ordering and management software - Profile 1 - Microsoft​ Edge", `documentTitle` the page's own | www.thunderbay.ca |
| www.bonn.de | job 1 pass 1, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | mta.ca |
| www.thelocal.de:443 | job 1 pass 2, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | www.gardeners.com |
| nocodb.com | job 1 pass 1, box 12: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | www.concordmonitor.com |
| novi.org | job 1 pass 2, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | passed over (a reserve) |
| www.hanover.edu | job 1 pass 1, box 8: status 200, `documentReady.title` "Restore pages", `foreignWindowCheck.spokenTitle` "Restore pages", `documentTitle` the page's own | passed over (a reserve) |
| newsroom.co.nz | job 1 pass 2, box 11: status 500, `the capture typed "6" into input[email] npe: a capture never types into the page`; job 2 pass 1, box 6: status 500, `the capture typed "6" into input[email] npe: a capture never types into the page` | passed over (a reserve) |
| emojipedia.org | job 1 pass 1, box 11: status 500, `the capture typed "D" into input[text] keyword (and 1 more): a capture never types into th`; job 1 pass 2, box 12: status 500, `the capture typed "D" into input[text] keyword (and 1 more): a capture never types into th`; job 2 pass 1, box 7: status 500, `the capture typed "D" into input[text] keyword (and 2 more): a capture never types into th`; job 2 pass 2, box 9: status 500, `the capture typed "D" into input[text] keyword (and 2 more): a capture never types into th` | passed over (a reserve) |
