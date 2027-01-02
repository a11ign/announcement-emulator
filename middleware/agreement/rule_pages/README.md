# Rule pages (A11-1298)

Small made-up pages that ask real NVDA about every case of a rule at once, before a real page does. The pages are ours, so their words are in git. Their figure is their own and is never added to a figure of real pages: this
folder is no round, and no pass reads it. Nothing under `middleware/runtime/` names it or a case of it.

From `middleware/agreement`:

    python3 -m rule_pages make geometry --seed 1 --out rule_pages/pages/geometry
    python3 -m rule_pages check rule_pages/pages/geometry [--chrome <path>]

## Reading the set with both

1. Serve the pages to the boxes, and submit one fleet job over them, two passes (the address is this host's, as the fleet reaches it):

       atomaut process start --name=rule-pages --limit=6h --port=18990 --dir=middleware/agreement -- python3 -m rule_pages.serve rule_pages/pages/geometry <address> 18990
       fleet capture submit --pages <a JSON list of http://<address>:18990/<page>.html> --boxes <free boxes> --passes 2 --steps 600 --label <ticket>
       fleet job fetch <job> --to <dir>

2. Keep what NVDA said, have Foresay read the same files with the corpus project of `dev_loop.sh`, and compare:

       python3 -m rule_pages nvda <dir>/<job> --out rule_pages/results/geometry/nvda.json
       atomaut budget run --name=rule-pages --jobs=4 -- rule_pages/read_foresay.sh rule_pages/pages/geometry <loop home> rule_pages/results/geometry
       python3 -m rule_pages compare rule_pages/results/geometry --pages rule_pages/pages/geometry

   `compare` writes `results/<family>/comparison.json` and the family's counts into `figure.json`. A case is `differs`, `agrees`, `not steady` (the two passes of NVDA differ), `not read` (NVDA said nothing of it, or a
   reader did not press a key of its own) or `not laid out`. What is said of no case is in no case's status: it is counted beside them as `ofNoCase`. The figure of these pages is their own, and its aim is 100%.
3. Keep the cases that agree as a fixed test: `python3 -m rule_pages fixtures rule_pages/pages/geometry --chrome <a build's Chromium> --out rule_pages/fixtures/geometry/<159|160>`.
   `test_a11_1298_rule_pages_agreed.py` runs Foresay on those reads, with no browser and no Windows.

The geometry set's answer is [geometry.md](geometry.md).

## Making a set

`make` writes, for each page, `<page>.html` and `<page>.keys.json`, and `cases.json` for the set. The same family and seed give the same bytes. `check` lays each page out at the boxes' window size (1920 x 1009), writes
`layout.json`, and lists each case the browser does not show as meant: such a case is not counted.

Two things the browser does with these pages are left as it does them, and are part of what is compared. A box with `overflow: scroll` whose content spills and holds nothing focusable is itself a Tab stop, named by
the image inside it. A Tab to a button outside a `hidden` or `scroll` box scrolls the box, and it stays scrolled; `check` measures each case before that.

The geometry check asks of each element: its tag, name, whether it is a Tab stop and takes the focus, visibility, size, place, box, `overflow`, and that the case is inside the window. It does not ask whether the element is
painted over, nor read the accessibility tree.

## Keys

A case is a page and its keys. `<page>.keys.json` is the keys in order, each with the cases it belongs to. A key that begins `list:` or `walk:` asks the whole page (an elements list, the Tab walk) and stands once; any other
is its case's own. The worker's capture makes these lists and the Tab walk itself; it has no request for a case's own keys yet.

## A family

One file in `families/`, found by its name. The maker and the check know none. It gives:

| name | what it is |
|---|---|
| `PROPERTIES` | each property and its values; a case is one value of each |
| `page_of(case)` | the page the case stands on |
| `words(case)` | what names the case, after `case `; no two alike |
| `markup(case, name)` | its HTML, with the element under test marked `data-subject` |
| `keys(case)` | its keys, in order |
| `CSS` | its style rules |
| `MEASURE` | JavaScript, `element => facts`, run in the browser |
| `laid_out(case, facts)` | `None`, or why the case is not as meant |
| `laid_out_after(case, facts)` | optional: judged after the element is focused and the case's own keys (`tab`, `enter`, `space`) are pressed |

The maker puts a plain link before and after each case, so that an empty list or a lost place cannot pass as a result.

## How the other behaviours would be written

None of these is made yet: none is built before geometry has run on real NVDA.

* **Behaviour that changes after load:** the markup's script changes the element on an event the reading can see (a key, a focus), never after a time. `keys` holds that key, `laid_out` judges the page before it and `laid_out_after` after it.
* **Focus:** `keys` holds `tab` or `enter`; `MEASURE` says what `document.activeElement` is.
* **Updates of the virtual buffer:** as a change after load, with the keys that read the line again after the event.
* **Accessible names:** the properties are the sources of a name (`alt`, `aria-label`, `aria-labelledby`, `title`, content); each source holds its own word.
* **Live regions:** the event writes into a region whose politeness, `aria-atomic` and presence at load are the properties; `laid_out_after` checks what was written.
* **Moving by keyboard:** the case's own keys are the sequence, such as `tab`, `tab`, `enter`.

## Other families

Not made: click listeners added after load, elements replaced while focused, carousels, visited links and new tabs, required and invalid fields, descriptions, live regions, nested scrolling and transforms, frames, quick Tabs.
