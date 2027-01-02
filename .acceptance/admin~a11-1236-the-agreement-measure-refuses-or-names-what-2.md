# A round that names an archive it does not hold is refused (A11-1236, step 2 of 2)

`capture_viewport.records_in_round` read a round with a `fleet-records.sha256` and no `fleet-records.tar.gz` as a round with no records, so `dev_loop.py` planned its pages with no recorded viewport or step plan and said nothing. It now ends with one line naming the round and the missing file. A round with neither file still gives no records.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1236_missing_archive.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capture_viewport.py'
```
