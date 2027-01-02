"""A11-645: one row for each unit of a pass, with what the two sides said of it and what the reading knew of the element and the page. What measure.py, round.py and round2_records.py make is read as they left
it, and nothing of the measure is decided again here.

    python3 -I build_units.py <a pass's out folder> <its readings folder> [--proof <split-proof.json>]

writes `<out>/units/units.jsonl`, which units.mjs turns into Parquet. The out folder is dev_loop.sh's (`scored/<round>`, `work/<round>`, readings under `<readings>/<build>`) or the production exam's home
(`score/<side>/{round,work}`, readings under `<readings>/<side>/<build>`). The rows hold what was said of third parties' pages: they stay on this host (ADR 0047)."""
import argparse, collections, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import measure                       # noqa: E402
import round2_records as records     # noqa: E402
import unexplained_split as split    # noqa: E402

COMPARED = ('fleet-vs-passive', 'page-state', 'fleet-differs', 'unfinished-sweep', 'probe-failed')      # the kinds of a unit that was set beside a prediction
LEFT_OUT = ('second-lap', 'outside-page', 'not-reached', 'over-memory', 'contradicts-itself')
FROZEN_HOST = 'http://capture-host:'
PAGE_DRIFT_DIALOG = 'page drift: dialog'
ONE_SIDED = ('fleet only', 'foresay only')
NEVER = float('inf')
RUN_TIMES = ('startedAt', 'finishedAt')      # what tells one run from another: its `times.json` has them, and the score copies them into passive-runs.json. A replay keeps its recording's, so `places_of` alone tells two replays apart
KEYS = {'title': 'load', 'stops': 'Tab', 'field': 'click', 'headings': 'h', 'landmarks': 'd', 'formFields': 'f', 'graphics': 'g', 'links': 'k', 'lists': 'l', 'frames': 'm'}      # `typed`: the digit itself
OFF_SCREEN = ', off screen'
SAID_BESIDE = ('visited', 'clickable', 'off screen', 'focused', 'selected', 'expanded', 'collapsed', 'checked', 'not checked', 'pressed', 'not pressed')      # of a control, and no part of which one it is

with open(os.path.join(HERE, 'columns.json'), encoding='utf-8') as _columns: COLUMNS = tuple(json.load(_columns))

DialogSpans = collections.namedtuple('DialogSpans', 'paired fleet_only foresay_only')      # the fleet's spans over its stops (A11-742): the dialogs both sides recorded, and those of one side alone
Scored = collections.namedtuple('Scored', 'round scored work readings')      # one round's folders: what was scored, what was measured, and where its readings may be


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def scorings(out, readings):
    """The rounds the out folder holds scores of."""
    found = []
    for scored in sorted(glob.glob(os.path.join(out, 'scored', '*'))):
        name = os.path.basename(scored); linux = os.path.join(out, 'linux-readings.txt')
        beside = [open(linux, encoding='utf-8').read().strip()] if os.path.exists(linux) else []      # macOS readings are scored into the out folder of a Linux pass
        found.append(Scored(name, scored, os.path.join(out, 'work', name), [readings, *beside]))
    for scored in sorted(glob.glob(os.path.join(out, 'score', '*', 'round'))):
        side = os.path.basename(os.path.dirname(scored))
        if not os.path.isdir(os.path.join(scored, 'held-out')):      # a side nobody read: an exam scored before A11-850 has its round folder all the same
            print(f'left out: {side} (not scored)', file=sys.stderr)
            continue
        found.append(Scored(side, scored, os.path.join(os.path.dirname(scored), 'work'), [os.path.join(readings, side)]))
    if not found: raise FileNotFoundError(2, 'no scored round', os.path.join(out, 'scored'))
    return found


def report_of(scoring, build, reading):
    """The Playwright report of one reading: in the folder whose `times.json`, where it has one, names that reading."""
    for folder in scoring.readings:
        path = os.path.join(folder, build, 'report.json'); times = os.path.join(folder, build, 'times.json')
        if os.path.exists(path) and (not os.path.exists(times) or load(times).get('reading') == reading): return path
    raise FileNotFoundError(2, f'no {reading} report of {build}', os.path.join(scoring.readings[0], build, 'report.json'))


