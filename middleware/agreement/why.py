"""A11-1137: why Foresay said what it said of one unit of a pass. It replays that unit's page from the pass's recording with the history on (`AE_HISTORY`, results/dev-loop/history.md) and prints the history of the phrase
that stands against the unit.

    python3 why.py <out dir> <port> <channel> <i> [--build <build>] [--json]

<out dir> is a pass or a replay whose table of units is built (units/README.md) and whose readings were recorded (`dev_loop.sh --record`). The unit is named as `miss-groups.md` names it. The replay is by this working
tree, with the pass's bundle; where its words are not those in the table, that is said. A unit Foresay did not say has no phrase: what was dropped or lost near its place is printed, and no cause is guessed.

What is printed holds the page's words: it goes to the terminal, and no file is written that outlives the command (ADR 0047)."""
import argparse, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'units'))
sys.path.append(os.path.join(HERE, '..', 'runtime'))      # for the history's reader alone: the replay runs in its own process
import build_units                 # noqa: E402
import bundle_store                # noqa: E402
import compare_replays as cr       # noqa: E402
import measure                     # noqa: E402
import reading_turn                # noqa: E402
import replay_pass as rp           # noqa: E402
from predictor.history import read as read_history      # noqa: E402
from predictor.nvda import as_logged, phrase             # noqa: E402  (after `measure`: it puts q3/, which has a measure.py of its own, on the path)

WALKS = {'headings': 'heading', 'landmarks': 'landmark', 'formFields': 'formField', 'graphics': 'graphic', 'links': 'link', 'lists': 'list', 'frames': 'frame'}      # the walk of a sweep that makes each list (q3/sweep.py)
OTHER_ANSWER = 'this tree answers differently from the pass: the words replayed are not the words in the table'
NOT_SAID = 'Foresay said nothing that stands against this unit'
NOTHING_FOUND = 'nothing was dropped or lost near its place'
UNBOUNDED = 'no unit near it was said, so its place is not known: these are all that the page dropped or lost'


class Refused(Exception):
    """What was asked cannot be done: the message says why."""


# ---- the unit

def page_rows(out_dir, port):
    """The table's rows of the page on `port`, of the Linux reading."""
    path = os.path.join(out_dir, 'units', 'units.jsonl')
    try:
        with open(path, encoding='utf-8') as f: return [row for row in map(json.loads, f) if row['reading'] == 'devtools-linux' and row['port'] == port]
    except (OSError, ValueError, KeyError) as e: raise Refused(f'the table of units cannot be read ({path}): {e!r}') from None


def version(row): return [int(n) for n in row['build'].split('.')]


def unit_of(out_dir, port, channel, i, build=None):
    """(the unit's row, the rows of its channel on its page in its round and build): of the Linux reading; the newest build that missed it, else the newest that has it."""
    rows = [row for row in page_rows(out_dir, port) if row['channel'] == channel]
    found = [row for row in rows if row['i'] == i and build in (None, row['build'])]
    if not found: raise Refused(f"the table holds no unit {port} {channel} {i}" + (f' on build {build}' if build else ''))
    unit = max(found, key=lambda row: (row['verdict'] == 'miss', version(row)))
    return unit, [row for row in rows if (row['build'], row['round']) == (unit['build'], unit['round'])]


def readings_of(out_dir):
    """The readings folder of the pass, which holds its recordings: a replay's pass.json names them as `recordings`."""
    try:
        with open(os.path.join(out_dir, 'pass.json'), encoding='utf-8') as f: told = json.load(f)
        readings = told.get('recordings') or told['readings']
    except (OSError, ValueError, KeyError) as e: raise Refused(f'{out_dir} has no pass.json that names its readings: {e!r}') from None
    if not os.path.exists(os.path.join(readings, rp.RECORDINGS)): raise Refused(f'the readings of this pass were not recorded ({readings}): read it with dev_loop.sh --record')
    return readings


# ---- the replay

