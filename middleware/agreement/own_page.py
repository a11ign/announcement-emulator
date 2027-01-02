"""A11-1064: a reading whose lists contradict its own page is not scored. The page is read again once, from a clean start, and where it contradicts itself again it is named as not read.
A11-1153: a reading that lost part of its page (`lost_part`) is read again and named the same way.
A11-1191: a page whose browser crashed (browser_crash.py) is read again, alone, at most twice more, and one that crashed in its last reading is named and fails the pass.

    python3 own_page.py again <report.json> <pages file> <out pages file>      writes the pages of the report that are to be read again, and nothing where there are none (--crashes: but those `crashed` takes)
    python3 own_page.py crashed <pages file> <round> <folder> <report.json>...  writes a pages file for each page whose latest reading in the reports crashed, and prints the files
    python3 own_page.py replace <joined folder> <repeat folder>...             puts each repeated test in the place of the first in the joined report, and writes <joined folder>/repeated.json
    python3 own_page.py queued <repeated.json> <queue.json>                    adds the pages whose run died and was made again (page_queue.py, A11-1150)
    python3 own_page.py still-crashed <repeated.json>...                       status 1, and the pages by name, where a page's browser crashed in its last reading
    python3 own_page.py say <repeated.json> ...                                how many readings were repeated, and the pages not read, by name
    python3 own_page.py lost <report.json> ...                                 the readings of each report that would be read again, and why: a check of reports already kept (it writes nothing)

A folder here holds a `report.json` and a `run.json`, the second either beside it or under `announcement-emulator/`, as a suite's run leaves it.

The check takes the prediction alone: its sweeps, the census of the tree a sweep was made from, what the sweep says of that tree, what the runtime says it lost and what the walk noted of the page (`left`). It reads no fleet record and is given no score, so no page can be read again because it
scored badly. This module imports neither what reads the fleet's records nor what scores: measure.py imports it, and not it measure.py."""
import argparse, base64, json, os, re, sys, urllib.parse
import browser_crash      # beside this file, and it reads nothing but a test's own note

# the lists a sweep's census counts, by the name of the count (middleware/runtime/sweeper.py `census_of`). A report from before A11-1236 has no `formField` or `list`, and is read as it was
CENSUS_KINDS = {'headings': 'heading', 'links': 'link', 'graphics': 'graphic', 'landmarks': 'landmark', 'formFields': 'formField', 'lists': 'list'}
TREE_COUNTS = ('heading', 'link', 'graphic', 'landmark')      # the counts a sweep is chosen by: an empty document's are all nothing
TAB_KEYS = ('Tab', 'Shift+Tab')      # the walk's own steps: one of them not heard is a stop not read
OLD_KEYS_LOST = 11      # a report of before `byKey` cannot say which keys were lost: more than this many of them holds a Tab (the walk presses 11 other keys at most: 1 Escape and Control+Home before its Tabs, 2 Escapes and 6 characters after)


def chosen_sweep(prediction):
    """The sweep of a prediction whose lists are the page's: the first `load` sweep that counted something (an empty document's counts nothing), or the last of those made again after the page changed (`late`). None where there is none."""
    swept = [s for s in prediction['sweeps'] if s['trigger'] == 'load']
    counted = [s for s in swept if any((s.get('census') or {}).get(count) for count in TREE_COUNTS)]
    sweep = (counted or swept or [None])[0]
    again = [s for s in counted if s.get('late') and sweep and (s.get('url'), s.get('atMs')) == (sweep.get('url'), sweep.get('atMs'))]      # the same load, swept again after the page changed (`late`)
    return again[-1] if again else sweep


def read_from_a_dialog(sweep):
    """The reasons of a sweep read from a dialog that no tree from before the first key vouches for, and that lists none of a kind the page holds outside it."""
    rooted = (sweep.get('tree') or {}).get('rooted')
    if not rooted or rooted['seenBeforeKeys']: return []
    missing = [f'{kind} ({count})' for kind, count in rooted['outside'].items() if count and not sweep['lists'].get(kind)]
    return [f"read from a dialog that no tree from before the first key had the focus in, with none of what the page holds outside it: {', '.join(missing)}"] if missing else []


