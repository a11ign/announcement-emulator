# Reading and scoring a batch (A11-1052)

Proven on batch a's first ten pages, Chromium 160, on 2026-12-27. No figure is reported from that run. `H` is the batch's home on the host, `middleware/` the working directory, and the batch's server is running.

```sh
H=$HOME/.local/share/a11ign/wide-set-1/<batch>
# after `frozen_pages.sh collect <job>` with FROZEN_HOME=$H
python3 agreement/wide_set.py starts $H/records
python3 agreement/sweep_plans.py pages $H/frozen-pages-real.json $H/records $H/sweep-plans-host.json
EXAM=wide-set-1 FROZEN_HOME=$H DEV_LOOP_BUILDS=160.0.8195.19=1.66.0 AE_SWEEP_PLANS=$H/sweep-plans-host.json SHARDS=<n> LOCK_WAIT_SECONDS=3600 sh agreement/production_exam.sh read frozen 160.0.8195.19
EXAM=wide-set-1 FROZEN_HOME=$H DEV_LOOP_BUILDS=160.0.8195.19=1.66.0 sh agreement/production_exam.sh score $H/frozen-pages.json $H/results
```

**`$H/frozen-pages.json` holds the learning pages only, and nothing writes it yet.** `frozen-gate.json` names its pages by `capture-host`, as the records do, but it still lists the sealed pages. Keep the entries of its `sample` whose `live` is a `live` of `frozen-pages-real.json`, which `wide_set.py split` cut to the learning pages. It stays on the host: it lists learning pages by port.

**Every stage that opens a browser** (A11-1052's Decisions, 2026-12-27) runs with `TMPDIR` set to a folder of its own under `/dev/shm` (`mktemp -d`), removed when the stage ends, so that the browser's throwaway profile is in memory. Recordings and results stay on the drive.
