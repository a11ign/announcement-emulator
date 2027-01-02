"""A11-234 round one: the ceiling the oracle's own noise puts on the agreement, the figures by announcement shape with every miss attributed, the movement against the previous round, and the supported-versions list the
figures fill (middleware/results/agreement-round-1/rule.md).

    python3 round.py report --work <dir> --out <dir> [--notes attribution-notes.json] [--previous <dir>] [--list middleware/supported-versions.json --dates <build>=<YYYY-MM-DD> ... [--figure <path>]]
    python3 round.py blocked <report.json>

`<dir>/<held-out|fitted>/<build>/<reading>/agreement.json` is what `measure.py --include-unstable --tolerate-census --out` wrote for the reading (`ext-linux`, `devtools-linux`, `devtools-macos`, the control
`devtools-ubuntu-ci`), `<reading>-second/` the same with `--second` (agreement/measure_round.sh makes both), and `<reading>/blocked.json` the pages whose corpus test did not finish in the reading's first run
(`round.py blocked`). The attribution is compare_builds.py's, which is compare_sources.py's with `chromium build` added, and three causes are added to its closed list here: `test blocked`, `offscreen frame` and `page state`
(the page was in another state on one side, so units of it are not agreed or missed, and each one that differs is listed under that cause: a cookie banner open on one side only, which takes the whole page out
(A11-583, agreement/banner_state.py, measure.py's `banner`), or a fleet Tab walk that started with disclosures left open, which takes out only what the fleet read after its sweep pressed one and leaves that page's
title, headings and landmarks in the figure (A11-595, A11-602, measure.py's `leftOpen`)). An `agreement.json` in which a compared page records no banner state is refused.
A `page state` entry is not among the units a `misses.json` counts: the unit is out of the figure.
A Tab stop `measure.py` kept under the kind `second-lap` (past the walk's first lap) or `outside-page` (on Edge's own toolbar) (A11-610, listed here by A11-681) is in no figure and is no miss: `rates.json` counts them as
`leftOutStops` and the text lists them as it lists `page state`. `--previous` gives no movement against an `agreement.txt` made on the other side of that rule: the two figures differ by points the rule makes (1.4 to 2.0 on
round two's records, `BAND` being 0.6), and the text says so.
A unit `measure.py` kept under the kind `fleet-differs` (A11-621, round four on: the fleet's two captures disagree on it) is in no figure and in no miss class: `rates.json` counts it as `fleetDiffers` and says the
figure with those units as `headlineWithFleetDiffers`, and the text prints both figures.
A unit `measure.py` kept under the kind `unfinished-sweep` (A11-712, round five on: the fleet's sweep of its list gave up on `cap` or `deadline`) is in no figure and in no miss class either: `rates.json` counts it as
`unfinishedSweeps` and says the figure with those units as `headlineWithUnfinishedSweeps`, and the text prints both figures.
A unit under the kind `probe-failed` (A11-1122: an error of ours stopped the channel's probe) is counted the same way, as `failedProbes` and `headlineWithFailedProbes`.
`rates.json` also holds `spread` (A11-1236): the first run's figure and the second's (`<reading>-second/`) over the pages that have units in both, and the pages only one of them has. The spread bar (round2_records.py) is read on it.
`report` writes, under `--out`, `<set>/<build>/<source>-<os>/{agreement.txt,misses.json,rates.json}` for every reading, `round.txt` and `round.json`; with `--list` it also writes the held-out figures into the
supported-versions list, which this and compare_builds.py are the only things that fill. `--figure` is the directory the list names for a figure, with `{set}`, `{build}` and `{key}`: round one's by default, and a later round's own
(A11-584). Nothing here writes an a11ign evidence field: the output is a measurement of a prediction (ADR 0047)."""
import argparse, collections, json, math, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import banner_state                 # noqa: E402
import compare_sources as cs        # noqa: E402
import compare_builds as cb         # noqa: E402
import measure                      # noqa: E402

SETS = ('held-out', 'fitted')
Z = 1.96            # the Wilson interval is the 95% one
BAND = 0.6          # points: what the same pages moved with nothing changed but the run (middleware/results/tree-source/rule.md, A11-208's 80.8% and 81.4%)
# the misses the oracle or the test made, and not the middleware or the emulator (rule.md, "Low confidence"); every other cause counts against the middleware
ORACLE_CAUSES = ('page moved', 'oracle milestone', 'chromium build', 'network/runner', 'test blocked', 'page state')
EXTRA_CAUSES = ('chromium build', 'one reading', 'test blocked', 'offscreen frame', 'page state')      # `one reading` may be the middleware's own fault, so it is no oracle cause (A11-875)
FIGURE = 'middleware/results/agreement-round-1/{set}/{build}/{key}/'
CHANNELS = cb.CHANNELS
LISTED_FLAGS = 10   # how many low-confidence shapes the text names
SECOND = 'agreement-second.txt'      # the second capture against the second run, copied beside each figure (it is a check, not the figure)