def walks_cut_short(sweep):
    """The reasons of an empty list whose walk did not run to both ends, of a kind the census of the page's tree counts. An empty list from a finished walk is a reading: an element no walk stops at is not in the order NVDA reads."""
    cut = {kind: stop['reason'] for stop in sweep.get('cutShort', []) for kind in stop['kinds']}
    census = sweep.get('census') or {}
    return [f"no {kind}, from a walk that did not finish ({cut[kind]}), on a page whose tree holds {census[counted]}"
            for kind, counted in CENSUS_KINDS.items() if kind in cut and census.get(counted) and not sweep['lists'].get(kind)]


def next_to_nothing(sweep):
    nearly = sweep.get('nearlyEmpty')
    return [f"almost nothing found on a page whose tree had {nearly['treeNodes']} nodes"] if nearly else []


def never_swept(prediction):
    """The reason of a prediction whose load was never swept, so that every list of it is empty."""
    skipped = [s['reason'] for s in prediction.get('sweepsNotMade', []) if s['trigger'] == 'load']
    return [f'its load was not swept: {skipped[0]}'] if skipped else []


def contradicts(prediction):
    """Why the lists of a prediction are not a reading of its page, or [] where they are."""
    sweep = chosen_sweep(prediction)
    if sweep is None: return never_swept(prediction)
    return [reason for check in (read_from_a_dialog, walks_cut_short, next_to_nothing) for reason in check(sweep)]


# ---- a reading that lost part of its page (A11-1153). Each sign is Foresay's own: no unit the fleet read or the page was expected to have is looked at, so a miss is never a reason to read again

def lost_keys(prediction):
    """(the Tab presses the runtime did not hear, the key presses of a report that does not name them)."""
    losses = prediction.get('lostEvents', [])
    tabs = sum(loss.get('byKey', {}).get(key, 0) for loss in losses for key in TAB_KEYS)
    return tabs, sum(loss['byKind'].get('keydown', 0) for loss in losses if 'byKey' not in loss)


def lost_part(prediction):
    """Why a prediction is a reading of only part of its page, or [] where nothing says so."""
    reasons = []
    tabs, unnamed = lost_keys(prediction)
    if tabs: reasons.append(f"{tabs} Tab press{'es were' if tabs > 1 else ' was'} not heard")
    # NVDA's caret went to the top at it: without it the walk's stops are predicted from the wrong place (A11-1162)
    if any(loss.get('byKey', {}).get('Control+Home') for loss in prediction.get('lostEvents', [])): reasons.append('Control+Home was not heard')
    reasons += [f"the page went away before the walk's last Tab ({kind})" for kind in dict.fromkeys(note['kind'] for note in prediction.get('left', []))]
    if any(s['trigger'] == 'asked' and s['reason'] == 'the page was closed' for s in prediction.get('sweepsNotMade', [])):
        reasons.append('the second reading of its lists was not made: the page was closed')
    if unnamed > OLD_KEYS_LOST: reasons.append(f'{unnamed} key presses were not heard, in a report that does not name them')
    return reasons


def not_a_reading(prediction):
    """Every reason a prediction is not scored as a reading of its page."""
    return contradicts(prediction) + lost_part(prediction)


# ---- the reports of the corpus test

def specs(report):
    """Each corpus test's (address, spec) of a Playwright JSON report."""
    def walk(suite):
        for inner in suite.get('suites', []): yield from walk(inner)
        for spec in suite.get('specs', []):
            named = re.match(r'keyboard walk of (\S+)$', spec.get('title', ''))
            if named: yield named.group(1), spec
    for suite in report.get('suites', []): yield from walk(suite)


def attached(attachment): return json.loads(base64.b64decode(attachment['body']))


def with_walk_note(prediction, attachments):
    """`prediction` with `left`, what its walk noted of the page going away (sample-suite/tests/corpus/left.ts), from the test's attachments by name. A test of before that note has none."""
    if 'test-left.json' in attachments: prediction['left'] = attached(attachments['test-left.json'])
    return prediction