def recording_of(readings, build, port):
    """(batch folder, worker, recording) of the last test of the page on `port`: the one whose prediction the measure read."""
    index = rp.read_index(readings)
    if build not in index['builds']: raise Refused(f'the pass recorded no build {build}')
    batches = rp.chosen_recordings(readings, {**index, 'builds': {build: index['builds'][build]}}, {port})[build]
    batch = sorted(batches)[-1]
    worker = max(batches[batch])
    return batch, worker, batches[batch][worker]


def cut_of(recording, port, work):
    """The rows of the page on `port` alone, as a recording (page_rows.py)."""
    store = os.path.join(work, 'cuts'); os.makedirs(store)
    pages = cr.cut_recording(store, cr.Recording(None, None, None, None, recording, ()), 'recording', store, lambda page: port in page.ports)
    held = [page for page in pages if port in page.ports]
    if not held: raise Refused(f'the recording holds no whole page on port {port}: {recording}')
    return cr.cut_path(store, held[-1].digest)


def plans_source(out_dir, readings):
    """The step plans the pass walked under: a replay's were made again (replay_pass.sh), else those kept with the recordings."""
    made = os.path.join(out_dir, 'replay-work', rp.SWEEP_PLANS)
    return made if os.path.exists(made) else os.path.join(readings, rp.SWEEP_PLANS)


def replay_with_history(bundle, readings, recording, port, work, step_plans):
    """(the replay's output file, the history it wrote) of one page's rows, under the pass's step plans, with this working tree."""
    out = os.path.join(work, 'replay.json'); history = os.path.join(work, 'history')
    plans, _ = cr.plans_of(step_plans, {port}, work)
    env = cr.environment(cr.Recording(None, readings, None, None, recording, ()), plans, bundle)
    command = [os.path.join(bundle, 'python', 'bin', 'python3'), '-I', os.path.join(HERE, '..', 'runtime', 'replay.py'), cut_of(recording, port, work), '--out', out]
    done = subprocess.run(command, capture_output=True, text=True, errors='replace', env={**env, 'AE_HISTORY': history})
    if done.returncode: raise Refused(f'the replay exited {done.returncode}, {cr.exception_of(done.stderr)}')
    if not os.path.isdir(history): raise Refused('the replay kept no history: ' + next((line for line in done.stderr.splitlines() if line.startswith('history:')), 'it said nothing of why'))
    return out, read_history(history)


def prediction_of(batch, worker, output, port, work):
    """(the records of the replay, the page's prediction as the measure reads it): the report is made by the package's own code (replay_report.mjs). Each record's `ms`, a measured duration that nothing reads, is
    replaced by its place among the records, which the report keeps as `runtimeMs`: so what a phrase of the report was read from is known."""
    replayed = rp.loop.load(output)
    for n, record in enumerate(replayed['records']): record['ms'] = n
    rp.loop.write_json(output, replayed)
    folder = os.path.join(work, 'batch'); os.makedirs(folder)
    rp.write_replayed_batch(folder, {worker: output})
    rp.rebuild_batch(batch, folder, os.path.join(folder, 'made'))
    predictions = measure.passive_predictions(rp.loop.load(os.path.join(folder, 'made', 'report.json')))
    found = [prediction for address, prediction in predictions.items() if cr.port_of({'url': address}) == port]
    if not found: raise Refused(f'the replay of port {port} made no prediction')
    return replayed['records'], found[0]


def replayed_page(out_dir, readings, unit, work):
    """(records, prediction, history) of the unit's page, replayed."""
    port = unit['port']
    batch, worker, recording = recording_of(readings, unit['build'], port)
    home = os.path.dirname(os.path.dirname(os.path.abspath(readings)))
    with bundle_store.held() as store:
        bundle = store.take(home, unit['build'], rp.bundle_of)[0]
        output, history = replay_with_history(bundle, readings, recording, port, work, plans_source(out_dir, readings))
    return (*prediction_of(batch, worker, output, port, work), history)


# ---- which rows are the unit's

def word_of(part):
    """A part's words as the synthesizer got them, else as NVDA made them."""
    return part['spoken'] if part['spoken'] is not None else part['made']


