# Two readers: <what was compared> (<ticket>)

Before box time is asked for any unit, run `explain` on it, from `middleware/agreement`:

```sh
python3 -m two_readers.explain <page> [<channel> <unit>]
```

`two_readers compare` runs it on every unit that separates the readers, into `explain/` beside its `--detail` file. It reads kept captures and the saved page only, and prints evidence, never a verdict.

**"Not explained" is allowed only with the three fields below filled. "Not traced" is not an answer.**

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
