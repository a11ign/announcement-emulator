# Why Foresay said a phrase: the history (A11-1137)

`AE_HISTORY=<folder>` makes the runtime write, for each phrase, which element it came from, which of NVDA's functions made each part, what the browser had said of the element, and whether NVDA cancelled or dropped it. It is off
by default, and then nothing of it is imported or watched. It changes no phrase and no record of the runtime: a replay gives the same records with it on and off. A live run with it on is slower (see Cost), so it can read a page's trees at other moments, and a long sweep can meet its time limit.

```sh
AE_HISTORY=~/history python -I middleware/runtime/replay.py <recording.jsonl.gz>      # a replay
AE_HISTORY=~/history <any run of the middleware>                                      # a live run: the runtime and its sweeper both take it
```

**The history holds page text, typed characters and addresses.** A folder that does not exist is made with mode 0700 (one that does keeps its mode), each file with 0600, a relative path is under where the run started, and a folder inside a git checkout is refused (ADR 0047): the run says so on stderr and goes on without
a history. Nothing of it goes to a record, a report or Grafana. A write that fails, or a failure of the watching of NVDA's functions, ends the history and not the run.

## The history of a missed unit

```sh
python3 middleware/agreement/why.py <out dir> <port> <channel> <i> [--build <build>] [--json]
```

It takes a unit of a pass's table (`units/README.md`), as `miss-groups.md` names it and writes the command under each. It replays that one page from the pass's recording (`dev_loop.sh --record`) with the history on, by
this working tree and the pass's bundle, and prints the rows that stand against the unit. Without `--build`, the newest build that missed it. It waits while a full pass or an exam is being read.

