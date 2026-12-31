# Two readers: <what was compared> (<ticket>)

Before box time is asked for any unit, run `explain` on it, from `middleware/agreement`:

```sh
python3 -m two_readers.explain <page> [<channel> <unit>] [--keys]
```

`two_readers compare` runs it on every unit that separates the readers, into `explain/` beside its `--detail` file. It reads kept captures and the saved page only, and prints evidence, never a verdict. `--keys` also opens a browser on the host and presses each reader's own keys on the saved page, for a unit that follows key presses; `compare --keys` does it for every such unit that separates the readers.

**"Not explained" is allowed only with the three fields below filled. "Not traced" is not an answer.**

**The reasons are in the tool's `--out` report.** Each page that is not `alike` has a `reason` under `pages`, and each unit one in its row of `differences`, with the captures, steps and times it rests on, or the words `reason not known`. Quote them; do not guess one. A reason you find yourself is stored beside the tool's with the captures that show it, and `compare --reasons` carries it:

```sh
python3 -m two_readers reason <reasons.json> --report <report.json> --page <page> [--unit <channel> <number>] --by <role> --why <text> --evidence <capture> ...
```

A unit's reason can be late words, a moving part or the page's own keys (with `--keys`); `explain` prints what each rests on. A moving part names each item by the number of its own unit in the channel, with the captures of each side that met it and the page's ages. `compare` counts each side's captures by worker code under `worker codes`; `--code` takes every version that counts, and `--sides code` sets two versions of one reader against each other.

No page text or address goes into the report (ADR 0047): name the output's path on the host, not what it says of the page.

## The answers

| Answer | Units |
|---|---|
| <answer> | <count> |

## The units

| Page | Channel | No. | What it is | Answer |
|---|---|---|---|---|
| <port> | <channel> | <n> | <what kind of thing, not its words> | <answer> |

## Not explained

One block for each unit, or for each group with one output.

### <port> `<channel>` <n>

* **`explain` output:** `<path of the .txt on the host>`
* **Ruled out, and by what in the output or a capture:** <...>
* **The next thing to check:** <one check, and what each result of it would mean>
