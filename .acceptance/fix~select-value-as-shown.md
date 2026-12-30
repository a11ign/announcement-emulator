# A focused menu's value is told as the screen shows it

The page's note of a select held the option's own label, and Blink holds the text the screen shows, `text-transform` with it.

Acceptance:

```bash
cd middleware/runtime && python3 -m unittest test_a11_1110_states.TheNoteOfStates
```

Mutation: have `asShown` return `text` at once in `middleware/runtime/page_script.py`, and `test_a_select_s_option_as_the_screen_shows_it` fails.
