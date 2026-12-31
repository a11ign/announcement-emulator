"""A11-1155: where the time of the walk of a live page (`readListsAsNvda`, the `asked` sweep) goes, and whether its lists are the same in two readings.

    python3 walk_times.py times <reading> ... [--ports 18112,18519]
    python3 walk_times.py lists <reading a> <reading b> [--ports ...]

A <reading> is a pass folder of `dev_loop.sh --record` ($DEV_LOOP_HOME/readings/pass-<n>). `times` reads its recordings and prints, for each build and page, the seconds in each part of the walk. `lists` compares each
page's `asked` lists of the two, kind by kind and in order, and exits 1 where they differ. Both print ports, kinds, counts and places, never a page's text (ADR 0047)."""
import argparse, collections, glob, gzip, json, os, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure                     # noqa: E402
import replay_pass as replay       # noqa: E402

PREDICTION = 'predicted-nvda-speech.json'
# the parts of a walk, in the order of the report's table
PARTS = (('span', 'span (call to last scroll)'), ('firstQuestion', 'call to first question'), ('movedScroll', 'question to scrolled, moved'), ('readWait', 'scrolled to the start of its read'),
         ('read', 'the read that answers it'), ('takenUp', 'tree taken up by the predictor'), ('sweeperAfterTree', 'sweeper, tree to next question'), ('stillScroll', 'question to scrolled, no read'),
         ('sweeperAfterStill', 'after a scroll that no tree was read for'))
COUNTS = (('scrolls', 'scrolls asked'), ('moved', 'scrolls read for'), ('met', 'met a read under way'), ('unanswered', 'no tree came'), ('neverStill', 'page not still at the limit'), ('reads', 'reads from the first question'))


def port_of(url):
    try: return urllib.parse.urlsplit(url or '').port
    except ValueError: return None


def rows_of(path):
    """The rows of a recording that say when something of a walk happened; the ticks, which are most of them, are passed over unread. A file that was cut off is read as far as it goes."""
    opened = gzip.open if path.endswith('.gz') else open
    with opened(path, 'rt', encoding='utf-8') as lines:
        try:
            for line in lines:
                if not line.startswith('{"k":"tick"'): yield json.loads(line)
        except (EOFError, ValueError): return


def walk_times(rows):
    """{port: {part or count: seconds or number}} of the walks in one recording's `rows`."""
    ports, calls, reads = {}, {}, collections.defaultdict(list)      # `reads`: page -> (start, end, taken up, why) of each tree read, in order
    asked_at = None      # when the sweeper's last result was taken: the question, where the next thing from the page is its answer
    for row in rows:
        body = row.get('body') or {}
        if row['k'] == 'swept': asked_at = row['arrived']
        elif row['k'] == 'snap':
            ports.setdefault(body['page'], port_of(body.get('url')))
            start = body['t'] / 1000; end = start + body.get('ms', 0) / 1000
            reads[body['page']].append((start, end, max([end, row.get('arrived', end), *row.get('clock', ())]), body.get('why', ())))
        elif row['k'] == 'page' and body.get('e') == 'asked-lists': calls[body['page'], body['id']] = {'called': row['arrived'], 'scrolls': []}
        elif row['k'] == 'page' and body.get('e') == 'asked-scrolled' and (body['page'], body['id']) in calls:
            scrolls = calls[body['page'], body['id']]['scrolls']
            question = scrolls[-1]['scrolled'] if scrolls and scrolls[-1]['more'] else asked_at      # the next of a list is asked by the runtime, with no result of the sweeper's between
            scrolls.append({'question': question, 'scrolled': row['arrived'], 'more': bool(body.get('more')), 'read': bool(body.get('moved') or body.get('fresh')) and not body.get('more'), 'neverStill': body.get('still') is False})
    found = {}
    for (page, _), call in calls.items():
        of = found.setdefault(ports.get(page), collections.Counter())
        of.update(parts_of_call(call, reads[page]))      # `+=` would drop a part whose sum so far is not above zero
    return found


def parts_of_call(call, reads):
    found = collections.Counter()
    scrolls = call['scrolls']
    if not scrolls: return found
    found['span'] = scrolls[-1]['scrolled'] - call['called']
    found['firstQuestion'] = scrolls[0]['question'] - call['called']
    found['reads'] = sum(1 for read in reads if scrolls[0]['question'] <= read[0] <= scrolls[-1]['scrolled'] + 1)
    for at, scroll in enumerate(scrolls):
        question, scrolled = scroll['question'], scroll['scrolled']
        next_question = scrolls[at + 1]['question'] if at + 1 < len(scrolls) else None
        found['scrolls'] += 1; found['neverStill'] += scroll['neverStill']
        if not scroll['read']:
            found['stillScroll'] += scrolled - question
            if next_question is not None and not scroll['more']: found['sweeperAfterStill'] += next_question - scrolled
            continue
        found['moved'] += 1; found['movedScroll'] += scrolled - question
        found['met'] += any(start < scrolled - 0.001 < end for start, end, _, _ in reads)      # a tree's time is in whole milliseconds: the answering read is not one under way
        answer = next((read for read in reads if read[0] >= scrolled - 0.001 and 'asked-scrolled' in read[3]), None)
        if answer is None or next_question is not None and answer[0] > next_question:
            found['unanswered'] += 1; continue
        start, end, taken, _ = answer
        found['readWait'] += max(0, start - scrolled); found['read'] += end - start; found['takenUp'] += taken - end
        if next_question is not None: found['sweeperAfterTree'] += next_question - taken
    return found


