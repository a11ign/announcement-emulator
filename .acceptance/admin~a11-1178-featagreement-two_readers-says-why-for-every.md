https://linear.app/a11ign/issue/A11-1178/featagreement-two-readers-says-why-for-every-page-it-leaves-out-and

Refs A11-1178

`explain` shows the words that came after their step closed beside how long the other side listens, and what a moving part said over time; `compare` gives both as a unit's reason; `--code` takes several worker versions, and `--sides code` compares two versions of one reader.

Acceptance:

```sh
cd middleware/agreement && python3 -m unittest two_readers.test_late_and_moving two_readers.test_reasons two_readers.test_explain two_readers.test_pace two_readers.test_two_readers two_readers.test_design
```
