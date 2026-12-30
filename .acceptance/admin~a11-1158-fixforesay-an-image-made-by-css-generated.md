# An image NVDA rendered without its link has a space for its text

`rules.md` `rendered-alone`. The boxes' words for the pages of `middleware/sample-suite/pages/a11-1158/` are in `middleware/runtime/fixtures/a11-1158/nvda.json`. The tests that run the stand-in need NVDA's source: the `runtime-nvda` job runs them, and here they skip without it. The tests that open a real Chromium (`ThePagesNote`) skip where there is none.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1158_rendered_alone.py'
```