def is_closed(cause): return cs.is_cause(cause) or cause in EXTRA_CAUSES


def wilson_upper(agreed, units, z=Z):
    """The upper bound of the Wilson score interval of `agreed` in `units`."""
    if not units: return 1.0
    p = agreed / units
    centre, spread = p + z * z / (2 * units), z * math.sqrt(p * (1 - p) / units + z * z / (4 * units * units))
    return min(1.0, (centre + spread) / (1 + z * z / units))


def low_confidence(agreed, units, overall, causes):
    """A shape is low confidence when the interval of its agreement lies below the overall rate (so the shape is weaker than the whole, and not by chance in a few units) and at least one of its misses is the
    middleware's or the emulator's and not the oracle's."""
    return bool(units) and wilson_upper(agreed, units) < overall and any(c not in ORACLE_CAUSES for c in causes)


def printed(agreed, units):
    """The rate as agreement.txt prints it, one decimal of a percent, as a fraction: the list and the figure never read differently."""
    return round(float(f'{100 * agreed / units:.1f}') / 100, 3)


# ---- the corpus tests that did not finish

def unfinished(report):
    """The addresses whose corpus test did not pass in a Playwright JSON report: it timed out or failed before it had typed."""
    found = []
    def walk(suite):
        for s in suite.get('suites', []): walk(s)
        for spec in suite.get('specs', []):
            m = re.match(r'keyboard walk of (\S+)$', spec['title'])
            if m and any(not t['results'] or t['results'][-1]['status'] != 'passed' for t in spec['tests']): found.append(m.group(1))
    walk({'suites': report['suites']})
    return found


def read_blocked(set_dir, build, name):
    path = os.path.join(set_dir, build, name, 'blocked.json')
    if not os.path.exists(path): raise FileNotFoundError(f'{path}: measure_round.sh writes it for every reading; without it a page whose test did not finish would count against the middleware')
    with open(path) as f: return set(json.load(f))


# ---- the causes

def retag(miss, name, blocked):
    """The miss with the two causes this round adds, where their evidence holds. `test blocked`: nothing was typed because the corpus test did not finish, which is not a prediction at all (the three classes
    that measure.py names from the strings come first, and none of them has nothing predicted). `offscreen frame`: the extension's tree has the frame and nothing in it, because Chromium does not tell the
    browser process of a frame it does not draw (step-1-misses.md), and the DevTools port's tree has it."""
    if miss['channel'] in ('typed', 'field') and miss['predicted'] is None and miss['address'] in blocked and miss['cause'] not in ('prompt', 'language', 'history'):
        return {**miss, 'cause': 'test blocked', 'reason': 'the corpus test did not finish in this reading\'s first run, so nothing was typed'}
    if name == 'ext-linux' and miss['channel'] == 'frames' and miss['cause'].startswith('tree:'):
        return {**miss, 'cause': 'offscreen frame', 'reason': f'{miss["reason"]}; the extension has the frame and nothing in it'}
    return miss


def page_state_misses(set_dir, build, name):
    """(the units `measure.py` kept under the kind `page-state`, which are a whole page with a banner open on one side only or one whose load did not end, or what was read after the first press on a page whose Tab walk started with disclosures left open, as misses
    of `page state` where the two sides differ; how many units and pages those are). The reading is refused when a page it compared records no banner state (banner_state.require)."""
    with open(os.path.join(set_dir, build, name, 'agreement.json')) as f: agreement = json.load(f)
    banner_state.require(agreement['status'])
    units = [r for r in agreement['rows'] if r['kind'] == 'page-state']
    misses = [{'address': r['address'], 'channel': r['channel'], 'i': r['i'], 'expected': r['expected'], 'predicted': r['predicted'], 'measureClass': r['class'], 'cause': 'page state',
               'reason': agreement['status'][r['address']]['reason'], 'read': False, 'shape': r['shape'], 'stable': r['stable']} for r in units if not r['ok']]
    return misses, {'units': len(units), 'pages': len({r['address'] for r in units})}


def units_of_kind(set_dir, build, name, kind):
    """{units, agreed, pages} of the units `measure.py` kept under `kind`: `agreed` is how many of them the prediction matched all the same."""
    with open(os.path.join(set_dir, build, name, 'agreement.json')) as f: units = [r for r in json.load(f)['rows'] if r['kind'] == kind]
    return {'units': len(units), 'agreed': sum(r['ok'] for r in units), 'pages': len({r['address'] for r in units})}


