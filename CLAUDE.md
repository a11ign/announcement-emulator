# announcement-emulator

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

How the loop works: [middleware/results/dev-loop/README.md](middleware/results/dev-loop/README.md) and [replay.md](middleware/results/dev-loop/replay.md).
