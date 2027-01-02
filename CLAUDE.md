# foresay

**Never create a repository called `announcement-emulator` in the `a11ign` organisation again**, not even for a moment. This repository had that name, and GitHub's redirect from it would then end for good, for every old link, clone and commit address.

## Checking a fix to Foresay (A11-876)

* **Fix the rule, not the page** (A11-1051): find the rule's row in `middleware/docs/rules.md`, name its place in NVDA's or Chromium's source in the pull request, and make Foresay follow it for every page. A rule fixed before that still misses is replaced, not patched.
* No branch for one page. A miss that no rule in the source decides is left, and what was learned is written down.
* A fix commit carries the line `Rule: <id>` (the row's id) in its message.
* Test on small generated pages that exercise the rule from every side, and on the failing pages: `middleware/agreement/dev_loop.sh <out> --only <ports | worst:<n> | cause:<name>>`, or `replay_pass.sh` with the same `--only` where the change is the predictor's alone.
* To compare two trees over recordings (a base with a change), use `python3 middleware/agreement/compare_replays.py <base> [<other>]`, never a script of your own: it remembers each answer, so a base is replayed once for every ticket. Call it directly, not under `atomaut budget run` (A11-1006).
* What it is run on (A11-1034): the ticket's pages, plus the pages where the change fires, then the pull request; the next full pass proves the rest. Name them (`--recordings <pass>:<ports>`) or give `--changed`, which picks them where it can. A whole pass is refused unless `--whole "<why>"` says why, and only the Owner or a ticket that asks for it gives that.
* One full pass (`--full "<why>"`) after a batch of fixes, made by the Owner or by a ticket that says so.
* At most two readings run at once on the agents host, with no more than 6 shards together, each in a `DEV_LOOP_HOME` of its own: give `SHARDS=3` to an `--only` run so that another can read beside it. Call `dev_loop.sh <out> --only ... --wait 1800` directly: it waits for its turn, then asks the board for its own lease. Never put it under `atomaut budget run`, and never write a `flock` of your own round it (A11-947).
* `dev_loop.sh` and `replay_pass.sh` say as they start how long the pass should take and when it should end. Never wrap either in a `timeout`.
* A script that opens saved pages in a browser runs through `middleware/agreement/copy_limit.sh <workers> <command>...` (A11-1057): a browser otherwise leaves the board's group, and one page can take the host's memory.
* A ticket's acceptance asks for its pages' before and after, not for a new figure.
* The keep rule (`dev_loop.py keep`) judges the batch's full pass, not each fix.
* From a merged batch to the next tickets, one command: `middleware/agreement/next_batch.py` (how a run uses it is in the development loop's page, A11-1015).
* **The whole Python suite is CI's.** Before a push, run the test modules of the files you changed and those that name them (`cd middleware/runtime && python3 -m unittest test_<one> test_<two>`), then push: CI runs every module in about 6 minutes. `unittest discover -p 'test_*.py'` over `middleware/runtime`, or `suite.py nvda`, takes 30 minutes or more on the agents host and up to 10 GB that other tickets wait for. To see one red module of CI again, run that module.
* A break check names the faults of the lines you changed, each with the test modules that reach them, never the whole suite for each fault.

How the loop works: [middleware/results/dev-loop/README.md](middleware/results/dev-loop/README.md) and [replay.md](middleware/results/dev-loop/replay.md).

## Comparing speed and memory (A11-1231)

* "No difference that can be told" is not "the same": quote the answer's sentence on what size of change it could not tell.
* An ordinary change: the short form, once: `atomaut budget run --name=<ticket>-compare -- python3 middleware/benchmark/compare.py origin/main --layout <full layout>`. It ends within 10 minutes.
* Choosing between candidates by memory: add `--only memory`.
* `--long` or `--full` only when the ticket asks for a wall time or a heavy case, or the short form says "no difference that can be told" and the ticket's decision hangs on it. Name one case, and say the expected time first.
* Do not run a comparison again until it passes: "no difference that can be told" is a result, and goes in the pull request with its spread.

Which command does what: [middleware/benchmark/README.md](middleware/benchmark/README.md).

## Two readers that differ (A11-1136)

* Run `python3 -m two_readers.explain <page> [<channel> <unit>]` (from `middleware/agreement`) before asking for box time. It reads the kept captures and the saved page's own scripts: no box, no new capture. With `--keys` it also presses each reader's keys on the saved page, which opens a browser on this host. `two_readers compare` runs it by itself, into `explain/` beside `--detail`, and takes `--keys` too.
* "Not explained" is allowed only with its output, what was ruled out, and the next thing to check. "Not traced" is not an answer.
* A report of the two readers starts from [middleware/agreement/two_readers/report-template.md](middleware/agreement/two_readers/report-template.md).
* The output holds page text: it stays in the host's records folder (ADR 0047).
