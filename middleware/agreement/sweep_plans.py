"""A11-805: the walk the fleet made of a page's lists, read from its record, so that Foresay can make the same walk and be compared with it.

Worker 0.23.11 fixes each sweep's length in steps before it starts (the page's step plan, A11-763), and a sweep that takes them all ends `budget`. Such a list is the fleet's walk of part of the page, not the page's list: it is compared with
a walk of Foresay's made under the same plan (middleware/runtime/sweeper.py `planned_sweep`), and measure.py decides by what a record says, not by its date or the worker's version.

    python3 sweep_plans.py pages <pages.json> <records dir> <out.json>      the step plan of each page, by the address the browser opens
    python3 sweep_plans.py counts <before agreement.json> <after agreement.json>      what became of the fleet's units between two scorings of the same readings

Only the walk's CONDITIONS are read from a record: the steps each type was given (`sweepStepPlan.caps`), where a walk that stopped on `budget` went on (`sweep.forward`), whether a walk from the top read the first element (the mark has a `head`, A11-810; its value is not read), and whether it watched for the walk back, with the page's census count of the type (the mark has a `meeting`, A11-804; its value is not read). Never what the walk found: not a phrase, a step count, a count of
rows or a stop phrase. If Foresay's page runs out before the plan does, or its walk lands elsewhere, that is a real miss and stays one.

The file `pages` writes is what AE_SWEEP_PLANS names for the run that reads the pages."""
import argparse, collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))      # q3 last: it has a measure.py of its own
import sweep      # noqa: E402  (q3/sweep.py)

# the structure lists of a record, by the type its sweep and its step plan name
LABELS = {'headings': 'heading', 'landmarks': 'landmark', 'formFields': 'formField', 'graphics': 'graphic', 'links': 'link', 'lists': 'list', 'frames': 'frame'}


def whole(n): return isinstance(n, int) and not isinstance(n, bool) and n >= 0


def diagnostics_of(record): return (((record or {}).get('capture') or {}).get('diagnostics')) or []


def plan_marks(diagnostics):
    """[(index, mark)] of the `sweepStepPlan`s made from a page's census."""
    return [(at, e) for at, e in enumerate(diagnostics) if isinstance(e, dict) and e.get('event') == 'sweepStepPlan' and e.get('fromCensus') is True and isinstance(e.get('caps'), dict)]


def last_attempt(diagnostics):
    """The marks of the last attempt's sweeps: a recovered capture can hold a discarded attempt's before them (A11-865). The worker marks `documentReady` before its sweeps and the plan after them; all the marks where it made no plan."""
    planned = plan_marks(diagnostics)
    end = planned[-1][0] if planned else len(diagnostics)
    began_at = max((at for at, e in enumerate(diagnostics[:end]) if isinstance(e, dict) and e.get('event') == 'documentReady'), default=0)
    return diagnostics[began_at:]


def step_plan(record):
    """`{caps, forward[, head, meet]}` of the walk the fleet made of a page, or None where the record has no plan to say: no capture, no `sweepStepPlan` that was made from the page's census (`fromCensus`), or no caps. `caps` is the steps each type
    was given. `forward` is, for each type whose backward walk ended `budget`, how its sweep went on (`sweep.forward`), whatever that says: a value this model does not walk is for `walks_forward` to refuse, not to hide. `head` is `{type: True}` for each type whose `sweep` mark has a `head`, whatever stop sent it to the top, and the plan has no such key where none has:
    a record made before A11-810 gives the plan it always gave. `meet` is `{type: census count or None}` for each type whose mark has a `meeting`: its walk from the top watched for the walk back (A11-804)."""
    diagnostics = diagnostics_of(record)
    marks = plan_marks(diagnostics)
    if not marks: return None
    _, last_plan = marks[-1]
    caps = {label: cap for label, cap in last_plan['caps'].items() if whole(cap)}
    if not caps: return None
    sweeps = [e for e in last_attempt(diagnostics) if isinstance(e, dict) and e.get('event') == 'sweep' and isinstance(e.get('type'), str)]
    forward = {}
    for e in sweeps:
        if e['type'] in caps and e.get('prevStop') == 'budget' and e['type'] not in forward and e.get('forward') is not None: forward[e['type']] = e['forward']
    head = {e['type']: True for e in sweeps if 'head' in e}
    census = last_plan.get('census') if isinstance(last_plan.get('census'), dict) else {}
    meet = {e['type']: census_of(census, e['type']) for e in sweeps if 'meeting' in e}
    return {'caps': caps, 'forward': forward, **({'head': head} if head else {}), **({'meet': meet} if meet else {})}


def kind_starts(record):
    """`{type: ms}` on the capture's clock: when the walk of each kind of list began, by its `sweep` mark, which is written as it ends and holds the time of each direction. The last attempt's alone (`last_attempt`)."""
    return {e['type']: e['atMs'] - e['prevMs'] - e.get('nextMs', 0) for e in last_attempt(diagnostics_of(record)) if isinstance(e, dict) and e.get('event') == 'sweep' and isinstance(e.get('type'), str) and 'prevMs' in e}