def fleet_differs_of(set_dir, build, name):
    """{units, agreed, pages} of the units `measure.py` kept under the kind `fleet-differs`: the fleet's two captures disagree on them, so they are in no figure and are no miss. `agreed` is how many of them the prediction
    matched all the same. A reading made before the rule (rounds one to three) has none."""
    return units_of_kind(set_dir, build, name, 'fleet-differs')


UNFINISHED_NOTE = " and the lists the fleet's sweep did not finish"
FAILED_NOTE = " and the channels a probe of ours failed on"


def unfinished_sweeps_of(set_dir, build, name):
    """{units, agreed, pages} of the units `measure.py` kept under the kind `unfinished-sweep` (A11-712): the fleet's sweep of their list gave up on a limit, so they are in no figure and are no miss. `agreed` is how many of
    them the prediction matched all the same. The pages stay compared. A reading made before the rule (rounds one to four) has none."""
    return units_of_kind(set_dir, build, name, 'unfinished-sweep')


def failed_probes_of(set_dir, build, name):
    """{units, agreed, pages} of the units `measure.py` kept under the kind `probe-failed` (A11-1122): a probe of ours failed on their channel, so they are in no figure and are no miss. A reading made before the rule has none."""
    return units_of_kind(set_dir, build, name, 'probe-failed')


LEFT_OUT_KINDS = ('second-lap', 'outside-page')      # the Tab stops measure.py keeps out of every figure and lists (A11-610): past the walk's first lap, and on Edge's own toolbar
NO_LEFT_OUT = {kind: {'units': 0, 'pages': 0} for kind in LEFT_OUT_KINDS}


def any_left_out(left_out): return any(left_out[kind]['units'] for kind in LEFT_OUT_KINDS)


def left_out_stops_of(set_dir, build, name):
    """{kind: {units, pages}} of the stops `measure.py` kept under `second-lap` and `outside-page`: they are in no figure and are no miss, as `page-state` units are not. A reading made before the rule (rounds one and two) has none."""
    with open(os.path.join(set_dir, build, name, 'agreement.json')) as f: rows = json.load(f)['rows']
    return {kind: {'units': len(found), 'pages': len({r['address'] for r in found})} for kind in LEFT_OUT_KINDS for found in [[r for r in rows if r['kind'] == kind]]}


def pressed_open_of(set_dir, build, name):
    """{units, agreed, pages} of the units `measure.py` kept under the kind `page-state` only because the fleet's probe pressed a control open on a page that is otherwise compared (A11-620): they are in no figure, and
    `agreed` is how many of them the prediction matched all the same. The pages stay compared. A reading made before the rule has none."""
    with open(os.path.join(set_dir, build, name, 'agreement.json')) as f: agreement = json.load(f)
    units = measure.pressed_open_units(agreement['rows'], agreement['status'])
    return {'units': len(units), 'agreed': sum(r['ok'] for r in units), 'pages': len({r['address'] for r in units})}


def attribute_set(set_dir, notes=()):
    """({build: {reading: Reading}}, {build: {reading: [miss]}}, {build: {reading: set aside}}) of one set of pages: every miss has exactly one cause of the closed list."""
    builds, second = cb.load_builds(set_dir)
    for build, readings in builds.items():
        lacking = [n for n in readings if n not in second[build]]
        if lacking: raise ValueError(f'{build}: no -second reading for {lacking}; without it `chromium build` is never assigned')
    attributed = cb.attribute_builds(builds, second, notes)
    aside = {}
    for build, readings in attributed.items():
        aside[build] = {}
        for name, misses in readings.items():
            blocked = read_blocked(set_dir, build, name)
            other, aside[build][name] = page_state_misses(set_dir, build, name)
            readings[name] = [retag(m, name, blocked) for m in misses] + other
            bad = [m['cause'] for m in readings[name] if not is_closed(m['cause'])]
            if bad: raise ValueError(f'{build} {name}: a cause that is not in the rule: {sorted(set(bad))}')
    return builds, second, attributed, aside


# ---- the rates

def tally(rows, keyf):
    t = collections.OrderedDict()
    for r in rows:
        c = t.setdefault(keyf(r), [0, 0]); c[0] += r['ok']; c[1] += 1
    return t


def pair(t, label): return dict(zip(('agreed', 'units'), t.get(label, [0, 0])))


def without_pages(reading, addresses):
    """{agreed, units} of a reading's figure with the units of those pages left out."""
    kept = [r for r in reading.main.values() if r['address'] not in addresses]
    return {'agreed': sum(r['ok'] for r in kept), 'units': len(kept)}


NO_FLEET_DIFFERS = {'units': 0, 'agreed': 0, 'pages': 0}
NO_PRESSED_OPEN = dict(NO_FLEET_DIFFERS)
NO_UNFINISHED_SWEEPS = dict(NO_FLEET_DIFFERS)
NO_FAILED_PROBES = dict(NO_FLEET_DIFFERS)


