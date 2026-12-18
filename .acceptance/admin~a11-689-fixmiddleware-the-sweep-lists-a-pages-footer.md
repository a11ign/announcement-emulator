# A11-689: the link sweep lists a page's footer links in NVDA's order when the page shows its "back to top" link only once scrolled

The runtime's converter finds a link to the top of the page that the browser's tree leaves out (not drawn, or `aria-hidden` and clear), and the sweep of a page read to its bottom (`repeatBottom`) reads the page again with that link in the tree, so the link sweep begins where the fleet's did: the footer's links in reverse, ending on "Back to top". The study is `middleware/results/round-3-causes/a11-689-footer-link-order.md`.

Acceptance:
```bash
(cd middleware/runtime && python3 -m unittest test_scrolled_top_link test_sweep_start test_sweeper test_node_loss test_modal_at_load test_sweep_limit test_axtree test_incremental -v 2>&1 | tail -4)
test -f middleware/results/round-3-causes/a11-689-footer-link-order.md
grep -q a11-689-footer-link-order middleware/results/round-3-causes/a11-620-form-fields-links-graphics.md
```
