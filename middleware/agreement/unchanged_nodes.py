"""A11-1196: how much of a page's tree is the same as at the read before, counted over recordings.

    python3 unchanged_nodes.py <readings of a pass> --ports <port>,<port>...

A recording (runtime/main.py `Recording`) keeps every converted tree as a `snap` row. Each tree of a page is compared with the tree before it of the same page, node by node, a node being the one with the same `uid`.
For each port and build it gives: the trees; the share of nodes that are identical; the share that are identical but for the box and `off screen`; the reads whose shape is the same (the same nodes, in the same order, with
the same roles and children); and of those, what in a node changed, so that a read that a conversion in part could not take can be told. Recordings hold third parties' words: only ports, counts and field names are printed."""
import argparse, collections, glob, gzip, json, os, re, sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runtime'))      # for page_rows alone
import page_rows      # noqa: E402

BOX = ('location', 'unclippedLocation')
MOVED = (*BOX, 'clippedBy', 'clippedShut')      # what follows from where boxes are
TEXTUAL = ('staticText', 'inlineTextBox', 'lineBreak')


def but_box(node):
    """A node without its box and `off screen`."""
    kept = {k: v for k, v in node.items() if k not in BOX}
    kept['state'] = {k: v for k, v in node.get('state', {}).items() if k != 'offscreen'}
    return kept


def shape(tree):
    return [(n['uid'], n['role'], n.get('childrenIx')) for n in tree['nodes']]


def changed_fields(a, b):
    """The names of what differs between two trees of the same shape, but for the box, `off screen` and the focus: `text` for the name of a text, `state.<name>` for a state, else the field."""
    out = set()
    for x, y in zip(a['nodes'], b['nodes']):
        if x == y: continue
        for k in x.keys() | y.keys():
            if k in MOVED or x.get(k) == y.get(k): continue
            if k == 'state': out |= {f'state.{s}' for s in x[k].keys() | y[k].keys() if x[k].get(s) != y[k].get(s) and s not in ('offscreen', 'focused')}
            else: out.add('text' if k == 'name' and x['role'] in TEXTUAL else k)
    out |= {k for k in ('url', 'title') if a.get(k) != b.get(k)}
    return out


class Count:
    def __init__(self):
        self.trees = self.pairs = self.nodes = self.identical = self.but_box = self.same_shape = 0
        self.reads_with = collections.Counter()      # {a field: the reads of the same shape in which it changed}

    def add(self, before, tree):
        self.trees += 1
        if before is None: return
        self.pairs += 1
        held = {n['uid']: n for n in before['nodes']}
        for node in tree['nodes']:
            was = held.get(node['uid'])
            self.nodes += 1
            self.identical += was == node
            self.but_box += was is not None and but_box(was) == but_box(node)
        if shape(before) != shape(tree): return
        self.same_shape += 1
        self.reads_with.update(changed_fields(before, tree))


def count_recording(lines, ports, counts, build):
    """Adds to `counts[(port, build)]` the trees of each page of one recording whose address names one of `ports`."""
    page_port, last = {}, {}
    for line in lines:
        if not line.startswith((b'{"k":"page"', b'{"k":"snap"')): continue
        if line.startswith(b'{"k":"page"'):
            number = page_rows.PAGE.search(line)
            if number and number[1] not in page_port and (port := page_rows.port_of(line)): page_port[number[1]] = port
            continue
        tree = json.loads(line)['body']
        number = str(tree['page']).encode()
        port = page_port.get(number) or page_rows.port_of(line)
        if port not in ports: continue
        counts[(port, build)].add(last.get(number), tree)
        last[number] = tree


def recordings_holding(readings, ports):
    """The recordings of the batches whose report names one of `ports` (all of them where a batch has no report): a pass holds gigabytes of them."""
    named = re.compile('|'.join(rf'\b{port}\b' for port in sorted(ports)))
    for batch in sorted(glob.glob(os.path.join(readings, '*', 'batches', '*'))):
        report = os.path.join(batch, 'report.json')
        if os.path.exists(report):
            with open(report, encoding='utf-8') as f:
                if not named.search(f.read()): continue
        yield from sorted(glob.glob(os.path.join(batch, 'recording-*.jsonl.gz')))


def count(readings, ports):
    counts = collections.defaultdict(Count)
    for path in recordings_holding(readings, ports):
        with gzip.open(path, 'rb') as f: count_recording(f, ports, counts, os.path.relpath(path, readings).split(os.sep)[0])
    return counts


def share(part, whole): return f'{100 * part / whole:.1f}%' if whole else '-'


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('readings'); parser.add_argument('--ports', required=True)
    args = parser.parse_args(argv)
    ports = [int(p) for p in args.ports.split(',')]
    counts = count(args.readings, set(ports))
    print('| Page | Build | Trees | Nodes identical | Identical but for box and off screen | Reads with the same shape |\n| --- | --- | --- | --- | --- | --- |')
    for port in ports:
        for build in sorted(b for p, b in counts if p == port):
            c = counts[(port, build)]
            print(f'| {port} | {build.split(".")[0]} | {c.trees} | {share(c.identical, c.nodes)} | {share(c.but_box, c.nodes)} | {c.same_shape} of {c.pairs} |')
    print('\n| Page | Build | What changed, in how many of the reads with the same shape |\n| --- | --- | --- |')
    for port in ports:
        for build in sorted(b for p, b in counts if p == port):
            said = ', '.join(f'{name} {n}' for name, n in counts[(port, build)].reads_with.most_common(8)) or 'nothing'
            print(f'| {port} | {build.split(".")[0]} | {said} |')
    return 0 if len({p for p, _ in counts}) == len(ports) else 1


if __name__ == '__main__': sys.exit(main())