def spread_of(first, second):
    """The two runs' figures over the pages that have units in both (A11-1236): a page one run alone read moves that run's figure and says nothing of run-to-run noise. The other pages are named."""
    one, two = ({row['address'] for row in reading.main.values()} for reading in (first, second))
    def over(reading):
        rows = [row for row in reading.main.values() if row['address'] in one & two]
        return {'agreed': sum(row['ok'] for row in rows), 'units': len(rows)}
    return {'pages': len(one & two), 'first': over(first), 'second': over(second), 'onlyFirst': sorted(one - two), 'onlySecond': sorted(two - one)}


def rates_of(reading, misses, held_out, aside=None, fleet_differs=None, pressed_open=None, left_out=None, unfinished_sweeps=None, failed_probes=None, second=None):
    """Everything a figure says by shape and by channel, the fleet against itself beside it: what is committed beside `agreement.txt` (`rates.json`) and what the list is filled from."""
    main, fleet = list(reading.main.values()), list(reading.fleet.values())
    agreed, units = cs.headline(reading)
    by_channel_main, by_channel_fleet = tally(main, lambda r: r['channel']), tally(fleet, lambda r: r['channel'])
    by_shape_main, by_shape_fleet = tally(main, cs.shape_name), tally(fleet, cs.shape_name)
    causes = collections.defaultdict(collections.Counter)
    for m in misses: causes[' + '.join(m['shape'])][m['cause']] += 1
    overall = agreed / units if units else 0.0
    unread = banner_state.second_without_unit(reading.status)
    differs = dict(fleet_differs or NO_FLEET_DIFFERS)      # a copy: each reading's rates are its own
    pressed = dict(pressed_open or NO_PRESSED_OPEN)
    unfinished = dict(unfinished_sweeps or NO_UNFINISHED_SWEEPS)
    failed = dict(failed_probes or NO_FAILED_PROBES)
    shapes = {s: {**pair(by_shape_main, s), 'ceiling': pair(by_shape_fleet, s), 'misses': dict(causes[s].most_common()),
                  'lowConfidence': low_confidence(*by_shape_main[s], overall, causes[s])} for s in sorted(by_shape_main, key=lambda s: (-by_shape_main[s][1], s))}
    return {'heldOut': held_out, 'pages': sum(s['status'] == 'comparable' for s in reading.status.values()), 'headline': {'agreed': agreed, 'units': units},
            'ceiling': {'agreed': sum(r['ok'] for r in fleet), 'units': len(fleet)},
            'byChannel': {ch: {**pair(by_channel_main, ch), 'ceiling': pair(by_channel_fleet, ch)} for ch in CHANNELS if ch in by_channel_main}, 'shapes': shapes,
            'causes': dict(collections.Counter(m['cause'] for m in misses).most_common()), 'otherPageState': aside or {'units': 0, 'pages': 0},
            'secondRunUnread': {'pages': unread, 'headlineWithout': without_pages(reading, unread)},
            'fleetDiffers': differs, 'headlineWithFleetDiffers': {'agreed': agreed + differs['agreed'], 'units': units + differs['units']},
            'leftOutStops': {kind: dict((left_out or NO_LEFT_OUT).get(kind) or NO_LEFT_OUT[kind]) for kind in LEFT_OUT_KINDS},
            'pressedOpen': pressed, 'headlineWithPressedOpen': {'agreed': agreed + pressed['agreed'], 'units': units + pressed['units']},
            'unfinishedSweeps': unfinished, 'headlineWithUnfinishedSweeps': {'agreed': agreed + unfinished['agreed'], 'units': units + unfinished['units']},
            'failedProbes': failed, 'headlineWithFailedProbes': {'agreed': agreed + failed['agreed'], 'units': units + failed['units']},
            **({'spread': spread_of(reading, second)} if second else {})}


def list_entry(rates, date, figure):
    """The list's figure for a reading, from its rates: the rate agreement.txt prints, the population, the ceiling, and each shape's rate and flag."""
    h, c = rates['headline'], rates['ceiling']
    if not c['units']: raise ValueError('the figure has no ceiling: no page has a second fleet capture to compare the first with')
    return {'agreement': printed(h['agreed'], h['units']), 'units': h['units'], 'date': date, 'figure': figure,
            'population': {'pages': rates['pages'], 'heldOut': rates['heldOut'], 'units': h['units']},
            'ceiling': {'agreement': printed(c['agreed'], c['units']), 'units': c['units']},
            'shapes': {s: {'agreement': round(v['agreed'] / v['units'], 3), 'units': v['units'], 'lowConfidence': v['lowConfidence']} for s, v in rates['shapes'].items() if v['units'] and s}}      # a unit whose words have no shape (an empty string) has no key a report could look up


