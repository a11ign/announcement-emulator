# A node NVDA rendered again with no text of its own leaves a blank line (A11-1265, step 1 of 2)

Where NVDA renders a node again and reuses all that has text in it, a node that is interactive or has a name or a description gets a space after its last child (`gecko_ia2.cpp:1310-1324`; `predictor/read_again.py` `keep_rendered_without_text`). Where that node is the document, Control+End reads `blank`, and the first item of a list says the landmark round it. The made pages are `middleware/sample-suite/pages/a11-1265/`, and the fleet's words for them are in `middleware/runtime/fixtures/a11-1265/nvda.json`. The words' test needs NVDA and skips without it.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1265_blank_last_line
```
