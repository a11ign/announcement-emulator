# A11-1043: an inert link, line breaks that are not rendered, and a header that shrinks

Three general rules, each tied to the function that decides the words. The readings of the ticket's pages are in `middleware/results/dev-loop/a11-1043/closing.md`; they need the agents host and are not run here.

The first block runs the three rules' tests on made-up pages (the three that boot NVDA skip without NVDA's source). The second holds that what the rules sit beside is unchanged.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1043_*.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1010_redrawn_gone_and_blank.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_scrolled_top_link.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_incremental.py' -v
```