def refuse_replaced(scored_run, path, which):
    """Stops the build where the report at `path` is of another run than the one that was scored: none of its units is then one the score knows. A run or a `times.json` without both times says nothing of which it is, and is left to `places_of`."""
    times = os.path.join(os.path.dirname(path), 'times.json')
    there = load(times) if os.path.exists(times) else {}
    if any(name not in run for run in (scored_run, there) for name in RUN_TIMES): return
    if all(scored_run[name] == there[name] for name in RUN_TIMES): return
    scored, found = (' to '.join(run[name] for name in RUN_TIMES) for run in (scored_run, there))
    sys.exit(f'build_units.py: the readings were replaced after the score: {which}: the score was made from the reading of {scored}, and the one in {os.path.dirname(path)} is of {found}')


# ---- what stands against a unit

def predicted_lists(prediction):
    """({channel: the predicted list}, {channel: the speech record of each place in it}) for `stops`, `field` and `typed`. Which record is which unit is measure.passive_channels' to say: it is asked over records
    whose words are their own places."""
    if prediction is None: return {}, {}
    speech = prediction['predictedSpeech']
    lists = measure.passive_channels(prediction)[0]
    numbered = {**prediction, 'predictedSpeech': [{**record, 'text': n, 'repeatFocus': n} for n, record in enumerate(speech)]}
    places = measure.passive_channels(numbered)[0]
    lists['title'] = [measure.norm(title) for title in lists['title']]
    return lists, {channel: [speech[n] for n in places[channel]] for channel in ('stops', 'field', 'typed')}


def scored_lists(lists, prediction, rows):
    """The predicted lists as these rows were scored: a list the rows call `planned` was compared with the walk made under the fleet's step plan (measure.followed_lists, A11-805), not with the whole list. So was one they call `moved` (measure.moved_walks, A11-909)."""
    walked_for = {row['channel'] for row in rows if row.get('planned') or row.get('moved')}
    if not walked_for: return lists
    walked = measure.chosen_sweep(prediction)['planned']['lists']
    return {**lists, **{channel: walked[channel] for channel in walked_for}}


def standing(oracle, predicted):
    """{place in `oracle`: the place in `predicted` that stands against it}, by measure.alignment: the equal pairs, and inside each gap the n-th unmatched place against the n-th."""
    pairs, gaps = measure.alignment(oracle, predicted)
    places = dict(pairs)
    for i1, i2, j1, j2 in gaps: places.update({i1 + k: j1 + k for k in range(min(i2 - i1, j2 - j1))})
    return places


def stop_places(oracle, predicted):
    """{place in `oracle`: the place in `predicted`} for the stops measure.compare scores apart from `standing` (A11-755): a moved stop (an `order` unit) stands against the predicted stop it moved to, and a stop that
    stands where it stood stands there, though the matching left it out."""
    in_matching = {i for i, _ in measure.alignment(oracle, predicted)[0]}
    places = {}
    for i, (state, j) in enumerate(measure.stop_order(oracle, predicted)):
        if state == measure.ORDER: places[i] = j
        elif state == measure.AGREED and i not in in_matching: places[i] = i
    return places


def scored_places(channel, compared, predicted):
    """{position in `compared`: place in `predicted`}: `standing`, with a stop's own place where the unit was scored against it (`stop_places`). The stops were compared with the walk's first lap (measure.predicted_lap,
    A11-965), and their places are told in the whole walk."""
    oracle = [row['expected'] for row in compared]
    if channel != 'stops': return standing(oracle, predicted)
    lap = measure.predicted_lap(predicted, oracle)
    words = [phrase for _, phrase in lap]
    placed = standing(oracle, words)
    for position, place in stop_places(oracle, words).items():
        if compared[position]['predicted'] == words[place]: placed[position] = place
    return {position: lap[place][0] for position, place in placed.items()}


def places_of(rows, lists):
    """{(channel, i): place in the predicted list} for the compared units of one page. Words at that place other than the ones the unit was scored with stop the build: the score was made with another measure, or from another report."""
    by_channel = collections.defaultdict(list)
    for row in rows:
        if row['kind'] in COMPARED: by_channel[row['channel']].append(row)
    found = {}
    for channel, compared in by_channel.items():
        compared.sort(key=lambda row: row['i'])
        predicted = lists.get(channel, [])
        for position, place in scored_places(channel, compared, predicted).items():
            row = compared[position]
            if row['predicted'] != predicted[place]: sys.exit(f"build_units.py: the report is not the one that was scored: {row['address']} {channel} {row['i']} was scored with other words: the score was made with another measure, or from another report; score the pass again")
            found[(channel, row['i'])] = place
    return found