def start_ages(record):
    """`{type: ms}`: the page's age, since its latest load (two_readers/moments.py `loads`), at which each kind's walk began (A11-1230); a kind the record holds no time for, or no load before, is left out."""
    starts = kind_starts(record)
    if not starts: return {}
    from two_readers import moments      # here and not above: it reads measure, which reads this
    loads = moments.loads(record['capture'])
    before = {kind: [load for load in loads if load <= at] for kind, at in starts.items()}
    return {kind: round(at - max(before[kind])) for kind, at in starts.items() if before[kind]}


ANCHORED = ('list', 'frame')      # the kinds the worker begins from the top, with Escape and Control+Home (screenreader-worker `anchorFirst`, sweep.structure_sweep)
ANCHOR_KEYS = ['escape', 'control+home']


def anchor_ages(record):
    """`{type: ms}`: the page's age, since its latest load, at which the box pressed the Escape ahead of each walk of `ANCHORED` (A11-1252): of the last attempt's keys since its `documentReady`, the anchor keys
    that are the last two before that walk began (`kind_starts`). A kind is left out where the record holds no such keys, as guidepup's hold no times at all, or no load before them."""
    starts = kind_starts(record)
    marks = [mark for mark in last_attempt(diagnostics_of(record)) if isinstance(mark, dict)]
    begun = next((mark.get('atMs') for mark in marks if mark.get('event') == 'documentReady'), 0)
    if not starts: return {}
    from two_readers import moments      # here and not above: it reads measure, which reads this
    loads = moments.loads(record['capture'])
    keys = [(at, key.lower()) for at, key, _ in moments.key_records(record['capture']) if at >= begun]
    found = {}
    for kind in (kind for kind in ANCHORED if kind in starts):
        pressed = [press for press in keys if press[0] <= starts[kind]][-len(ANCHOR_KEYS):]
        if [key for _, key in pressed] != ANCHOR_KEYS: continue
        at = pressed[0][0]
        before = [load for load in loads if load <= at]
        if before: found[kind] = round(at - max(before))
    return found


def read_ages(record):
    """`[ms]`: the page's age, since its latest load, at which the box pressed each Down arrow of its read-through, in order (A11-1267): the keys between the last attempt's `documentReady` and its `readThrough` mark.
    [] where the record holds no times for its keys, as guidepup's do not."""
    from two_readers import moments      # here and not above: it reads measure, which reads this
    marks = [mark for mark in last_attempt(diagnostics_of(record)) if isinstance(mark, dict)]
    begun = next((mark.get('atMs') for mark in marks if mark.get('event') == 'documentReady'), None)
    ended = next((mark.get('atMs') for mark in marks if mark.get('event') == 'readThrough'), None)
    if begun is None or ended is None: return []
    loads = moments.loads(record['capture'])
    keys = [at for at, key, _ in moments.key_records(record['capture']) if key.lower() == 'downarrow' and begun <= at <= ended]
    return [round(at - max(load for load in loads if load <= at)) for at in keys if any(load <= at for load in loads)]


def census_of(census, label):
    """The page's count of a type as the worker's walks read it (`censusCountOf`), or None: it has none for form fields."""
    count = census.get(label)
    return count if label != 'formField' and whole(count) else None


def walks_forward(plan, channel, stops):
    """Whether the walk the plan names for this list is one Foresay makes: a list whose backward walk ended `budget` goes on as the record says, and only `fromHere` and `fromTop` are known (a later worker that records another is
    followed once the model knows it, and until then the list is not compared). A list that did not stop on `budget` going back has no forward walk to know."""
    if (stops or {}).get('prev') != 'budget': return True
    return plan['forward'].get(LABELS[channel]) in sweep.PLANNED_FORWARD_WALKS


def plans_for(pages, records_of, environ=os.environ):
    """`{address: plan}` for the pages whose records give a plan, by the address the browser opens (`url`, else `address`): the first record that has one, in pass order. For a run that holds the page's clock
    (`AE_PAGE_CLOCK`), a plan also has the first capture's `starts`, at which the walk begins each kind of list (A11-1230), its `anchors`, at which it presses the anchor keys of a kind that has them (A11-1252), and its `reads`, at which the walk's read-through comes to each line (A11-1267): by the real clock the waits
    would cost minutes. Neither is part of `step_plan`, which measure.py compares."""
    found = {}
    for page in pages['sample']:
        records = records_of(page)
        plans = [plan for plan in map(step_plan, records) if plan]
        if not plans: continue
        is_held = environ.get('AE_PAGE_CLOCK') == '1'
        ages = {'starts': start_ages(records[0]), 'anchors': anchor_ages(records[0]), 'reads': read_ages(records[0])} if is_held else {}
        found[page.get('url') or page['address']] = {**plans[0], **{name: at for name, at in ages.items() if at}}
    return found


