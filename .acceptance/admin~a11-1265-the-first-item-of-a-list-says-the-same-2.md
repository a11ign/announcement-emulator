# The graphics' walk back starts from the page as Control+End finds it (A11-1265, step 2 of 2)

NVDA presses Control+End with the page at its top, before it chooses the walk that follows. So the walk back leaves out what only a scroll shows (`predictor/scrolling.py` `shown_after_the_end`) whatever that walk is, and has the blank last line NVDA's buffer has there (`gecko_ia2.cpp:1310-1324`; `renderedWithoutTextAtTop`), which takes the place of A11-1222's measured rule. The made pages are `middleware/sample-suite/pages/a11-1265/`, and the fleet's words for them are in `middleware/runtime/fixtures/a11-1265/nvda.json`. The words' test needs NVDA and skips without it.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1265_end_of_the_walk test_a11_1222_end_of_the_page
```
