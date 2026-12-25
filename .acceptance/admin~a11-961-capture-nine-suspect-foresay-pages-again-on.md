# A11-961: nine suspect pages captured again, under a rule fixed before the captures

`recapture_verdict.py` says from fleet records alone whether a page's new pair of captures replaces its stored pair. A11-961 replaced 18170 and 18706. It did not replace 18657: the rule said to, and the ticket's Decisions keep its stored records. The replaced records stay on the host, named by hash in
each round's `host-records.json`. The block needs Python only. It runs the rule's tests, the host-record tests and the CI reader of a changed round, then checks that no record archive changed and that no
added line holds an address.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_recapture_verdict.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round2_records.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_930_clickable.py'
git diff --exit-code --stat origin/main...HEAD -- '*fleet-records.tar.gz' '*fleet-records.sha256'
python3 -c "import re,subprocess,sys; diff=subprocess.run(['git','diff','origin/main...HEAD'],capture_output=True,text=True,check=True).stdout; found=[l for l in diff.splitlines() if l.startswith('+') and re.search(r'(?<![0-9.])([0-9]{1,3}[.]){3}[0-9]{1,3}(?![0-9.])',l)]; print(len(found),'added lines hold an address'); sys.exit(bool(found))"
```
