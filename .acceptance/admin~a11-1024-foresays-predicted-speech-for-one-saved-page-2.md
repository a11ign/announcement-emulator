# A11-1024 step 2: repeated readings say what is noise

`reading_diff.py spoken` tells each page `same`, `unsteady`, `differs` or `missing` from two recorded readings of each side (or two readings of one code), by the lines the page was told. It prints ports, counts, kinds and causes, never a page's words. What two readings of the ticket's 22 pages gave is in `middleware/results/dev-loop/a11-1024/closing.md`.

The block runs the command's tests, on records made in the test.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_diff.py'
```