# ---- the columns

def geometry_columns(record):
    """The columns of the trees a focus record names (`focusGeometry`, runtime/predictor/off_screen.py `focus_geometry`); none for a reading made before it."""
    found = (record or {}).get('focusGeometry')
    if not found: return {}
    reading = found.get('reading')
    out = {'stays_off_screen': found.get('staysOffScreen'), 'answered_by': found.get('answeredBy'), 'reading_ended': (reading or {}).get('ended'), 'reading_waited_ms': (reading or {}).get('waitedMs')}
    viewports = {}
    for side in ('before', 'after'):
        tree = found.get(side)
        if not tree: continue
        location, viewport = tree.get('location') or {}, tree.get('viewport') or {}
        viewports[side] = viewport
        out.update({f'{side}_{name}': location.get(name) for name in ('left', 'top', 'width', 'height')})
        out.update({f'{side}_offscreen': tree.get('offscreen'), f'{side}_clipped_by': tree.get('clippedBy'), f'{side}_clipped_shut': tree.get('clippedShut'),
                    f'{side}_scroll_x': viewport.get('pageX'), f'{side}_scroll_y': viewport.get('pageY')})
    before, after = viewports.get('before', {}), viewports.get('after', {})
    out.update(viewport_width=before.get('clientWidth'), viewport_height=before.get('clientHeight'))
    for column, key in (('scroll_dx', 'pageX'), ('scroll_dy', 'pageY')):
        if before.get(key) is not None and after.get(key) is not None: out[column] = after[key] - before[key]
    return out


def without_fragment(url): return (url or '').split('#')[0]


def banner_state(status):
    """What the measure said of the two sides' consent banners on a page: one word where they agree."""
    states = status.get('bannerState') or {}
    fleet, passive = (((states.get(side) or [None])[0] or {}).get('state') for side in ('fleet', 'passive'))
    return fleet if fleet == passive else f'fleet {fleet} / foresay {passive}'


def page_columns(address, prediction, status, frozen_bind):
    """The columns that are the same on every unit of a page."""
    facts = (prediction or {}).get('pageFacts') or []
    at_address = [f for f in facts if without_fragment(f.get('url')) == without_fragment(address)]
    fact = (at_address or facts or [{}])[-1]      # the last document: what stood at the address first may have been a check on the way to it
    frozen = address.startswith(FROZEN_HOST)
    return {'address': address, 'port': int(split.port_of(address)) if frozen else None,
            'scroll_behavior': fact.get('scrollBehavior'), 'scroll_behavior_html': fact.get('scrollBehaviorHtml'), 'scroll_behavior_body': fact.get('scrollBehaviorBody'),
            'reduced_motion_no_preference': fact.get('reducedMotionNoPreference'), 'page_viewport_width': fact.get('viewportWidth'), 'page_viewport_height': fact.get('viewportHeight'),
            'consent_vendor': fact.get('consentVendor'), 'banner_state': banner_state(status),
            'frozen_url': address.replace('//capture-host:', f'//{frozen_bind}:') if frozen and frozen_bind else None}


def key_of(row): return row['expected'] if row['channel'] == 'typed' else KEYS[row['channel']]


def says_off_screen(text): return None if text is None else OFF_SCREEN in text


def control_of(phrase):
    """Which control a phrase is of: its name; where it has none that can be read off it (a role said first, a landmark), all of it. The states come off first: one said before the role would be read as part of the name."""
    kept = ', '.join(part for part in phrase.split(', ') if part not in SAID_BESIDE)
    return split.name_of(kept) or kept


# ---- the modal dialogs of the two sides (A11-742)