def attachments_in(spec):
    """The attachments, by name, of the last result of a spec's tests that left a prediction, or None where none did."""
    for test in reversed(spec.get('tests', [])):
        attachments = {a['name']: a for a in (test.get('results') or [{}])[-1].get('attachments', [])}
        if 'predicted-nvda-speech.json' in attachments: return attachments
    return None


def prediction_in(spec):
    """The prediction of the last result of a spec's tests, or None where it left none."""
    attachments = attachments_in(spec)
    return None if attachments is None else with_walk_note(attached(attachments['predicted-nvda-speech.json']), attachments)


def over_memory(spec):
    """Whether the page of a spec was over its memory limit: its tab is closed for it, and the measure says so (A11-1057)."""
    attachments = attachments_in(spec) or {}
    return 'test-memory.json' in attachments and bool(attached(attachments['test-memory.json']).get('overLimit'))


def failures(report):
    """{address: reasons} of the pages of a report that are to be read again."""
    found = {}
    for address, spec in specs(report):
        if browser_crash.did_not_start(spec): found[address] = ['its browser did not start']
        prediction = prediction_in(spec)
        if not prediction: continue
        reasons = contradicts(prediction) if over_memory(spec) else not_a_reading(prediction)      # a page over its limit is closed by design, and not read again for that
        if reasons: found[address] = reasons
    return found


def entries(pages, addresses):
    """The entries of a pages file (a list, or `{sample: [...]}`) of these pages."""
    listed = pages if isinstance(pages, list) else pages['sample']
    return [page for page in listed if page.get('address', page.get('url')) in addresses]


def pages_to_repeat(report, pages, without=()):
    """The entries of a pages file whose pages are to be read again, but for the addresses `without`."""
    return entries(pages, set(failures(report)) - set(without))


# ---- the pages whose browser crashed (A11-1191)

def crashed(reports):
    """{address: ends} of the pages whose latest reading in these reports, in the order they were made, crashed."""
    latest = {address: browser_crash.ends_in(spec) for report in reports for address, spec in specs(report)}
    return {address: ends for address, ends in latest.items() if ends}


def crashed_command(pages, number, folder, report_files):
    """A pages file for each crashed page, named to sort after the shared repeat (`repeat/`), which a replay joins by name."""
    found = crashed([load(path) for path in report_files if os.path.isfile(path)])
    for i, entry in enumerate(entries(load(pages), found)):
        address = entry.get('address', entry.get('url'))
        name = name_of(address) if name_of(address).isdigit() else f'live{i}'      # a live page's name is its address, which is no file name
        out = os.path.join(folder, f'repeatc{number}-{name}.json')
        write(out, [entry])
        print(f"{name_of(address)}: {'; '.join(browser_crash.said(found[address]))}", file=sys.stderr)
        print(out)


# ---- several runs of the suite, joined (dev_loop.py `merge`, replay_pass.py)

def narrowed(report, keep):
    """The report with only the specs `keep` says yes to, and no suite that is left with none."""
    def narrow(suite):
        specs = [s for s in suite.get('specs', []) if keep(s)]
        suites = [n for n in (narrow(s) for s in suite.get('suites', [])) if n]
        return {**suite, 'specs': specs, 'suites': suites} if specs or suites else None
    return {**report, 'suites': [n for n in (narrow(s) for s in report.get('suites', [])) if n]}


SUMMED = ('wallMs', 'drainMs', 'tests', 'flags', 'lostEvents', 'unheardKeys', 'nearlySilentTests', 'browserNotReachedTests', 'startedLateTests', 'recordsOutsideAnyTest')      # of a run summary: what adds up over runs


def without_superseded(reports):
    """`reports`, each without the tests of the pages that a later one has a prediction of: a page read again (A11-1064) has one test, its second, in a live reading and in a replay of it."""
    later, kept = set(), []
    for report in reversed(reports):
        kept.append(narrowed(report, lambda spec: spec.get('title', '').removeprefix('keyboard walk of ') not in later) if later else report)
        later |= {address for address, spec in specs(report) if prediction_in(spec)}
    return kept[::-1]


def workers_of(report, run):
    """The workers of a run summary. Where its report has a crash, one whose browser ended before it was named is left out: it is no reading in another build."""
    crash = any(browser_crash.ends_in(spec) for _, spec in specs(report))
    return [worker for worker in run.get('workers', []) if not (crash and browser_crash.lost_its_browser(worker))]


