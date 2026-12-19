"""The sweep marks of Foresay against the fleet's, page by page (A11-738).

    python3 sweep_marks.py <readings folder of one build> <fleet-records.tar.gz> <port> [<port> ...]

For each port (a page of the dev set) and each leaf sweep (heading, formField, graphic, link) it prints whether the `forward`, `prevStop` and `nextStop` of Foresay's load sweep (`walks` of the report's records) equal
those of the fleet's capture, for each of the fleet's two passes. Only these three values are read and printed (and counts): no phrase, so nothing of a page's speech leaves the folders. Exit 1 when one differs, and when a page's fleet records lack a pass or a leaf mark (nothing to compare is no pass).
"""
import glob, gzip, io, json, os, re, sys, tarfile

LEAF = ('heading', 'formField', 'graphic', 'link')
FIELDS = ('forward', 'prevStop', 'nextStop')


def marks_equal(foresay, fleet):
    """{type: {field: (foresay's value, the fleet's value)}} of the fields that differ, for each leaf type the fleet has a mark of; a type Foresay has no mark of differs in all three."""
    differ = {}
    for kind, theirs in fleet.items():
        mine = foresay.get(kind) or {}
        wrong = {f: (mine.get(f), theirs.get(f)) for f in FIELDS if mine.get(f) != theirs.get(f)}
        if wrong: differ[kind] = wrong
    return differ


def fleet_marks(capture):
    """The fleet's leaf marks of one capture: {type: {forward, prevStop, nextStop}} from the diagnostics' `sweep` events."""
    return {d['type']: {f: d.get(f) for f in FIELDS} for d in capture.get('diagnostics', []) if d.get('event') == 'sweep' and d.get('type') in LEAF}


def foresay_marks(reading, port):
    """The `walks` of the first load sweep of the page on `port`, over the batches of a reading (None where no record has them)."""
    for path in sorted(glob.glob(os.path.join(reading, 'batches', '*', 'records-*.json'))):
        with open(path) as f: records = json.load(f)
        for r in records:
            if r.get('kind') == 'sweep' and r.get('trigger') == 'load' and re.search(r':%s/' % re.escape(port), r.get('url', '')) and r.get('walks'): return r['walks']
    return None


def fleet_captures(tarball, port):
    """{pass name: capture} of the fleet's records of the page on `port` (`...-<port>-<digest>.f1.json`, `.f2.json`)."""
    found = {}
    with tarfile.open(tarball) as tar:
        for member in tar.getmembers():
            m = re.search(r'-%s-[0-9a-f]+\.(f\d)\.json$' % re.escape(port), member.name)
            if m: found[m.group(1)] = json.load(tar.extractfile(member))['capture']
    return found


PASSES = ('f1', 'f2')


def missing(captures):
    """What the fleet's records of one page lack, as lines: a pass of the two, or a leaf sweep's mark in a pass. A page with none of them is all lines: a comparison that has nothing to compare is not a pass."""
    lines = ['no fleet record of pass %s' % name for name in PASSES if name not in captures]
    for name, capture in sorted(captures.items()):
        lines += ['pass %s has no %s sweep mark' % (name, kind) for kind in LEAF if kind not in fleet_marks(capture)]
    return lines


def main(argv):
    reading, tarball, ports = argv[0], argv[1], argv[2:]
    bad = 0
    for port in ports:
        mine = foresay_marks(reading, port)
        captures = fleet_captures(tarball, port)
        for line in missing(captures): print('%s: MISSING %s' % (port, line)); bad += 1
        for name, capture in sorted(captures.items()):
            theirs = fleet_marks(capture)
            differ = marks_equal(mine or {}, theirs)
            bad += bool(differ) or mine is None
            shown = {k: (mine or {}).get(k, {}).get('forward') for k in LEAF}
            print('%s %s: %s; forward %s' % (port, name, 'equal (%d sweeps, 3 fields each)' % len(theirs) if not differ and mine else 'DIFFER %s' % (differ or 'no walks in the reading'), shown))
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
