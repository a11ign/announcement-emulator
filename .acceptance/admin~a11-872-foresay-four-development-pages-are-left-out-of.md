# A11-872: the Osano pages are served without their consent banner

`osano.com` joins the consent-management hosts the page server blocks, and `bobsredmill.com` is served without the form library that block lets run. The five Osano and Boston Globe pages are captured again and their records replaced.

The first command checks the block and the unserved script (two tests fail on the base). The second reads the three rounds' record archives against their manifests, and checks that each replaced record is a whole capture holding no consent wording (on the base, 18527, 18660, 18663 and 18116 hold it).

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py'
python3 -c "
import sys, json; sys.path.insert(0, 'middleware/agreement'); import round2_records as r
seen = []
for f in ('frozen-pages-1920x1080', 'production-exam-4', 'production-exam-5'):
    for n, b in r.records_in('middleware/results/' + f + '-nvda-2026-3-2').items():
        if n.split('-')[2] in ('18116', '18527', '18628', '18660', '18663'):
            seen.append(n); assert json.loads(b)['status'] == 200, n
            assert not any(w in b for w in (b'Cookie Consent Banner', b'Storage Preferences', b'ACCEPT ALL')), n
assert len(seen) == 10, seen
print('10 records, no consent wording')
"
```