def words_of(row):
    """The phrase of one row, as a sweep's lists hold it (q3/sweep.py `phrase_of`)."""
    return as_logged(', '.join(map(word_of, row['parts'])))


def said_pieces(utterance):
    """What an utterance says, without its empty strings (rules.md `empty-piece`), so that a record's words and its history row's match however they were written down."""
    return [piece.strip() for piece in f'{utterance} '.split(', ') if piece.strip()]      # the space makes a comma that ends the utterance a separator too


def moves_of(rows):
    """The rows of each action: [[row]], those of one `record` number, in the order made."""
    found = {}
    for row in rows: found.setdefault(row['record'], []).append(row)
    return list(found.values())


def utterances_of(rows):
    """The utterances of the rows of an action that NVDA gave the synthesizer, as a speech record has them."""
    return [pieces for row in rows if row['outcome']['outcome'] != 'dropped' and (pieces := said_pieces(phrase([word_of(part) for part in row['parts']])))]


class Page:
    """One replayed page: which rows of its history stand against a place of the prediction's lists."""
    def __init__(self, records, prediction, history, unit_rows):
        self.records, self.prediction, self.history = records, prediction, history
        lists, self.moves = build_units.predicted_lists(prediction)
        walked_for = {channel for channel in WALKS if self.words_differ(lists, channel, unit_rows)}
        planned = (measure.chosen_sweep(prediction) or {}).get('planned') or {}      # a list the pass compared with the walk under the fleet's step plan (measure.followed_lists)
        self.lists = {**lists, **{channel: planned['lists'][channel] for channel in walked_for if channel in planned.get('lists', {})}}

    @staticmethod
    def words_differ(lists, channel, unit_rows):
        said = lists.get(channel, [])
        return any(row['channel'] == channel and row['foresay_index'] is not None and said[row['foresay_index']:row['foresay_index'] + 1] != [row['foresay_text']] for row in unit_rows)

    def says(self, unit):
        """Whether the replay says at the unit's place what the table says Foresay said there."""
        place, said = unit['foresay_index'], self.lists.get(unit['channel'], [])
        return place is not None and said[place:place + 1] == [unit['foresay_text']]

    def rows(self, channel, place):
        """(the rows of the history, a note or None) for the phrase at `place` of the list `channel`."""
        return self.sweep_rows(channel, place) if channel in WALKS else self.speech_rows(channel, place)

    def speech_rows(self, channel, place):
        record = self.records[self.load_record() if channel == 'title' else self.moves[channel][place]['runtimeMs']]
        at_the_move = self.rows_of_record(record)
        repeated = self.repeated_rows(record, at_the_move) if channel in ('stops', 'field') else []
        note = 'the unit is compared with what NVDA+Tab says (`repeatFocus`); what was said at the move comes first' if repeated else None
        return at_the_move + repeated, note

    def rows_of_record(self, record):
        """The rows of the action a speech record was made by. A row's `record` counts what the predictor made, and the records of a replay hold the runtime's own too (main.py), so the two are matched by what both
        say: the page, the event, its time and the words. Of records that say all of these alike, the n-th is the n-th such action."""
        def alike(r): return (r.get('kind'), r.get('page'), r.get('t'), r.get('cause'), r.get('utterances')) == ('speech', record.get('page'), record.get('t'), record.get('cause'), record.get('utterances'))
        nth = next(n for n, r in enumerate(filter(alike, self.records)) if r is record)
        wanted = [said_pieces(utterance) for utterance in record.get('utterances', [])]
        of_event = [row for row in self.history.get('runtime', []) if (row['page'], row['answers']['t'], row['answers']['event']) == (record.get('page'), record.get('t'), record.get('cause'))]
        found = [rows for rows in moves_of(of_event) if utterances_of(rows) == wanted]
        return found[nth] if nth < len(found) else []

    def repeated_rows(self, record, at_the_move):
        """The rows of what NVDA+Tab said of a move. Where the page took the focus away again (a `focus-left` record), it was asked once more, of no event: those rows are found by their words."""
        asked = [row for row in self.history.get('runtime', []) if row['page'] == record.get('page') and row['answers']['event'] == 'repeatFocus']
        later = next((r for r in self.records if r.get('kind') == 'focus-left' and (r.get('page'), r.get('stopAt')) == (record.get('page'), record.get('t'))), None)
        if later: return [row for row in asked if row['answers']['t'] is None and utterances_of([row]) == [said_pieces(later['repeatFocus'])]][:1]
        return [row for row in asked if row['answers']['t'] == record.get('t') and (not at_the_move or row['record'] == at_the_move[0]['record'])]

    def load_record(self):
        """The record the title is read from, as measure.passive_channels takes it."""
        loads = [s for s in self.prediction['predictedSpeech'] if s['cause'] == 'load']
        return ([s for s in loads if not measure.blank_load(s['utterances'])] or loads)[0]['runtimeMs']

    def sweep_rows(self, channel, place):
        """The rows of the key presses of the list's walk that said its words. A walk is made more than once (a tree without some elements, the fleet's step plan), and no row says which made the list: where the presses that
        say the words are of different elements, each element's first is given."""
        said = as_logged(self.lists[channel][place])
        tree = self.records[measure.chosen_sweep(self.prediction)['runtimeMs']].get('treeAt')
        walk = [row for row in self.history.get('sweeper', []) if row['answers']['event'] == f'sweep:{WALKS[channel]}']
        firsts = [row for row in walk if row['sequence'] == 1 and words_of(row) == said]
        firsts = [row for row in firsts if row['tree'] == tree] or firsts
        of_element = {}
        for row in firsts: of_element.setdefault((row['element'] or {}).get('uid'), row)
        found = [row for first in of_element.values() for row in press_of(walk, first)]
        note = f'{len(of_element)} elements are said with these words by the walk: the list does not say which it holds' if len(of_element) > 1 else None
        return found, note

    def dropped_between(self, channel, before, after):
        """(the rows dropped or lost between the rows of the said units `before` and `after` (their places in the list, or None at an end)), in the file the channel's phrases are in."""
        file = 'sweeper' if channel in WALKS else 'runtime'
        bounds = [self.rows(channel, place)[0] if place is not None else [] for place in (before, after)]
        earlier, later = ([row['n'] for row in rows] for rows in bounds)
        if earlier and later and min(earlier) > max(later): earlier, later = later, earlier      # a walk back lists what is before after what is behind it
        low, high = max(earlier, default=0), min(later, default=float('inf'))
        return [row for row in self.history.get(file, []) if row['outcome']['outcome'] == 'dropped' and low < row['n'] < high
                and (channel not in WALKS or row['answers']['event'] in (f'sweep:{WALKS[channel]}', 'sweep:read'))]


