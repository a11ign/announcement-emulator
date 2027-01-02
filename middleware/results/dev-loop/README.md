Every figure on this page is a DEVELOPMENT figure on SEEN pages (the frozen copies of the pages of rounds 2, 3 and 4, the PRIMARY set, and those rounds' live pages, the secondary set), never the production figure. The pages were read by the fleet before this loop began, and the loop was fitted to them, so their figures flatter the middleware. The production figure is a fresh held-out round, the final exam, which is a separate ticket. Nothing here goes into `supported-versions.json` or the middleware README.

# The development loop (A11-627)

One run fixes, measures, and fixes again, against the fleet captures already committed (`../frozen-pages/`, `../agreement-round-4/`, `../agreement-round-2/`, `../agreement-round-3/`), instead of one ticket and one fresh round for each batch of fixes.

**Primary and secondary.** The frozen pages (`../frozen-pages/`, A11-630) are the development pages saved once and served as the same bytes to the fleet and to Foresay: nothing drifts, so they are what a fix is judged on, and their figure is told first. The live pages of rounds 4, 2 and 3 are reported beside it and never keep or drop a fix (the ticket's Decisions, A11-627): round 4's captures were the primary set until the frozen pages landed, and rounds 2 and 3 were hours old when the loop first read them. A line of `rounds.txt` with the word `secondary` is such a round.

## Strict agreement (A11-1299)

Under the figure, `dev-figure.txt` has the lines of [strict_agreement.py](../../agreement/strict_agreement.py), for each reading and set, each on its own line. An exam has them in `strict.txt` and `strict.json` of its results folder.

| line | what it is |
| --- | --- |
| exact agreement | the figure above: matches of the units compared |
| coverage | units compared of all of NVDA's units |
| strict agreement | matches of **all** of NVDA's units, so that one not compared counts as a miss. A unit NVDA's two captures disagree on (`fleet-differs`) is one, and is said apart as disputed |
| pages with no miss, walks with no miss | at least one unit compared and none missed; a walk is one list, or the Tab walk, of one page |
| words missing, words not expected | words only one side has, and in brackets the phrases that have any. A phrase of Foresay's that stands against no unit is not expected. The line says how many of those words are where NVDA was not asked: past the last stop the fleet's Tab walk reached, unless that walk came round, and in a field the capture typed nothing into |
| against | units won, lost, newly compared and no longer compared since the pass `miss_groups.py previous` names, by both tables of units |

A pass with a page missing (no fleet reading, lost, or served differently) or a walk cut short begins `INCOMPLETE`, names the pages by port, and prints no percentage of agreement or coverage. A count a pass scored before A11-1299 lacks is `not recorded`, never 0. Made-up pages (A11-1298, `agreement/rule_pages/figure.json`) are a section of their own and in no number of real pages.

## Rounds kept on this host (A11-1238)

Exam 8's 44 pages and the 386 learning pages of `wide-set-1` are secondary rounds whose files are not committed. Each set has a figure of its own in `dev-figure.txt` (`production-exam-8`, `wide-set-1`) and neither judges a fix. The words of a `rounds.txt` line:

* `secondary`: reported apart.
* `asked`: read only where `--also <set>` names its set, or `--only` asks for one of its pages. A set is the first name of `snapshots=`.
* `snapshots=<folder>`: the home of its saved pages under `~/.local/share/a11ign`, one name or two (`wide-set-1/a`).
* `kept=<folder>`: the folder there that holds its records archive, and its manifest and job notes where the round has none committed. A round with no committed `frozen-pages.json` reads its home's, which must list the pages and ports of the `accepted.json` beside it.

| command | primary | exam 8 | rounds 2 to 4, live | wide set |
| --- | --- | --- | --- | --- |
| `--full` | yes | yes | yes | no |
| `--full --primary-only` (what the compute server passes) | yes | no | no | no |
| either, with `--also wide-set-1` | as above | as above | as above | yes |
| `--only <ports>` | pages asked for and guards | pages asked for | no | pages asked for |

`--also production-exam-8` works beside `--primary-only` too. A kept round whose files are missing ends the pass before it takes a turn, naming the round and the file; where `AE_COMMITTED_RECORDS_ONLY` is set (CI) it is left out and that is said. A pass that only scores, and a replay, score a kept round only where the readings hold its pages.

A pass's own server gives each page of these homes the port its `serve.json` records (`frozen_pages.py serve --recorded`): a removed page's port stays unused. The standing server serves exam 8's home and none of the `asked` ones, and keeps its strict check: a home with a snapshot removed is refused there. One process holds the `readers.lock` of every home of a pass until it ends.

## Page servers and ports (A11-873)

**Leave these ports alone: 18500-18541 (exam 4, `production-exam-4-a11-765`), 18600-18719 (exam 5, `production-exam-5`) and 19040-20299 (exam 8, `production-exam-8`, and the four homes of `wide-set-1`, A11-1238).** The shared service serves those of exams 4, 5 and 8 all the time, beside its own home (A11-1059: every home `rounds.txt` names with `snapshots=` and not `asked`), so a pass borrows it and starts no server; the wide homes' ports are a pass's own, for as long as it reads them. `sh middleware/agreement/frozen_pages.sh check-pages` says of every development page whether it answers, and exits 1 where one does not. A run that serves those homes for work of its own takes ports from 21000-29999 (21500 and 21600, say), from a folder of its own that holds a `snapshots/` of links to the home's (`ln -s <home>/snapshots/* <folder>/snapshots/`), with its `--out` file in that folder: `frozen_pages.py serve --base-port` over the home's own `snapshots/` is refused where the home's `serve.json` records other ports (A11-1241). Above 32768 is where the kernel gives ports from, and `dev_loop.sh` takes its download mirror's port there.

Where the service does not serve a home, a pass starts its own server, as below. The service is borrowed even where it answers differently from the pass's working tree, and the pass names the first such request: it is read as it runs from `main`, as the first home always was (A11-722). A pass that finds a port of these held does not fail at once. A server that answers every recorded request of the pages the pass reads as the pass's working tree would (status, content type, content security policy, body) is borrowed, named, and left running: the browser gets the same bytes from the same address, so the figure is not changed. Anything else is waited for, 10 minutes for each home (`DEV_LOOP_PORT_WAIT`, in seconds), with its PID, command and systemd unit named; then the pass ends with exit 1 before any reading. A reading during which a borrowed server was replaced or stopped is not kept.

## When to read what (A11-876)

* **Fix and test on the failing pages**, with `--only` (`dev_loop.sh` to read them, [`replay_pass.sh`](replay.md) where the change is the predictor's alone).
* **One full pass after a batch of fixes**, made by the Owner or by a ticket that says so: `--full "<why>"`.
* **Comparing two trees** (`compare_replays.py`, A11-1034): the ticket's pages, plus the pages where the change fires, then the pull request; the next full pass proves the rest. It refuses a whole pass unless `--whole "<why>"` says why.
* **A ticket's acceptance asks for its pages' before and after**, not for a new figure.
* **The keep rule** (below) judges the batch's full pass, not each fix.
* **A change to a rule names its construct** (A11-1093) and reads the pages that hold it, beside the ticket's own pages: below.

## Guards chosen by the rule's construct (A11-1093)

A fix is judged on its failing pages, and a page that holds what the rule decides can break unseen where none of the guards holds it. So **a change to a rule names its construct in the pull request and reads the pages this lists**, beside the ticket's own:

```sh
atomaut budget run --name=construct-guards -- python3 middleware/agreement/next_batch.py guards <construct>
```

| Construct | A page holds it where |
| --- | --- |
| `image-in-link` | an image with no name is inside a link that has an address |
| `busy` | an element other than a document is marked `aria-busy` |
| `first-stop-not-first-focusable` | the boxes' first Tab stop is another control than the first focusable node of the document |

Where no construct says what the change touches, add a row to `CONSTRUCTS` in `middleware/agreement/construct_pages.py`, and one here.

The first line it prints is the ports, as `--only` takes them. The second says how many, of which pass and build, and **which pages could not be judged, and why**: they are not proven free of the construct. It reads the last full pass on the host (`dev-loop-last-full.json`): for each page, the last loaded tree of the newest build's recording whose read had ended by the first key, and for the boxes' words the pass's units table. The first question of a pass takes about a minute on one core; what a recording says is kept, so the next takes seconds. It prints ports and counts only (ADR 0047).

Where it lists more than 24 pages, replay them all (`compare_replays.py`, the pages named) and read only those whose answers differ.

## From a merged batch to the next tickets (A11-1015)

`middleware/agreement/next_batch.py` takes a run from a merged batch of fixes to the next tickets. A run does it in this order:

1. Fetch, and stand on `origin/main` with a clean tree. Run `python3 middleware/agreement/next_batch.py batch`. It starts nothing. Status 3 (nothing merged since the last full pass can move a figure) or 5 (a pass for this batch was already read) means there is nothing to do. 4: a full pass or an exam runs or waits, so ask again later. 2: what it says is in the way.
2. Export the open tickets to a file through the tracker's connector: every ticket of the team that is not completed or canceled, with its description, as a JSON list of `{"key", "title", "text"}`.
3. Start the pass so that it outlives the session, and outside any lease: `atomaut process start --name=next-batch --limit=3h -- python3 middleware/agreement/next_batch.py start <out dir> --tickets <file>`. Then write a `working` outcome whose `until` is the end that the pass says as it starts (`atomaut process log next-batch`). Never wrap it in `atomaut budget run` or `timeout`. It runs one `dev_loop.sh --full` and ends with the report.
4. When it has ended, export the open tickets again and run the report again, into the same out dir, since the list is over an hour old by then: `python3 middleware/agreement/next_batch.py report <out dir> --before <out dir>/before --tickets <file>` (`start` keeps there what the report reads of the pass before, since the pass's tidy may remove that pass). `report` also reads two passes that were made without `start`.
5. File the texts of `next-batch.json` (`tickets`: `title`, `description`, `priority`, `repo`). A session that has `file_ticket` calls it once for each. A ticket run may not call the board's tools: it writes `writer-request.json` in its ticket's folder, at most 3 entries, each asking for the ticket to be filed as written, and names a fourth in its outcome.
6. Quote no page text in a pull request or in anything public: `next-batch.md` and `next-batch.json` quote third parties' pages and stay on the host (ADR 0047).

The command never files, publishes, touches a box, changes a pin or starts an exam.

**One pass for one batch.** `start` records it in `~/.local/share/a11ign/dev-loop-batches/<commit of the last full pass>.json` before it starts, and `dev_loop.sh --since <commit>` ends before the build where another full pass has been named since. The record holds while its process lives or its loop home has a reading of that name. To read a batch a second time, remove the file the refusal names and give the pass a `--pass` name of its own.

**Misses by rule (A11-1051).** A rule is a row of [rules.md](../../docs/rules.md). `nvda_rules.py` places each missed (unit, build) of the pass and of the last exam on a row by what differs between the two texts, which is its symptom and not an established cause; a miss it cannot place is `no rule known`. The report counts them by rule, rules fixed before first. A rule was fixed before where `nvda_rules.HISTORY` names a ticket (the past; not added to) or a `fix(` commit carries the line `Rule: <id>`, so every fix commit carries it.

**The last exam.** `--exam production-exam-<n>` names it; without it, it is the one of the highest number with a committed Linux figure for each build. Its figure and coverage stand beside the development figure, since they are of pages Foresay had not seen. Its misses are read from `~/.local/share/a11ign/<exam>/units/units.jsonl`, and are as Foresay was at the exam's commit. A page that is in the pass too is counted from the pass. Where the table is not on the host, the report says so and counts the pass alone.

**What a ticket text holds.** One rule, at most four texts: rules fixed before that still miss, then the others, most units first, and always one for `no rule known` where it has a unit. Each names the rule's place in the source, what Foresay does there, the earlier tickets, and every unit of the pass and the exam by reference; a text is held to 7000 letters by cutting the units' words, whole pages first; no reference is cut, so a rule with very many units on very many pages can pass 7000. A rule gets no text where an open ticket has the line `Rule: <id>` (`Rule: no rule known` for that one), or where open tickets cover all its units: a ticket covers a unit that its title or text names, or a page whose port its title holds where it names no unit of that page. A ticket that only says the rule's id is named beside the rule and covers nothing: read it before filing. The units lost since the pass before are in the report and are marked in their rule's text. The pull request named beside one is a pointer, never its cause.

## Waiting for a reading's turn (A11-947)

**At most two readings run at once on this host, with no more than 6 shards together** (below). **Call `dev_loop.sh` directly, with `--wait <seconds>` where another may be reading** (`dev_loop.sh <out> --only ... --wait 1800`). Never put it under `atomaut budget run`, and never write a `flock` of your own round it: a run that waits inside a lease holds the cores and memory that a running reading needs.

**The compute server has no such turn** (A11-1197): where its cluster's queue is named, readings run side by side and the queue alone holds their copies back ([side by side](a11-1197/side-by-side.md)).

* The script waits for its turn **before** it asks the board for anything, and says whose reading it waits for (ticket, PID, command, how long). It then asks for its own lease, `foresay-reading`, starting with no fewer than 2 copies for `--only` (3 cores) and 4 for `--full` (5 cores).
* **What the lease holds follows the shards** (A11-947, A11-1090). A shard is a copy, and copies and cores are two figures: a copy uses 1.2 cores (`COPY_CORES_PERCENT` in `middleware/agreement/budget.sh`, from [A11-1069](a11-1069/copies.md)). The lease asks for the cores of the copies, rounded up, and for the memory they use together (`COPY_USES_MIB`, 1037 MiB each, the 8 copies of A11-1069) with room for one of them to grow to its limit (`COPY_MIB`, 2304 MiB since [A11-940](a11-940/step-2.md)). There are as many copies as pages read (for `--only`, the pages asked for and the guard pages), at most 8, fewer where `WORKERS` or `SHARDS` take fewer, and no more than the free memory less 8 GB holds (the pass's own `MemoryHigh`), so that no core is booked for a copy that will not start: 8 copies ask for 10 cores and 9.3 GB, 2 (`SHARDS=2`) for 3 cores and 3.3 GB. With `SHARDS=1` the workers share one limit, and `COPY_MIB` is asked for each. Do not name a figure yourself. Where the board grants less, the reading takes the copies that the cores (rounded down) and the memory carry, and its opening line says so.
* **`SHARDS=9` to `16`** reads in more than 8 copies, for a pass alone on a quiet host: 12 ask for 15 cores and 13.4 GB, 16 for 20 cores and 17.4 GB, by the same rule. It waits to be the only reading. It is lowered to what the lease carries; a larger number is lowered to 16. Its time is not kept as the next pass's. With no `atomaut` it is lowered by memory and by another reading alone.
* **Readings start in the order they arrived** (A11-1170). Each takes a place in line as it starts and keeps it until it has a slot, so while the first waits for its lease no later one asks for a lease, and one that loses its turn is still first. An earlier reading whose loop home is busy is passed over, unless it must be alone.
* `--wait 0`, the default, is refused at once (status 2) where the reading cannot start now, also behind a reading that only waits, which it names. A wait that runs out ends with 75, and nothing was read. `--wait` does not count the time the board takes to give a reading its own lease, but it does count the time behind an earlier reading that waits for one.
* Started inside a lease while another reading runs or waits ahead of it, it ends at once with status 2 and that reading's name, whatever `--wait` says.
* **`production_exam.sh read` waits in the same line** (A11-1177), for `LOCK_WAIT_SECONDS` (1200), with the same statuses, and asks for one lease for the whole reading, which its shards share.
* Without `atomaut` (CI, another host) it waits the same way and reads with no lease.
* **What still comes out of order:** `unexplained_split.sh` takes the slots with no place, so it can cost the first in line one turn (it keeps its place). A branch from before places takes none until it merges `main`. A reading that passed over one whose home was busy, and still waits for its lease when that home comes free, can take one slot ahead of it. A reading that ends with 77 keeps its old number: it is ahead of every reading that came after it and still stands in line, and it waits to be alone. Exception: a later reading that had already left the line when the 77 came may take one slot first. And the first in line holds up the ones behind it for as long as it has no slot, although one of them could have had one: while it waits long for its lease, or, once it has it, for a build of its own working tree to end.

### A few held-out pages (A11-1177)

`dev_loop.sh` reads development pages only. **Held-out pages are read by `production_exam.sh read`**, in an exam home of the ticket's own whose page list holds only those pages:

```bash
# $H/frozen-pages-real.json: the list of the set's home, cut to the pages wanted. $H also holds that home's serve.json, and the projects `production_exam.sh build` makes there
EXAM=wide-set-1 FROZEN_HOME=$H DEV_LOOP_BUILDS=160.0.8195.19=1.66.0 LOCK_WAIT_SECONDS=1800 sh middleware/agreement/production_exam.sh read frozen 160.0.8195.19
```

* **Fewer than 20 pages is a few** (`PAGES_BAR`: an exam that compares fewer fails by its own rule). No option says so: the script counts the list of the side it reads. 20 pages or more, or a list it cannot read, is an exam, which is read alone.
* It takes one slot and runs beside another reading, at most **3 copies** and no more than pages, in a scope slowed at 2304 MiB (`COPY_MIB`) for each copy. `SHARDS` can only lower that; a larger number is lowered to 3, and the opening line says so. A replay or `why.py` does not wait for it.
* Call it directly, never under `atomaut budget run`: it waits in line for its turn and asks for its own lease.

### Two at once

The limit is `READINGS_AT_ONCE` (2) and `SHARDS_AT_ONCE` (6) in `middleware/agreement/reading_turn.py`, the one place for both. 6 is the number of shards that was proved ([`a11-947/proof.md`](a11-947/proof.md)); a later proof may raise it.

* **The first reading takes what it takes** (up to 8 shards). A second starts beside it only where at least 2 of the 6 are left, and takes no more than those. A reading of 5 or more shards therefore runs alone. **Give `SHARDS=3` to an `--only` run** so that another can read beside it.
* **What runs alone:** a `--full` pass (it is never narrowed: it waits), an exam (`production_exam.sh read` of 20 pages or more), `unexplained_split.sh`, and `follow_service.py`'s restart.
* While a `--full` pass or an exam is being read, `compare_replays.py` and `replay_pass.sh` wait for it to end before they start, and one already running finishes the recordings under way and starts no other until then (A11-1036).
* **Each reading has its own `DEV_LOOP_HOME`.** A second one in the same home waits. From a ticket's worktree, a home of another ticket or of the Owner is refused ([replay.md](replay.md), A11-1032).
* **A script from before two could run** (a branch without this) never reads beside another: the second slot is taken only beside a reading that wrote its line in the lock file.
* **What the two share:** builds from one working tree take turns. A page server that a reading starts for an exam's home runs in a scope of its own and ends itself once no reading uses it. Where the other reading's server answers differently from this working tree, the reading gives its lease back and waits to be alone. Older passes are tidied only when no other reading runs. A reading that starts beside another is slowed at twice its leased memory.

**How long a pass takes is said, not guessed.** As it starts, `dev_loop.sh` (and [`replay_pass.sh`](replay.md)) says how long the pass is expected to take and the time it should end, from the last pass's time a page and the copies it starts (for a replay, the cores it has) (`pass_time.py`; the figures are in `~/.local/share/a11ign/dev-loop-pass-times.json`, one file for every loop home). Until a pass of that kind has been timed it says that it is not known. A file of figures that cannot be read is named, with the reason, and left as it is for you to repair or remove; the pass goes on. **Do not wrap either script in a `timeout`**: a guess that is too short loses the pass.

A reading in copies (`SHARDS` above 1) says it from **each page's own last time** instead (A11-1150, below), and falls back to the time a page where no page of the set has one.

## The copies take pages from a queue (A11-1150, A11-1194)

With `SHARDS` above 1, a **copy** is a loop that takes one page at a time, when it is free, from the pages of **every build of the pass** (`page_queue.py`, a queue for each build and one order across them): **the slowest first**, by that page's last time, and before them the pages with no time. A tie goes to the build named first. Each page is a run of the corpus of its own, in the copy's project for that build, with that build's browser, its own runtime and memory limit. Copy minutes go idle only at the end of the pass. Each build keeps its own readings folder, report, failures and spoilt-reading rules: it is checked and kept once the queue is read, after its repeated readings, so a build that fails leaves the others. A build that cannot be prepared is left out of the queue. The copies are no more than `SHARDS` and the pages of one build. With `SHARDS=1` (the batch path) the builds are read in turn.

* **A page's time** is the wall time of its whole run. It is kept in `~/.local/share/a11ign/dev-loop-page-times.json`, one file for every loop home, by build and by the page's address with `capture-host` in it, when a build's reading is kept (not for a `DEV_LOOP_COPIES` reading). A page with no time in this build takes another build's. A file that cannot be read is named and left as it is, and every page then counts as unknown. It stays on the host.
* **Filling it from a kept reading:** `python3 middleware/agreement/page_times.py seed <readings dir> --pass-json <out dir>/pass.json` takes each page's test duration from the `report.json` files.
* **The expected end** gives the known times of every build's pages to the copies in queue order, an unknown page counting as its build's median, and adds what the last pass of that scope took beside its reading. `pass.json` holds it as `expectedSeconds`, beside `wallSeconds`.
* **A copy that dies.** A page's run is dead where it left no reading, its runtime failed, or its loop ended with the page. The page goes back to the front of the queue once, for another copy (one more loop is started where none is left), the dead run's folder is moved out of the build's batches, and the log says `copy <n> died on page <port>: read again by copy <m>`. A second death stands: with no reading the build is not kept, and with a failed runtime it is spoiled and its recordings are kept apart. The limit on processes killed for memory is counted for each build by itself. Each page of the set has exactly one run in the reading, or the build is not kept.
* **As each build is finished** the reading prints `idle copy-minutes in <build>: <n>` (the copies times the span from the queue's first page's start to its last page's end, less the time on pages, told of the build whose page ended last and 0 for the others, so that the builds add up to the pass's figure; also `idleCopyMinutes` in `pass.json` and `foresay_idle_copy_minutes` in the monitoring), and names **the three slowest pages** by port with where their time went: before the lists, the load's lists, the second reading of the lists (`asked`), and the rest (Tab walk, Escape, typing). The two list sweeps can overlap, so each has its own time.

## How a pass ends (A11-874)

A `dev_loop.sh` pass runs in a systemd scope of its own under `pass_scope.py`. However it ends (done, failed, stopped or killed), nothing it started is left running; a page server it only borrowed is in another scope and stays.

* **The out dir.** The pass works in `<out dir>.unfinished` and moves it into `<out dir>` once it is finished. A pass that failed leaves what `<out dir>` holds as it was; the next pass into it replaces `<out dir>.unfinished`.
* **The readings.** A build is read into `readings/unfinished/pass-<n>-<time>-<pid>/`, renamed to `readings/pass-<n>/` once every build was read, before scoring. A scoring fault keeps the reading: score it again with `--score-only`. No script deletes unfinished readings; delete them by hand.
* **Pages that all fail alike** (A11-1125) end the pass at once: where the first pages to finish, as many as there are copies and at least 3, have all failed with one error raised in the test's own code, the reading stops, says the error and its file and line once, and ends with 1. One page that reads, or one that fails of itself (a crash, a load that never ends, a time limit), and it goes on. The full stacks are in `<out dir>.unfinished/read-<build>.log`.
* **A build that was not read** ends the pass there, unscored, with a non-zero status. With `--only`, the builds that were read are still compared, in `<out dir>.unfinished`.
* **A build that was stopped** leaves `build.unfinished` in the loop's home, and `--no-build` is refused until a build is finished.

## A pass inside a lease (A11-1239)

A pass started inside a lease of `atomaut budget run` (the caller's control group has a number in `memory.max`, and `$ATOMAUT_BUDGET_MEMORY` is set) is held to that lease, with the copies beside it:

* It runs in a slice of its own below the caller's, `<caller's slice>-foresay<pid>.slice`, which has the caller's `MemoryMax` and `MemorySwapMax` and a CPU weight of 100 for each job of the lease. The pass's own scope still has no `MemoryMax`, and its `MemoryHigh` is as before.
* **At the cap the pass ends whole**, with status 137 and a line that names the cap (said by the process that stays in the caller's scope, so also where the kernel ended the supervisor), and nothing of it is scored. A copy that reaches only its own limit does not count: its page is reported as over its limit, as before.
* A lease that the board raises (`budget share`, an elastic lease) raises the slice within 5 seconds. It is never lowered. One small process stays in the caller's scope while the pass runs, since an empty scope is removed, and there is then nothing to raise.
* The pass's scope ends with what the caller's scope ends with (`PartOf`), so stopping herdr stops the pass.
* Where the limit cannot be set, the pass does not start. An empty slice stays after a pass; the next start in the same slice removes it.

Everywhere else (CI, the compute server, a person's shell, a run's bare commands) a pass starts as it did.

## A few pages (`--only`, A11-876)

```sh
middleware/agreement/dev_loop.sh <out dir> --only <ports | worst:<n> | cause:<name>> [--before <out dir of a pass>] [--record] [--no-build] [--pass <n>] [--wait <seconds>]
```

It reads the saved pages asked for and the guard pages (`agreement/guard-pages.txt`: six short pages that agree on every unit) in both builds, then scores them BEFORE and AFTER. The report begins **These pages only, not the figure**: for each page asked for and each build, agreed / units and the misses by cause, before and after, and the misses gained and lost; a guard page is named only where something was gained, entered or left, or it was not compared. It writes `<out>/only-pages.txt`, `only-pages.json` and `pass.json`, with its working files under `<out>/only/`; there is no `dev-figure.json` and no `scored/`, and `--score-only` refuses the readings. The files quote pages and stay on the host (ADR 0047).

* **Which pages:** `18527,18521` are ports. `worst:<n>` takes the n pages with the most misses in BEFORE (or in the last full pass, where BEFORE is none), and `cause:<name>` every page with that cause: a whole group (`unexplained, stops`) or the part before its comma.
* **BEFORE** is the pass `--before` names, else the last full pass on the host: a `--full` pass that read and scored every build writes `~/.local/share/a11ign/dev-loop-last-full.json` (`only_pages.py remember <out dir>` names an earlier one). Both sides are scored now, by the working tree, from their readings. With neither, the run ends before it builds. The exit status says whether the reading and scoring worked, not whether the fix helped.
* **`--record`** keeps the recordings beside `only.txt`, leaves `recordings/current` where it is, and prints the `replay_pass.sh` command that replays them.

## Which comparison tells a change (A11-1024)

* **A change to the predictor alone:** `python3 middleware/agreement/compare_replays.py <base> [<other>]`. A replay has no reading noise, so one difference is a change.
* **What a replay cannot show** (the browser's side, the page server, a new browser build): two readings of each side, each with `--record`, then

  ```sh
  python3 middleware/agreement/reading_diff.py spoken --before <readings> <readings> --after <readings> <readings> --build <chromium build>
  ```

  `<readings>` is a `readings/pass-<n>` folder. It reads what a page was told: the speech records in order, what NVDA+Tab said of each stop, and the lists of the last `load` sweep (the lists of a dialog's or a state's sweep are not compared). A page is `same` (all four alike), `differs` (at some line, both readings of one side differ from both of the other), `unsteady` (anything else: it differs from itself) or `missing` (a reading does not have it). With `--before` alone it says how two readings of one code differ. It prints ports, counts, kinds and causes, never a page's words (ADR 0047).

## What a pass leaves, and what is kept (A11-904)

At its end a pass (not a `--score-only` run) tidies the older passes of its home. A pass is a `readings/pass-<n>` with the out folders in the home whose `pass.json` names it, or either one alone. These are kept whole:

* the last full pass and the full pass before it, the one `recordings/current` points at, and any named in `dev-loop-last-full.json`;
* one a process of this user is in (working folder, open file, argument, an argument whose `pass.json` names its readings, or `replay_pass.sh --pass <n>`);
* one with a file `keep` in its reading or an out folder (its first line is shown as the reason);
* one that ended less than 3 days ago.

An out folder with a `keep` file and a `pass.json` that cannot be read stops the whole tidy, since the reading it keeps is not known.

From any other pass go each build's `batches/` and `report.json`, `recordings.json`, `sweep-plans.json`, the out folders' `work/`, `replay-work/`, `replayed/`, `units/`, `only/<side>/work/`, and the `*.log` files. `dev-figure.*`, `pass.json`, `scored/` and every other file stay. Such a pass cannot be replayed, scored again or be BEFORE: give it a `keep` file while it still has to.

### The limit on a loop home (A11-907)

The passes a home keeps may hold 30 GB together. Above that, a pass whose only keep reason is "ended less than 3 days ago" goes, oldest first, by the same list of names; a pass under 24 hours old is never taken, and the listing says when the limit cannot be met. In `cache/` and `projects/` the two newest Chromium builds stay, and in `mirror/` the newest version link.

### The three areas of `tidy` (A11-907)

`python3 middleware/agreement/dev_loop.py tidy` lists all three areas with sizes and why each kept thing is kept, and the folders of `~/.local/share/a11ign` that no rule knows. It removes nothing.

| Area | What | Removed by |
| --- | --- | --- |
| home | the passes of `DEV_LOOP_HOME`, and the limit | `tidy --apply` (or `--area home`) |
| tickets | ticket folders | `tidy --apply --area tickets` |
| exams | `production-exam*` homes | `tidy --apply --area exams` |

**The first removal is made by hand**, in each home, for its limit, and for each of the two other areas: until `--apply` has run there, the end of a pass removes nothing under that rule. After it, the end of a pass tidies the current home, every other loop home that has a `tidy.json`, and each area applied once. A pass that finds less than 60 GB free says so before it reads.

The removal runs at idle disk priority, in batches of 200 files or 256 MB, waits while `/proc/pressure/io` says `some avg10` is over 20, and never follows a link. At the end of a pass it stops after 5 minutes and the next pass goes on.

**Kept in every area:** what a process of this user is in; what `dev-loop-last-full.json` names; the saved pages a `rounds.txt` line or the frozen-pages service reads; what a link in another folder of `~/.local/share/a11ign` points into (or above); a folder with a file `keep`. Where one of those files is there and cannot be read (or `rounds.txt` is missing), everything stays and the listing names the file.

**Ticket folders** are `dev-loop-a11-<n>`, `a11-<n>` and, in `~/.cache/atomaut/tmp`, `run-t-a11-<n>` (each with an optional `-<suffix>`, and loose `a11-<n>-*` files there). They go when a merged pull request of `a11ign` closes the key at least 3 days ago, no open one names it, and nothing in the folders changed for 3 days. Without an answer from `gh` they stay. A git checkout in the top three levels with uncommitted changes or commits on no remote stays, and for a worktree the clone that holds its git data.

**Exam homes** are cleared once `origin/main` holds `middleware/results/<home>/bars.txt` and what would go is 3 days old:

| Kind | Rule |
| --- | --- |
| `hars/`, `snapshots/`, `index-before-*` | keep: the live pages have changed since |
| `records*/`, `job*/`, `gate-job/`, top-level `*.json` | keep: the fleet's captures and the choice of pages |
| `readings*/`, `macos-merged-*/`, `macos-partial/`, `score*/`, `units/`, `shots/` | keep: the held-out reading |
| `recording-*.jsonl(.gz)` at any depth, `*.jsonl` in `rec` or `rec<n>` | remove: recordings |
| `batches*/` | remove: merged into `readings/` |
| `bundle/`, `pack/`, `mirror/`, `cache/`, `projects/` | remove: `production_exam.sh build` makes them again |
| `macos-download/`, `macos-shards-*/` | remove once `macos-merged-<build>/` has a `report.json` for each build in them |
| `*.log`, `serve.requests` | remove |
| anything else | keep, and listed |

## A page served by different code (A11-941)

A saved page whose fleet capture and reading have different `served` hashes is `served by different code`: it gives no unit and no miss, and `agreement.txt` names it with both commits. `dev_loop.py keep` refuses a figure with fewer pages compared than the one before, so a page set aside does not make a fix look good. A page with no recorded identity on a side is compared, and the report counts them.

Capture the page again, or, where the two are judged to give the same page as read (a change that gives every page new bytes, say), add the pair to `middleware/agreement/served_equal.json`: `{"page": "<address>", "served": ["<one hash>", "<the other>"], "reason": "...", "evidence": "<the file that shows it>"}`. The hashes are in the round's `fleet-job.json` and the reading's `served.json`.

## A page lost in one build (A11-945)

A page that is `not comparable` or `no passive reading` in one build and `comparable` in another leaves the lost build's figure, so `dev_loop.py figure` does not accept such a pass: `dev-figure.txt` begins `FIGURE NOT VALID`, naming each build's ports with their status, `dev-figure.json` has `met: false` and `lostPages`, and the command exits 3, which leaves the pass `.unfinished` with its reading kept. Each reading's line says `(<compared> of <expected> pages compared)`, expected being every page with a fleet reading; a page lost in every build, and a pass of one build, show only there. A page of a secondary round is listed and does not fail. A round scored before this has no `page-status.json` and is not judged.

Such a pass ends as any scoring fault does: it has no `pass.json` and no units table, `--before` cannot name it, and tidy does not count it as a full pass, so a later pass can take its reports. **Put a `keep` file in its `readings/pass-<n>/` while it is still wanted** ([what tidy keeps](#what-a-pass-leaves-and-what-is-kept-a11-904)). A full replay and a `--score-only` of the same reading end the same way.

## A copy's memory limit (A11-1057)

A copy is one run of the corpus: its Playwright runner, browser and runtimes. `dev_loop.sh` and `production_exam.sh` start each one through `middleware/agreement/copy_limit.sh`, in a systemd scope of its own beside the pass's, with `MemoryMax` of `COPY_MIB` (2304 MB) for each worker and no swap. The scope ends with the pass, and its browser has no session bus to leave it by. No more shards are started than the pass's `MemoryHigh` holds by the one rule above (`memory_holds` in `budget.sh`: what the copies use together, and room for one to reach its limit), so their limits may add up to more than it: a page that grows still ends inside its own copy.

Over the limit the kernel ends one process, normally the page's tab. That page is reported as **not read, over its memory limit**, whatever speech it left: no unit of it is agreed or missed, all of them are listed as `over-memory`, so coverage falls, and `dev-figure.txt` names the page for each build. A page over the limit in one build alone makes the figure not valid, as any page lost in one build does ([above](#a-page-lost-in-one-build-a11-945)). The copy reads its next page.

Where a copy takes its pages from a queue (A11-1150) a run holds one page, so the three pages below are counted over a copy's runs of a build.

Where something else was ended (a runtime, the browser), what the copy read after it is not to be trusted: the copy is read again, and the page that was open is reported as over the limit without being opened. With several workers it is first read again with one. After 3 such pages the reading is refused, with their names. `<out dir>/copies.log` holds a line for each copy (processes killed, the group's peak, its limit, the pages over it), and `memoryKills` in `pass.json` counts the kills in the copies' groups.

A script of your own that opens saved pages in a browser runs through it too: `middleware/agreement/copy_limit.sh 1 node probe.mjs <address>`.

## A reading that lost part of its page (A11-1153)

A **lost reading** is one that Foresay's own signals say did not read part of its page (`own_page.py` `lost_part`): a Tab, Shift+Tab or Control+Home press that the runtime did not hear (`byKey` of a report's `lostEvents`, the cause `unheard` among them: a press that never came to it, A11-1162); a page that closed, crashed or got another document between the end of its load and the walk's last Tab (`test-left.json`); or a second reading of the lists that ended with the page closed. A report made before lost keys were named is judged by more than 11 lost key presses. No unit is looked at, so a miss never causes another reading.

A **retake** is the one repeat of it, the same one a page whose lists contradict it gets (A11-1064): alone, in a clean browser and runtime. Lost twice, the page is `not read, it lost part of its page`: no unit of it is agreed or missed, it counts against coverage, and the summary names it with why. A page over its memory limit is not retaken for having closed.

`python3 middleware/agreement/own_page.py lost <report.json> ...` says which readings of reports already kept would be retaken.

## A page whose browser crashed (A11-1191)

A **crash** is what the browser itself says: the page's `crash` event, or the browser's `disconnected` event, noted for the whole of a page's test (`sample-suite/tests/corpus/browser-end.ts`, attached as `test-browser-end.json`). No error's words are read, and a tab the memory limit ended is not a crash.

A page with that note is read again, whether or not it left a prediction, after the other repeats, each time alone with a browser and a runtime of its own, **at most twice**. A page that crashed in its last reading is named and **fails the pass**, also where both builds lost it (the pass ends with 1, or with the figure's 3, and is not finished).

A failure that is not the browser's crash is not read again for this reason. The repeats decided before go on as they were: a reading that contradicts its page (A11-1064), one that lost part of its page (A11-1153) and a run that died, given to another copy (A11-1150).

Beside the figure the pass names every page it read again and why, with how many readings a crashed page had, the runs that died, and the pages that `open.ts` had to open again after a crash on their load.

## More than 8 copies, measured (A11-1057)

`DEV_LOOP_COPIES=<8 to 16> dev_loop.sh <out> --only ...` reads in that many shards, whatever the lease and the pass's `MemoryHigh` would lower them to. It waits to be the only reading, asks for the cores of each copy and for the memory the measured pages held (9.2, 13.0 or 16.7 GB up to 8, 12 and 16 copies), and each copy keeps its own limit. It is for measuring: its copies are never lowered, unlike those of `SHARDS`, and a reading is in at most 8 where neither is given.

`python3 middleware/agreement/capacity.py run <out dir> --only <ports> --before <out dir of a pass> --until <YYYY-MM-DDTHH:MM:SSZ>`, with `DEV_LOOP_HOME` set to a home whose projects are built, reads the pages with 8, 12 and 16 copies and writes `<out dir>/table.md` after every reading: counts alone, a row for each counted reading with the measurement's own cores and the cores others used, a line for each size with what was not counted, then the host before and during each (load, cores, disk stall, milliseconds a write took). The pages, the guard pages among them, must divide evenly by 8, 12 and 16 (a multiple of 48), so that no size is slower only for a part-filled last round.

The first round reads 8, 12 and 16 once each; the second, started only when the first is whole, 16, 12 and 8. Inside a round the first size still missing is taken whose memory `atomaut budget` can give (9.2, 13.0 or 16.7 GB). Readings are made until each size has two that count, or until `--until`, after which nothing is started and a reading still running is ended. There is no count of attempts. The host is quiet when what is not the measurement's uses at most 1.5 cores on average (`--quiet-cores` sets another limit, which `runs.json` keeps): that is waited for over 30 s holding nothing, then both reading slots are taken for one reading, only where they are free at that moment. A reading does not count where the others used more than that limit, its copies were not started within 5 minutes of taking the slots, or the time was over, and after it nothing is held for 5 minutes. One ended because less than 4 GB stayed available for 15 s counts: it is that size's answer. A size whose readings fail 3 times on a quiet host is given up and named. Once each size has its two, a size is read again for as long as no counted reading of each size has the others within 1 core of each other, the size farthest from the middle first. `--spoiled-by <system unit>` (the measurement of 2026-12-28 names `fstrim.service`, the daily trim) starts no reading while that unit runs, and ends without counting one during which it runs. A run that was stopped goes on from `<out dir>/runs.json`.

The measurement's own processor time is read, once a second, from the control groups of its processes (each copy's scope among them), so that a tab whose browser ended first is not counted as another's; its processes in the group it was started in are counted by their own time. The shared page server is counted among the others. What the table is made to say is written under it by whoever ran it; the measurement of 8, 12 and 16 copies on this host is [A11-1069's](a11-1069/copies.md).

## A full pass

```sh
middleware/agreement/dev_loop.sh <out dir> --full "<why>" [--tickets <file>] [--pass <n>] [--no-build] [--primary-only] [--also <set>] [--record] [--wait <seconds>]
```

The reason is written into `pass.json` (`"full"`, with the `"commit"`). Without `--only`, `--full` or `--score-only` the script prints the two forms and ends before it builds or reads anything.

1. Builds the Linux bundle and the package from the working tree (`bundle/build.sh linux-x64`, `pnpm run build`, `npm pack`) and installs them into one project for each build under `~/.local/share/a11ign/dev-loop/projects/<build>/`: Chromium `160.0.8195.19` with `@playwright/test` 1.66.0, and `159.0.8154.6` with 1.65.2. Each project has its own `ANNOUNCEMENT_EMULATOR_PATH` cache (`dev-loop/cache/<build>`), as round three's lesson was.
2. Reads the development pages (`<out dir>/dev-pages.json`, the union of the rounds listed in `rounds.txt`, each page tagged with its round) once in each build, with the DevTools tree. **Memory** (the ticket's Decision of 2026-12-16, which replaces the 14 GB cap of its MEMORY LIMIT Decision: readings were killed part-way under it): the run starts itself in a systemd scope that the kernel slows once it holds what was free as it started less 8 GB (`MemoryHigh`), with no hard cap of its own, as a reading killed by its own cap is a reading wasted (inside a lease the lease's cap holds it, [above](#a-pass-inside-a-lease-a11-1239)). It reads with one Playwright worker to each `COPY_MIB` of that, 2 to 8 and no more than the copies the cores and memory `atomaut budget run` gave it carry (`WORKERS=<n>` takes fewer; the corpus project is `fullyParallel`, so the workers are the shards). **Shards (A11-738, the Owner's direction; the default A11-786)**: under `atomaut budget run`, with `SHARDS` unset, each build is read in min(8, the copies the lease carries) shards, never fewer than 1 (`WORKERS=<n>` takes fewer); `SHARDS=<n>` (up to 16) overrides it, and `SHARDS=1` or no budget takes the batch path. The opening line of each build names the count and where it came from. Start a pass as `middleware/agreement/dev_loop.sh <out> ... --wait 1800`, with no `atomaut budget run` round it: the script asks for its own lease ([waiting for a turn](#waiting-for-a-readings-turn-a11-947)). A lease of 1 core reads in one run (about 45 min a build, against about 18 for 8 shards), so a full pass starts with no fewer than 4 copies (5 cores). `DEV_LOOP_BATCH` applies only to the batch path (`SHARDS=1`). **A board that gives no job (A11-868)** (the host is under pressure, or short of memory) is waited for, the board asked again every 15 s, and the build is then read with the whole lease: a reading never runs narrow on a wide lease. After `BUDGET_WAIT_SECONDS` (1800) the pass starts nothing more, says which builds it did not read and ends with 75, which gives the lease back. `SHARDS=<n>` deals the pages into n runs of near-equal size (never more runs than pages) of one worker each, read side by side, each in a copy of the project of its own, and a pass that is read so takes about the 20 minutes the method asks for: every pass after A11-738's first is read with `SHARDS=8`, and five pages to a worker to a run (`DEV_LOOP_BATCH`), each run with browsers and runtimes of its own, and joins their reports (as the ticket's Decision of 2026-12-16 has it, in place of the plan's one run with nothing to join: browsers are restarted only between runs). A second reading is refused while one runs. Chromium leaves such a scope for one of its own unless it has no session bus, which the script sees to. Each copy is held to a limit of its own, and a page over it is reported as not read ([below](#a-copys-memory-limit-a11-1057)). Outside a limited copy a page whose renderer passes 1200 MB is ended by the walk and fails alone (`tests/corpus/memory.ts`, A11-940). The page that once grew its tab without end (18115, businessinsider) has been served repaired since 2026-12-22 (A11-838). Eight workers, on all four rounds, took the agents host out of memory on 2026-12-16. The builds are read one after the other. A pass reads the frozen pages (`--primary-only`); the live rounds are read every third pass. A round that has a `frozen-pages.json` is read from the snapshot server of `frozen_pages.sh`, which the script starts and stops, on the address in `$FROZEN_HOME/serve.json` (or `FROZEN_BIND`); the snapshots are on the agents host only, under `$FROZEN_HOME` (default `~/.local/share/a11ign/frozen-pages`). A reading whose workers report another Chromium build is not kept. The reports hold third parties' speech and the repository is public (ADR 0047): they stay on the host and are never committed.

   `--only` reads its pages in the same way, in no more copies than it has pages (the asked and the guard ones, at most 8 unless `SHARDS` asks for more), and scores them as above in place of steps 3 and 4. A port the set does not hold is refused.
3. Scores each round with its own pages file and committed fleet records, with the measure as the rounds ran it (`measure_round.sh`, `round.py report`, `round2_records.py runs` and `bars`, unchanged), and adds the rounds up (`dev_loop.py figure`): the primary figure against 93% (the secondary rounds apart, below it), each round's own figure beside the sum, every class above 1.5% of the units, the top 10 miss causes. `--primary-only` reads only the primary rounds, which is what a pass needs. It writes `dev-figure.txt` and `dev-figure.json` to `<out dir>`.
4. One run stands for both runs `measure_round.sh` takes (as `check_round3_tab_stops.sh` did), so the spread between two runs, a production-round bar, is not this loop's.
5. **Its misses, grouped by symptom (A11-1000).** These groups are for reading a pass and are not to be filed as tickets (A11-1051: [the texts are one a rule](#from-a-merged-batch-to-the-next-tickets-a11-1015)). After the table of units is built, `miss_groups.py build <out dir>` writes `miss-groups.md` and `miss-groups.json`. It takes the units of `devtools-linux` missed on every build of the table (the one-build misses are listed apart), and groups them by what differs between the boxes' text (`fleet_text_1`) and Foresay's (`foresay_text`), and by which side says it: the group id is `<foresay-only|boxes-only|both>/<rule>`. The rules are the table `RULES` in the script, the first that holds; a new one is a new row. Each group is a ticket body and names no cause. `dev_loop.sh` passes it the pass that was last before this one (`--before`), for each unit's state there, and `--tickets <file>`, a JSON list of `{"key", "title", "text"}` of the open tickets, whose groups are then marked: by the line `Miss group: <id>` every body carries, or by units named as `18663 headings 17, links 30`. The script reads files and git, never a tracker. Run it again by hand on any pass that has its table: `python3 middleware/agreement/miss_groups.py build <out dir> --before <out dir> --tickets <file>`. The two files quote third parties' pages and stay on the host; only the summary at the head of `miss-groups.md` quotes none.

The macOS readings run through `.github/workflows/tab-stops-macos.yml` unchanged (its stamp's `pages:` line names the committed `dev-pages.json`, the list of the LIVE pages, which no run writes; `dev_loop.py pages` makes it again when the live rounds change), every few passes, in the background: a pass does not wait for one. The frozen pages are served on the agents host alone, so macOS reads the live ones. They are scored by `dev_loop.sh <out> --score-only <readings dir> devtools-macos`, which leaves the frozen round out and sums the live rounds as its figure; `<out>` is the directory of a full Linux pass (not `--primary-only`) over them: the figure's tables are read beside `devtools-linux`'s, and the script stops without it.

**The keep rule** (`dev_loop.py keep <before> <after>`): a fix is kept only if the Linux development figure rises on at least one build and falls on neither, and no class's share of a reading's units rises by more than 0.6 points (`round.py`'s `BAND`: what the same pages moved with nothing changed but the run). A pass decided by under 0.1 point is judged on the mean of two runs, never more than two (A11-740: two readings of one package, on one build, differ by under 0.1 point where the pages' own behaviour does not move; A11-738 had 0.3 to 0.8). Until replay scoring (A11-646) lands, a pass reads build 160 alone to decide (`DEV_LOOP_BUILDS=160.0.8195.19=1.66.0`), and 159 is read after, for the pull request's record only. Rows up to pass 21 were decided under the earlier rule: both builds, and a second run under 1 point. A dropped fix is reverted and its row says why.

**When the loop stops** (the ticket's Decisions, in place of the plan's 10 passes): three passes in a row each add less than 0.5 points to the Linux primary figure, or every class left is the fleet's page state. **Done when** (the last pull request only): at least 93% on every listed reading with no class above 1.5%, or the table says what is left and why.

## The table

| pass | cause (fixed, or dropped) | PR | Linux 160 before -> after | Linux 159 before -> after | classes over 1.5% (over 2%) | workers, wall time |
|---|---|---|---|---|---|---|
| 0 | rounds 2 and 3: the baseline, main's runtime | [#88](https://github.com/a11ign/announcement-emulator/pull/88) | 68.7% | 68.7% | 160: 7 (7), 159: 7 (7) | 8, 20 min 44 s |
| 1 | rounds 2 and 3, mean of two: the sweeps start where the read-through ended. Dropped, the heading classes rose; judged again in pass 3 | none | 68.7% -> 68.6% | 68.7% -> 68.2% | 160: 7 (6), 159: 7 (6) | 8, 21 min |
| 2 | round 4: the baseline of the primary set, main's runtime | none | 88.3% | 87.0% | 160: 2 (1), 159: 2 (1) | 4, 24 min 50 s |
| 3 | round 4, mean of two: pass 1's fix again. Dropped, 160 fell (159 rose) | none | 88.3% -> 87.8% | 87.0% -> 87.7% | 160: 1 (1), 159: 1 (1) | 4 and 8, 26 and 14 min |
| 4 | round 4, mean of two: a node with no name that moves is not a scroll (`off screen` on stops). Dropped, both fell | none | 86.9% -> 86.6% | 86.7% -> 86.7% | 160: 2 (1), 159: 2 (1) | 8, 15 and 14 min |
| before 5 | frozen pages: the baseline of the primary set, main's runtime (A11-630's reading, scored again) | [#95](https://github.com/a11ign/announcement-emulator/pull/95) | 86.4% | 88.6% | 160: 4 (3), 159: 3 (2) | 8 |
| 5 | frozen pages, mean of two: a page's lists leave out what it marks `aria-hidden`. **Kept** | [#96](https://github.com/a11ign/announcement-emulator/pull/96) | 86.4% -> 88.2% (87.9, 88.6); the code as merged read 88.5% | 88.6% -> 88.6% | 160: 3 (2), 159: 3 (2) | 8, 15 and 16 min |
| 6 | frozen pages: the sweeps start where the read-through ends (pass 1's idea again). **Kept** | [#97](https://github.com/a11ign/announcement-emulator/pull/97) | 88.5% -> 89.6% | 88.6% -> 90.3% | 160: 3 (2), 159: 3 (2) | 8, 17 min |
| 7 | frozen pages, mean of two: a scroll is told by where the page is scrolled to (`off screen`). Dropped, 159 fell | none | 89.6% -> 90.1% (90.2, 90.0) | 90.3% -> 90.0% (90.0, 90.1) | 160: 3 (2), 159: 3 (2) | 8 and 6, 18 and 19 min |
| 8 | frozen pages, mean of two: the page's first unlabelled image is offered a description, as the fleet's Edge does. **Kept** | [#99](https://github.com/a11ign/announcement-emulator/pull/99) | 89.6% -> 90.5% (90.5, 90.5) | 90.3% -> 90.7% (90.7, 90.6) | 160: 3 (2), 159: 3 (2) | 6, 21 and 20 min, memory capped |
| 9 | frozen and live pages: speech and `required` as the fleet's log and browser have them. **Reading thrown away** (runtimes killed at the memory cap) and read with pass 10 | with pass 10 | - | - | - | 6, 55 min |
| 10 | frozen pages, mean of two, with pass 9: a control its containers clip away is off screen. **Kept** | [#100](https://github.com/a11ign/announcement-emulator/pull/100) | 90.5% -> 91.2% (91.2, 91.3) | 90.7% -> 91.3% (91.1, 91.5) | 160: 3 (2), 159: 3 (2) | 6, 21 and 22 min, memory capped |
| 11 | the corpus walk goes to the fleet's cap of 150 stops (a measure change, for the stops the fleet meets after the test's one lap). **Parked** until HEY-143: one page alone exceeds the memory cap | none | not read | not read | - | 6, 4 and 2, each spoiled |
| 12 | frozen pages: a control out of view on a page that scrolls smoothly is off screen. Dropped, both fell | none | 91.5% -> 91.0% | 91.4% -> 91.2% | 160: 3 (2), 159: 3 (2) | 6, 20 min, memory capped |
| 13 | frozen pages: a control out of view as it takes the focus is off screen. Dropped, 160 fell | none | 91.5% -> 91.1% | 91.4% -> 91.4% | 160: 3 (2), 159: 3 (2) | 6, 21 min, memory capped |
| 14 | frozen pages, mean of two: a character that a focus style changes (an icon font's arrow) is said as it is shown on focus. **Kept** | [#101](https://github.com/a11ign/announcement-emulator/pull/101) | 91.5% -> 91.5% (91.6, 91.5) | 91.4% -> 91.6% (91.6, 91.7) | 160: 3 (2), 159: 3 (2) | 5 and 4, 30 and 36 min, slowed |
| 15 | frozen pages: the test's walk goes on to the fleet's cap of 150 stops. A change of the measure (the ticket's Decision of 2026-12-16): the figure before is the old walk's, on the same runtime. **Kept** | [#103](https://github.com/a11ign/announcement-emulator/pull/103) | 91.5% -> 93.1% | 91.6% -> 93.2% | 160: 2 (1), 159: 2 (1) | 4, 36 and 38 min, slowed |
| 16 | frozen pages: a control still outside the window as it takes the focus is off screen (read together with pass 17's change). Dropped, both fell | none | 93.1% -> 92.9% | 93.2% -> 93.0% | 160: 2 (1), 159: 2 (1) | 4, 39 min, slowed |
| 17 | frozen pages, mean of two: a description a tooltip gives a control as it takes the focus is said. **Kept** | [#104](https://github.com/a11ign/announcement-emulator/pull/104) | 93.1% -> 93.2% (93.2, 93.2) | 93.2% -> 93.4% (93.3, 93.4) | 160: 2 (1), 159: 2 (1) | 4, 38 and 38 min, slowed |
| 18 | a finished page state is keyed by its own address (A11-640). Not read: no dev page changes address, so it is not counted as a measured pass | [#105](https://github.com/a11ign/announcement-emulator/pull/105) | not read | not read | - | - |
| 19 | frozen pages, mean of two: focus inside a shadow tree is told as the element that has it, not the tree's host. **Kept**; `unexplained, stops` does not move | [#106](https://github.com/a11ign/announcement-emulator/pull/106) | 93.2% -> 93.3% (93.3, 93.2) | 93.4% -> 93.5% (93.5, 93.4) | 160: 2 (1), 159: 2 (1) | 4, 38 and 38 min |
| 20 | not a reading, so not counted as a measured pass: when the fleet says `off screen`, from two fleet jobs on test pages. No rule for the runtime came out of it and nothing changed | [#107](https://github.com/a11ign/announcement-emulator/pull/107) | not read | not read | - | - |
| 21 | frozen pages, mean of two: `off screen` for a control kept left of the page or above it, which no scroll reaches. **Dropped** by the keep rule (the figure fell on both builds) | [#109](https://github.com/a11ign/announcement-emulator/pull/109) | 93.3% -> 93.1% (93.2, 93.0) | 93.5% -> 92.9% (92.5, 93.4) | 160: 2 (1), 159: 2 (1); first reading 2 (2) | 4, 38 and 37 min |
| 22 | frozen pages, mean of two: a frame that takes the focus itself is a stop of the walk (`no counterpart, stops`, the one Foresay-own kind). **Kept** on the unit evidence (3 of its 4 units agree, in both readings) with the figure inside the band | [#117](https://github.com/a11ign/announcement-emulator/pull/117) | 93.1% -> 93.2% (93.0, 93.4) | not read (160 decides) | 160: 2 (2), then 2 (1); before 2 (2) | 4, 12 min 45 s and 11 min 20 s |
| 23 | frozen pages: no fix, a final reading of merged `main` (#116 and #117 together, which no pass had read), both builds, recorded. `unexplained, stops` has no Foresay-own kind worth a fix (below). **The loop ends here** by the stop rule, with the table of what is left | this pull request | 93.2% -> 93.4% (the same package read again: 93.4 and 93.0 in pass 22) | not read -> 93.2% | 160: 2 (1), 159: 2 (1) | 4, 26 min 4 s for both builds, no process killed |
| 1920x1080 | frozen pages **at the fleet's new window**: a change of the set, as "before 5" was, and no fix. The 65 pages captured again at 1920x1080 ([`../frozen-pages-1920x1080`](../frozen-pages-1920x1080/README.md)), read by the same package at each page's recorded viewport, both builds. The loop's primary set is now this folder | this pull request | 93.4% -> 96.2% (the set changed, not Foresay's code) | 93.2% -> 95.6% | 160: 1 (0), 159: 1 (0) | 4, 25 min 41 s for both builds, no process killed |
| 1920x1080, A11-664 | dictionary.com and thesaurus.com `unexplained, stops` (90 of 153 units): **no fix, and the cause is the fleet's page state.** The ticket's cause (a label said twice) is not on these pages; the 90 are Foresay's stops in the consent dialog, which the fleet's page had already closed. [`pass-a11-664.md`](pass-a11-664.md) | this pull request | 96.2% -> 96.2% (no code changed) | 95.6% -> 95.6% | 160: 1 (0), 159: 1 (0); 63 units (0.7%) left once the 90 are set aside | no reading: the unit evidence is in the committed scored pass |
| 1920x1080, A11-671 | a focused element is not `invisible` (`PN.invisible()` in the stand-in). **Dropped** by the keep rule: replayed over one recording, 8518 of 8907 units with and without it (95.6%). A `KeyError` on the focus chain found on the way is fixed. And the empty edit's placeholder: a fleet job of 19 shapes falsified the plan's hypothesis; no rule, no code. [`pass-a11-671-invisible.md`](pass-a11-671-invisible.md), [`pass-a11-671-placeholder.md`](pass-a11-671-placeholder.md) | this pull request | 95.6% -> 95.6% (replay) | not read | 160: 1 (0) | 4, 15 min 33 s to record, replay 6 min |
| A11-718 | the corpus walk starts at the document start, as the fleet's does (jsfiddle.net's editor took the focus on load and the walk began in it). **A deliberate change of the measure (Owner, 2026-12-19)**, kept by decision and not by the keep rule: the figure before is the old walk's, on the same runtime. [`pass-a11-718.md`](pass-a11-718.md) | this pull request | 95.8% (old walk) -> 96.5% | not read (160 decides) | 160: 1 (0) before and after | 4, 13 min each |
| A11-738 1 | the leaf sweeps (headings, form fields, graphics, links) walk as the fleet's protocol 30 to 32 walks them: `Control+End`, back once, then `tail`, `fromTop` or `fromHere`. **Kept** by decision (the figure rose 11 points on both builds, 60 pages, 7671 units): [`a11-738/pass-1.md`](a11-738/pass-1.md); `no counterpart, links` 554 -> 1 units. The loop's `main` is A11-669's reading of the same pages (85.9%) | this pull request | 85.9% -> 97.2% | 85.9% -> 97.5% | 160: 0, 159: 0 (before: 4) | 4, 23 min 56 s for both builds, no process killed |
| A11-738 shards check | no fix: pass 1's package read again with `SHARDS=8`, to prove the shards. Not counted as a measured pass ([`a11-738/pass-1.md`](a11-738/pass-1.md)) | this pull request | 97.2% -> 96.9% (the same code) | 97.5% -> 97.1% | 160: 0, 159: 0 | 8, 11 min 13 s for both builds |
| A11-738 2 | no fix: graphics and headings are at zero after pass 1; `no counterpart, formFields` 36 units (0.5%, 27 on 18182) is under the stop threshold and inside the reading band. Dropped, no code ([`a11-738/pass-2.md`](a11-738/pass-2.md)) | this pull request | 97.2% -> 96.3% (noise) | 97.5% -> 97.0% | 160: 0, 159: 0 | 8, 11 min 54 s for both builds |
| A11-738 3 | no fix: closing reading of `main`; the target holds, the largest class is `unexplained, stops` at 0.8% over 15 pages. Dropped, no code ([`a11-738/pass-3.md`](a11-738/pass-3.md)) | this pull request | 96.3% -> 97.1% (noise) | 97.0% -> 97.3% | 160: 0, 159: 0 | 5, 15 min 37 s for both builds |
| A11-740 1 | the load is swept from the page before the test's first key (the trees the test's own keys make are no part of it), where a page that kept drawing was swept from the tree after the test's last key (18182, 18112, 18145); `reading_diff.py` names the cause of each page that moves between two readings. **Kept**: two readings of the final code, 8 and 5 workers, 97.0% and 97.0% (160), 96.9% and 96.9% (159); a replay of the A11-738 pair gives 96.4% and 96.5% on 160 where it gave 96.3% and 97.1%. Dropped: a scroll signal from the viewport (K2), a fullest-tree rule (F). `chromium build, headings` on 18112 went from 20 units to 1 and 0 ([`a11-740/pass-1.md`](a11-740/pass-1.md)) | this pull request | 96.3% / 97.1% (the same code, twice) -> 97.0% / 97.0% | 97.0% / 97.3% -> 96.9% / 96.9% | 160: 0, 159: 0 | 8 and 5, 11 min 11 s and 14 min 17 s for both builds |
| A11-740 2 | a box of neither width nor height is `off screen` (18167's 15 buttons), the summaries of a `<details name>` are grouped buttons (18122); `tab_stop_causes.py` reads the steady round and gives each of the 54 `unexplained, stops` units a cause. **Kept on the evidence of the units** (159 +0.4 point in two readings and -0.3 in the third; 160 is 96.5%, 97.1% and 97.2%, the swing is 18111's scroll and 18173's late load, both named): the strict keep rule is not met on 160's first reading ([`a11-740/pass-2.md`](a11-740/pass-2.md)) | this pull request | 97.0% -> 96.5% / 97.1% / 97.2% | 96.9% -> 97.3% / 97.3% / 96.6% | 160: 0, 159: 0 | 8, 11 min 25 s for both builds |
| A11-740 3 | no fix: `chromium build, headings` on 18112 was step 1's wobble (0 units now); the closing reading of `main`; what is left is the pages' own behaviour and the scorer's alignment ([`a11-740/pass-3.md`](a11-740/pass-3.md)) | this pull request | 97.2% -> 97.5% (the code is step 2's, read again) | 96.6% -> 97.7% | 160: 0, 159: 0 | 8, 11 min 21 s for both builds |
| A11-759 1 | no fix: a740-9's kept readings scored with the current measure (#160, #162, #163), score only, no reading; the figure and the 7671 units do not move, the stops classes are relabelled (`order, stops` 16 / 12 appears). No Foresay-side class is over 0.5%: the stops classes are 33 units of Foresay-side or open cause (0.43%), 22 of page state. Dropped, no code ([`a11-759/rescore.md`](a11-759/rescore.md)) | this pull request | 97.5% -> 97.5% (the same readings) | 97.7% -> 97.7% | 160: 0, 159: 0 | score only, 19 s |
| A11-761 1 | exam 4 joins the loop (a primary round read from its own snapshot home, `rounds.txt`'s `snapshots=`), and the figure is told for the development set, exam 4 and both together, with the `fleet-differs` and unfinished-sweep units counted beside it. **No fix: the baseline of the combined set**, main's runtime, read twice. Exam 4's 92.8% is the last held-out reading. [`a11-761/pass-1.md`](a11-761/pass-1.md) | this pull request | combined 96.2% and 95.9% (development 97.4% and 97.4%, exam 4 92.3% and 91.0%) | combined 95.8% and 96.2% (development 97.2% and 97.3%, exam 4 91.1% and 92.4%) | 160: 0, 159: 0 | 8, 17 min and 15 min |
| A11-761 2 | the corpus walk goes 10 Tabs past the fleet's cap of 150 (the fleet's stops begin one after Foresay's on 11 development pages, so its last stop had no counterpart), and the walk's own start span is no lost record. `no counterpart, stops` on the development set 13 and 12 -> 3 and 3 in all four readings; the figure does not rise past the reading noise (keep rule's figure condition not met). [`a11-761/pass-2.md`](a11-761/pass-2.md) | this pull request | combined 96.2% and 95.9% -> 95.8% (9559) and 95.9% (9565); development 97.4% -> 97.1% and 97.3% | combined 95.8% and 96.2% -> 95.9% (9568) and 95.8% (9556) | 160: 0, 159: 0 | 8, 17 min and 17 min |
| A11-761 3 | the readings of exam 4 made repeatable: the corpus walk scrolls the page down and back before its load goes quiet (18419's load sweep read a partial accessibility tree, 15 headings, or the full one, 43, by the host's load; the fleet has 43). Exam 4's two readings of one code differ by 0.3 (160) and 0.1 (159) points, were 0.5 and 0.4. [`a11-761/pass-3.md`](a11-761/pass-3.md) | this pull request | combined 95.8% and 95.9% -> 96.3% and 96.6%; exam 4 91.5% and 91.0% -> 92.8% and 93.1% | combined 95.9% and 95.8% -> 96.1% and 96.3%; exam 4 91.2% and 90.8% -> 93.0% and 93.1% | 160: 0, 159: 0 | 8, 19 and 17 min |
| A11-761 4 | a page event received more than 1 s late was dated by the receipt, later than the Tabs after it, and the predictor told them in the wrong order (the dev set's `order, stops` wobble on 18176, 18174, 18123, 18118, 18173). The tolerance is 10 s. `order, stops` units 72 and 61 -> 8 and 4 (160). [`a11-761/pass-4.md`](a11-761/pass-4.md) | this pull request | combined 96.3% and 96.6% -> 96.9% and 96.8%; development 97.4% and 97.6% -> 98.0% and 98.1% | combined 96.1% and 96.3% -> 97.1% and 96.9%; development 97.1% and 97.3% -> 98.2% and 98.0% | 160: 0, 159: 0 | 8, 18 min and 18 min |
| A11-764 1 | the corpus project's default window is 1904 x 1041, the fleet's records' innerWidth x innerHeight (it took 1920 x 1009). Inert on scored pages, which carry their own size; 159 b lost 156 units on 18148 to Foresay's silent loss of focus speech in that one reading (not the window); the re-read is 97.1%. [`a11-764/pass-1.md`](a11-764/pass-1.md) | this pull request | combined 96.9% / 96.9% (160), 97.0% / 95.4% (159) |
| A11-809 1 | exam 5 joins the loop (a primary round read from its own snapshot home), its budget lists are walked as the fleet walked them, and every figure is told with the share of the fleet's units that are in it, which a kept fix may not lower. The table of units reads a planned list from the planned walk. Baseline reading `a809-1e`, not a fix: no keep rule. [`a11-809/pass-1.md`](a11-809/pass-1.md) | this pull request | - -> 98.2% (14581 / 14846), 55.1% in the figure | - -> 98.2% (14585 / 14846), 55.1% in the figure | 0 (0) | 6 workers, 33 min |
| A11-809 3 | a focused list item whose name the browser was asked for too late is named from what it holds, by Chromium's own rules. **Kept**: 10 units turn right over the two builds, none is newly missed. Replayed over the baseline's recordings, so step 2's capture-side fixes are in neither figure. [`a11-809/pass-3.md`](a11-809/pass-3.md) | this pull request | 98.2% -> 98.2% (14581 -> 14586 / 14846), 55.1% in the figure | 98.2% -> 98.3% (14585 -> 14590 / 14846), 55.1% in the figure | 0 (0) | replay, 4 jobs, 30 min for each side |
| A11-809 4 | the closing reading of both builds (`a809-4b`), then a number field's value is told selected after a Tab, which a live walk reads too late to see (**kept**: 11 units turn right, none is newly missed; replayed over the closing reading's recordings). What is left of P02 and P04 to P14, with causes and owners: [`a11-809/closing.md`](a11-809/closing.md) | this pull request | 98.2% -> 98.3% (14581 -> 14587 / 14846), 55.1% in the figure | 98.2% -> 98.5% (14585 -> 14619 / 14846), 55.1% in the figure | 0 (0) | 6 workers, 62 min; replay 19 min |
| A11-930 | no fix to Foresay: 18653's and 18538's `clickable` misses were of worker 0.26.0's records; both pages captured again. A change of what is scored against: no keep rule. [`a11-930/closing.md`](a11-930/closing.md) | this pull request | 18653 205/223 -> 222/222, 18538 161/166 -> 165/165 (new records) | the same | n/a | 8, a replay of 16 min |
| A11-931 | `off screen` on stops, two causes, both **kept**: Chromium's 1 pixel for a box of no size at the edge of a clipping box (18116, 18659), and a link that the page's own focus handler carries out of its clipping box (18633). Capture side, so read with `--only --record` and not replayed. Not added: a box left of the page's origin is off screen (5 stops right, 13 at risk). [`a11-931/closing.md`](a11-931/closing.md) | this pull request | 18116 291 -> 303 / 303, 18633 287 -> 295 / 295, 18659 182 -> 187 / 190 | 291 -> 303, 287 -> 295, 176 -> 187 | n/a | 3 shards, about 20 min a side |
| A11-935 2 | the corpus walk waits for a page that turns to rest, the tree before the first key is swept, and a dialog that holds the focus is swept from the dialog. **Kept**. A change of the walk: the next full pass is not comparable page by page with `owner-4`, and a page with a live timer takes up to a minute longer on each build. Read with `--only --record`. [`a11-935/closing.md`](a11-935/closing.md) | this pull request | 18153 155 -> 160 / 160, 18515 9 -> 12 / 16, 18170 68 -> 68 / 81 | 153 -> 160, 9 -> 12, 68 -> 68 | n/a | 6 workers, about 6 min a side for four pages |
| A11-1018 2 | a link to the top that the page does not draw took a step of the links' walk back and was told first in the graphics (18157). **Kept**: 2 units turn right on each build, none is newly missed. 18114's `Previous` button is in no tree that is swept, and stays missed. Read with `--only`. [`a11-1018/closing.md`](a11-1018/closing.md) | this pull request | 18157 166 -> 168 / 168, 18114 320 -> 320 / 321 | 166 -> 168, 320 -> 320 | n/a | 3 shards, 11 min 28 s for 8 pages over both builds |
| A11-1042 | an `aria-modal` dialog that holds the focus as the page loads is what the load is read from, as the worker holds its Escape for it, and a key does not change it. **Kept**: 11 units turn right on each build on three exam 8 pages, none is newly missed on them or the guards. Read with `--record` and replayed. [`a11-1042/closing.md`](a11-1042/closing.md) | this pull request | 19043 11/14 -> 14/14, 19066 10/13 -> 13/13, 19113 5/10 -> 10/10 | the same on 159 | n/a | 1 reading of 9 pages, replayed |
| A11-1028 2 | the units the boxes say and Foresay does not: no rule. 18170's five are on the slide strip (the owner's note), 18712's two are Edge's own page, and no cause that could be a rule was found for the other seven. No runtime change. [`a11-1028/closing.md`](a11-1028/closing.md) | this pull request | 9 pages, not the figure: agreed units as `closing.md` tables them | the same | n/a | 2 `--only` readings, 17 min 25 s and 23 min 31 s |
| A11-1043 | an `inert` link is no link to the top; a landmark in content not rendered yet is said as far as its first line break; a header that only loses items is met as scrolled by the form field and list walks. **Kept**: every unit of 19041, 19065 and 19071 the ticket names agrees on both builds, and the guards gain no miss. Read with `--only --record`. [`a11-1043/closing.md`](a11-1043/closing.md) | this pull request | 19041 235 -> 236 / 236, 19065 120 -> 125 / 125, 19071 171 -> 172 / 173 | 19065 122 / 125 (the page's carousel), the others the same | n/a | 3, 4 pages and the guards |

## Pass 0: what the baseline is made of

`pass-0.txt` and `pass-0.json` hold the figure and the class table (counts and page addresses only). 44 of the 57 development pages are in the figure; the 13 others are `no fleet reading`, `other page state` or `not comparable` in their round (their units are not in any figure). Both builds read 68.7% (4225 of 6152 units on 160, 4224 on 159) against the 93% bar, with 7 classes over 1.5% (all 7 over 2%).

What the largest classes are made of, read off the pages (the rows are in `pass-0.txt`; each is a reading of the pass, not a verdict on every page of its class):

* **The page changed since the fleet captured it** (a drift, recorded and skipped): the news and aggregator pages (news.ycombinator.com, independent.co.uk, voanews.com, slashdot.org, nbcnews.com, epa.gov's news list) list other stories now than in their capture, so the same index holds another heading or link. They are most of `no counterpart, stops`, `unexplained, links`, `unexplained, headings` and a part of `no counterpart, links`. The pass cannot tell these from the middleware's own misses (only two passive readings of one page could, and the plan keeps one), so each is a candidate for the owner's fresh capture of the development set.
* **The fleet's page state** (recorded and skipped): the fleet's sweep pressed disclosures open before it read the lists that follow (regex101.com's menus, the government banners' "Here's how you know"), and its Edge scrolled the page, so elements that appear on scroll are in its lists (noaa.gov's "Back to top"). The middleware reads the page it is given and presses nothing.
* **Not yet attributed**: timeanddate.com's table (144 + 56 units on 160). The fleet speaks the table's header cell as its heading alone ("Current Local Times Around the World, column 3, Denver, link"); the live tree's header cell holds the heading and the two "Sort By" and "Cities Shown" selects, and NVDA's buffer text of that cell (`virtualBuffers/__init__.py`, the `table-columnheadercells` handling) then names the whole of it, so the sweep's 80-character key (`q3/sweep.py` `DEDUPE_KEY_LEN`) is the same for every cell and the list collapses to 108 of 211 links. The fleet's page had the two selects (its Tab stops include both; its form-field list holds neither), so why NVDA on the fleet names the cell by the heading alone was not settled then. Pass 5 settled it: the two selects are `aria-hidden`.
* **A reading that depends on the host's load** (noise to be measured, not a cause): costco.com, homedepot.com, zappos.com and walmart.com load their lists as the test's own Tab walk scrolls, so a reading under load (the host runs another ticket's captures beside this one) has fewer headings, form fields and graphics than the same page replayed from a recording (costco.com: 8 headings in the pass, 29 replayed). Two readings of the same code differed by 0.9 point on 160 and 0.0 on 159.

No measure question stands between the figure and the bar yet: the classes are the measure's own.

**On macOS**, pass 0's reading of Chromium 160 (run [49644075082](https://github.com/a11ign/announcement-emulator/actions/runs/49644075082)) is 66.6% of rounds 2 and 3 (3743 of 5617 units, 41 pages compared) against 68.7% on Linux, with 8 classes over 1.5%. The job for 159 was cancelled before it read.

The live pages read on macOS after pass 10 (run [49785816261](https://github.com/a11ign/announcement-emulator/actions/runs/49785816261)) give 71.6% on 160 and 74.8% on 159, against 74.1% and 77.0% after pass 5, scored the same way against the same captures. The live pages had had ten more hours to change, so the two cannot be told apart from the code's part, and neither is compared with a frozen figure.

## Pass 2: what is left in round 4, the primary set

The baseline on round 4 (main's runtime): 87.0% on Chromium 159 (3017 of 3468 units) and 88.3% on 160 (3062), 21 pages compared. Two classes are over 1.5%: `unexplained, stops` (102 units) and `no counterpart, stops` (57). What is behind the largest classes:

* **The fleet's page state.** bu.edu (49 + 14 units), cms.gov (11) and nist.gov: the fleet's disclosure probe opened a menu or a search box before the walk, so its stops are those of the open page ("Close Site Search ... expanded"). dictionary.com and thesaurus.com (and tutorialspoint.com, staples.com, purdue.edu): a consent banner that one of the two readings saw and the other did not. The middleware presses nothing on the page it is given.
* **The page changed since the capture, or between visits.** vitacost.com's headings and landmarks (28 and 18 units) are other products at each visit; the lists of motherjones.com and businessinsider.com hold newer stories.
* **U+FEFF** (doi.gov, wisc.edu, 1 or 2 units): the character is in the prediction and not in the fleet's speech. Where NVDA or its synthesizer path removes it is not found.

## Pass 3: pass 1's fix on round 4

The first reading with the fix was 88.0% on 160 and 87.8% on 159, the second 87.5% and 87.7%. The keep rule takes the mean of two and drops a fix whose figure falls on either build, so it is dropped, though 159 rose by more than 160 fell. The two readings are 45 minutes apart and `unexplained, headings` went from 11 units (pass 2) to 26 and then 33 on 160, most of them motherjones.com: the live pages move away from the 19:00 captures as the night goes on. From pass 4 on, the "before" of a pass is main's runtime read just before the "after".

## Pass 4: `off screen` on stops

The fleet says `off screen` for utexas.edu's "More ... pages" menu buttons and the prediction did not: between the two trees that `stays_off_screen` reads, a slide track (a box with no name) went off the screen and another came on, which `view_moved` took as the page being scrolled. The fix counted only nodes with a name. It did what it was for (utexas.edu's four stops agreed in both readings) and it cost about as much on northwestern.edu, where menu links that the fleet does not call `off screen` were now called so. On the mean of two readings both builds fell (160 by 0.23, 159 by 0.06), so it is dropped. Its test is not kept. bu.edu had 31 `off screen` differences in the one "before" reading and 2 in every other reading of round 4, so they say nothing of either runtime.

## What these readings can still tell apart

Main's runtime read 88.3% of round 4 on 160 at 22:02Z (pass 2) and 86.9% at 23:10Z (pass 4's "before"), with no change of code: the pages move away from the 19:00 captures, motherjones.com most (20 more units differ 15 minutes apart). Of the 456 counted differences on 160 in that "before", 404 are on eight pages whose largest differences are the fleet's page state or a change of the page (bu.edu, cms.gov, dictionary.com, thesaurus.com, adafruit.com, vitacost.com, motherjones.com, businessinsider.com; not every unit of them was read). The 52 on the other pages are 1.5% of the units, the largest family being `off screen` said or left out on a stop (15 units). So a fix of the runtime can now add less than round 4's captures move in an hour. The next passes need pages that do not move (A11-630's frozen snapshots, which become the primary set when they land) or a fresh capture of the development set.

## Pass 5: what the page hides, and the frozen pages

Chromium takes an `aria-hidden` mark back once the focus has been among what it hides, and keeps it back. A sweep is made from the last tree of a page's state, which is often the one the test's Tabs left, while the fleet's NVDA lists a page it has just loaded. timeanddate.com's world clock showed it: two hidden `<select>`s came back into the header of the table, and every cell was then named by that header, so the list of links collapsed. The lists now leave such parts out; what is said of a focus move is made from the whole tree, as before. 200 units of that page's links agree on Chromium 160 that did not. Chromium 159's reading of the page agreed before, and 159's figure moved by one unit.

After the review's changes the pass was read a third time: 88.5% on 160 (8377 units) and 88.6% on 159 (8388). The two runs that judged the fix differ by 0.7 point on 160 with the same code and the same pages, as much as most of the causes left are worth. Two things moved. A page that is not quiet for 1.5 s before the test starts to Tab is swept from a later tree (house.gov's form fields on 159, 14 units: the later tree holds its tabs in another order, and the reading of 160 had that tree in the baseline too). And one page (18150 in `frozen-pages.json`) lost its Tab stops in one run: 2 of 60 agreed, 54 in the other run and in the baseline. The frozen pages also run the real clock: a page that writes today's date differs from its record after midnight UTC (house.gov's schedule, 5 units).

## Pass 6: where the sweeps start

The fleet's worker reads a page from the top, a line at a time, and its sweeps begin where that reading ended. A sweep goes back from there first and then on, so the place fixes the order of a list, and the order is part of what is compared. The runtime started every sweep at the bottom. It now reads the page the same way first. salon.com's 64 headings agree where 1 did, vitacost.com gains 41 heading units and purdue.edu 12, on both builds. The 160 run also lost units where 159's run of the same code did not: a gallery's graphics, swept from a later tree (18125 in `frozen-pages.json`), a carousel's form fields (18107), headings, landmarks and stops on three more pages, and the text typed in one test (18118). One saved tree of each of the first five, swept with and without the change, gives the same lists, so these are read as differences between runs.

Pass 1 tried this on the live pages of rounds 2 and 3, and pass 3 on round 4's, and both dropped it: the pages had moved since the fleet read them, and one build fell. On pages that do not move it adds 99 units on 160 and 153 on 159.

It costs sweep time: the reading is one key a line, in the sweeper's own process, 1 to 6 s more a page on the five pages timed. The pass as a whole took 17 minutes, against 16.

## Pass 7: a scroll told by the page's scroll position

Pass 4's idea in another form. `view_moved` takes the page as scrolled from which nodes are on the screen; this fix read the scroll position that `DOMSnapshot` gives instead. Its own effect was small: the `off screen` word agreed on 8 more units on 160 and on none on 159, bu.edu gained a few stops, and skip links on nps.gov that move by a CSS transition were newly, and wrongly, called `off screen`. The rest of the difference between the figures is between runs. On the mean of two readings 160 rose by 0.49 points and 159 fell by 0.22, so the keep rule drops it. Neither its code nor its test is kept.

## Pass 8: the image that asks for a description

The fleet's Edge says "To get missing image descriptions, open the context menu., Unlabelled graphic" of one image on a page: the first `<img>` with no `alt`, `aria-label` or `title`. Nine of the development pages have it, each once. The DevTools tree never does, as the browser adds it where it speaks to a screen reader. The converter now names that image so. It does two things: the prompt itself agrees wherever it is said, and the image is found by the graphics sweep, which leaves the caret where the fleet's left it before the links sweep begins. On news.ycombinator.com the whole list of links had run the other way.

Both readings were under the memory cap. In the second the cap killed the tab of irs.gov's forms page (18128 in `frozen-pages.json`) as well as the businessinsider one it kills in every pass, so 160 has 14 units fewer there.

## Passes 9 and 10: what the fleet's log and browser make of a control

**Pass 9, speech and `required`.** The fleet's log trims NVDA's strings by JavaScript's idea of white space, which takes the zero-width mark U+FEFF (doi.gov's headlines). And the DevTools tree gives `required` to a text field and not to a searchbox, a select or a radio button that has the attribute, which NVDA on the fleet says of them.

Its own reading is thrown away. It was of every set at once, and the memory cap killed the Python runtime of four workers in each build; the pages those workers read afterwards had no element sweeps predicted, and the pass was scored 5 to 7 points down all the same. The harness now refuses a reading in which a runtime failed. Pass 9 changes about 14 units, so it was read with pass 10 rather than alone again.

**Pass 10, a control its containers clip away.** Chromium calls an object off screen where a box that holds it clips it away, wherever in the viewport its own box is: a shut drawer on motherjones.com, a sub-menu of no height on voanews.com, bu.edu's menu. NVDA on the fleet says `off screen` of each link the Tab key reaches there, and the runtime judged by the viewport alone. Passes 4 and 7 had looked for the cause in scrolling.

The first reading of it showed one fault: a link round an image is an inline box, one line high, which lay past the box that clips the image (14 links of one page were wrongly called off screen). An inline element is now as large as what is in it.

The two readings that judged the pass were of the code before a second review's fixes. One of those fixes took a node that had moved to be one its box could show, and the next reading gave back most of the gain (90.6% on 160): the browser scrolls a shut box's content too, and moves the link that takes the focus to the top of a box of no height. What a box of no width or height clips is now off screen whether it moved or not. The code as merged read 91.5% on 160 (8656 units) and 91.4% on 159 (8648).

## Passes 11 and 15: the walk to the fleet's cap

The test's walk ended after one lap, and the fleet's often goes on to 150 stops: its probe compares what NVDA said, which seldom repeats exactly. Pass 11 made the walk go on to the cap. Three readings of it were spoiled by the memory cap, with 6, 4 and 2 workers, and it was parked on a reason that was wrong: the page that alone went over the cap (18115, businessinsider) already walks all 150 stops on main. With the harness as pass 14 left it nothing is killed, and pass 15 read it, old walk and new on one runtime:

| | 160 old | 160 new | 159 old | 159 new |
|---|---|---|---|---|
| figure | 91.5% (8655) | 93.1% (8808) | 91.6% (8669) | 93.2% (8821) |
| past the end of the predicted walk | 180 | 5 | 180 | 5 |
| `no counterpart, stops` | 237 | 181 | 238 | 182 |
| `unexplained, stops` | 228 (2.4%) | 296 (3.1%) | 227 (2.4%) | 294 (3.1%) |

`unexplained, stops` rises, past the keep rule's 0.6 points, and by the rule alone the pass would be dropped. It is kept, as the ticket has decided the walk. The rise is units changing class: of the 76 that newly count there on 160, 62 were past the end before and only 3 had matched. 67 are on the two dictionary pages, where the test's browser shows a consent dialog the fleet did not have, and the longer walk now goes on into it.

**Some of the new figure comes from stops the fleet never pressed Tab for.** `measure.py` cuts the fleet's walk to its first lap and reads the predicted walk whole, so where the fleet's walk began part-way round a page, a second lap of the predicted walk matches its last stops. Units of the fleet's first lap matched only by predicted stops beyond the number of Tabs the fleet pressed, on 160: 21 with the old walk (17 of them on one page) and 50 with the new. Without the 29 the new walk adds, 160 is 8779 units, 92.8%: **under 93%**. With none of either walk's, the old walk is 8634 (91.2%) and the new 8758 (92.6%). The gain of the longer walk holds; that dev is over 93% does not hold counted that way. Cutting the predicted walk to the fleet's Tabs would be a further change of the measure, which has not been decided. (From A11-965 the predicted walk is cut to its first lap, so a later lap matches none of the fleet's stops; see [a11-965/closing.md](a11-965/closing.md). The figures above are as they were measured.)

## Pass 12: smooth scrolling

A page may ask for smooth scrolling, and the control the Tab key reaches far down it is then still out of view as it takes the focus. The fix said `off screen` of it. It gained about 20 units a build and said `off screen` of about 45 more where the fleet did not (48 of the runtime's misses on 160 said it alone, against 5 before): NVDA on the fleet mostly asks after the scroll has brought the control in. Read once, not the twice the keep rule asks of a move under 1 point, as dropping it leaves main as it was. Neither its code nor its test is kept.

## Pass 13: off screen at the moment of focus

Pass 12 again, judged at the moment the control takes the focus and on every page. Walked slowly (a Tab every 700 ms) on four pages, being out of view at that moment picked out all 19 of the aligned stops where the fleet says `off screen`, and 8 of the 197 where it does not. At the test's own pace (100 ms) it did not hold: it gained about 30 to 45 units a build and said `off screen` alone on about 45 more than before, on northwestern.edu's carousel and on marksandspencer.com most. Read once, as pass 12 was. Neither its code nor its test is kept.

## Pass 14: what a focus style draws

census.gov's cards draw one arrow at rest and another on `:focus`. The fleet reads the second, and the test's walk is on before any tree shows it. The page's listener now says which characters CSS draws in the element as it takes the focus, and the focus is predicted with those. A character is only changed where it can be told which it replaces: the page's own words and an author's `aria-label` are left as they are. The 18 units on census.gov agree in both readings. The last review made the rule narrower after the two readings; it was checked on census.gov's tree (20 of 20 arrow links as before), not read again.

The same pull request changes the harness: a project made earlier gets the tests of now, and the memory rules above.

## Pass 16: off screen, outside the window when it takes the focus

The exam of 28 fresh pages (A11-641) failed on unexplained stops, and `off screen` said by the fleet or by Foresay alone was the largest kind of them, 78 of its 122 units; the dev pages had 32 units of it. Passes 12 and 13 had tried the moment of focus. This one asked more: the control is wholly outside the window as it takes the focus and still is in the tree after the move. Counting only the units where `off screen` changed, it gained 7 and lost 28 on 160, and gained 3 and lost 29 on 159: the fleet did not say it of those controls. Read once, in the same reading as pass 17's change. Neither its code nor its test is kept. Nothing the page's own script sees tells when the fleet's NVDA reads the control, so a further try needs evidence of that from the fleet.

## Pass 17: a description given on focus

A tooltip's script adds `aria-describedby` to its button as it takes the focus, so no tree read before the move has it. NVDA says it; the runtime now asks the browser for it with the name. It matches 8 units on each build, all on one dev page.

## The unexplained stops: the fleet's page state, ours, and unknown

The second exam of fresh pages (A11-642) was filed on this: `unexplained, stops` that are ours at or under 1.5% of all units on the dev pages. `unexplained_split.py` splits the class by rule, from the fleet's captures, the reading and a browser that presses on each saved page what the fleet's probes pressed. A unit is **page state** where a rule shows it, **unknown** where the test's browser had a consent dialog the fleet did not have (every unit of such a page), and **ours** otherwise. Run it after a pass: `sh middleware/agreement/unexplained_split.sh <the pass's out folder> <its readings folder>`.

On the frozen pages, Chromium 160, of 9462 units:

| reading | the class | page state | unknown | ours |
|---|---|---|---|---|
| pass 14, the test's old walk, about when the first exam ran | 228 (2.4%) | 94 (1.0%) | 18 (0.2%) | 116 (1.2%) |
| pass 17, second reading | 288 (3.0%) | 94 (1.0%) | 85 (0.9%) | 109 (1.2%) |

**The unknown units, settled once.** The two pages (dictionary.com and thesaurus.com, 85 units) were walked again with their dialog dismissed first, one at a time (the suite's `banner` project): 81 of the units then match, and 4 do not (three of a third party's video player, one `off screen`). With those 4 counted as ours, pass 17 is **page state 175 (1.8%), ours 113 (1.2%)**.

**The dev figure does not tell what fresh pages will give.** The dev pages have guided every pass, and ours was 1.4% or less at the time of the first exam, which failed with Foresay's share of the class at 2.8%.

## Pass 19: focus inside a shadow tree

A window listener hears only a shadow tree's host of a focus inside it, and nothing of a move within one tree. Two to three units on each build, on abebooks.co.uk and caniuse.com, go from `section, focused` to the control's own words; the rest of the difference between readings is movement. The dev pages hold few web components. It is the first of three passes on `unexplained, stops` for a general fix (the owner's rule of 2026-12-16): the class does not move.

## What is left of the unexplained stops

After pass 19, on the second reading, Chromium 160 (9461 units; 159 reads the same to 1 unit). The class is 287 units (3.0%): 94 are page state by the split tool's rules, 85 stood under a consent dialog (81 page state and 4 ours, settled above), and 108 are counted as ours. These are **the 108**, sorted by a test a reader can repeat on the captures. The judgement column is a reading of the evidence, not the tool's count: the tool still says ours 112 (1.2%) with the 4.

| kind | units | evidence | judgement |
|---|---|---|---|
| after a button the fleet had open and the test's walk had shut | 40 (0.4%) | ocw.mit.edu, 38: the fleet's walk says `Level, button, focused, expanded`, then `Topics, ... expanded`, and walks their check boxes; its probes had pressed both. The test's walk says `collapsed`. classes.berkeley.edu, 2: the same with filter buttons | page state: the controls are not on the test's page |
| the two sides differ only in `off screen` | 40 (0.4%) | see below: 27 are the fleet saying it on a page that scrolls smoothly; 13 are others (12 on pages that do not) | the 27: the fleet's timing. The 13: open |
| a name the test's walk never says | 12 (0.1%) | house.gov (3, other entries in a list of hearings), fda.gov (3, an `OK` button in a box the test never meets), netlify.com (2, a banner), ocw.mit.edu (2, a name cut to fit: `Engi...` and `Engin...`, so the fonts' widths), ed.ac.uk (1, a button in a closed shadow tree, a limit of Foresay), pbs.org (1, another headline) | page state for most; not shown by rule |
| the same words at another place or count | 9 (0.1%) | energy.gov (4, a carousel on another slide), nsw.gov.au (2, a search box the fleet's walk meets and the test's meets as a button first), three other pages (1 each) | mostly state; not shown by rule |
| the same name in other words | 7 (0.1%) | cms.gov (2, a search field and a button's role), five other pages (1 each) | **could be ours**: a general fix is not yet found |

**`off screen`.** Passes 4, 7, 12, 13 and 16 each tried a rule for it and were dropped. This time the fleet was asked directly, with three small pages of links at known distances (two captures each, on two boxes):

- On the page that does not scroll smoothly the fleet never said `off screen`.
- On the page that does (`scroll-behavior: smooth`, also when asked for only under `prefers-reduced-motion: no-preference`) it said it for 6 or 7 of 8 links far below the window, and for the plain links at each point where the list passed the bottom of the window.
- The same with 2,000 and with 10,000 more elements on the page: the page's size does not decide it.

So NVDA asks while the scroll is still going. **On the saved real pages that does not give a rule.** Walking the smooth-scrolling ones in a Linux browser with the scroll made instant, 43 Tab presses reached a control that had been wholly outside the window: the fleet said `off screen` for 8 of them (mostly marksandspencer.com and hud.gov) and not for 35 (mostly irs.gov, purdue.edu, utexas.edu and northwestern.edu). What differs on those pages was not found; where that browser's window stands may also differ from the fleet's. Saying it for every such press would add about four wrong words for each right one.

**For the owner's gate:** ours is under 1.5% with every kind counted as ours. No general fix for the class is in sight beyond the last row; another measured pass would move at most a few units.

## Pass 21: off screen for what no scroll can reach

**The cause.** `stays_off_screen` takes any scroll of the page as bringing the focused element into view. A drawer kept left of the page, or a box above its top, cannot be scrolled to, yet the browser still scrolls up or down towards it. The fleet, on made-up pages: `off screen` on every link of such drawers in both captures, and on none of the skip links that show themselves on focus (one that slides in: 1 of 5 stops).

**Dropped.** The page script told the runtime where the element was, and the runtime used it over the scroll. The mean of two readings fell on both builds, so the rule reverts it (the code is in this pull request's first commit). Where the fall came from, by the figure's own channels:

- **Tab stops, about 17 units on each build:** the list on gao.gov (18102) said its items' ordinals in all four new readings, which moves the alignment. It also did so in 6 of 13 earlier readings. Whether the change makes it likelier is not shown.
- **159's first reading:** headings on independent.co.uk (18173) lost the word `clickable`; that reading's sweep began earlier. The change touches focus only.
- **Outside those**, the change moved about one unit (a skip link on nps.gov). The frozen pages do not show what it fixes.

## Off screen and smooth scrolling: the rule tried on dev

The owner's hypothesis, after exam 2 (A11-642): the fleet says `off screen` on a Tab when the scroll to the element is animated (`scroll-behavior: smooth`), so the focus is heard before the element has arrived. **The rule tried:** off screen where the element was off the screen at the key press and the document's computed `scroll-behavior` is smooth.

**The mechanism holds on made-up pages** (two captures each, links 500px apart): `off screen` on 10 of 12 with smooth on `:root`, 9 or 10 with it asked for only under `prefers-reduced-motion: no-preference`, 9 with a smooth inner box; 2 with the links 120px apart; none with no smooth scrolling, with `smooth` on `body` alone, or in a box that is not smooth.

**The rule does not stand on the frozen pages.** A Linux browser at the fleet's 1008x729 pressed Tab through each page and noted where the element was before each press; the stops were matched by name to the first lap of the fleet's captures, keeping those on which the captures agree. Stops off the screen at the press that the scroll brought in:

| | fleet says `off screen` | does not |
|---|---|---|
| document scrolls smoothly | 26 | 60 |
| it does not | 46 (45 of them bu.edu's menu, which the runtime already says) | 196 |

- **Smooth scrolling looks necessary:** without it, bu.edu apart, 1 of 192.
- **It is not enough:** where the runtime does not already say it, the rule would add 23 right words and 52 wrong ones. irs.gov, purdue.edu, utexas.edu and northwestern.edu scroll smoothly and the fleet said it on none of 31.
- **Distance does not settle it:** scrolled under 300px, 3 of 21; 300 to 800px, 17 of 53; 800 to 2000px, 4 of 10; over that, 2 of 2.

What else decides it on real pages is not known. The count is of stops the walk and the fleet could be matched on by name, not of the figure's units.

**sfgate.com (the exam page the owner named apart).** Its consent banner at 1008x729, on the live page in this host's browser: every control Tab reaches is inside the window (237px to 709px), and the document does not scroll smoothly. So neither explains it here. The fleet's capture of houstonchronicle.com, with a banner of the same vendor, holds Tab for 150 stops and never says `off screen`, and made-up banners shown 14 ways (sliding, fading, framed, over a scrolled page and so on) did not reproduce it. **The cause is not found.**

## The fleet does not repeat `off screen` on a smooth-scrolling page

The check the ticket asked for after pass 21 ([Decisions of 2026-12-16](https://linear.app/a11ign/issue/A11-627/featmiddleware-a-fix-and-measure-loop-on-the-captured-development-set), "After pass 21 (PR #109)"): how often the fleet's two captures of one page disagree with each other about `off screen`.

| Tab stops on which either capture says `off screen` | pages that scroll smoothly | pages that do not |
|---|---|---|
| all first-lap stops the two captures share: they disagree on | 31 of 66 | 0 of 110 |
| the stops of the table above (off the screen at the press), matched in both: they disagree on | 20 of 47 | 0 of 59 |

- **The finding:** on a smooth-scrolling page, what the fleet says of `off screen` differs from one capture to the next on about half the stops it says it on. Elsewhere it did not differ once. That is what a race between the scroll's animation and the moment the focus is heard would do.
- **What the table above dropped:** those 20 stops, all on smooth-scrolling pages. Of the ones the scroll brought in, 9 of 30 differ; of the ones still outside afterwards, 11 of 17. (The table also counts stops matched in one capture only.)
- **Half is a floor for what is racy, not a count of it:** two captures of a coin toss agree half the time.
- **The measure already leaves these out:** a unit on which the two captures disagree is in no figure and is no miss (`fleet-differs`). What, if anything, to change is proposed apart, for the owner to decide.

**`off screen` is parked** (same Decision) until the fleet's boxes are at 1920x1080 (A11-643), where most of these scrolls do not happen. It is checked again there.

**sfgate.com: the fleet's banner against today's.** Only sfgate's entry of exam 2 was read (its two captures, and its frozen copy loaded in this host's browser).

- The fleet's captures hold Tab inside six banner controls for 150 stops and say `off screen` on every one, at 1008x729 in one capture and 1000x676 in the other.
- The frozen copy's banner is not a taller variant: at both sizes it sits where today's live banner sits (top 171px or 118px, ending 4px above the window's foot), with the same six controls, all inside the window.
- One difference: today's live page locks the body's scroll (`overflow: hidden`); the frozen copy did not in this browser.
- The captures hold no DOM, so what the fleet's Edge had on the screen is not known. **The cause is not found.**

## Pass 22: what `no counterpart, stops` is made of, and a frame that takes the focus

The ticket's Decision of 2026-12-16 ("On #111"): before any fix, say which kinds make up the class, then fix the largest Foresay-own kind. The class is 203 units on 160 in the reading of pass `a11-645c` (frozen pages, main as of #115). The Decision says 180, from pass 21's reading; the 23 more are not accounted for, and gao.gov's 18, below, are in some readings and not in others (pass 21's notes). Counted from that reading's table of units (`agreement/units`), read off the pages' walks and not proven unit by unit:

| kind | units | whose | two examples |
|---|---|---|---|
| Panels and menus the fleet's probes left open, whose controls the fleet's Tab walk then meets | 109 | the fleet's page state | classes.berkeley.edu 65 (`Art Practice filter, button`), nps.gov 21 (`Plan Your Visit, link`); adafruit.com 14, epa.gov 9 |
| The walk starts elsewhere than the fleet's | 28 | the walk's start | jsfiddle.net 25 (the editor takes the focus on load, and the test's Tab goes on from it: Foresay's walk begins in it and goes round six controls; the fleet's begins at the top of the page), catalog.data.gov 3 (`Here's how you know, button`, `Home`, `MENU`: the first three stops of the fleet's walk) |
| One more stop on one side shifts the alignment by a lap | 18 | the page's state | gao.gov only: Foresay's Chromium Tabs three `READ MORE` links of its carousel, the fleet's Edge two, so the longest run of equal stops the measure keeps is the second lap of Foresay's list, and the fleet's last 18 stops (`Flicker icon, link` to `Skip to main content`) are beyond its end |
| A consent dialog's ring holds a link that Chromium's Tab never reaches | 17 | the browsers' | trello.com only: the fleet's ring is the dialog's five controls and `Skip to main content`; in Playwright's Chromium the sixth Tab leaves the page (no element has the focus) and the seventh is the dialog's first control. Checked with a log of every `focusin`: the skip link never takes the focus there |
| A dialog the fleet's captures hold no trace of | 6 | not known | dictionary.com 3 (`Open site navigation menu, menu button`), thesaurus.com 3 |
| A frame with nothing in it to focus takes the focus | 4 | **Foresay's** | gao.gov (`You Tube, document, focused, read only, ￼`), nist.gov (`Stream, document, ...`); energy.gov, census.gov. The `unexplained, stops` class has one more (northwestern.edu), and caniuse.com's is in `fleet-differs` |
| Others, one cause each | 21 | not looked at one by one | marksandspencer.com 4, house.gov 3, census.gov 2 (dates), w3schools.com 2, nsw.gov.au 2, tablesgenerator.com 2, and six pages with one |

**The table's `whose` column says `foresay` for 190 of the 203.** It names a unit Foresay's when the unit is not page state by the measure's own rules, which the panels and the rest are not: the column's rule 4 is "any other miss". By what the pages do, Foresay's own is the frame's 4 and, among the 21, what was not looked at. The largest Foresay-own kind is the frame.

**The cause of the frame.** A frame whose document holds nothing that can take the focus is a Tab stop in Chromium: the page above gets a `focusout` for the control before it, and no `focusin` for anything (a log of the events on gao.gov's frozen copy: `out DIV#:Video URL`, then nothing, then `in A#:TRICARE`). The listener the runtime puts in every page heard only `focusin`, so the move was never told. The frame's own window hears the focus. The fleet's NVDA+Tab says the frame's document at that stop, named by its title.

**The change** (`cdp.py`, `predict.py`):

- the page script, in a frame only, tells a move to the frame's document when the window gets the focus and no element of the frame has it (an element that has it tells it with its own `focusin`, as before);
- NVDA says nothing as the focus gets there (its buffer holds no text for the frame's document), and NVDA+Tab, which is what the measure reads for each stop, has the words. So in agreement mode the move is recorded as a stop with nothing said (`utterances: []`, `repeatFocus` the phrase). Outside agreement mode nothing is recorded and no event is reported lost: a test's own report does not change.

**What the measure and the tests show.** On gao.gov's frozen copy, in a reading of that page alone (20 s): the walk's list had no stop between `Press Release ...` and `TRICARE Fails ... section`; with the change it has `You Tube, document, focused, read only, ￼`, the fleet's phrase to the character. `test_frame_document_focus.py` replays a recording of a page with a frame (3 stops, each said as NVDA+Tab says it) and `test_cdp.py` runs the page script on a stand-in window. The pass itself, below.

**Pass 22's reading** (Linux 160 only, as the Decision of 2026-12-16 has it; development figure on seen pages, frozen pages; 4 workers; no process killed at the memory cap). Before: 8808 of 9462 = 93.1% (`a11-645c`). After: 8815 of 9475 = 93.0%, and on the same package again 8847 of 9475 = 93.4% (mean 93.2%, two readings of one package 0.4 points apart: the band, as in pass 21). `no counterpart, stops` 203 -> 202 and 180 (2.1% -> 2.1% and 1.9%); `unexplained, stops` 302 -> 293 and 299 (3.2% -> 3.1% and 3.2%). No class rises. The figure alone does not decide this pass (the change is worth about 3 units, 0.03 points, far under the 0.3-point margin): the units do.

- **The frame units.** The units table of both readings has the frame's stop `agree` on gao.gov (stop 45), nist.gov (5) and census.gov (14), which were misses in `a11-645c`. energy.gov (16) stays a miss: the fleet's phrase there ends `off screen`, which is the parked `off screen` question (A11-643), and not the frame's. northwestern.edu (119) is a miss on another cause (the stop is a slide's text); caniuse.com (39) is the fleet's `blank` document, `fleet-differs`.
- **The rest of the movement is not the change's.** The change adds a stop on four pages only (a count of the readings' frame stops, the same in both readings: gao.gov, nist.gov, energy.gov and census.gov, 2 or 3 stops each). The pages that moved most are not among them: gao.gov +1 and +17 (the carousel, as pass 21 notes; it is one of the four, and the +17 is the carousel's lap, not the frame), northwestern.edu -8 and +4 (a link kept `invisible` by the page in one walk and not in the other), utexas.edu +6 and +7, voanews.com +5 and +5 (both readings; not looked into), the others at most 4.
- **Kept** by the keep rule's text as far as one build reads: the figure rises on the mean of the two readings and falls on neither of them by more than the band, and no class's share rises. The honest limit: reading 1 alone is 0.1 points under before, and the change's own effect is under what the pages move by; the keep rests on three units flipping for the reason the change names, and on the live check of gao.gov's frozen copy (one `You Tube, document, focused, read only, ￼` stop per lap, where there was none).
- **The macOS reading** was not run: the frozen pages are served on the agents host alone, and the Decision queues it behind A11-645 and A11-647's.

**Next pass.** What `no counterpart, stops` leaves (200 units) is not Foresay's: the fleet's page state (109), the walk's start (28: jsfiddle.net's editor, catalog.data.gov), a lap's alignment (gao.gov 18), trello.com's skip link (17, the browser), and a tail. Two of those want a decision about the measure and not a fix: whether the walk starts from the top of the page when the page takes the focus on load (jsfiddle.net, the fleet's `resetFocusToDocumentStart` does it) and whether trello.com's ring may hold a link that Playwright's Chromium never reaches (the measure names no such thing). The pass after this one takes `unexplained, stops` (293 to 299 units, 3.1-3.2%, three pages hold 189 of them: the search page 104, 18124 43, 18120 42).

## Pass 23: the last reading, and where the loop ends

Development figures on seen pages (the frozen pages), never the production figure. The reading is of `main` as merged (the pull requests #116, A11-646, and #117, pass 22, which no pass had read together: #116 changed `main.py`'s recording and #117 `cdp.py` and `predict.py`), both builds, recorded (`--record`), 4 workers, 26 min 4 s, no process killed at the memory cap, 65 pages of which 60 are compared.

| build | figure | `unexplained, stops` | `no counterpart, stops` | other classes over 1% |
|---|---|---|---|---|
| Chromium 160.0.8195.19 | 8846 of 9475 = **93.4%** | 290 (3.1%) | 180 (1.9%) | none |
| Chromium 159.0.8154.6 | 8832 of 9475 = **93.2%** | 291 (3.1%) | 180 (1.9%) | none |

Both builds are over the 93% bar. Two classes are over 1.5% and one over 2%, so the ticket's "no class above 1.5%" is not met as the measure counts. What stands in the way is not Foresay's, as the two tables below show.

### What `unexplained, stops` (290 units on 160) is made of

Counted from the pass's units table (`units/units.jsonl`), by what the fleet's text and Foresay's text differ in. The kinds are read off the units, by a script that compares the two texts; "page state" is the fleet's browser showing a page the test's does not, and not a fault of the prediction.

| kind | units | whose | pages |
|---|---|---|---|
| ocw.mit.edu: panels the fleet's probes left open, whose controls its Tab walk meets | 104 | the fleet's page state | ocw.mit.edu 104 |
| A consent dialog the fleet's captures hold no trace of | 85 | the fleet's page state (81 of 85 match once the dialog is dismissed, "The unknown units, settled once" above) | dictionary.com 43, thesaurus.com 42 |
| The two sides differ only in `off screen` | 38 | the race between NVDA and the scroll, parked until the fleet's 1920x1080 (A11-643, "The fleet does not repeat `off screen`" above) | marksandspencer.com 10, nsw.gov.au 7, house.gov 4 |
| The two sides differ only in `expanded` against `collapsed` | 10 | state the fleet's probes pressed | nine pages, one or two units each (nps.gov's find-a-park 2) |
| The fleet's first stop is the `Here's how you know` button, open | 6 | state the fleet's probes pressed | six pages, one unit each: the `.gov` banner's `Here's how you know` button, the fleet's first stop, which its probes had opened |
| Others, one cause each | 47 | cms.gov 11 (a menu open), classes.berkeley.edu 6 (a filter open), census.gov 6 (the calendar's date), northwestern.edu 5 (a video's text `Unable to play media.`), the rest one to four each: not looked at one by one | 30 pages |

By the pages' own behaviour no large kind here is Foresay's: 243 of the 290 are page state or parked, and the 47 left are 0.5% of the units, spread over 30 pages with no kind of more than 11 units. The one-unit differences read (the order of a label and a role on one page's search field, an empty description on two others) are not one cause. A fix for any of them moves the figure by about 0.01 points, which no reading can tell from the run-to-run band (0.4 points on this loop's readings), so no pass could keep it by the keep rule. `no counterpart, stops` (180 units) is the table of pass 22, of which the one Foresay-own kind, the frame, is fixed: its 178 units are the fleet's page state (109), the walk's start (28), a lap's alignment (18), the browsers' (17, trello.com) and a dialog (6), and the tail of 21 is under 0.3%.

### Why the loop ends

The ticket's Decision of 2026-12-15 (overnight) has the loop stop "when 3 passes in a row each add less than 0.5 points to the Linux development figure, or every remaining class is the fleet's page state rather than the prediction". Both hold:

- The measured passes since the walk went to the fleet's cap (pass 15, the last to add more than 0.5 points, a change of the measure) are 16 (dropped, -0.2), 17 (+0.1), 19 (+0.1), 21 (dropped, -0.2) and 22 (+0.1 on the mean of two readings): five in a row under 0.5. Passes 18 and 20 were not readings.
- The two classes over 1.5% are, by the units above, the fleet's page state (`ocw.mit.edu`, the dictionary dialog, the panels), a parked question of the fleet's own timing (`off screen`), and two questions about the measure (below). What is Foresay's in them is 47 and about 21 units, 0.7% together.

The Decision of 2026-12-16 ("Only measured passes count, and the loop does not stop while a large class is not shown to be the fleet's page state") is met: each large class is shown above, by its units, to be page state, the browsers', or the measure's. The shares of `unexplained, stops` that are "ours" are 0.5% of the units, under the 1.5% the second exam asked for (A11-642).

### What is left, and why

| what | units (160) | share | why it is left | what would decide it |
|---|---|---|---|---|
| `unexplained, stops`: ocw.mit.edu's open panels | 104 | 1.1% | the fleet's page state | a fresh capture whose probes close what they open, or a measure that starts the walk as the fleet's probes left the page |
| `unexplained, stops`: the dictionary.com and thesaurus.com dialog | 85 | 0.9% | the fleet's captures hold no trace of a dialog the test's browser shows; dismissing it in the test would change what is measured | the owner: whether the test dismisses a consent dialog (a measure change) |
| `off screen` only | 38 | 0.4% | the fleet itself does not repeat it on a smooth-scrolling page (#110, #111); the measure was kept | the fleet at 1920x1080 (A11-643, under way): recheck then |
| `no counterpart, stops`: panels and menus the fleet's probes left open | 109 | 1.2% | the fleet's page state (classes.berkeley.edu 65, nps.gov 21, adafruit.com 14, epa.gov 9) | as ocw.mit.edu's |
| `no counterpart, stops`: the walk starts elsewhere | 28 | 0.3% | jsfiddle.net's editor takes the focus on load and the fleet's walk begins at the top of the page: a question of the measure. **Decided by the Owner on 2026-12-19 (A11-718): the walk starts at the document start** (section below) | done in A11-718 |
| `no counterpart, stops`: a lap's alignment | 18 | 0.2% | gao.gov's carousel has three `READ MORE` stops in Foresay's Chromium and two in the fleet's Edge | not Foresay's: the browsers' |
| `no counterpart, stops`: trello.com's skip link | 17 | 0.2% | Playwright's Chromium never gives a consent ring's skip link the focus: the browsers' | the owner: whether the measure names such a unit (found on the path, below) |
| the tails (`no counterpart, links` 38, the formFields, headings and graphics classes under 0.2% each) | 159 | 1.7% | none of them is over 0.4%; each is a page or two | not a class of the bar |

**The fresh capture the plan names.** `page moved` and `fleet-differs` are not among the classes over 1.5% (the frozen pages do not drift), so the plan's ask for a fresh capture of the development set is not made.

**Questions about the measure** (none was changed by this loop): whether the corpus walk resets the focus to the document start as the fleet's does (jsfiddle.net, 25 units) was decided afterwards by the Owner, 2026-12-19, and changed in A11-718 (section at the end of this page); and whether trello.com's ring may hold a link that Playwright's Chromium never reaches (17 units). They are in the pull request's `found-on-path.json` of pass 22 and are for the owner's Decision.

**The final exam** is the fresh held-out round of A11-642 and what follows it, and is not this ticket's. The figures on this page are development figures on seen pages.

## What is left on the frozen pages

As of pass 10, three classes are over 1.5% on each build. Their 654 units on 160, by whose they are:

| class | units | page state: the fleet saw a different page | ours | not settled |
|---|---|---|---|---|
| `unexplained, stops` | 238 | 147 | 64 | 27 |
| `no counterpart, stops` | 238 | 104 | 60 | 74 |
| past the end of the predicted walk | 178 | 62 | 115 | 1 |
| all three | 654 | 313 | 239 | 102 |

* **Page state, panels the fleet opened.** Its probes pressed menus and filters before the walk and left them open. Pressing the same controls on the same frozen pages brings up the controls missing from the test's walk: 66 of 67 on ocw.mit.edu, 58 of 65 on classes.berkeley.edu, and most or all on cms.gov, adafruit.com, nps.gov and epa.gov.
* **Page state, a consent dialog the fleet did not have.** On dictionary.com and thesaurus.com the fleet's captures hold no trace of the dialog, and the test's walk is held inside it. It is served from the same recording; why the fleet's browser does not show it is not known. Dismissing it in the test would change what is measured.
* **Ours, the walk stops and the fleet presses on: 186.** The test's walk ended when the focus came round (until pass 15); the fleet's goes on. trello.com 98 (the fleet is in the same ring of a consent banner and a skip link, up to 108 stops), marksandspencer.com 45, nsw.gov.au 25, bu.edu 14 (its fleet walk began inside an open menu). Passes 11 and 15 are this.
* **Ours, other words for the same control: 53.** census.gov's arrows (pass 14) are the largest part.
* **Not settled: 102**, jsfiddle.net's code editor the largest.

93% is 8800 of 9462 units. With pass 15 both builds are over it as the measure counts (8808 and 8821; see pass 15 for how much of that is matched past the fleet's Tabs), and one class is over 2%: `unexplained, stops`, at 3.1%.

## 1920x1080: the set moves to the fleet's new window (A11-644)

The fleet reads pages in a maximised 1920x1080 window at 100% scaling (A11-643), and its viewport is 1920 x 1009. The development set's fleet records were all at the old window (1008 x 729 for 107 of the 130, 1000 x 676 for 22), so the loop was steering at a window users no longer have. The 65 frozen pages were captured again on the fleet, the same saved bytes, and the loop's primary set is now [`results/frozen-pages-1920x1080`](../frozen-pages-1920x1080/README.md) (`rounds.txt`). [`results/frozen-pages`](../frozen-pages) stays, unread by the loop: the same URLs in two rounds would give duplicate test titles.

Foresay is read at each page's recorded viewport (`agreement/capture_viewport.py`), and at its own default, 1920 x 1009, where a page has none. The reading is one pass of each build with no fix: **96.2% on Chromium 160 and 95.6% on 159, against 93.4% and 93.2% at the old window** (pass 23). The row above says that the set changed and not the code. What moved is in the new folder's README: the classes over 1.5% went from two to one, and `unexplained, stops` fell from 290 to 153 units and `no counterpart, stops` from 180 to 25, mostly pages whose open panels and skip links were counted as the fleet's page state at the old window (ocw.mit.edu, classes.berkeley.edu, trello.com). The dictionary.com and thesaurus.com dialog (90 units) is the largest part of what is left, and is not the window's.

The old figures are not comparable beyond this: a different capture of the fleet (protocol 25, not 24), one more page compared (61, not 60), and no page was read at both windows by one capture. Passes that follow compare with this row.

## A11-718: the walk starts at the document start

**This is a deliberate change of the measure (Owner, 2026-12-19).** The 2026-12-16 Decision on #111 kept the measure as it was in pass 22; for this one point the Owner's Decision of 2026-12-19 (option B, "start the corpus walk from the document start") supersedes it. The measure compares Foresay's walk with the fleet's on the same page, and when they start in different places the units measure the harness, not Foresay.

**The cause, proved on the frozen jsfiddle.net page** (Owner's condition 1; full proof in [`pass-a11-718.md`](pass-a11-718.md)). The test's `blur()` empties `document.activeElement` but Chromium keeps the sequential focus navigation starting point where the focus was (A11-638). On jsfiddle.net the editor takes the focus on load, so the old walk went round the editor: 28 of its first 30 stops are the editor's one kind of element. With the start moved to the start of the body (`startAtDocumentStart`, `sample-suite/tests/corpus/start.ts`) the first stop is the page's first tabbable control in document order, and its first five stops are of the same kinds as the fleet's.

**The reading** (Linux 160.0.8195.19, frozen-pages-1920x1080, 4 workers, one reading each side, the same package; the before is **the old walk's figure**):

| | old walk (before) | new walk (after) |
|---|---|---|
| figure | 95.8% (8854 of 9246) | 96.5% (8921 of 9246) |
| `no counterpart, stops` | 76 units | 27 units |
| `unexplained, stops` | 165 units (1.8%) | 169 units (1.8%) |
| classes over 1.5% | 1 (`unexplained, stops`) | 1 (`unexplained, stops`) |
| jsfiddle.net `no counterpart, stops` | 25 | 2 |
| jsfiddle.net `unexplained, stops` / `history, stops` | 0 / 0 | 4 / 6 |
| catalog.data.gov `no counterpart, stops` | 7 | 0 |

The figure is not judged by the keep rule: the change is kept by the Owner's Decision, as pass 15 was. The rise of 4 units in `unexplained, stops` is on jsfiddle.net, where 25 stops that had no counterpart now have one and 10 of them are not told as the fleet's. The 1920x1080 row's 96.2% is an earlier reading of the same package and differs from this section's 95.8%; the before here is the one made beside the after, and the difference between readings of one package was not examined. Of the 49 units that `no counterpart, stops` lost, 23 are jsfiddle.net's and 7 catalog.data.gov's; the other 19 are on other pages and were not examined.

The structure and large projects take the same start, because their bodies are held equal to the corpus one (`agreement/test_large_walk.py`, `test_structure_walk.py`). Their walks changed with it and are not read again here. `banner-held`, `paced` and `tab-walk` keep the blur: they are separate measurements and the Decision names the corpus walk. Figures are development figures on seen pages.
| A11-765 1 | exam-4 pages: each snapshot's clock is its page's earliest fleet `capturedAt` (`set-clock-from-records`). **Kept** by the keep rule (exam 4 rose on both builds; combined flat, inside the spread). 18413's 37 misses -> 25-29. [`a11-765/pass-1.md`](a11-765/pass-1.md) | this pull request | 96.9% -> 96.8% / 97.0% | 97.0% -> 97.0% / 97.1% | 160: 0, 159: 0 | 8, two readings of 17 and 16 min |
| A11-765 2 | exam-4 18407: a link the author named that holds block content keeps its children in the buffer (3 variants, replay over `a765-1b`). **Dropped** by the keep rule (development fell 0.3-0.4 on both builds; exam 4 rose 0.4). [`a11-765/pass-2.md`](a11-765/pass-2.md) | none | 97.0% -> 96.8% | 97.1% -> 96.9% | 160: 0, 159: 0 | replay, 10 min each |
| A11-765 3 | 18439's form-field list: the sweep's disclosure probe leaves the caret where it was, so the backward walk goes on past the first collapsed control. Replay over `a765-1b`: **kept** by the keep rule (rose on both builds, fell on neither). [`a11-765/pass-3.md`](a11-765/pass-3.md), [`a11-765/step-3-form-fields.md`](a11-765/step-3-form-fields.md) | this pull request | 96.9% -> 97.25% (mean of two readings) | 97.05% -> 97.35% | 160: 0, 159: 0 | two readings per build, in the note |
| A11-765 4 | 18409's `::after` image of a link is a graphic of no text (`a.btn:after { content: url() }`). Replay over `a765-3b`: **kept** (rose on both builds, fell on neither). [`a11-765/pass-4.md`](a11-765/pass-4.md) | this pull request | 97.2% -> 97.4% (replay) | 97.4% -> 97.5% | 160: 0, 159: 0 | replay 8 min |
| A11-765 5 | the exam-4 pages scored against a recapture from frozen pages (the fleet against itself 89.8% -> 99.3%); readings of #176's code. A change of what is scored against, not of Foresay: no keep rule. [`a11-765/pass-5.md`](a11-765/pass-5.md) | this pull request | exam 4: 94.8% -> 98.5% (not comparable: new records) | 94.9% -> 98.6% | n/a | two readings per build, in the note |
| A11-770 3 | the form-field probe puts back what NVDA announced of the caret's containers (`speakTextInfoState`), so the siblings of a collapsed control are not announced with their landmark and list again (18103: 6 units a reading, 18111). Replay base vs reading: **kept** by the keep rule (rose on 159, +2 on 160, fell on neither). [`a11-770/pass-3.md`](a11-770/pass-3.md) | this pull request | 97.9% -> 97.9% / 98.0% | 98.6% -> 98.6% / 98.5-98.6% | 160: 0, 159: 0 | 8, two readings of 18 min, base by replay |
| A11-770 4 | the walk's test types into an editor made of another element (`contenteditable`/`textbox`), and NVDA's focus object follows its node by id when the tree is read again, so the typed keys of 18181 are spoken. Replay over `a770-4a` and readings `5a`/`5b`: **kept** (rose on both builds, fell on neither). [`a11-770/pass-4.md`](a11-770/pass-4.md) | this pull request | 97.9% -> 98.0% / 98.0-98.1% | 98.6% -> 98.5-98.6% | 160: 0, 159: 0 | 8, two readings of 18 min, base `a770-3a`/`3b` |
| A11-770 6 | a landmark's `xml-roles` are the words the page wrote in its `role` attribute (`secondary-navigation`, `footer` say a bare `landmark`); 18174 9 -> 5 misses. Readings `6a`/`6b`: the figure is inside the run spread; kept for its page and the Owner's Decision order. [`a11-770/pass-6.md`](a11-770/pass-6.md) | this pull request | 98.0% / 98.1% -> 98.0% / 98.0-98.1% | 98.5% -> 98.4-98.7% | 160: 0, 159: 0 | 8, two readings of 18 min, base `a770-5a`/`5b` |
| A11-778 | a placeholder the page clears a moment after the focus (the Towson shape): a stop on a field with a placeholder waits for a tree 320 ms after the move and takes only its placeholder. Fleet job `fj-20261221T002348Z-264fd8`: NVDA says `blank` at every delay from 0 to 320 ms. Replay over one recording: **dropped** by the keep rule (the figure did not rise, and two units that agreed no longer do). [`pass-a11-778.md`](pass-a11-778.md) | this pull request | 98.0% -> 98.0% (replay, 9878 of 10083 units, 84 pages) | not read (160 decides) | 160: 0, 159: not read | 4, 17 min 58 s to record, replay 4 min 51 s |
| A11-770 7 | the suite's browser prefers reduced motion, as the fleet's Edge does (`--force-prefers-reduced-motion`): 18501's Splide carousel starts paused (`Start autoplay`, `Go to last slide`); 18501 6 -> 1-2 misses, 18113 3 -> 0-1. [`a11-770/pass-7.md`](a11-770/pass-7.md) | this pull request | 160: 98.0-98.1% -> 97.9% (18146's swing); 159: 97.8-98.0% -> 98.1-98.2% | exam 4 98.5% -> 98.8% (159) | 160: 0, 159: 0 | 8, two readings of 20 min, base `a770-5a`/`5b` |
| A11-779 | a stop shown as it took the focus is not `invisible` when the tree was read after its menu closed (the page's `focusin` says `shown`). One recording, replayed with and without: figure identical (9888 of 10083). **Kept** as a fix the development set cannot measure (pass 18's precedent). [`pass-a11-779-invisible.md`](pass-a11-779-invisible.md) | this pull request | 98.1% -> 98.1% | not read | - | 1, 45 min 29 s |
| A11-781 | the Foresay side of what A11-770 left: 18182's clock follows the fleet's records (host change); a field in an empty label is named by its title (18117 10 -> 6 / 4); a page that did not scroll cannot have brought a node on screen (18117, 18146); a native `<article>` has no `xml-roles` (no unit moves until A11-782's recapture). The stop rule's three are not counted: two measured pull requests, each under 0.3. [`a11-781/closing.md`](a11-781/closing.md) | #193, #196, #198, #199, this pull request | 98.0-98.2% -> 98.3-98.4% | n/a | 160: 0, 159: 0 | `a781r1`, `a781s2r1`, `a781s3r1` (SHARDS=8 from step 3), replay for step 4 |
| A11-934 | six shared causes: the walk's browser says it is a box's Edge and is told one `resize`, a refused frame reads no address and has its host for a title, an image list marker says nothing, a placeholder of spaces keeps its empty string. 25 pages read, not the figure; three landmark pages are not explained. [`a11-934/closing.md`](a11-934/closing.md) | #283, this pull request | 25 pages: 5141 -> 5149 of 5184 | 25 pages: 5140 -> 5149 of 5184 | n/a | 8, two readings of 11 min, base `main` |
| A11-991 | a feed the fleet's boxes loaded again is loaded again before the corpus walk, and a set that grew after the focus is told as it was (18135: 9 stops). A new exam's feeds are now loaded again, so its figure is not like for like with earlier ones. [`a11-991/closing.md`](a11-991/closing.md) | this pull request | 9 pages, not the figure: 18135 270 -> 279 of 279 | the same on 159 | 160: 0, 159: 0 | 3 `--only` readings of 13 to 18 min, one of them the base |
| A11-992 | the landmark before a list's first item: 18140 and 18174 are scored against records read from a rebuilt NVDA buffer, and a recapture that shows no rebuild is void. 18120 and 18124 are not established (A11-997). No Foresay code. [`a11-992/closing.md`](a11-992/closing.md) | this pull request | 7 pages, records changed | 7 pages, records changed | n/a | 1 of 7 pages and the guards, and 18174 again |
| A11-995 | a page with no `lang` has the browser's first language, and the lists are walked in the fleet worker's order, so 18106 and 18505 name a language where the boxes do. [`a11-995/closing.md`](a11-995/closing.md) | this pull request | 11 pages, not the figure: 18106 198 -> 202 of 202, 18505 208 -> 209 of 209 | 18106 197 -> 202 of 202, 18505 208 -> 209 of 209 | 159: 1 (18539, a Tab stop that also varies on `main`), 160: 0 | 2 `--only` readings of 17 pages, one of them the base, and 18539 again |
| A11-994 | `off screen` at the stops left after owner-11: what clipping boxes leave of a link, a tree of the move that shows it, a frame's document, an element that arrives hidden, a box right of the window. 18123 66 and 67, 18145 0 and 18539 18 agree in both builds; the other stops are named. [`a11-994/closing.md`](a11-994/closing.md) | this pull request | 26 pages and guards, not the figure: the 4 stops above agree | the same on 159 | 160: 2 (18146 stops 1, 2), by the page's own animation | 2 `--only` readings of the change (31 and 15 min), one of the base and 3 pages of the base again |
| A11-997 | 18120 and 18124 are scored against records read from a rebuilt NVDA buffer: the worker's first NVDA+F5 reloaded them, and its second rebuilds. No Foresay code. [`a11-997/closing.md`](a11-997/closing.md) | this pull request | 2 pages: 284 of 288 -> 288 of 288 | the same on 159 | 160: 0, 159: 0 | 1 `--only` reading of 2 pages and the guards |
| A11-998 | `clickable` before a heading, a link or a landmark: a listener the scroll brings is not heard on a node that was below the window before it (18663, **kept**), and 18114 and 18157 are scored against records read from a rebuilt NVDA buffer. For the five pages A11-930 left to capture again, [`a11-1018/closing.md`](a11-1018/closing.md) is the later word. [`a11-998/closing.md`](a11-998/closing.md) | [#339](https://github.com/a11ign/announcement-emulator/pull/339) | 4 pages and guards, not the figure: 18114 319/321 -> 320/321, 18157 133/135 -> 166/168, 18663 232/236 -> 243/243, 18686 314/318 -> 318/321 | the same on 159 | 160: 0, 159: 0 | 1 `--only` reading of 4 pages and the guards |
| A11-1007 | a link that appears as it takes the focus and stays off the screen is said `off screen`, and a Tab to an image map's area leaves NVDA's focus where it was. [`a11-1007/closing.md`](a11-1007/closing.md) | this pull request | 3 pages and guards, not the figure: 18511 stop 83 and 18125 stops 28 to 30 agree; 18125 143 of 143, 18511 225 of 226 | 18125 143 of 143, 18511 226 of 226 | 160: 0, 159: 0 | 2 `--only` readings of 12 min, 1 probe job |
| A11-1003 | pictures a scroll draws and the page keeps are in the graphics list (18514). 18170's nine slide units differ between box captures. `landmarks` 0 of 18514 is open and unexplained. [`a11-1003/closing.md`](a11-1003/closing.md) | this pull request | 2 pages and guards, not the figure: 18514 `graphics` 12 to 14 agree, 145 of 147 | the same on 159 | 160: 0, 159: 1 once (18170 `stops` 2, the same on `main` by replay) | 2 `--only` readings, 9 and 10 min |
| A11-1173 | the walk starts where the box's two earlier Tab probes left the page, measured with no Foresay attached, not where its sweeps did (rule `off-screen`: the moment of the reading is not the cause). It also says what the state is behind A11-1082's row of 11 header links. [`a11-1173/closing.md`](a11-1173/closing.md) | this pull request | 17 wide-set pages, not the figure: 3798 -> 3808 of 3885, the 8 header units agree | not read | none shown (19533's 5 units are also lost by a repeat of the old code); 18627, 18663 and the guards not read | 1 reading of 17 pages before and after, and 19533 again on both |
| A11-1198 | a change of what is scored against, not of Foresay: the three development sets in the repository are our own reader's captures of 30 and 31 December (NVDA 2026.3.2, worker code `f7b06d4e960aee58`), whole in their archives, and `--only` names the reader. Figures from before are not comparable. Until the next full pass is remembered on a host, `--only` without `--before` reports BEFORE as "not comparable, the fleet record changed" | this pull request | 3 pages and guards, not the figure, both sides scored against the new records: 18114 327/328, 18538 165/165, 18653 222/222, unchanged | the same on 159 | 160: 0, 159: 0 | 2 `--only` readings on the compute server, one of them the base |
| A11-1188 | a page every capture of the box loaded again is loaded again before the corpus walk, a feed or not, so a link to what the page wrote into its history as it was read is `visited` (18710: 2 stops). The corpus readings of those pages are not like for like with earlier ones. [`a11-1188/causes.md`](a11-1188/causes.md) | this pull request | 16 pages, not the figure: 18710 279 -> 281 of 282, the other 15 the same; 18112 (memory limit), 18170 and 18634 left out | the same on 159 | not counted | `--only` readings on the compute server |
| A11-1235 | the corpus walk resizes a page from the window its fleet record names (1896x988) to the one the box reads it in (1912x948), so what is off screen and where a line wraps follow the box. Corpus readings from before are not like for like. [`a11-1235/closing.md`](a11-1235/closing.md) | this pull request | 30 pages, not the figure: 6308 -> 6309 of 6330 (18660 `stops` 12), none lost | the same on 159 | not counted | 1 reading of each side on the compute server, 1 fleet job of 2 captures |
| A11-1284 | the corpus walk presses NVDA's `Control+Home` before it scrolls to its field and, in an agreement run, waits as the box's worker does before it focuses it, so a header or content the page puts in does not leave a typed field off screen. Field readings from before are not like for like. [`a11-1284/closing.md`](a11-1284/closing.md) | this pull request | 29 pages and 6 guards, not the figure: 8029 -> 8031 of 8037 (18114 `field` 0, 18686 `field` 0) | the same on 159 | not counted | `--only` readings on the compute server |
