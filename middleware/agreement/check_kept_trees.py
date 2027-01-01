"""A11-1204: on recorded pages, whether the facts the predictor keeps of a tree are what the tree gives with none kept, and whether the tree the runtime makes from the reader's differences is the tree read.

    python3 check_kept_trees.py <pass>:<port>,<port>... [--bundle <folder>]

<pass> is what compare_replays.py takes. Each page named is cut from its recording (page_rows.py) and replayed with `AE_CHECK_KEPT` (predictor/read_again.py), sweeps off: the passes that keep facts run on each tree read, not in a sweep.
Its recorded trees are then passed in turn through `answer_lines`, `line_of` and `_tree_of`, which is timed. `--bundle` replays with that bundle's NVDA in place of the pass's own, for a pass read before the runtime needed what it has now.
Exit status: 0 nothing differs, 1 something differs or a page had nothing to compare. Only ports, builds, counts and times are printed: recordings hold third parties' words."""
import argparse, collections, gzip, json, os, subprocess, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
RUNTIME = os.path.join(HERE, '..', 'runtime')
sys.path.insert(0, HERE)
sys.path.append(RUNTIME)
import changed_pages               # noqa: E402
import compare_replays as compare  # noqa: E402
import page_reader                 # noqa: E402
import page_rows                   # noqa: E402
import replay_pass as rp           # noqa: E402

READER = types.SimpleNamespace(cost={}, mismatches=0, ax_found=0)      # what `answer_lines` says of the read beside the tree


def transport(rows):
    """What the recorded trees of `rows` (parsed rows, in turn) give through the reader's difference and back: `reads`, how many came out unlike they went in (`differ`), the `nodes` of the largest and the seconds of the
    `scan`, the `lines` and the `copy`. A node equal to the one at its place in the tree before is made that very object first, as a conversion leaves it (A11-1196): a recording is parsed into objects of its own."""
    found = {'reads': 0, 'differ': 0, 'nodes': 0, 'scan': 0.0, 'lines': 0.0, 'copy': 0.0}
    sent, runtimes = {}, collections.defaultdict(lambda: types.SimpleNamespace(nodes=[]))
    for row in rows:
        if row['k'] != 'snap': continue
        body = row['body']; page = body.get('page'); before = sent.get(page, [])
        nodes = [before[ix] if ix < len(before) and before[ix] == node else node for ix, node in enumerate(body['nodes'])]
        began = time.perf_counter()
        *chunks, last = page_reader.answer_lines(found['reads'], {**body, 'nodes': nodes}, before, READER)
        scanned = time.perf_counter()
        changed = {ix: node for chunk in [json.loads(page_reader.line_of(message)) for message in chunks] for ix, node in chunk['nodes']}
        carried = time.perf_counter()
        rebuilt = page_reader.PageProcess._tree_of(runtimes[page], last['count'], changed)
        copied = time.perf_counter()
        found['reads'] += 1; found['nodes'] = max(found['nodes'], len(nodes))
        found['differ'] += rebuilt != body['nodes']
        found['scan'] += scanned - began; found['lines'] += carried - scanned; found['copy'] += copied - carried
        sent[page] = nodes
    return found


def kept_lines(path):
    """(the trees checked, those with a fact that differs, the names that differ) of what `AE_CHECK_KEPT` wrote."""
    if not os.path.exists(path): return 0, 0, []
    with open(path, encoding='utf-8') as f: lines = [json.loads(line) for line in f]
    checked = [line for line in lines if line['checked']]
    return len(checked), sum(bool(line['differ']) for line in checked), sorted({name for line in checked for name in line['differ']})


def replay(recording, bundle, out):
    """Replays the cut `recording` with the check on; the processor seconds it took. Raises with the exception's name alone where it fails."""
    env = {**compare.environment(recording, None, bundle), 'AE_CHECK_KEPT': out}
    before = os.times()
    done = subprocess.run([os.path.join(bundle, 'python', 'bin', 'python3'), '-I', os.path.join(RUNTIME, 'replay.py'), recording.path, '--no-sweeps', '--report-focus', '--out', out + '.answer'],
                          capture_output=True, text=True, errors='replace', env=env)
    after = os.times()
    if done.returncode: raise compare.Refused(f'a replay ended with {done.returncode}, {compare.exception_of(done.stderr)}')
    return after.children_user + after.children_system - before.children_user - before.children_system


def check_page(recording, port, bundle, work):
    """(the line that says what was found of the page on `port` in `recording`, whether it passed)."""
    path = os.path.join(work, f'{port}-{recording.build}.jsonl.gz')
    for cut in page_rows.cuts(changed_pages.runtime_replay().raw_lines(recording.path, True)):
        if port not in cut.ports: continue
        with gzip.open(path, 'wb', compresslevel=1) as f:
            for line in cut.lines: f.write(line); f.write(b'\n')
        break
    else: return f'{recording.build} port {port}: no whole page in the recording', False
    out = path + '.kept'
    seconds = replay(recording._replace(path=path), bundle, out)
    trees, unlike, names = kept_lines(out)
    sent = transport(map(json.loads, changed_pages.runtime_replay().raw_lines(path, True)))
    for name in (path, out, out + '.answer'):
        if os.path.exists(name): os.remove(name)      # third parties' words
    return line_of_page(recording.build, port, trees, unlike, names, sent, seconds), bool(trees and sent['reads']) and not unlike and not sent['differ']


def line_of_page(build, port, trees, unlike, names, sent, seconds):
    each = lambda part: 1000 * sent[part] / max(sent['reads'], 1)
    return (f"{build} port {port}: kept facts: {trees} trees compared, {unlike} differ{' (' + ', '.join(names) + ')' if names else ''}; transport: {sent['reads']} reads compared, {sent['differ']} differ; "
            f"largest tree {sent['nodes']} nodes; a read: scan {each('scan'):.2f} ms, lines {each('lines'):.2f} ms, copy {each('copy'):.2f} ms, the replay's processor time {1000 * seconds / max(trees, 1):.0f} ms a tree")


def pages_named(specs):
    """[(recording, port)] of each port of each `<pass>:<ports>`, in each recording that was tested on it."""
    found = []
    for spec in specs:
        ports = compare.named(spec)[1]
        if not ports: raise compare.Refused(f'name the pages: {spec}:<port>,<port>')
        found += [(recording, port) for recording in compare.recordings_named_by(spec) for port in sorted(ports & set(recording.ports))]
    return found


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('recordings', nargs='+')
    parser.add_argument('--bundle')
    a = parser.parse_args(argv)
    try:
        pages = pages_named(a.recordings)
        passed = bool(pages)
        with tempfile.TemporaryDirectory() as work:
            for recording, port in pages:
                bundle = os.path.abspath(a.bundle) if a.bundle else rp.bundle_of(os.path.dirname(os.path.dirname(recording.readings)), recording.build)
                line, page_passed = check_page(recording, port, bundle, work)
                print(line, flush=True)
                passed = passed and page_passed
    except compare.Refused as refused:
        print(f'check_kept_trees: {refused}', file=sys.stderr)
        return 1
    print('all the same' if passed else 'NOT all the same, or nothing was compared')
    return 0 if passed else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
