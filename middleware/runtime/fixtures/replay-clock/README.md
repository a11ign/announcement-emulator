# replay-clock (A11-646)

`v2-<name>.jsonl.gz` is a recording as `AE_RECORD` writes it since A11-646 (`main.py`, `Recording`): every row of what the browser's side told the runtime, and every call of the loop that drives the predictor between two events (`tick`, `swept`, `drained`), each with the times the runtime read from the clock while it did it, the answers it was given (`busy`) and the number of sweep results it took (`taken`). Its first row is `meta`.

`v2-<name>.sent.json.gz` is `{records, stats}`, what that same run sent the middleware (its `record` lines, and the totals of its `drained`). `test_replay_clock.py` replays the recording and finds those records in it, but for how long each took (`ms`).

The two are made from the sessions of `../devtools-tab-order.jsonl.gz` and `../devtools-basket-live.jsonl.gz`, which are of pages of `middleware/sample-suite` (no third party's): `main.py` is told them over its collector, as the browser's side tells it, waits eight seconds (so that the page's state is swept in an idle moment of the run, and the result taken in the loop), is drained and quits.

**Words rewritten by A11-1195** (rules.md `empty-piece`): in `v2-tab-order.sent.json.gz` the `text` and `utterances` of the load record, where NVDA's fleet record keeps an empty piece between two links (`link, Home, , link, Basket`). The strings NVDA makes did not change, only how they are written down, so no other field was touched and the recording was not made again. The same rewrite was made in `../devtools-main-records.json.gz`.

To make them again, with the emulator's virtualenv and NVDA's source in `$EMU_DOWNLOADS`: `python3 middleware/runtime/test_replay_clock.py --make`. A change to `main.py`'s loop that changes what a recording holds is made again with it.

They are not named `devtools-*` because `test_main.py` replays every `devtools-*.jsonl.gz` under `fixtures/` against a golden of its own.