def spans_of(events):
    """The modal dialogs of one side's `DialogEvent`s, as `{key: (role, name), start, end}` in the order they opened. A span runs over the Tab presses from `start` (the step it opened at: stops from that place on are inside it)
    to `end` (the step it closed at: the stops from there on are not). A dialog never closed runs to the end of the walk. A step of `null` is outside the walk: an open with one covers no stop, unless the dialog was there at the
    start (`load`), and a close with one is after the walk. A dialog that is not modal does not hold Tab and is no span."""
    spans = []
    for e in events:
        if not isinstance(e, dict) or e.get('role') is None or e.get('event') not in ('dialogOpened', 'dialogClosed'): continue
        key = (e['role'], e.get('name'))
        if e['event'] == 'dialogClosed':      # a close is matched by what it names, whatever its own `modal` says
            for span in spans:
                if span['key'] == key and not span['closed']:
                    span['end'] = e.get('step') if e.get('step') is not None else NEVER; span['closed'] = True
                    break
        elif e.get('modal'):
            start = e.get('step') if e.get('step') is not None else (0 if e.get('trigger') == 'load' else NEVER)
            spans.append({'key': key, 'start': start, 'end': NEVER, 'closed': False})
    return sorted(spans, key=lambda span: span['start'])      # the n-th by the step it opened at


def foresay_events(prediction):
    """The page's `DialogEvent`s as the reading's report says them (`dialogs` of the report: `opened` or `closed`, and `scope` `page` for the shared shape; foresay-playwright/src/format.ts `dialogMarksIn`)."""
    marks = [m for m in (prediction or {}).get('dialogs') or [] if m.get('scope') == 'page']
    return [{**m, 'event': 'dialogOpened' if m['event'] == 'opened' else 'dialogClosed'} for m in marks]


def dialog_spans(capture, prediction):
    """`(paired, fleet_only, foresay_only)`, each a list of the fleet's spans over its stops, or None where the capture says nothing of dialogs, or Foresay made no reading of the page (a capture before protocol 34 has no `dialogEvents`, and `null` is a watch that could
    not be read: neither shows that the fleet had none). Two modal dialogs pair when their role and name are equal (`None` with `None`), the n-th of one side with the n-th of the other by the step they opened at: a timer meets
    the two walks at a different press, so the steps are not asked to be equal. A paired dialog is the fleet's span. One that is on one side only is that side's, and a Foresay-only one stands over the fleet's stops by its own steps."""
    events = (capture or {}).get('dialogEvents')
    if not isinstance(events, list) or prediction is None: return None      # no reading of the page is no reading that saw no dialog
    fleet, foresay = spans_of(events), spans_of(foresay_events(prediction))
    paired, fleet_only, foresay_only = [], [], []
    for key in dict.fromkeys(span['key'] for span in fleet + foresay):
        ours, theirs = [s for s in fleet if s['key'] == key], [s for s in foresay if s['key'] == key]
        paired += ours[:len(theirs)]
        fleet_only += ours[len(theirs):]; foresay_only += theirs[len(ours):]
    return DialogSpans(paired, fleet_only, foresay_only)


def dialog_of(spans, i):
    """`both`, `fleet only`, `foresay only` or None for the fleet's stop `i`: the stop of press `i + 1` is inside a span that opened at step `start` (after press `start`) and closed at step `end` when `start <= i < end`.
    A dialog on one side only decides it over one that both had."""
    if spans is None: return None
    def inside(found): return any(s['start'] <= i < s['end'] for s in found)
    if inside(spans.fleet_only): return 'fleet only'
    if inside(spans.foresay_only): return 'foresay only'
    return 'both' if inside(spans.paired) else None


# ---- whose a unit is (README.md): each rule in order, the first that holds

