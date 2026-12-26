# A11-1011: the framed-listener test waits for state, and a frame reached late is judged as one reached in time

## Which side was slow

Planning forced each order of events (2026-12-26). A late answer from a frame did not make the runtime take it for deaf. A late arrival of the runtime did give a false warning, for a frame whose page had replaced `window.dispatchEvent`, and it sent an `observe` from a sandboxed frame that runs no script. The test's fixed waits made that order happen now and then. So both sides are changed. That this order is what happened in the three workers' runs is an inference.

## The changes

* `page_script.py`: the dispatch used to find lost listeners is the browser's own `EventTarget.prototype.dispatchEvent`, not what the window has when the script goes in. `__aeCure` does nothing in a document that runs no listener.
* `test_a11_984_framed_listener.py`: it waits for the script, for each frame's last answer and for each key's events, with one limit of 60 s. A browser that is there and does not start, or a driver that ends, is a failure and no skip. Stderr is compared by the runtime's "could not be listened on" lines, as under load it also says truthfully that a reader process was given up.

## The load

`atomaut budget run --jobs=2 --min-jobs=2 --memory=3GB --name=a11-1011-whole -- load.sh <copy> <runs> <logs>`. `node` on the `PATH` it adds is `systemd-run --user --scope --quiet <node> "$@"`, so the browser is outside the quota.

```bash
#!/bin/bash
# usage: load.sh <copy> <runs> <logdir>. 6 busy loops and the runtime (CPU quota 10%) on 2 cores; node, and so the browser, outside the quota.
S=$(dirname "$(readlink -f "$0")")
c=$(python3 -c 'import os; print(",".join(map(str, sorted(os.sched_getaffinity(0))[-2:])))')
pids=(); trap 'kill "${pids[@]}" 2>/dev/null; wait 2>/dev/null' EXIT
for i in 1 2 3 4 5 6; do taskset -c "$c" timeout 1500 python3 -c 'while True: pass' & pids+=($!); done
echo "cores $c, loops ${pids[*]}"
cd "$1/middleware/runtime" || exit 1
for i in $(seq 1 "$2"); do
  t=$(date +%s)
  PATH="$S/nodebin:$PATH" timeout 250 systemd-run --user --scope --quiet -p CPUQuota=10% taskset -c "$c" python3 -m unittest test_a11_984_framed_listener > "$3/run_$i.log" 2>&1
  r=$?
  echo "run $i exit $r $(( $(date +%s) - t ))s $(grep -E '^Ran |^OK|^FAILED' "$3/run_$i.log" | tr '\n' ' ')"
  [ $r -eq 0 ] || exit 1
done
```

## Runs under it

| file | runs | result |
|---|---|---|
| `main` at `b1611c0a`, 12 tests | 3 (stopped at the first failure) | runs 1 and 2 pass, run 3 fails |
| this change, 17 tests | 20 | all 20 pass, none skipped, 43 to 52 s each |

The old file's failure was `test_a_frame_that_runs_no_listener_is_said_once_and_not_cured`, on the extra stderr line about a reader process, not on either message the ticket reports. Those two come from the late order, which the new tests force: with the guard on `__aeCure` taken away, `1 != 0`; with the dispatch fix taken away, the "could not be listened on" line.

## Each behaviour taken away

The whole file on a copy with one thing broken (limit lowered to 15 s):

| taken away | tests that failed |
|---|---|
| the dispatch fix | own dispatch, there first |
| the guard on `__aeCure` | no scripts, there first |
| the guard on a page's `EventTarget` | own `EventTarget`, there first |
| the window's dispatch altogether (the page's is asked) | own dispatch, in time and there first |
| `_check_frames` in `_install` | the 4 there-first tests with a frame of the page's own site |
| `_cure` | 9: other site, unbound, healthy there first, bare, replaced, deaf, and own dispatch, own `EventTarget` and no scripts there first |
| a key told twice | 11, the healthy frame among them |
| `mute` read as `deaf` | no scripts, in time and there first |
| nothing said when giving up | uncurable, no scripts (both) |
| an error answer not let be | nothing is said of a page that has gone |
| a second ask beside the first | a frame that is being asked is not asked beside |
| a browser that does not start is a failure | a browser that is there and does not start is a failure |
| a browser that is not there is a skip | a browser that is not there is a skip |

## Page 18104

`SHARDS=3 dev_loop.sh <out> --only 18104 --record --primary-only` (pass 52, `b1611c0a` with this change): in each of the two builds the video frame told 7 events (1 `observe`, 3 `focusin`, 3 `keydown`), no runtime or reading log has a "could not be listened on" line, 148 of 149 units before and after, and no guard page gained a miss. One reading to each side. No full pass.

## Not covered

* A page that replaces `EventTarget.prototype.dispatchEvent` itself before the runtime is there: the script has no untouched copy to take.
* A sandboxed frame reached late no longer sends one `observe` of its dialogs and form errors, which is what a frame reached in time does.