# the production exams (A11-641, then A11-642 and A11-665) were measured after round four, and their folders name no round: between four and five, so a round five takes none's place in the record
PRODUCTION_EXAM_ROUNDS = {'production-exam': 4.5, 'production-exam-2': 4.6, 'production-exam-3': 4.7, 'production-exam-4': 4.8}
ROUND_OF_FIGURE = re.compile(rf"(?:^|/)(?:agreement-round-(\d+)|({'|'.join(PRODUCTION_EXAM_ROUNDS)}))/")


def round_of(figure):
    """The round a list entry's figure belongs to, from the folder it names (`middleware/results/agreement-round-<n>/...`, or a production exam's)."""
    found = ROUND_OF_FIGURE.search(figure.get('figure') or '')
    if not found: raise ValueError(f"the figure {figure.get('figure')!r} names no agreement-round-<n> folder, so the round it would be kept under as the record is not known")
    return PRODUCTION_EXAM_ROUNDS[found[2]] if found[2] else int(found[1])


def keep_earlier(earlier, replaced):
    """`earlier` (newest round first) with the figures `replaced` ({key: figure}) added under the round each one names: nothing already kept is dropped, and a round's figures stay together."""
    rounds = {e['round']: dict(e['measured']) for e in earlier}
    for key, figure in replaced.items(): rounds.setdefault(round_of(figure), {})[key] = figure
    return [{'round': n, 'measured': dict(sorted(rounds[n].items()))} for n in sorted(rounds, reverse=True)]


def replaced_by_a_later_round(build, new):
    """{key: figure} of the build's listed figures that the entries `new` replace with a figure of another round, which are the ones to keep as the record. A figure of the same round is the one filled again, and is not among them.
    A figure of an older round than the one listed is refused: `measured` holds the latest round's."""
    replaced = {key: old for key, old in build['measured'].items() if key in new and old != new[key] and round_of(old) != round_of(new[key])}
    older = sorted(key for key, old in replaced.items() if round_of(old) > round_of(new[key]))
    if older: raise ValueError(f"Chromium {build['chromium']}: {older} would be replaced by a figure of an older round than the one listed; the list holds the latest round's figures in `measured`")
    return replaced


def fill_list(listing, entries):
    """`listing` with each build's listed readings replaced by the round's: `entries` is {build: {key: list entry}}. A build the round did not measure is left as it is; so is a reading of a measured build that it
    did not measure. A figure that a round replaces is not dropped: it moves into the build's `earlier`, the record of the rounds before, under the round its path names (`agreement-round-<n>`); a figure of the same
    round is the one filled again and is replaced, and a figure of an older round than the one listed is refused. The record is read by no run (supported.ts `agreementFor` reads `measured` only)."""
    builds = []
    for b in listing.get('builds', []):
        if b['chromium'] in entries:
            new = entries[b['chromium']]
            replaced = replaced_by_a_later_round(b, new)
            b = {**b, 'measured': dict(sorted({**b['measured'], **new}.items()))}
            if replaced or b.get('earlier'): b['earlier'] = keep_earlier(b.get('earlier', []), replaced)
        builds.append(b)
    unknown = [c for c in entries if c not in {b['chromium'] for b in builds}]
    if unknown: raise ValueError(f'the list does not name Chromium {unknown}: its Playwright versions are not known here (compare_builds.py --list adds a build)')
    return {**listing, 'builds': builds}


# ---- the previous round

def parse_figure(text):
    """(agreed, units, {shape: (agreed, units)}) of the headline block of an agreement.txt: the last `all channels` line and the last by-shape table, which are the every-channel ones."""
    heads = re.findall(r'^all channels: (\d+) of (\d+) units agreed', text, re.M)
    if not heads: raise ValueError('no headline line')
    block = text.split('agreement by shape')[-1]
    shapes = {}
    for line in block.splitlines():
        cells = line.split(' | ')
        first, label = re.match(r'^\s*(\d+) / (\d+)\s', cells[0]), re.search(r'(?:\d+\.\d%|n/a)\s{2}(\S.*)$', cells[-1])
        if len(cells) == 3 and first and label: shapes[label.group(1).strip()] = (int(first.group(1)), int(first.group(2)))
    return int(heads[-1][0]), int(heads[-1][1]), shapes


def points(before, after):
    """The change from one (agreed, units) rate to another, in points of a percent; rounded, so that exactly the band's width reads as within it."""
    return round(100 * (after[0] / after[1] - before[0] / before[1]), 9)


def movement(before, after):
    """`up`, `down` or `within` (the run-to-run band) for two (agreed, units) rates."""
    if not before[1] or not after[1]: return 'not compared'
    change = points(before, after)
    return 'within' if abs(change) <= BAND else ('up' if change > 0 else 'down')


