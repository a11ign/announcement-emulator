# A rule behind every miss that is left after owner-15

`middleware/results/dev-loop/a11-1111/causes.md` gives each of the 54 units no other ticket covers one of four verdicts, lists the 20 others with their ticket, and gives each rule Foresay has wrong its expected gain and a proposed ticket. No code changes.

The block reads pass owner-15's `miss-groups.json`, so it runs on the agents host. It fails if one of the 74 units is missing or listed twice, if a verdict is not one of the four, or if a `Foresay's rule wrong` row has no source with a line number.

Acceptance:

```bash
python3 -I - <<'EOF'
import collections, json, os, re
groups = json.load(open(os.path.expanduser('~/.local/share/a11ign/dev-loop-owner-1222/out/owner-15/miss-groups.json')))
units = [u for g in groups['groups'] for u in g['units']] + groups['one_build']
wanted = {f"{u['port']}/{u['channel']}/{u['i']}" for u in units}
assert len(wanted) == 74, len(wanted)
listed, verdicts, section = collections.Counter(), collections.Counter(), ''
allowed = ('recording wrong', "Foresay's rule wrong", 'the page moved', 'only a clean recording can tell')
for line in open('middleware/results/dev-loop/a11-1111/causes.md', encoding='utf-8'):
    if line.startswith('## '): section = line[3:].strip()
    if not section.startswith(('Covered by', 'Every examined')) or not line.startswith('| 1'): continue
    cells = [c.strip() for c in line.strip().strip('|').split(' | ')]
    here = re.findall(r'\b1\d{4}/[A-Za-z]+/\d+\b', cells[0])
    listed.update(here)
    if section.startswith('Covered'): continue
    assert cells[2] in allowed, (cells[0], cells[2])
    verdicts[cells[2]] += len(here)
    if cells[2] == "Foresay's rule wrong": assert re.search(r':\d+', cells[4]), (cells[0], cells[4])
assert set(listed) == wanted, (sorted(wanted - set(listed)), sorted(set(listed) - wanted))
assert max(listed.values()) == 1, [u for u, n in listed.items() if n > 1]
print(len(listed), 'units, each once;', sum(verdicts.values()), 'examined:', dict(verdicts))
EOF
```
