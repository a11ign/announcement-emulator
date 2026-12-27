# The redrawn header is the one the scroll finished swapping, and 18115's drawer links are held by a test

18128: the header listed for a `load` comes from the scrolled tree whose swap is furthest along, not from the one read furthest down. 18115: no code change; `right_of_the_window` already answers the order that failed, and a test now holds it.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1023_settled_header test_a11_1023_fixed_drawer test_a11_1010_redrawn_gone_and_blank test_a11_996_swapped_by_the_scroll test_a11_994_off_screen
```