* Where the words replayed are not those in the table, it says that this tree answers differently from the pass, and prints no row for them.
* A unit Foresay did not say has no phrase: it prints the rows dropped or lost between its neighbours' rows, or that there are none. It names no cause.
* No row says which walk of a sweep made a list (a walk is made again without some elements, or under the fleet's step plan). The walk of the sweep's own tree is taken, and where presses of several elements said the
  words, each element's first is printed and that is said.

It prints page text to the terminal and keeps no file.

## The history at a unit the two readers differ on

```sh
python3 -m two_readers.explain <page port> <channel> <number> --foresay <out dir> --show      # from middleware/agreement
```

`--foresay` (off by default) adds, under each unit, what Foresay says at its place and the history of it, by the functions of `why.py`; <out dir> is the same as `why.py`'s. The page is replayed once, which takes minutes.
The newest build of the pass that has the page is taken. Foresay's list is placed against the unit's list as the measure places it against the fleet's, so the unit's number is the one `explain` gives, not the pass's.

* A channel Foresay has no list for (`transcript`, `focusContext`, the other probes) is printed as `missing`, and so is a page the pass does not hold or cannot replay, with why.
* Without `--show` the terminal gets the functions, lines and outcomes and no page words; the files under the records folder hold the whole.

## Files

One file for each process: `runtime-<pid>.jsonl` and `sweeper-<pid>.jsonl`, with `-<k>` after the number where a file of that name is already there. A line is a row, or `{"update": <n>, "outcome": …}`, which replaces the outcome of row `n` (a cancel is heard after the row was written).
`predictor.history.read(folder)` answers `{"runtime": [rows], "sweeper": [rows]}` with the updates applied.

## A row

One row for each speech sequence NVDA makes, in the order made: `n` names a row. A runtime keeps only some of them as records (a sweep keeps the first of each key press, and tells nothing of a read-through's), and a row does not say which.

| Field | Holds |
|---|---|
| `n` | the row's number in its file |
| `record`, `sequence` | the runtime: the number of records the predictor had made before the action's (`page-facts`, and the `error` and `verify` records of the runtime's own loop, are sent past it and not counted), and the phrase's place among that action's sequences; a dropped or `repeatFocus` row has the number of a record that is not its own. A sweep: `record` is `{walk, action}`, the walk (`null` while the page is read through) and the key press's number in it. A walk is made by several walkers, so these numbers repeat. `null` for a row outside both |
| `page`, `tree` | the page's number, and the time of the tree the document was reading |
| `answers` | `event` (`load`, `focus`, `typed`, `live`, `alert`, `state`, `repeatFocus`, `sweep:<walk>`, `sweep:read`, `other`), its time `t`, and `key`: the last key the test pressed before it (`{key, t}`; in a sweep, the sweep's own key, with no time) |
| `element` | the element the event is of, and in a sweep, which has none, that of the first part, which may be a container (each part has its own): `uid`, `backendId` (`null` in a tree that has none), `role`, and `path`, such as `main[1] > heading[2] > link[1]`: each step the role and its place among its parent's children of that role |
| `parts` | each string: `made` as NVDA built it, `spoken` as the synthesizer got it, its own `element`, the `file`, `function` and `line` that made it, and `askedBy`, the script or event of NVDA's the phrase answers |
| `read` | for each element of the phrase: `values` (below), and `nvda`, what each call of `getPropertiesSpeech` for it was given |
| `outcome` | `spoken`, `cancelled` or `dropped`, with `by` |

A value is `{property, value, from, readAt, age, since, sinceAge, before}`:

* `from: "tree"`: as the tree had it. `readAt` is that tree's time, `since` the time of the first tree that had this value, `before` the value before it. A state that has gone has `value: null` and its `before`.
* `from: "report"`: taken from the page's own report at NVDA's moment, with that event's time. A live region's words are a `text` value of this kind.
* `from: "ours"`: our own code made it. `by` names the function, `rule` the row of `middleware/docs/rules.md` it follows (`null` where there is none), and `arrived` is what the tree had. `msaaState`, `ia2State` and
  `ia2Role` are worked out by `emu/standin.py` for NVDA and are always of this kind.

`age` and `sinceAge` are the event's time less `readAt` and `since`, in ms. **A negative age** is a tree that began after the event.

## Outcomes

`spoken` says NVDA gave the sequence to the synthesizer's stand-in.

| Outcome | By what |
|---|---|
| `cancelled` | NVDA's code called `cancelSpeech`: the file, function and line that called it. Foresay has no synthesizer, so it cannot know whether the phrase had finished: it was cancelled **if it was still being spoken**, `msAfter` ms after its event |
| `cancelled`, `derived: true` | the focus moved on, so a focus phrase NVDA gave its expiry command expires (`eventHandler.py:186`; one of a control in focus mode, not what browse mode reads at the focus), unless its element holds the new one, with the move. Worked out by our code from NVDA's rule: `eventHandler` is a stand-in here |
| `dropped` | Foresay did not tell it: said unheard to restore a buffer, an empty phrase, or an event given up on (`record_lost`), with its cause; such a row has no parts |

## What it cannot say

* **A key press is not shown as cancelling speech.** The test's keys go to the browser and not through NVDA, so NVDA's own cancel at a key (`inputCore.py:593`) does not run.
* **The age is as exact as the tree reads are.** An incremental read keeps the parts it had no sign of a change in, and the predictor is not told which.
* **A live region's element is found by its words**, since NVDA is given the words alone: the smallest live region of the newest tree that holds them as whole words, and none where two as small do.
* **`values` are the properties the stand-in hands NVDA from the node**, not a record of each one NVDA asked for. `nvda` is what NVDA put into words.
* **A sweeper is sent the tree alone**, so its values have no `since` or `before`, and it does not know what the runtime changed in the tree before sending it.
* **Where one string object is used twice** (a space, or one of NVDA's role and state labels), the first maker may be named.
* **A sweeper reads one tree after another with no notice of a new one**, so a value of a later tree that our code once made of an earlier one is still told as `ours`.
* **Only the trees of the 8 pages read last are remembered**: `since` and `before` of an older page start again.

A replay writes the same history as the run, but for the process numbers in the files' names.

## Cost

Off: one look at the environment at NVDA's boot; over 59 recordings no difference above the base's own spread. On, the words are the same and the time is not. One run each, speech then sweeps, off to on:

| Recordings | Speech | Sweeps | History |
|---|---|---|---|
| the 60 kept fixtures | 12.6 s to 19.4 s (1.5 times) | 58.8 s to 133.4 s (2.3 times) | 14 MB |
| two runtimes of the sample suite, 1,421 phrases | 13.5 s to 45.4 s (3.4 times) | 69 s to 240 s (3.5 times) | 37 MB |

It is for looking into a phrase, not for a full pass.
