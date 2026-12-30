# A focused menu's value is told as the screen shows it

The page's note of a select tells its value as Blink holds it: the option's `aria-label`, else its label as the screen shows it, in capitals, in small letters or capitalised where `text-transform` says so.

Where the page alone cannot know the shown text, the note holds no value, and the value is the one in the browser's own tree, which is Blink's. That is so for any other `text-transform` (`math-auto`) and for a select with `appearance: base-select`.

Acceptance:

```bash
cd middleware/runtime && python3 -m unittest test_a11_1110_states.TheNoteOfStates
```

Mutation: have `asShown` return `text` at once in `middleware/runtime/page_script.py`, and `test_a_select_s_option_as_the_screen_shows_it` fails.