class Page:
    """What the rules of `whose` read of one page: the fleet's first capture and the predicted Tab walk."""
    def __init__(self, capture, said, rows, shown, places, prediction=None):
        self.capture, self.said, self.shown = capture, said, shown
        self.dialogs = dialog_spans(capture, prediction)
        self.tabs = len(split.interaction(capture).get('focusOrder') or [])
        self.dialog = split.under_a_dialog(said, capture)
        lap = sorted((row for row in rows if row['channel'] == 'stops' and row['kind'] in COMPARED), key=lambda row: row['i'])
        run = next((n for n, row in enumerate(lap) if row['kind'] != 'fleet-vs-passive' or row['ok']), len(lap))
        began_elsewhere = bool(lap) and lap[0]['expected'] in said[1:]
        self.walk_start = {row['i'] for row in lap[:run]} if began_elsewhere else set()      # the unbroken misses at the start of the fleet's lap, whose first stop the prediction meets later
        self.browser = self.ring_stops(lap, places)

    def ring_stops(self, lap, places):
        """The stops of the fleet's lap that its browser takes and the test's Chromium never focuses: a ring stop (the same words come at least twice in the lap) whose every occurrence the prediction did not say, between two agreed
        stops that stand next to each other in its walk, at a control that is none of its stops."""
        by_place = {row['i']: row for row in lap}
        walked = set(map(control_of, self.said))
        def agreed(i): return i in by_place and by_place[i]['kind'] == 'fleet-vs-passive' and by_place[i]['ok'] and places.get(('stops', i)) is not None
        def skipped(row):
            i = row['i']
            return (row['kind'] == 'fleet-vs-passive' and not row['ok'] and places.get(('stops', i)) is None and agreed(i - 1) and agreed(i + 1)
                    and places[('stops', i + 1)] == places[('stops', i - 1)] + 1 and control_of(row['expected']) not in walked)
        ring = collections.defaultdict(list)
        for row in lap: ring[row['expected']].append(row)
        return {row['i'] for same in ring.values() if len(same) >= 2 and all(skipped(row) for row in same) for row in same}

    def whose(self, unit, miss):
        why = split.why(unit['fleet_text_1'], self.said, self.dialog, self.shown) if unit['verdict'] == 'miss' else None
        if unit['verdict'] == 'page-state' or (miss or {}).get('cause') == 'page state' or why in (split.HAD_OPEN, split.BEHIND): return 'page state'
        if unit['dialog'] in ONE_SIDED and unit['verdict'] == 'miss': return PAGE_DRIFT_DIALOG
        if why == split.UNKNOWN: return 'unknown'
        if unit['channel'] == 'stops' and ((unit['foresay_index'] is not None and unit['foresay_index'] >= self.tabs) or unit['i'] in self.walk_start): return 'walk start'
        if unit['channel'] == 'stops' and unit['i'] in self.browser: return 'browser'
        return 'foresay' if unit['verdict'] == 'miss' else None

    def dialog_side(self, unit):
        """Which side saw the modal dialog the fleet's stop stands in (`dialog_of`); only a stop of the fleet's lap that was compared with a prediction."""
        return dialog_of(self.dialogs, unit['stop_index']) if unit['channel'] == 'stops' and unit['verdict'] in ('agree', 'miss') else None


# ---- the rows

def unit_row(row, second, place, moves):
    """What the two sides said of one unit, and what the reading knew of the element at its focus move."""
    channel = row['channel']
    foresay = row['predicted']
    unit = {'channel': channel, 'i': row['i'], 'stop_index': row['i'] if channel == 'stops' else None, 'foresay_index': place, 'key': key_of(row),
            'fleet_text_1': row['expected'], 'fleet_text_2': second['predicted'] if second else None, 'fleet_agrees': second['ok'] if second else None,
            'foresay_text': foresay, 'same_control': None if foresay is None else control_of(row['expected']) == control_of(foresay),
            'verdict': ('agree' if row['ok'] else 'miss') if row['kind'] == 'fleet-vs-passive' else row['kind'],
            'in_figure': row['kind'] == 'fleet-vs-passive', 'stable': row['stable'], 'cause': row['class'], 'class': row['class'],
            'foresay_says_off_screen': says_off_screen(foresay), 'fleet_says_off_screen': says_off_screen(row['expected'])}
    if channel in ('stops', 'field') and place is not None: unit.update(geometry_columns(moves[channel][place]))
    return unit


