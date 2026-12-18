# A11-683: the page behind a modal dialog open at the first read is not built, because the fleet's NVDA does not read it either

No change to the runtime. The ticket asked for the page behind an open modal dialog to be built into the tree the runtime reads (for example `Accessibility.getPartialAXTree` per DOM node), and conditioned it: "first, establish what the fleet's NVDA reads on such a page". That is already established, by A11-614.

## The answer

The fleet's NVDA reads only the dialog. [a11-614-modal-at-load.md](a11-614-modal-at-load.md) holds 4 fleet records on 4 boxes, on 2 pages (ryanair.com and euronews.com), NVDA 2026.1.1 and Edge 156.0.4314.42, from fleet job `fj-20261214T233114Z-338ec5`. Each is the notice's own heading, links and buttons and nothing of the page behind it: no landmark, and 2 links on ryanair where the page has about 101. The mechanism is in NVDA's source (`release-2026.1.1`): a web dialog gets a browse-mode buffer of its own, rooted at the dialog (`WebDialog.shouldCreateTreeInterceptor`).

The empty sweep the ticket cites (run 49490108108, A11-606's base run) was fixed by A11-614: a tree that is a modal dialog alone is swept from the dialog, and the report no longer says `nearlyEmpty` with `dialogOnly`. In A11-614's macOS runs 49546849682 and 49550423459, ryanair's `load` sweep listed 1 heading, 2 links and 3 form fields in both runs that had the modal open at the first read. That is the fleet's count.

## Checked on 2026-12-18

* `deploy-pins.json` on `origin/main` of `control`: `nvda.version` and `edge.version` print `2026.1.1 156.0.4314.42`, the versions of the records above.
* `python3 -m unittest test_modal_at_load test_empty_load_sweep -v` in `middleware/runtime`: `Ran 40 tests ... OK` (the tests that need NVDA are not run in this check).

## Why the page behind is not built

A tree with the page behind the dialog would make Foresay predict speech and lists that the fleet's NVDA does not produce, the opposite of what it is for (ADR 0047: the output is a prediction of NVDA). `../dev-loop/pass-a11-664.md` set the same precedent: a change that moves Foresay away from what NVDA reads is not made.

## What would reopen it

A fleet NVDA or Edge version that reads past a modal dialog, or fleet records of a page whose modal is open at its first read that hold the page behind it. Either is a new ticket with that evidence.

## Not in this record

The ryanair runs where the notice opened after the page's first tree (A11-614 filed that through `found-on-path.json`), and `banner_state.py`'s classification of the notices.