def rate(counts): return cs.rate(*counts)


# ---- the tables

def render_reading(name, rates, previous):
    lines = []
    out = lines.append
    h, c = rates['headline'], rates['ceiling']
    every_unit = rates.get('headlineWithFleetDiffers') or h      # the ceiling is over every unit, the ones the fleet disagrees on included (A11-621)
    pressed_units = (rates.get('pressedOpen') or NO_PRESSED_OPEN)      # the lists a press set aside (A11-620) are units of the previous round's figure too
    unfinished_units = (rates.get('unfinishedSweeps') or NO_UNFINISHED_SWEEPS)      # so are the lists the fleet's sweep did not finish (A11-712)
    failed_units = (rates.get('failedProbes') or NO_FAILED_PROBES)      # and the channels a probe of ours failed on (A11-1122)
    out(f"  {name}: {h['agreed']} of {h['units']} units = {rate((h['agreed'], h['units']))} on {rates['pages']} pages; the fleet agrees with itself on {c['agreed']} of {c['units']} = {rate((c['agreed'], c['units']))}"
        f" (the ceiling: agreement above it cannot be told from the oracle's noise)" + ('' if c['units'] == every_unit['units'] else f"; NOTE the ceiling is over {c['units']} units and the figure over {every_unit['units']}: a page lacks a second fleet capture, or a probe of ours failed in it"))
    other = rates['otherPageState']
    if other['units']: out(f"    not in the figure: {other['units']} units of {other['pages']} pages in another page state (a cookie banner open on one side only, disclosures the fleet's sweep left open, or a load that did not end); the ones that differ are the `page state` misses")
    pressed, with_pressed = rates.get('pressedOpen'), rates.get('headlineWithPressedOpen')
    if pressed and pressed['units']:      # of the units just named: the lists a press set aside on pages that stay compared (A11-620)
        out(f"      of them {pressed['units']} units of {pressed['pages']} pages are lists the fleet's probe pressed a control open before it read (the pages stay compared); "
            f"with them counted: {with_pressed['agreed']} of {with_pressed['units']} = {rate((with_pressed['agreed'], with_pressed['units']))}")
    unfinished, with_unfinished = rates.get('unfinishedSweeps'), rates.get('headlineWithUnfinishedSweeps')
    if unfinished and unfinished['units']:      # the lists the fleet's sweep gave up on (A11-712), on pages that stay compared
        out(f"    not in the figure: {unfinished['units']} units of {unfinished['pages']} pages are lists the fleet's sweep did not finish (`unfinished-sweep`, ended on `cap` or `deadline`; the pages stay compared and the units are no miss); "
            f"with them counted: {with_unfinished['agreed']} of {with_unfinished['units']} = {rate((with_unfinished['agreed'], with_unfinished['units']))}")
    if failed_units['units']:
        with_failed = rates['headlineWithFailedProbes']
        out(f"    not in the figure: {failed_units['units']} units of {failed_units['pages']} pages are of channels a probe of ours failed on (`probe-failed`; the pages stay compared and the units are no miss); "
            f"with them counted: {with_failed['agreed']} of {with_failed['units']} = {rate((with_failed['agreed'], with_failed['units']))}")
    left_out = rates.get('leftOutStops') or NO_LEFT_OUT
    if any_left_out(left_out):
        out(f"    not in the figure: {left_out['second-lap']['units']} stops of {left_out['second-lap']['pages']} pages after the walk's first lap, and {left_out['outside-page']['units']} stops of {left_out['outside-page']['pages']} pages "
            f"outside the page (the browser's own UI); they are no miss (`second-lap`, `outside-page`)")
    differs, with_them = rates.get('fleetDiffers'), rates.get('headlineWithFleetDiffers')
    if with_them:
        out(f"    not in the figure: {differs['units']} units of {differs['pages']} pages that the fleet's two captures disagree on (`fleet-differs`, the page's own state and no miss); "
            f"with them counted: {with_them['agreed']} of {with_them['units']} = {rate((with_them['agreed'], with_them['units']))}")
    unread = rates['secondRunUnread']
    if unread['pages']:
        w = unread['headlineWithout']
        out(f"    the second passive run recorded nothing for {len(unread['pages'])} compared pages; the figure leaves them in; with them left out: {w['agreed']} of {w['units']} = {rate((w['agreed'], w['units']))}")
    has_left_out = any_left_out(left_out)
    like_for_like = not previous or previous.get('leftOut', has_left_out) == has_left_out      # a figure made with the rule against one made without it differs by points the rule makes
    if previous and not like_for_like:
        out(f"    NOTE the previous figure {'lists no' if has_left_out else 'lists'} stops left out of it past the walk's first lap or outside the page and this one {'does' if has_left_out else 'lists none'}: "
            f"a figure made with A11-610's rule differs from one made without it by points the rule makes (1.4 to 2.0 on round two's records, the band is {BAND}), so no movement is given")
    elif previous:
        before, now = previous['headline'], (every_unit['agreed'] + pressed_units['agreed'] + unfinished_units['agreed'] + failed_units['agreed'], every_unit['units'] + pressed_units['units'] + unfinished_units['units'] + failed_units['units'])      # like for like: the previous figure counts every unit, so this one does too
        out(f"    against the previous figure ({before[0]} of {before[1]} = {rate(before)}), counting the units the fleet disagrees on in both{' and the lists a press set aside' if pressed_units['units'] else ''}{UNFINISHED_NOTE if unfinished_units['units'] else ''}{FAILED_NOTE if failed_units['units'] else ''}: {points(before, now):+.1f} points, {movement(before, now)}")
    out('    by channel (agreed / units, the fleet against itself beside it):')
    for ch, v in rates['byChannel'].items(): out(f"      {ch:<11} {v['agreed']:>4} / {v['units']:<4} {rate((v['agreed'], v['units'])):>6}   fleet {rate((v['ceiling']['agreed'], v['ceiling']['units'])):>6}")
    out('    by shape (the ten commonest; a flag is a low-confidence shape):')
    for s, v in list(rates['shapes'].items())[:cs.TOP]:
        was = previous and like_for_like and not (differs and differs['units']) and not pressed_units['units'] and not unfinished_units['units'] and not failed_units['units'] and previous['shapes'].get(s)      # the shapes are counted without those units, so there is no like-for-like previous rate where there are some
        move = f"   previous {rate(was)}: {movement(was, (v['agreed'], v['units']))}" if was else ''
        out(f"      {s[:52]:<52} {v['agreed']:>4} / {v['units']:<4} {rate((v['agreed'], v['units'])):>6}   fleet {rate((v['ceiling']['agreed'], v['ceiling']['units'])):>6}{move}{'   LOW CONFIDENCE' if v['lowConfidence'] else ''}")
    flagged = [s for s, v in rates['shapes'].items() if v['lowConfidence']]
    out(f"    low-confidence shapes: {len(flagged)} of {len(rates['shapes'])} (all in rates.json); the commonest:")
    for s in flagged[:LISTED_FLAGS]: out(f"      {s[:52]:<52} {rates['shapes'][s]['agreed']:>4} / {rates['shapes'][s]['units']:<4} {rate((rates['shapes'][s]['agreed'], rates['shapes'][s]['units'])):>6}")
    out('    every miss has one cause: ' + (', '.join(f'{k} {v}' for k, v in rates['causes'].items()) or 'no misses'))
    out('    causes by shape (the ten commonest):')
    for s, v in list(rates['shapes'].items())[:cs.TOP]:
        if v['misses']: out(f"      {s[:52]:<52} " + ', '.join(f'{k} {n}' for k, n in v['misses'].items()))
    return '\n'.join(lines)