def press_of(walk, first):
    """A key press's rows: `first` and those that follow it in the walk's answer to the same press."""
    rows = [first]
    for row in walk[walk.index(first) + 1:]:
        if row['sequence'] != rows[-1]['sequence'] + 1 or row['record'] != first['record']: break
        rows.append(row)
    return rows


def answer(unit, unit_rows, page):
    """What the command says of a unit: {unit, rows, notes}. `unit_rows` are those of its channel on its page."""
    rows, notes = of_unsaid(unit, unit_rows, page) if unit['foresay_index'] is None else of_said(unit, page)
    return {'unit': unit, 'rows': rows, 'notes': notes}


def of_said(unit, page):
    """(the rows, the notes) of a unit Foresay said something of."""
    if not page.says(unit): return [], [OTHER_ANSWER]
    rows, note = page.rows(unit['channel'], unit['foresay_index'])
    notes = [note] if note else []
    return rows, notes if rows else [*notes, 'no row of the history says these words']


def of_unsaid(unit, unit_rows, page):
    """(what was dropped or lost near its place, the notes) of a unit Foresay said nothing of."""
    said = sorted((row for row in unit_rows if row['foresay_index'] is not None and page.says(row)), key=lambda row: row['i'])
    before = next((row['foresay_index'] for row in reversed(said) if row['i'] < unit['i']), None)
    after = next((row['foresay_index'] for row in said if row['i'] > unit['i']), None)
    rows = page.dropped_between(unit['channel'], before, after)
    unbounded = [UNBOUNDED] if rows and before is None and after is None else []
    other = [OTHER_ANSWER] if any(row['foresay_index'] is not None and not page.says(row) for row in unit_rows) else []
    return rows, [NOT_SAID, *other, *unbounded, *([] if rows else [NOTHING_FOUND])]