def merge_runs(reports, runs):
    """The one report and run summary of several runs of the suite, a later run's reading of a page taking the place of an earlier one's."""
    report = {**reports[0], 'suites': [suite for each in without_superseded(reports) for suite in each.get('suites', [])]}
    run = {**runs[0], 'workers': [worker for each, summary in zip(reports, runs) for worker in workers_of(each, summary)]}
    for key in SUMMED:
        if key in run: run[key] = sum(each.get(key) or 0 for each in runs)
    return report, run


def reading_of(spec):
    """(the spec's prediction or None, the ends of its browser)."""
    return prediction_in(spec), browser_crash.ends_in(spec)


def repeats(report, *later, asked=(), crashes_too=False):
    """[{address, reasons, valid}] of the pages of `report` that were to be read again, `later` being the reports of the repeats in the order they were made. A page whose last one left no prediction is not valid.
    With `crashes_too` (dev_loop.sh, A11-1191; the final exam says its repeats as before), a page that crashed also has `readings`, how many it was given (`asked`: the addresses each repeat was made for, one for a repeat that left no report), and `crashed`, whether its last one did too."""
    first = dict(specs(report))
    again = [dict(specs(each)) for each in later]
    failed, crashes = failures(report), crashed([report]) if crashes_too else {}
    rows = []
    for address in first:
        readings = [reading_of(found[address]) for found in [first, *again] if address in found]
        ends = [end for _, noted in readings for end in noted] if crashes_too else []
        if address not in failed and address not in crashes and not ends: continue
        prediction, last = readings[-1]
        reasons = list(dict.fromkeys(failed.get(address, []) + browser_crash.said(ends)))
        valid = len(readings) > 1 and bool(prediction) and not last and not not_a_reading(prediction)
        row = {'address': address, 'reasons': reasons, 'valid': valid}
        if ends: row |= {'readings': 1 + max(sum(address in each for each in asked), len(readings) - 1), 'crashed': bool(last)}
        rows.append(row)
    return rows


def reopened(reports):
    """[{address, opens}] of the pages that open.ts had to open more than once, its browser having crashed on the load (A11-868): they were read, and a crash that grows is seen."""
    most = {}
    for report in reports:
        for address, spec in specs(report):
            for test in spec.get('tests', []):
                for a in (test.get('results') or [{}])[-1].get('attachments', []):
                    if a['name'] == 'test-opens.json': most[address] = max(most.get(address, 1), attached(a)['opens'])
    return [{'address': address, 'opens': opens} for address, opens in most.items() if opens > 1]


def with_queued(rows, queue):
    """`rows` with the pages of a queue (page_queue.py) whose run died and was made again: in the page's own row where it has one, matched by name, as the queue names a page with another host."""
    rows = [dict(row) for row in rows]
    repeated = {name_of(row['address']): row for row in rows if 'opens' not in row}
    for page in queue['pages'].values():
        if not page['deaths']: continue
        why, row = f"its run died: {page['why']}", repeated.get(name_of(page['address']))
        if row: row.update(reasons=[why, *row.get('reasons', [])], valid=row['valid'] and page['state'] == 'kept')
        else: rows.append({'address': page['address'], 'reasons': [why], 'valid': page['state'] == 'kept'})
    return rows


def name_of(address): return str(urllib.parse.urlsplit(address).port or address)


def still_crashed(rows): return [name_of(r['address']) for r in rows if r.get('crashed')]


def said(rows):
    """The lines a pass says of its repeats: how many, also when none, each page with why it was read again (those not read first, by name), and the crashes of the browser."""
    repeated = [r for r in rows if 'opens' not in r]
    def why(r): return f"  {name_of(r['address'])}: {'; '.join(r['reasons'])}" + (f" ({r['readings']} readings)" if 'readings' in r else '')
    lines = [f"Readings repeated: {len(repeated)}" + (f" ({', '.join(name_of(r['address']) for r in repeated)})" if repeated else '')]
    lost = [r for r in repeated if not r['valid']]
    if lost: lines += [f"Not read, by name: {', '.join(name_of(r['address']) for r in lost)}", *(why(r) for r in lost if r.get('reasons'))]
    read = [why(r) for r in repeated if r['valid'] and r.get('reasons')]
    if read: lines += ['Read again, and then read:', *read]
    if still_crashed(repeated): lines.append(f"The browser crashed in the last reading of these pages, so the pass fails: {', '.join(still_crashed(repeated))}")
    opens = [f"{name_of(r['address'])} ({r['opens']} opens)" for r in rows if 'opens' in r]
    if opens: lines.append(f"Opened again, the page having crashed on its load: {', '.join(opens)}")
    return lines


