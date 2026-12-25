# A11-967: a capture whose page's load did not end is void, and its page is out of the figure

`load_state.py` says from a record's diagnostics whether the page's load ended. `recapture_verdict.py` voids a new capture that does not show it did, `measure.py` sets aside a page where a load did not end, and `capture_fleet.py` submits nothing while this host is losing network connections. The rule's commit was pushed before this ticket's captures were submitted. The block needs Python only. It runs the rule's tests, then checks that no record archive changed and that no added line holds an address.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_load_state.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_recapture_verdict.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_host_network.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capture_fleet.py'
git diff --exit-code --stat origin/main...HEAD -- '*fleet-records.tar.gz' '*fleet-records.sha256'
python3 -c "import re,subprocess,sys; diff=subprocess.run(['git','diff','origin/main...HEAD'],capture_output=True,text=True,check=True).stdout; found=[l for l in diff.splitlines() if l.startswith('+') and re.search(r'(?<![0-9.])([0-9]{1,3}[.]){3}[0-9]{1,3}(?![0-9.])',l)]; print(len(found),'added lines hold an address'); sys.exit(bool(found))"
```