# ---- the text

def quoted(value): return json.dumps(value, ensure_ascii=False)


def element_text(element):
    return 'no element' if element is None else f"{element['role']} {element['path']} (uid {element['uid']}, backendId {element['backendId']})"


def value_text(value):
    out = f"      {value['property']} = {quoted(value['value'])}  from {value['from']}"
    if value.get('by'): out += f" ({value['by']}, rule {value['rule'] or 'none'}" + (f"; arrived {quoted(value['arrived'])}" if 'arrived' in value else '') + ')'      # a calculated value arrived as nothing
    if value.get('age') is not None: out += f", age {value['age']} ms"
    if value.get('sinceAge') is not None: out += f", since {value['sinceAge']} ms ago"
    if value.get('before') is not None: out += f", before {quoted(value['before'])}"
    return out


def outcome_text(outcome):
    out = outcome['outcome'] + (' (derived)' if outcome.get('derived') else '')
    by = outcome.get('by')
    if isinstance(by, dict): out += f" by {by['function']} {by['file']}:{by['line']}" + (f", {outcome['msAfter']} ms after its event, if it was still being spoken" if outcome.get('msAfter') is not None else '')
    elif by: out += f': {by}'
    return out


def row_text(row):
    answers = row['answers']; key = answers.get('key')
    lines = [f"{answers['event']} at {answers['t']}" + (f", after the key {key['key']}" if key else '') + f": {outcome_text(row['outcome'])}", f"  element: {element_text(row['element'])}"]
    for part in row['parts']:
        lines.append(f"  {quoted(word_of(part))}  {part['function']} {part['file']}:{part['line']}  of {element_text(part['element'])}" + (f"  asked by {part['askedBy']}" if part['askedBy'] else ''))
    for read in row['read']:
        lines.append(f"  read of {element_text(read['element'])}:")
        lines += [value_text(value) for value in read['values']]
        lines += [f'      NVDA put into words: {quoted(given)}' for given in read['nvda']]
    return '\n'.join(lines)


def text_of(found):
    unit = found['unit']
    head = [f"{unit['port']} {unit['channel']} {unit['i']} on {unit['build']}: {unit['verdict']}", f"  boxes: {quoted(unit['fleet_text_1'])}", f"  Foresay: {quoted(unit['foresay_text'])}", *found['notes']]
    return '\n\n'.join(['\n'.join(head), *map(row_text, found['rows'])])


def why(out_dir, port, channel, i, build=None):
    unit, unit_rows = unit_of(out_dir, port, channel, i, build)
    readings = readings_of(out_dir)
    reading_turn.wait_while_alone('why')      # as every replay does while a full pass or an exam is read (A11-1036)
    with tempfile.TemporaryDirectory(prefix='why-') as work:
        records, prediction, history = replayed_page(out_dir, readings, unit, os.path.realpath(work))
    return answer(unit, unit_rows, Page(records, prediction, history, unit_rows))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('out'); ap.add_argument('port', type=int); ap.add_argument('channel', choices=measure.CHANNELS); ap.add_argument('i', type=int); ap.add_argument('--build'); ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    try: found = why(a.out, a.port, a.channel, a.i, a.build)
    except (Refused, SystemExit, OSError, RuntimeError, ValueError) as e:      # replay_pass.py refuses with SystemExit; a report that cannot be made again raises
        print(f'why.py: {e}', file=sys.stderr)
        return 1
    print(json.dumps(found, ensure_ascii=False, indent=1) if a.json else text_of(found))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