def check_lines(report):
    """The lines that say what a report already kept would have had read again: the readings it holds, each of them by port with its reasons, and how many could not be judged by every sign."""
    readings = [prediction for _, spec in specs(report) if (prediction := prediction_in(spec))]
    again = failures(report)
    old = sum(lost_keys(p)[1] > 0 for p in readings)
    unnoted = sum('left' not in p for p in readings)
    return [f"{len(readings)} readings, {len(again)} to be read again, {old} with lost keys judged by their count, {unnoted} with no note of the page going away",
            *(f"  {name_of(address)}: {'; '.join(reasons)}" for address, reasons in again.items())]


# ---- the command

def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write(path, value):
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def run_of(folder):
    beside = os.path.join(folder, 'run.json')
    return beside if os.path.exists(beside) else os.path.join(folder, 'announcement-emulator', 'run.json')


def asked_of(repeat):
    """The addresses a repeat was made for: its pages file stands beside its folder, also where the repeat was not kept."""
    if not os.path.isfile(f'{repeat}.json'): return set()
    return {page.get('address', page.get('url')) for page in load(f'{repeat}.json')}


def replace_command(joined, *folders, crashes_too=False):
    """The joined reading with each page of a repeat in the place of its first (`merge_runs`, as a replay joins them), and `repeated.json`, which is empty where nothing was to be read again. A repeat that
    was not kept leaves no folder, and its pages keep their reading of before."""
    report_file, run_file = os.path.join(joined, 'report.json'), run_of(joined)
    first = load(report_file)
    there = [folder for folder in folders if os.path.isfile(os.path.join(folder, 'report.json'))]
    later = [load(os.path.join(folder, 'report.json')) for folder in there]
    write(os.path.join(joined, 'repeated.json'), repeats(first, *later, asked=[asked_of(folder) for folder in folders], crashes_too=crashes_too) + (reopened([first, *later]) if crashes_too else []))
    report, run = merge_runs([first, *later], [load(run_file), *(load(run_of(folder)) for folder in there)])
    write(report_file, report); write(run_file, run)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('command', choices=['again', 'crashed', 'replace', 'queued', 'say', 'still-crashed', 'lost']); ap.add_argument('args', nargs='+'); ap.add_argument('--crashes', action='store_true', help="dev_loop.sh's: `again` leaves the crashed pages to `crashed`, and `replace` says the crashes")
    a = ap.parse_args(argv)
    if a.command == 'say':
        print('\n'.join(said([row for path in a.args for row in load(path)])))
    elif a.command == 'lost':
        for path in a.args: print('\n'.join([f'{path}:', *check_lines(load(path))]))
    elif a.command == 'replace':
        replace_command(*a.args, crashes_too=a.crashes)
    elif a.command == 'crashed':
        pages, number, folder, *reports = a.args
        crashed_command(pages, number, folder, reports)
    elif a.command == 'queued':
        rows, queue = a.args
        write(rows, with_queued(load(rows), load(queue)))
    elif a.command == 'still-crashed':
        names = [name for path in a.args for name in still_crashed(load(path))]
        if names:
            print(f"own_page.py: the browser crashed in the last reading of {', '.join(dict.fromkeys(names))}: the pass fails", file=sys.stderr)
            return 1
    else:
        report, pages, out = a.args
        first = load(report)
        skipped = set(crashed([first])) if a.crashes else set()
        for address, reasons in failures(first).items():
            if address not in skipped: print(f"{name_of(address)}: {'; '.join(reasons)}")
        found = pages_to_repeat(first, load(pages), skipped)
        if found: write(out, found)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
