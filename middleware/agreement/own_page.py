"""A11-1064: a reading whose lists contradict its own page is not scored. The page is read again once, from a clean start, and where it contradicts itself again it is named as not read.

    python3 own_page.py again <report.json> <pages file> <out pages file>      writes the pages of the report that are to be read again, and nothing where there are none
    python3 own_page.py replace <joined folder> <repeat folder>                puts each repeated test in the place of the first in the joined report, and writes <joined folder>/repeated.json
    python3 own_page.py say <repeated.json> ...                                how many readings were repeated, and the pages not read, by name

A folder here holds a `report.json` and a `run.json`, the second either beside it or under `announcement-emulator/`, as a suite's run leaves it.

The check takes the prediction alone: its sweep, the census of the tree it was made from and what the sweep says of that tree. It reads no fleet record and is given no score, so no page can be read again because it
scored badly. This module imports neither what reads the fleet's records nor what scores: measure.py imports it, and not it measure.py."""
import argparse, base64, json, os, re, sys, urllib.parse

# the lists a census counts, by the name of the count (q3/livepage.py `census`): it has none for form fields and lists
CENSUS_KINDS = {'headings': 'heading', 'links': 'link', 'graphics': 'graphic', 'landmarks': 'landmark'}


def chosen_sweep(prediction):
    """The sweep of a prediction whose lists are the page's: the first `load` sweep that counted something (an empty document's counts nothing), or the last of those made again after the page changed (`late`). None where there is none."""
    swept = [s for s in prediction['sweeps'] if s['trigger'] == 'load']
    counted = [s for s in swept if any((s.get('census') or {}).values())]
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


# ---- the reports of the corpus test

def specs(report):
    """Each corpus test's (address, spec) of a Playwright JSON report."""
    def walk(suite):
        for inner in suite.get('suites', []): yield from walk(inner)
        for spec in suite.get('specs', []):
            named = re.match(r'keyboard walk of (\S+)$', spec.get('title', ''))
            if named: yield named.group(1), spec
    for suite in report.get('suites', []): yield from walk(suite)


def prediction_in(spec):
    """The prediction of the last result of a spec's tests, or None where it left none."""
    for test in reversed(spec.get('tests', [])):
        attached = {a['name']: a for a in (test.get('results') or [{}])[-1].get('attachments', [])}
        if 'predicted-nvda-speech.json' in attached: return json.loads(base64.b64decode(attached['predicted-nvda-speech.json']['body']))
    return None


def failures(report):
    """{address: reasons} of the pages of a report whose lists contradict their own page."""
    found = {}
    for address, spec in specs(report):
        prediction = prediction_in(spec)
        reasons = contradicts(prediction) if prediction else []
        if reasons: found[address] = reasons
    return found


def pages_to_repeat(report, pages):
    """The entries of a pages file (a list, or `{sample: [...]}`) whose pages are to be read again."""
    listed = pages if isinstance(pages, list) else pages['sample']
    failed = failures(report)
    return [page for page in listed if page.get('address', page.get('url')) in failed]


# ---- several runs of the suite, joined (dev_loop.py `merge`, replay_pass.py)

def narrowed(report, keep):
    """The report with only the specs `keep` says yes to, and no suite that is left with none."""
    def narrow(suite):
        specs = [s for s in suite.get('specs', []) if keep(s)]
        suites = [n for n in (narrow(s) for s in suite.get('suites', [])) if n]
        return {**suite, 'specs': specs, 'suites': suites} if specs or suites else None
    return {**report, 'suites': [n for n in (narrow(s) for s in report.get('suites', [])) if n]}


SUMMED = ('wallMs', 'drainMs', 'tests', 'flags', 'lostEvents', 'recordsOutsideAnyTest')      # of a run summary: what adds up over runs


def without_superseded(reports):
    """`reports`, each without the tests of the pages that a later one has a prediction of: a page read again (A11-1064) has one test, its second, in a live reading and in a replay of it."""
    later, kept = set(), []
    for report in reversed(reports):
        kept.append(narrowed(report, lambda spec: spec.get('title', '').removeprefix('keyboard walk of ') not in later) if later else report)
        later |= {address for address, spec in specs(report) if prediction_in(spec)}
    return kept[::-1]


def merge_runs(reports, runs):
    """The one report and run summary of several runs of the suite, a later run's reading of a page taking the place of an earlier one's."""
    report = {**reports[0], 'suites': [suite for each in without_superseded(reports) for suite in each.get('suites', [])]}
    run = {**runs[0], 'workers': [worker for each in runs for worker in each.get('workers', [])]}
    for key in SUMMED:
        if key in run: run[key] = sum(each.get(key) or 0 for each in runs)
    return report, run


def repeats(report, second):
    """[{address, reasons, valid}] of the pages of `report` that were to be read again, `second` being what the repeat read. A page it has no prediction of is not valid."""
    again = {address: prediction_in(spec) for address, spec in specs(second)}
    return [{'address': address, 'reasons': reasons, 'valid': bool(again.get(address)) and not contradicts(again[address])} for address, reasons in failures(report).items()]


def said(repeated):
    """The lines a pass says of its repeats: how many, also when none, and the pages that are not read, by name."""
    def name(address): return str(urllib.parse.urlsplit(address).port or address)
    lines = [f"Readings repeated: {len(repeated)}" + (f" ({', '.join(name(r['address']) for r in repeated)})" if repeated else '')]
    lost = [name(r['address']) for r in repeated if not r['valid']]
    return lines + ([f"Not read, by name: {', '.join(lost)}"] if lost else [])


# ---- the command

def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write(path, value):
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def run_of(folder):
    beside = os.path.join(folder, 'run.json')
    return beside if os.path.exists(beside) else os.path.join(folder, 'announcement-emulator', 'run.json')


def replace_command(joined, repeat):
    """The joined reading with each page of the repeat in the place of its first (`merge_runs`, as a replay joins them), and `repeated.json`, which is empty where nothing was to be read again. A repeat that
    was not kept leaves no folder, and its pages keep their first reading."""
    report_file, run_file = os.path.join(joined, 'report.json'), run_of(joined)
    first = load(report_file)
    there = os.path.isfile(os.path.join(repeat, 'report.json'))
    second = load(os.path.join(repeat, 'report.json')) if there else {}
    write(os.path.join(joined, 'repeated.json'), repeats(first, second))
    if there:
        report, run = merge_runs([first, second], [load(run_file), load(run_of(repeat))])
        write(report_file, report); write(run_file, run)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('command', choices=['again', 'replace', 'say']); ap.add_argument('args', nargs='+')
    a = ap.parse_args(argv)
    if a.command == 'say':
        print('\n'.join(said([row for path in a.args for row in load(path)])))
    elif a.command == 'replace':
        replace_command(*a.args)
    else:
        report, pages, out = a.args
        found = pages_to_repeat(load(report), load(pages))
        if found: write(out, found)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