def recordings(reading):
    """(build, path) of each recording of a pass folder."""
    for path in sorted(glob.glob(os.path.join(reading, '*', 'batches', '*', 'recording-*.jsonl*'))):
        yield os.path.relpath(path, reading).split(os.sep)[0], path


def times(readings, ports=None):
    """{(build, port): the parts} over the recordings of `readings`."""
    found = {}
    for reading in readings:
        for build, path in recordings(reading):
            for port, parts in walk_times(rows_of(path)).items():
                if not ports or port in ports: found.setdefault((build, port), collections.Counter()).update(parts)
    return found


def times_lines(found):
    lines = []
    for build in sorted({build for build, _ in found}):
        ports = sorted((port for b, port in found if b == build), key=lambda port: -found[build, port]['span'])
        lines += [f'Chromium {build}, seconds', '', '| part | ' + ' | '.join(map(str, ports)) + ' |', '|---|' + '---|' * len(ports)]
        lines += [f'| {title} | ' + ' | '.join(f'{found[build, port][key]:.0f}' for port in ports) + ' |' for key, title in PARTS]
        lines += [f'| {title} | ' + ' | '.join(str(found[build, port][key]) for port in ports) + ' |' for key, title in COUNTS]
        lines.append('')
    return lines


def asked_lists(prediction):
    """{kind: the list} of a page's `asked` sweep, the lists walked under the fleet's step plan as `planned <kind>`; None where it has no such sweep."""
    asked = next((sweep for sweep in prediction['sweeps'] if sweep['trigger'] == 'asked'), None)
    if asked is None: return None
    return {**asked.get('lists', {}), **{f'planned {kind}': units for kind, units in (asked.get('planned') or {}).get('lists', {}).items()}}


def lists_of(reading, ports=None):
    """{(build, port): {kind: list} or None} of the pages of a pass folder."""
    found = {}
    for path in sorted(glob.glob(os.path.join(reading, '*', 'report.json'))):
        build = os.path.basename(os.path.dirname(path))
        with open(path, encoding='utf-8') as f: report = json.load(f)
        for spec in replay.specs_of({'suites': report['suites']}):
            port = port_of(spec.get('title', '').removeprefix(replay.WALK))
            if ports and port not in ports: continue
            for test in spec.get('tests', []):
                for result in test.get('results', []):
                    for attachment in result.get('attachments', []):
                        if attachment['name'] == PREDICTION: found[build, port] = asked_lists(measure.attached(attachment))
    return found


def compare(one, other):
    """A line for each page and kind of `one` and `other` (`lists_of`), and whether all are the same. A page or kind one side lacks is a difference."""
    lines, same = [], True
    for key in sorted(set(one) | set(other), key=str):
        build, port = key
        a, b = one.get(key), other.get(key)
        if a is None or b is None:
            same = False
            lines.append(f'{build} {port}: no `asked` lists on {" and ".join(side for side, lists in (("a", a), ("b", b)) if lists is None)}')
            continue
        differing = []
        for kind in sorted(set(a) | set(b)):
            x, y = a.get(kind), b.get(kind)
            if x == y: continue
            place = next((i for i, (p, q) in enumerate(zip(x or (), y or ())) if p != q), min(len(x or ()), len(y or ())))
            differing.append(f'{kind} {len(x or ())} and {len(y or ())} units, first differ at {place}')
        same = same and not differing
        lines.append(f'{build} {port}: ' + ('; '.join(differing) if differing else f'same, {sum(map(len, a.values()))} units in {len(a)} lists'))
    if not lines: return ['no page was read on either side'], False
    return lines, same


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('what', choices=('times', 'lists'))
    parser.add_argument('readings', nargs='+')
    parser.add_argument('--ports', type=lambda text: {int(port) for port in text.split(',')})
    given = parser.parse_args(argv)
    if given.what == 'times':
        found = times(given.readings, given.ports)
        print('\n'.join(times_lines(found) if found else ['no walk in these recordings']))
        return 0 if found else 1
    if len(given.readings) != 2: parser.error('`lists` compares two readings')
    lines, same = compare(*(lists_of(reading, given.ports) for reading in given.readings))
    print('\n'.join(lines))
    return 0 if same else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
