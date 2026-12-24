"""A11-940: what each page of a reading held in memory, from the `test-memory.json` the corpus walk attaches to each of its tests (sample-suite/tests/corpus/memory.ts).

    python3 page_memory.py table <readings dir>... [--top 10]     the pages with the largest whole copy, one row for each build of each, and the pages that gave no figure
    python3 page_memory.py suggest <readings dir>...              the memory to set aside for one copy: the largest whole-copy peak times 1.25, rounded up to the next 0.25 GB

A readings dir holds `<build>/report.json` (what dev_loop.sh keeps for a pass). A GB here is 1024 MB, as budget.sh counts it. A page with no figure is listed, and never counted as small. The whole copy is one
copy's only where Playwright ran one worker, as it does in a shard."""
import argparse, base64, glob, json, math, os, re, sys

MARGIN = 1.25
STEP_GB = 0.25
MB_PER_GB = 1024
TITLE = 'keyboard walk of '
COLUMNS = ('page', 'build', 'largest renderer MB', 'browser MB', 'whole copy MB', 'renderer growth over the Tab walk MB')


def specs(suite):
    """The specs of a suite of a Playwright JSON report, and of the suites in it."""
    yield from suite.get('specs', [])
    for inner in suite.get('suites', []): yield from specs(inner)


def page_name(title):
    """The page's address, with a server's numeric address written `capture-host`, as the committed files write it."""
    return re.sub(r'//\d+\.\d+\.\d+\.\d+(?=[:/]|$)', '//capture-host', title.removeprefix(TITLE))


def shortfall(report):
    """Why the peaks of a report may be under what the page holds, or None."""
    if 'overLimit' in report: return 'its tab was closed at the limit'
    if report.get('failedSamples'): return f"{report['failedSamples']} samples failed"
    return None


def measured(spec):
    """(figures, why there are none) of one page's test: its last attempt."""
    results = (spec.get('tests') or [{}])[-1].get('results') or [{}]
    attached = {a['name']: a for a in results[-1].get('attachments', [])}
    if 'test-memory.json' not in attached: return None, 'no memory report'
    report = json.loads(base64.b64decode(attached['test-memory.json']['body']))
    if 'unavailable' in report: return None, f"unavailable: {report['unavailable']}"
    if not report.get('peak'): return None, f"no sample was read ({report.get('lastFailure', 'none was taken')})"
    start, end = report['tabWalk']['start'], report['tabWalk']['end']
    peak = {key: value['mb'] for key, value in report['peak'].items()}
    return {'renderer': peak['renderer'], 'browser': peak['browser'], 'copy': peak['copy'] if report['workers'] == 1 else None,
            'growth': end['renderer'] - start['renderer'] if start else None, 'workers': report['workers'], 'short': shortfall(report)}, None


def read_reading(folder):
    """[(page, build, figures or None, why none)] of every report under a readings dir."""
    reports = sorted(glob.glob(os.path.join(folder, '*', 'report.json')))
    if not reports: raise ValueError(f'{folder} holds no <build>/report.json')
    rows = []
    for path in reports:
        with open(path, encoding='utf-8') as f: report = json.load(f)
        build = os.path.basename(os.path.dirname(path))
        for suite in report.get('suites', []):
            rows += [(page_name(spec['title']), build, *measured(spec)) for spec in specs(suite) if spec.get('title', '').startswith(TITLE)]
    return rows


def largest_copies(rows):
    """{page: the largest whole-copy peak it had in any reading and build}."""
    largest = {}
    for page, _, figures, _ in rows:
        if figures and figures['copy'] is not None: largest[page] = max(figures['copy'], largest.get(page, 0))
    return largest


def without_a_figure(rows):
    """[(page, build, why)] of the readings that gave no whole-copy figure."""
    return [(page, build, why or f"the whole copy is of {figures['workers']} workers; its largest renderer held {figures['renderer']} MB") for page, build, figures, why in rows
            if not figures or figures['copy'] is None]


def table(rows, top):
    """The Markdown table of the `top` largest pages, then what gave no figure."""
    largest = largest_copies(rows)
    ranked = sorted(largest, key=lambda page: (-largest[page], page))[:top]
    lines = ['| ' + ' | '.join(COLUMNS) + ' |', '|' + '---|' * len(COLUMNS)]
    for page in ranked:
        # the largest of the readings of one build, where a page was read more than once
        for build in sorted({b for p, b, f, _ in rows if p == page and f}):
            of_build = [f for p, b, f, _ in rows if p == page and b == build and f]
            cells = [max((f[key] for f in of_build if f[key] is not None), default='-') for key in ('renderer', 'browser', 'copy', 'growth')]
            lines.append('| ' + ' | '.join([page, build, *map(str, cells)]) + ' |')
    missing = without_a_figure(rows)
    lines += ['', f'{len(missing)} readings of a page gave no whole-copy figure' + (':' if missing else '.')]
    lines += [f'* {page} ({build}): {why}' for page, build, why in missing]
    short = sorted({(page, build, figures['short']) for page, build, figures, _ in rows if figures and figures['short']})
    if short: lines += ['', 'These held at least what is shown, and may hold more:', *(f'* {page} ({build}): {why}' for page, build, why in short)]
    return '\n'.join(lines)


def suggest(rows):
    """What to set aside for a copy, and the page that asks for it."""
    largest = largest_copies(rows)
    if not largest: raise ValueError('no page gave a whole-copy figure')
    page = max(largest, key=largest.get)
    gb = math.ceil(largest[page] * MARGIN / MB_PER_GB / STEP_GB) * STEP_GB
    short = sum(1 for _, _, figures, _ in rows if figures and figures['short'])
    return (f'{gb:g} GB a copy ({round(gb * MB_PER_GB)} MB): {page} held {largest[page]} MB, times {MARGIN}. Readings of a page with no figure: {len(without_a_figure(rows))}; '
            f'readings that may hold more than was seen: {short}.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('command', choices=('table', 'suggest'))
    parser.add_argument('readings', nargs='+')
    parser.add_argument('--top', type=int, default=10)
    asked = parser.parse_args(argv)
    try:
        rows = [row for folder in asked.readings for row in read_reading(folder)]
        print(table(rows, asked.top) if asked.command == 'table' else suggest(rows))
    except ValueError as error:
        sys.exit(f'page_memory.py: {error}')


if __name__ == '__main__': main()
