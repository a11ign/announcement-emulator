# A11-866: state words Foresay said differently from NVDA

A link whose `href` is written empty is `visited`, and a button the page shut after the focus reached it is not said `unavailable` in the focus announcement. The other words have written causes: `middleware/results/dev-loop/a11-866/closing.md`.

The command needs no NVDA.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_866_state_words.py' -v
```