class Reading:
    """One listed reading of one build in one round: its measured rows, its misses and its report."""
    def __init__(self, scoring, build, reading, of_round):
        folder = os.path.join(build, reading)
        self.agreement = load(os.path.join(scoring.work, 'held-out', folder, 'agreement.json'))
        self.figure = load(os.path.join(scoring.scored, 'held-out', folder, 'misses.json'))
        self.run = of_round['runs'][(reading, build)]
        report = report_of(scoring, build, reading)
        refuse_replaced(self.run, report, f'{scoring.round}, {reading}, {build}')
        self.predictions = measure.passive_predictions(load(report))
        self.misses = {(m['address'], m['channel'], m['i']): m for m in self.figure['misses']}
        self.walks, self.captures, self.bind, self.proof = of_round['walks'], of_round['captures'], of_round['bind'], of_round['proof']

    def class_of(self, miss):
        """The group round2_records counts this miss in."""
        missed = {m['i'] for m in self.figure['misses'] if m['channel'] == 'stops' and m['address'] == miss['address']}
        return records.group_of(miss, self.run, self.walks.get(miss['address'], []), missed, self.figure['status'].get(miss['address'], {}))

    def page_rows(self, address, rows):
        """The units of one page."""
        rows = [row for row in rows if row['kind'] in COMPARED + LEFT_OUT or row['kind'] == 'fleet-vs-fleet']
        second = {(row['channel'], row['i']): row for row in rows if row['kind'] == 'fleet-vs-fleet'}
        own = [row for row in rows if row['kind'] != 'fleet-vs-fleet']
        prediction = self.predictions.get(address)
        lists, moves = predicted_lists(prediction)
        lists = scored_lists(lists, prediction, own)
        places = places_of(own, lists)
        port = split.port_of(address) if address.startswith(FROZEN_HOST) else None
        page = Page(self.captures.get(address, {}), lists.get('stops', []), own, set(self.proof.get(port, [])), places, prediction)
        columns = page_columns(address, prediction, self.figure['status'].get(address, {}), self.bind)
        for row in own:
            unit = unit_row(row, second.get((row['channel'], row['i'])), places.get((row['channel'], row['i'])), moves)
            miss = self.misses.get((address, row['channel'], row['i']))
            if miss: unit['class'] = self.class_of(miss)
            unit['dialog'] = page.dialog_side(unit)
            unit['whose'] = page.whose(unit, miss)
            yield {**columns, **unit}

    def rows(self):
        by_page = collections.defaultdict(list)
        for row in self.agreement['rows']: by_page[row['address']].append(row)
        for address, rows in by_page.items(): yield from self.page_rows(address, rows)


def rows_of_round(scoring, bind, proof):
    """The rows of every listed reading of one scored round."""
    held = os.path.join(scoring.scored, 'held-out')
    found = [(build, reading) for build in sorted(os.listdir(held), reverse=True) for reading in records.LISTED if os.path.exists(os.path.join(held, build, reading, 'misses.json'))]
    of_round = {'runs': {(e['reading'], e['chromium']): e for e in load(os.path.join(scoring.scored, records.RUNS)).values() if e['run'] == 1},
              'walks': records.fleet_walks(scoring.scored), 'captures': split.captures(scoring.scored), 'bind': bind, 'proof': proof}
    for build, reading in found:
        for row in Reading(scoring, build, reading, of_round).rows():
            yield {'round': scoring.round, 'build': build, 'reading': reading, **row}


def frozen_bind():
    """The address frozen_pages.sh's server binds, or None where this host holds no saved pages."""
    home = os.environ.get('FROZEN_HOME') or os.path.expanduser('~/.local/share/a11ign/frozen-pages')
    path = os.path.join(home, 'serve.json')
    return load(path).get('bind') if os.path.exists(path) else None


def build(out, readings, proof=None):
    """Every row of the pass, each with every column of columns.json."""
    bind, shown = frozen_bind(), load(proof) if proof else {}
    rows = []
    for scoring in scorings(out, readings):
        for row in rows_of_round(scoring, bind, shown):
            unknown = set(row) - set(COLUMNS)
            if unknown: sys.exit(f'build_units.py: columns.json does not name {sorted(unknown)}')
            rows.append({**dict.fromkeys(COLUMNS), **row, 'out': out})
    return rows


def remove_earlier(folder):
    """What an earlier build left: a table that could not be made again must not be read as this one."""
    for path in [*glob.glob(os.path.join(folder, 'units.*')), *glob.glob(os.path.join(folder, 'view-*.html'))]: os.remove(path)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('out'); parser.add_argument('readings'); parser.add_argument('--proof', help="unexplained_split.sh's split-proof.json, for the rule of `whose` that needs a browser")
    a = parser.parse_args(argv)
    out = os.path.abspath(a.out); folder = os.path.join(out, 'units')
    os.makedirs(folder, exist_ok=True); remove_earlier(folder)
    try: rows = build(out, os.path.abspath(a.readings), a.proof)
    except FileNotFoundError as e: sys.exit(f'build_units.py: cannot read {e.filename}: {e.strerror}')
    with open(os.path.join(folder, 'units.jsonl'), 'w', encoding='utf-8') as f: f.writelines(json.dumps(row, ensure_ascii=False) + '\n' for row in rows)
    print(f'{len(rows)} units; whose: ' + ', '.join(f'{name or "none"} {n}' for name, n in collections.Counter(row['whose'] for row in rows).most_common()))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
