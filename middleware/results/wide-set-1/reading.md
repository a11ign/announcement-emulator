# Reading and scoring a batch (A11-1052)

The development loop reads the whole set, as a secondary one, with `dev_loop.sh <out> --full "<why>" --also wide-set-1` ([the loop's page](../dev-loop/README.md#rounds-kept-on-this-host-a11-1238)). The commands below score a batch as a held-out set.

**The four homes hold fewer snapshots than their `serve.json` lists** (counted 2027-01-02: a 98 of 117, b 208 of 236, c 225 of 253, d 199 of 223). A removed page's port stays unused, so a server of a home's own pages is started with `--recorded`: `FROZEN_HOME=$H sh agreement/frozen_pages.sh serve-start --own --recorded <bind> <first port>`. A copy of a home takes its `serve.json` along with `snapshots/`: without it, pages are numbered by place and other sites answer on the recorded ports (A11-1241).

Proven on batch a's first ten pages, Chromium 160, on 2026-12-27. No figure is reported from that run. `H` is the batch's home on the host, `middleware/` the working directory, and the batch's server is running.

```sh
H=$HOME/.local/share/a11ign/wide-set-1/<batch>
# in a home whose records are already collected, with FROZEN_HOME=$H
python3 agreement/wide_set.py starts $H/share-records     # after wide_accepted.py, below
python3 agreement/sweep_plans.py pages $H/frozen-pages-real.json $H/records $H/sweep-plans-host.json
EXAM=wide-set-1 FROZEN_HOME=$H DEV_LOOP_BUILDS=160.0.8195.19=1.66.0 AE_SWEEP_PLANS=$H/sweep-plans-host.json SHARDS=<n> LOCK_WAIT_SECONDS=3600 sh agreement/production_exam.sh read frozen 160.0.8195.19
EXAM=wide-set-1 FROZEN_HOME=$H DEV_LOOP_BUILDS=160.0.8195.19=1.66.0 sh agreement/production_exam.sh score $H/frozen-pages.json $H/results
```

**Do not collect again.** Each home's `records/` is merged from several jobs, and `frozen_pages.sh collect` empties it first. Leave that line out of the commands above.

**Some learning pages have no pair of captures** (`captures.md`). `python3 agreement/wide_accepted.py <out.sha256> $H` writes `$H/accepted.json`, the pages that have one, in the shape of `frozen-pages-real.json`. Give it to `sweep_plans.py pages` in place of that file. `production_exam.sh read` takes no pages file, so it reads every learning page; **leave `frozen-pages-real.json` as it is** and cut what is scored instead.

**To look at a few pages of a batch** (not to score them), read them in a home of the ticket's own whose `frozen-pages-real.json` lists only those, not in the batch's home: fewer than 20 pages take one slot and a share of the host, beside other readings ([a few held-out pages](../dev-loop/README.md#a-few-held-out-pages-a11-1177)).

**`$H/frozen-pages.json` holds the pages that are scored.** `wide_accepted.py` writes it beside `accepted.json`: `frozen-gate.json`, which also lists the sealed pages, cut to the pages read. Both files stay on the host: they list learning pages by port.

**Scoring needs the jobs' notes beside the merged records.** `score` packs the records and names the jobs that wrote them, from `<home>/records/.fleet-jobs`. Records copied there job by job do not bring it, so copy `<home>/records-by-job/*/.fleet-jobs/fj-*.json` (and a mixed job's) into it first.

**The misses by rule** of every batch at once, after each is scored (`README.md`):

```sh
W=$HOME/.local/share/a11ign/wide-set-1
python3 agreement/wide_misses.py results/wide-set-1/coverage.json a=$W/a b=$W/b c=$W/c d=$W/d
```

**Every stage that opens a browser** (A11-1052's Decisions, 2026-12-27) runs with `TMPDIR` set to a folder of its own under `/dev/shm` (`mktemp -d`), removed when the stage ends, so that the browser's throwaway profile is in memory. Recordings and results stay on the drive.