# ---- what became of the fleet's units between two scorings of the same readings

IN_FIGURE = 'fleet-vs-passive'
# the kinds of row that are a unit of the fleet's first capture against the first passive run: the figure's own, and the ones kept out of it
UNIT_KINDS = (IN_FIGURE, 'unfinished-sweep', 'probe-failed', 'fleet-differs', 'page-state', 'outside-page', 'second-lap', 'not-reached', 'over-memory', 'contradicts-itself')


def state_of(row):
    """`agreed` or `missed` for a unit in the figure, `left` for one kept out of it, and None where there is no such unit."""
    if row is None: return None
    if row['kind'] != IN_FIGURE: return 'left'
    return 'agreed' if row['ok'] else 'missed'


def units_of(agreement):
    """{(address, channel, i): row} of the fleet's units in one agreement.json."""
    return {(r['address'], r['channel'], r['i']): r for r in agreement['rows'] if r['kind'] in UNIT_KINDS}


MOVES = {('agreed', 'agreed'): 'stayed agreed', ('missed', 'agreed'): 'became agreed', ('missed', 'missed'): 'stayed missed', ('agreed', 'missed'): 'became missed', ('agreed', 'left'): 'left the comparison, was agreed',
         ('missed', 'left'): 'left the comparison, was missed', ('left', 'agreed'): 'joined the comparison, agreed', ('left', 'missed'): 'joined the comparison, missed'}


def moves(before, after):
    """{channel: Counter of what became of each unit} for the units the two scorings share (by page, channel and index in the fleet's list), and the figure of each with every unit that left the comparison counted as missed. A unit
    that is `left` in both is not counted: it was never in the figure."""
    was, now = units_of(before), units_of(after)
    by_channel, pages = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for key in sorted(was.keys() | now.keys(), key=str):
        a, b = state_of(was.get(key)), state_of(now.get(key))
        if a is None or b is None or (a, b) == ('left', 'left'): continue
        by_channel[key[1]][MOVES[(a, b)]] += 1; pages[key[0]][MOVES[(a, b)]] += 1
    return by_channel, pages


def figure(agreement, every_unit):
    """(agreed, units) of one scoring: the figure's own, or over every unit of the fleet's first capture with each that is in no figure counted as missed."""
    rows = [r for r in agreement['rows'] if r['kind'] in UNIT_KINDS]
    if not every_unit: rows = [r for r in rows if r['kind'] == IN_FIGURE]
    return sum(r['ok'] and r['kind'] == IN_FIGURE for r in rows), len(rows)


def counts_text(before, after):
    by_channel, pages = moves(before, after)
    names = list(MOVES.values())
    lines = ['units of the fleet\'s first capture, matched by page, channel and index: what became of each between the two scorings (before -> after)']
    lines += [f"  {ch}: " + ', '.join(f'{name} {counter[name]}' for name in names if counter[name]) for ch, counter in sorted(by_channel.items())]
    total = sum(by_channel.values(), collections.Counter())
    lines.append('  all channels: ' + (', '.join(f'{name} {total[name]}' for name in names if total[name]) or 'nothing moved'))
    for every in (False, True):
        (a, n), (b, m) = figure(before, every), figure(after, every)
        rate = lambda ok, units: f'{100 * ok / units:.1f}%' if units else 'n/a'      # noqa: E731
        lines.append(f"  figure {'with every unit that left the comparison counted as missed' if every else 'as measured'}: {a} of {n} = {rate(a, n)} -> {b} of {m} = {rate(b, m)}")
    lower = sorted(address for address, counter in pages.items() if counter['became missed'] or counter['left the comparison, was agreed'])
    lines.append(f"  pages with a unit that became missed or left the comparison agreed: {len(lower)}" + (': ' + ', '.join(lower) if lower else ''))
    return '\n'.join(lines)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('command', choices=['pages', 'counts']); ap.add_argument('args', nargs='+')
    a = ap.parse_args(argv)
    if a.command == 'counts':
        if len(a.args) != 2: sys.exit('sweep_plans.py counts <before agreement.json> <after agreement.json>')
        loaded = []
        for path in a.args:
            with open(path, encoding='utf-8') as f: loaded.append(json.load(f))
        print(counts_text(*loaded)); return 0
    if len(a.args) != 3: sys.exit('sweep_plans.py pages <pages.json> <records dir> <out.json>')
    pages_file, records, out = a.args
    with open(pages_file, encoding='utf-8') as f: pages = json.load(f)
    import capture_viewport      # here and not above: it reads round2_records, which reads measure, which reads this
    found = plans_for(pages, capture_viewport.records_in_dir(records))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f: json.dump(found, f, indent=1, ensure_ascii=False, sort_keys=True); f.write('\n')
    print(f"{len(found)} of {len(pages['sample'])} pages have a step plan in their records")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
