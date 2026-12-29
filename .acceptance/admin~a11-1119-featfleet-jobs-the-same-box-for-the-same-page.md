# A11-1119 step 2 of 2: the two-readers tool puts the second reader on the first's boxes

`two_readers design --jobs` prints one shell line a batch: it submits the first reader's job and then the second's with `--same-box-as` that job's ID. No line holds `--all-at-once`, which `fleet` refuses bare since step 1.

The test runs the printed lines in `sh` with a stand-in `fleet`, so it needs no box.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_design.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_two_readers.py'
```
