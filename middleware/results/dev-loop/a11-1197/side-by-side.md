# Readings side by side on the compute server (A11-1197)

Where the cluster's queue is named (`FORESAY_COPY_IN=pod` and `FORESAY_COPY_QUEUE`), Kueue is the only limit on how much is read at once. Such a reading of `dev_loop.sh` holds its loop home and slot 1 **shared**, so any
number run side by side. The rule is `queued_reading` in [reading_turn.py](../../../agreement/reading_turn.py). Every other host keeps the two slots and the 6 shards. An exam, a measurement of copies (`DEV_LOOP_COPIES`), and a reading
where the shared page server does not serve the saved pages still wait to be alone.

Two things the turn saw to while only one full pass ran at a time: a second queued full pass with `--since` is refused while the first is read, and `read_alone` (replays) and `next_batch.py` look at every holder of the shared
slot. What takes both slots without waiting (`capacity.py`, the follower that moves the page server, the tidy) finds them held for as long as queued readings overlap. Neither of the first two is on the compute server.

**Nothing runs side by side on the server until control's part below is made.**

Checked with a stand-in cluster only (`test_a11_1197_side_by_side.py`, `test_a11_1197_page_time.py`): no page was read by a real browser and nothing was handed to the server.

## What readings may share

| | Shared? | Why |
|---|---|---|
| The loop home | No, one for each reading | Its fixed names are one reading's: `batches/`, `queue-<build>.json`, `served-pages.json`, `served-before.json`, `finished-pages/`. `reading.lock` guards them |
| The package build (`bundle/`, `pack/`, `projects/`) | No | It is of one commit, and each build installs over the last |
| Foresay's installed runtime (`cache/<build>/`) | No | Each build removes and installs it, and copies read from it |
| Playwright's browsers (`~/.cache/ms-playwright`), the pnpm and npm stores | Yes | They are kept by version, and those tools lock them |
| Measured walk starts (`cache/earlier-probes/`) | Yes | Each file's name is a hash of the snapshot, the browser and the code, and it is moved into place whole |
| Page times (`dev-loop-page-times.json`) | Yes, already | Written under a lock |
| The server of the saved pages | Yes, it must be | One port for each page |
| The checkout | No, already one for each pass | A build writes `pins.json` in it |

## Does a page's time run while its copy waits?

No. The limits of the page (the test, its timeouts and the 180 s of a walk start) run inside the container, which has not started. The page's recorded time (`page_queue.py`, from `take` to `done`), which orders the next reading and
foretells its end (as if it were read with no other beside it), has the wait taken off: `copy_pod.py` measures it from the Job's creation until the container has begun, and the copy's line in `copies.log` carries it, the sum over its runs where a page is read again at the
memory limit. The monitoring is told `copy-wait` when the copy is handed to the cluster, so that its pass is one that reads and is told of where it dies, and `copy-start` once the container has begun, so that a copy that waits is not counted in `foresay_copies_running`. Its 300 s of silence are counted from the reporter's first sign, inside the container,
so they never ran while a copy waited. The copy-minutes told as idle are as before: a copy that waits for room has a page.

## In which order are copies admitted?

In the order they were created, over all readings: Kueue's default, with every copy the same size and no priorities. Each page is a Job of its own, made when its loop is free, so a reading never has more Jobs waiting than it has loops,
and a full pass goes to the back of the queue with every page. A page waits for the Jobs made before it and no others. Beside one full pass that is at most one round of 24 pages, about a minute and a half at the measured 83 s a page.

## What control needs (the owner makes it)

It can go in before or after this change: an older commit still takes its turn.

1. **`ansible/compute/files/foresay-loop.sh.j2`**: export `FORESAY_COPY_QUEUE=default`, the name of the LocalQueue in `queues.yaml`.
2. **`ansible/compute/files/foresay-gate.py`, a home for each pass**: give the unit `DEV_LOOP_HOME=$HOME/.local/share/a11ign/dev-loop-<name>`. The out folders stay where they are, so `fetch` and `--before` go on working. Before the
   pass starts, make `cache/earlier-probes` in that home a link to one folder that all passes share.
3. **The same file, a pass waits for the one it is compared with.** `--before <name>` works today only because the passes go one after the other. Side by side, the change's pass would start at once and end with "has no pass.json that names
   its readings: it cannot be BEFORE". So the unit first waits until `runs/<before>/ended` is there. If that holds anything but 0, or the unit `foresay-pass-<before>` is gone without having written it, the pass ends with a line that says so.
4. **The same file, the room on the disk**: when the pass has ended, remove `bundle`, `pack`, `mirror`, `projects`, `cache` and `batches` from its home (each path guarded, and the link itself, not what it points to). `readings` stays,
   since a later `--before` reads it. A queued reading holds no slot of its own, so it does not tidy older passes itself:
   `readings` grows until something removes what no later `--before` needs.
5. **`ansible/compute-server.yml`, the shared page server**: as foresay, `frozen_pages.sh service-install <the server's address> 18100`, once, while nothing is read. Without it every reading still waits to be alone. It also serves the two
   exam homes that `rounds.txt` names. Nothing moves it to a newer `main` there, since control's follower is not on that server: run it again, while nothing is read, after a merge that changes what it serves.
6. `queues.yaml` and `foresay-access.yaml` need no change.

To check it: hand in two small readings together. Both logs say `reading in ... with` within a few minutes of each other, and `kubectl -n foresay get jobs` never shows more than 24 that are not suspended.
