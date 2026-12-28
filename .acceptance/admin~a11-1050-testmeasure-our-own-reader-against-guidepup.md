# A11-1050, step 1: the comparison of the two readers, and its design

`middleware/agreement/two_readers/` designs the jobs, says which captures count, sorts every unit and reads the records part. The design and the rules are committed before any capture job (`docs/two-readers-a11-1050.md`). No capture is submitted by this change.

The command runs the tool on small made-up records, and holds the committed design equal to the one the tool writes from the development pages.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement/two_readers -t middleware/agreement -p 'test_*.py' -v
```