WITH_FLEET_DIFFERS = re.compile(r'^with the \d+ units .*?: (\d+) of (\d+) units agreed', re.M)


def figure_with_fleet_differs(text):
    """(agreed, units) of the figure with the units the fleet's two captures disagree on counted too, from an agreement.txt made under A11-621's rule; None for one made before it, whose `all channels` line is that figure."""
    found = WITH_FLEET_DIFFERS.findall(text)
    return (int(found[-1][0]), int(found[-1][1])) if found else None


LEFT_OUT_LINE = re.compile(r"^  stops out of the figure on \S+: (\d+) outside the page .*?, (\d+) after the walk's first lap", re.M)


def has_left_out_stops(text):
    """Whether an agreement.txt was made under A11-610's rule, which prints a line for each page with stops past the first lap or outside the page; one made before it prints none."""
    return any(int(outside) + int(lap) for outside, lap in LEFT_OUT_LINE.findall(text))


def previous_of(root, build, key):
    """The previous round's figure for the reading, as `parse_figure` reads it, or None. Its headline is the figure with every unit counted, which is what a round made before the rule measured, so that the movement
    against it is the prediction's and not the rule's. `leftOut` says whether it lists stops left out past the first lap or outside the page (A11-610), which render_reading reads to refuse a movement across that rule; a figure made under the rule with no such stop reads as made without it, and the movement is withheld, which errs on the side of no claim."""
    path = os.path.join(root, build, key, 'agreement.txt') if root else None
    if not path or not os.path.exists(path): return None
    with open(path) as f: text = f.read()
    agreed, units, shapes = parse_figure(text)
    return {'headline': figure_with_fleet_differs(text) or (agreed, units), 'shapes': shapes, 'leftOut': has_left_out_stops(text)}


