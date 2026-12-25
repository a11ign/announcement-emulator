# What the older page server had already cost (A11-941, step 2)

Development pages, SEEN. Pages and ports only; no address of the host.

**No record of the three primary rounds was served a page that is shown to differ from the one `main` serves, so none is replaced.** 252 records were served by code without the cookie change (A11-865). None lacked any of the other five changes in a way that touched its page.

## The service now

The Owner installed the follower from `main` at `42fa006` (`serve.json` names `server.commit`; control's unit carries the drop-in). From the follower's journal, moves no person started:

```
Dec 24 22:29:01 frozen-pages: the checkout moved 42fa006c to a97a737c: nothing the server runs changed, so it was not restarted
Dec 24 22:44:01 frozen-pages: the checkout moved a97a737c to 0bdbf216: nothing the server runs changed, so it was not restarted
Dec 24 23:14:01 frozen-pages: the checkout moved 0bdbf216 to 5a55396a: nothing the server runs changed, so it was not restarted
```

No file the server runs has merged since the install, so no move with a restart is in the journal. That path is held by the test instance in `test_follow_service.py` (`AMergedChangeIsLiveWithoutAHand`), which passed on this host.

## The six changes

| change | records it touched |
|---|---|
| cookie lifetimes (A11-865, `caa078d`) | 252: the tables below |
| Osano banner blocked (`b95e44d`) | none today: 18527, 18628, 18660 and 18663 were captured again by A11-872 with it |
| Bob's Red Mill without its form library (`de9ed4b`) | none today: captured again by A11-872 with it |
| a script ends at any end tag (`3555929`) | none: no committed record's page gets other bytes for it |
| hawaii.gov's copy (`1d162dc`, A11-919) | none today: 18505 was captured again through it |
| hung-up browsers (`273a6fc`, A11-938) | none: it changes no byte a page gets |

## Records from the shared service (`frozen-pages-1920x1080-nvda-2026-3-2`)

Every record by name, with its time, job and code, is in [`records.tsv`](records.tsv).

| served by | lacks | records | pages (both passes each, `capture-host-<port>-*.f1.json` and `.f2.json`) |
|---|---|---|---|
| `5b75d6a` | the cookie change | 126 | 18100, 18101, 18102, 18103, 18104, 18105, 18106, 18107, 18108, 18109, 18110, 18111, 18112, 18113, 18114, 18115, 18117, 18118, 18120, 18121, 18122, 18123, 18124, 18125, 18128, 18129, 18130, 18131, 18132, 18133, 18134, 18135, 18137, 18139, 18140, 18141, 18142, 18144, 18145, 18146, 18148, 18149, 18150, 18151, 18153, 18155, 18156, 18157, 18158, 18160, 18163, 18164, 18166, 18167, 18170, 18171, 18173, 18174, 18176, 18179, 18180, 18181, 18182 |
| `7c3abf5` | the cookie change | 2 | 18116 |

## Records from a run's own server (exams 4 and 5)

These did not come from the service: each server ran the code of the run that started it.

| round | served by | lacks | records | pages |
|---|---|---|---|---|
| exam-4 | `5b75d6a` | the cookie change | 48 | 18500, 18501, 18502, 18503, 18504, 18506, 18507, 18509, 18510, 18511, 18512, 18513, 18514, 18515, 18516, 18518, 18519, 18521, 18522, 18535, 18536, 18537, 18539, 18540 |
| exam-4 | A11-872's tree | the cookie change | 2 | 18527 |
| exam-5 | `5b75d6a` | the cookie change | 68 | 18600, 18602, 18603, 18604, 18606, 18607, 18608, 18609, 18626, 18627, 18630, 18631, 18632, 18633, 18634, 18654, 18657, 18659, 18662, 18676, 18678, 18679, 18685, 18686, 18688, 18689, 18702, 18704, 18705, 18706, 18708, 18709, 18710, 18712 |
| exam-5 | A11-872's tree | the cookie change | 6 | 18628, 18660, 18663 |
| exam-4 | A11-919's and A11-930's trees | nothing | 4 | 18505, 18538 |
| exam-5 | A11-930's tree | nothing | 2 | 18653 |

## Which pages really differ

The cookie change alters the clock script of every page. It alters what a page does only where the page writes a cookie whose lifetime is no longer than the time from the page's clock to the capture: the old code had let that cookie die before the page could read it.

1. Each recorded answer was built by the old code and by `main`, and compared. Other than the clock script, only the five A11-838 repairs (below) and changes already captured again differ.
2. Each page was loaded once in headless Chromium, and the cookies whose `expires` was moved were counted with their lifetimes. Of 126 pages served by old code, **36** write a cookie that was dead at capture.
3. 41 pages were read by the same Foresay build from the old code and from `main`, a second pair where the first differed. A page really differs when both readings of one side differ from both of the other; a page that also differs from itself is unsteady and is not recaptured on this evidence.

The 36 pages with a cookie dead at capture:

| result | pages |
|---|---|
| unsteady: not shown to differ (19) | 18112 barnesandnoble.com, 18114 vitacost.com, 18116 bostonglobe.com, 18139 amtrak.com/home.html, 18146 pbs.org/newshour, 18173 independent.co.uk, 18501 mo.gov, 18516 tommybahama.com, 18519 parachutehome.com, 18522 dallasobserver.com, 18537 portlandmaine.gov, 18540 everlane.com, 18657 shoppersdrugmart.ca, 18663 bigagnes.com, 18678 nbcchicago.com, 18679 wbur.org, 18685 opb.org, 18688 nbcwashington.com, 18710 bitwarden.com |
| same (16) | 18117 motherjones.com, 18118 salon.com, 18122 netlify.com, 18131 canada.ca/en/services/taxes.html, 18144 abc.net.au/news, 18145 voanews.com, 18166 homedepot.com, 18170 walmart.com, 18500 providenceri.gov, 18510 memphis.edu, 18527 juneauempire.com, 18604 paris.fr, 18633 valpo.edu, 18654 vinebox.com, 18659 stumptowncoffee.com, 18676 nbcdfw.com |
| test failed on both sides: not shown to differ (1) | 18515 hickoryfarms.com |

The readings were made on 2026-12-24, when more cookies had died than at the captures of 2026-12-22. So "same" holds for the capture too, and "differs" need not. [`pages.tsv`](pages.tsv) has, for each page, the page's clock, the capture's age, the dead lifetimes and how many spoken lines differ between the readings.

**18709 expensify.com** read differently on 2026-12-24 (160 lines against 167, each side twice the same: the old code's reading has no sign-up form). Its one-day cookie was 8 s short of expiry when the box captured it, so the box was served the page `main` serves. It was captured again before this was seen (`fj-20261224T235529Z-16f698`, 2 captures, none failed, from `main` `5a55396`): the old and the new records both hold the form. The new records are not committed, since they are of a newer worker and would change the round for no difference in the page.

## The five A11-838 pages

Their repairs are not among the six changes. `rounds.txt` already says that the captured pages are not the repaired ones.

| page | records and code | old against `main` |
|---|---|---|
| 18115 businessinsider.com | 2, service, `5b75d6a` | read the same |
| 18116 bostonglobe.com | 2, service, `7c3abf5` | unsteady: one focus line, as between two runs of one code |
| 18129 fda.gov | 2, service, `5b75d6a` | unsteady: 5 lines differ, against 1 and 3 between runs of one code |
| 18143 euronews.com | none committed | - |
| 18149 regex101.com | 2, service, `5b75d6a` | unsteady by the rule, but 38 lines differ against 4 and 5 between runs of one code: the repair very likely shows. Not recaptured here |

## The comparisons of A11-933 and A11-939

Both sides of each are boxes and were served by the same server, before the service was moved by hand (19:57Z on 2026-12-24; the last job ended 19:36Z). Nothing in them is recaptured.

**A11-933** (35): `fj-20261224T162531Z-2a486f` `fj-20261224T162533Z-181efa` `fj-20261224T162534Z-3c3c47` `fj-20261224T162536Z-2e3212` `fj-20261224T162538Z-2f690e` `fj-20261224T162540Z-0fc942` `fj-20261224T162541Z-2be0c7` `fj-20261224T162543Z-0f39ba` `fj-20261224T162940Z-0b0a7d` `fj-20261224T162942Z-06561c` `fj-20261224T162943Z-25c719` `fj-20261224T162945Z-0c95fc` `fj-20261224T162946Z-2ce715` `fj-20261224T162948Z-0dd63d` `fj-20261224T162949Z-2dcda7` `fj-20261224T162951Z-24aa10` `fj-20261224T163418Z-09d943` `fj-20261224T163419Z-28c19c` `fj-20261224T163421Z-0d7952` `fj-20261224T163422Z-335c42` `fj-20261224T163424Z-256732` `fj-20261224T163426Z-02ad80` `fj-20261224T163427Z-1fad77` `fj-20261224T163428Z-3e1fc8` `fj-20261224T163430Z-1bde31` `fj-20261224T163431Z-33fa67` `fj-20261224T163908Z-13cac0` `fj-20261224T163909Z-2fa9b5` `fj-20261224T163911Z-0dd039` `fj-20261224T163912Z-29d88b` `fj-20261224T163914Z-060019` `fj-20261224T163915Z-1fcd58` `fj-20261224T163917Z-1a68ab` `fj-20261224T163919Z-116a54` `fj-20261224T172644Z-15b000`
**A11-939** (37): `fj-20261224T182322Z-0fb557` `fj-20261224T183136Z-35031d` `fj-20261224T183138Z-1885af` `fj-20261224T183140Z-048501` `fj-20261224T183141Z-25e824` `fj-20261224T183143Z-0ae323` `fj-20261224T183144Z-2c9198` `fj-20261224T183146Z-0e39e5` `fj-20261224T183147Z-3b10b4` `fj-20261224T183607Z-0e9b8a` `fj-20261224T183608Z-324933` `fj-20261224T183610Z-13e4ed` `fj-20261224T183611Z-3261e9` `fj-20261224T183613Z-165389` `fj-20261224T183615Z-109206` `fj-20261224T183616Z-2eed7b` `fj-20261224T183618Z-109625` `fj-20261224T184048Z-1bfc50` `fj-20261224T184049Z-3cd507` `fj-20261224T184051Z-2dfcf8` `fj-20261224T184053Z-21e736` `fj-20261224T184055Z-024e95` `fj-20261224T184056Z-21c456` `fj-20261224T184057Z-3c41bd` `fj-20261224T184059Z-1ab2ee` `fj-20261224T184538Z-3b79ec` `fj-20261224T184540Z-1e560c` `fj-20261224T184541Z-3e7cfd` `fj-20261224T184543Z-1edadd` `fj-20261224T184545Z-025324` `fj-20261224T184546Z-239470` `fj-20261224T184548Z-327715` `fj-20261224T184550Z-12362a` `fj-20261224T190135Z-397cdd` `fj-20261224T190137Z-1e6047` `fj-20261224T190138Z-3cf4af` `fj-20261224T193056Z-3d5d87`

## Earlier rounds, no longer read

All captured before all six changes.

- `frozen-pages`: 2026-12-15.
- `frozen-pages-1920x1080`: 2026-12-17.
- `frozen-pages-1920x1080-steady`: 2026-12-19.
- `production-exam-4`: 2026-12-19.
- `production-exam-4-a11-765`: 2026-12-20.
- `production-exam-5`: 2026-12-21.
