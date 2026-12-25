# A focused modal notice gives the same lists whenever the load is read (A11-946)

Foresay listed 18662's country notice alone where the page went quiet before the first Tab, and the whole page where a key came first. A focused dialog that the page reports as `aria-modal`, over a page still in the tree, is no longer what the load is read from. Whether a key of the test put the focus in a dialog is now told by the keys heard on the page, not by why a tree was read.

The command runs the new cases and A11-935's with stand-ins for NVDA; a skip fails it. The counts on the saved pages are in `middleware/results/dev-loop/a11-946/closing.md`; they need recordings on the agents host, so they are not run here.

Acceptance:

```bash
sh -c 'cd middleware/runtime && out="$(python3 -B -m unittest -v test_a11_946_focused_modal test_a11_935_focused_dialog 2>&1)" && echo "$out" && ! echo "$out" | grep -q skipped'
```