def write_reading(out, set_name, build, name, reading, misses, rates):
    """`<out>/<set>/<build>/<source>-<os>/{misses.json,rates.json}` of one reading (`agreement.txt` is copied beside them): (the reading's key in the list, its directory)."""
    key = cb.FIGURE_KEY[name]
    d = os.path.join(out, set_name, build, key)
    os.makedirs(d, exist_ok=True)
    counts = collections.Counter((r['channel'], bool(r['ok'])) for r in reading.main.values())
    with open(os.path.join(d, 'misses.json'), 'w') as f:
        json.dump({'status': reading.status, 'units': {ch: [counts[(ch, True)], counts[(ch, True)] + counts[(ch, False)]] for ch in sorted({c for c, _ in counts})}, 'misses': misses}, f, indent=1, ensure_ascii=False)
    with open(os.path.join(d, 'rates.json'), 'w') as f: json.dump(rates, f, indent=1)
    return key, d


SET_LABEL = {'held-out': 'chosen and frozen before they were read', 'fitted': 'the six the emulator was fitted against: NOT held out'}


def report_set(set_name, set_dir, out, notes, previous):
    """(the text of one page set's tables, {build: {key: rates}}); every reading's figure is written under `out`."""
    builds, second, attributed, aside = attribute_set(set_dir, notes)
    texts, rates_by_build = [f'## {set_name} pages ({SET_LABEL[set_name]})'], {}
    for build in sorted(builds, reverse=True):
        rates_by_build[build] = {}
        texts.append(f'### Chromium {build}')
        for name in (n for n in cs.READINGS if n in builds[build]):
            rates = rates_of(builds[build][name], attributed[build][name], set_name == 'held-out', aside[build][name], fleet_differs_of(set_dir, build, name), pressed_open_of(set_dir, build, name), left_out_stops_of(set_dir, build, name), unfinished_sweeps_of(set_dir, build, name), failed_probes_of(set_dir, build, name), second=second[build][name])
            key, d = write_reading(out, set_name, build, name, builds[build][name], attributed[build][name], rates)
            for source, kept in ((os.path.join(set_dir, build, name, 'agreement.txt'), 'agreement.txt'), (os.path.join(set_dir, build, name + '-second', 'agreement.txt'), SECOND)):
                if os.path.exists(source): shutil.copy(source, os.path.join(d, kept))
            rates_by_build[build][key] = rates
            texts.append(render_reading(key, rates, None if set_name == 'held-out' else previous_of(previous, build, key)))
    return '\n'.join(texts), rates_by_build


def report(work, out, notes=(), previous=None):
    """(the text of round.txt, {set: {build: {key: rates}}})."""
    texts, all_rates = [], {}
    for set_name in (s for s in SETS if os.path.isdir(os.path.join(work, s))):
        text, all_rates[set_name] = report_set(set_name, os.path.join(work, set_name), out, notes, previous)
        texts.append(text)
    return '\n'.join(texts), all_rates


def update_list(path, all_rates, dates, figure=FIGURE):
    entries = {}
    for build, readings in all_rates.get('held-out', {}).items():
        if build not in dates: raise ValueError(f'--dates needs {build}=YYYY-MM-DD')
        entries[build] = {key: list_entry(r, dates[build], figure.format(set='held-out', build=build, key=key)) for key, r in readings.items() if key in cb.LISTED and r['headline']['units']}
    with open(path) as f: listing = json.load(f)
    filled = json.dumps(fill_list(listing, entries), indent=2) + '\n'      # built before the file is opened for writing: a refusal must not leave the list empty
    with open(path, 'w') as f: f.write(filled)


def main(argv):
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='command', required=True)
    r = sub.add_parser('report'); r.add_argument('--work', required=True); r.add_argument('--out', required=True); r.add_argument('--notes'); r.add_argument('--previous', help="the previous round's figures (middleware/results/playwright-versions)")
    r.add_argument('--list'); r.add_argument('--dates', nargs='*', default=[], metavar='BUILD=DAY'); r.add_argument('--figure', default=FIGURE, help='the directory the list names for a figure, with {set}, {build} and {key}')
    b = sub.add_parser('blocked'); b.add_argument('report')
    a = ap.parse_args(argv)
    if a.command == 'blocked':
        with open(a.report) as f: print(json.dumps(unfinished(json.load(f))))
        return 0
    text, all_rates = report(a.work, a.out, cs.load_notes(a.notes), a.previous)
    print(text)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'round.txt'), 'w') as f: f.write(text + '\n')
    with open(os.path.join(a.out, 'round.json'), 'w') as f: json.dump(all_rates, f, indent=1)
    if a.list: update_list(a.list, all_rates, dict(x.split('=', 1) for x in a.dates), a.figure)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
