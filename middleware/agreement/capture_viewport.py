"""A11-644: the window a page was captured in, read from the fleet's records, so that Foresay reads it at the size the fleet did.

A record's `capture.environment` holds `innerWidth` and `innerHeight`: what the page was laid out at, which is not the window's size (`windowSize`) and, at 1920x1080 maximised, is 1920 x 1009 (control:docs/fleet-reading-1920x1080.md).
The old development set's records are not all one size: 107 of the 130 read 1008 x 729, 22 read 1000 x 676 and one has no environment. A fixed size was wrong for those pages before the fleet moved.

    python3 capture_viewport.py pages <pages.json> <records dir> <out.json>      the pages file with `viewport` on each page whose records give one

A page entry's `viewport` is `{ "width": W, "height": H }`: `corpus.spec.ts` sets it before the page is opened.
Its `walkStart` is `{ "scrollY": N }`, where the box's sweeps left the page, where every pass says the same (A11-971, `sample-suite/tests/corpus/walk-start.ts`), with `"loadAgain": true` where every pass says the box loaded
the page again before that walk, a feed (A11-991) or not (A11-1188: what a page does while it is read is in the next document's history, so a link to it is `visited` there), and with `"reloaded": true` where any pass
says so: what its sweeps had scrolled inside the page was not so for that walk (A11-1149).
`"earlierTabs": [8, 8]` says that probes of the box pressed Tab between those sweeps and its walk, which then started where those Tabs left the page: `earlier_probes.mjs` measures that place and writes it as `scrollY`
before the pages are read (A11-1173).
Its `moments` are the page's ages, in ms since its latest load, at which the first capture made each step of the walk (A11-1230, `sample-suite/tests/corpus/moments.ts`): `reads`, the first line of its read-through (A11-1267, given no median); `lists`, the start of the first list; `tabs`,
each press of Tab, with `tabGap`, their median gap; `escape`; `typing`; and `reloadedBeforeEscape` where the box loaded the page again between its walk and Escape. A step a capture has no time for gets the median
over the pages that have one."""
import argparse, collections, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))      # q3 last: it has a measure.py of its own
import capture_fleet       # noqa: E402
import fleet_capture as fc  # noqa: E402
import measure              # noqa: E402
import round2_records as records  # noqa: E402


CONTEXT_STOPS = 8      # screenreader-worker 0.30.7 `capture-probes.ts` FOCUS_CONTEXT_STOPS


def recorded_viewport(record):
    """The viewport one record says its page was laid out at, or None where it says none (no capture, no environment, a size that is not a whole number above 0)."""
    environment = ((record or {}).get('capture') or {}).get('environment') or {}
    width, height = environment.get('innerWidth'), environment.get('innerHeight')
    whole = lambda n: isinstance(n, int) and not isinstance(n, bool) and n > 0      # noqa: E731
    return {'width': width, 'height': height} if whole(width) and whole(height) else None


def viewport_of(records):
    """The viewport `{width, height}` most often recorded among one page's records (given in pass order), or None where none has one. A tie goes to the one the earlier pass recorded."""
    seen = [(v['width'], v['height']) for v in map(recorded_viewport, records) if v]
    if not seen: return None
    counts = collections.Counter(seen)
    width, height = max(counts, key=lambda size: (counts[size], -seen.index(size)))
    return {'width': width, 'height': height}


def recorded_earlier_tabs(marks):
    """The Tabs each probe of the box pressed between its sweeps and its Tab walk, in order, such as `[8, 8]` (A11-1173; screenreader-worker 0.30.7 `capture-probes.ts`: `probeFocusContext`, then `probeFocusReveal`). They move
    the page, and the walk starts from where they leave it. A mark after the last `focusOrder` mark is of a probe that ran after the walk (A11-1046), and counts for nothing, as a probe that pressed none does.
    `focusReveal.tabs` counts its presses. `focusContext.stops` is the index of the Tab its loop ended at, so one more was pressed where it broke off before its eighth."""
    events = [mark.get('event') for mark in marks]
    if 'focusOrder' not in events: return []
    walk = len(events) - 1 - events[::-1].index('focusOrder')
    before = {mark.get('event'): mark for mark in marks[:walk]}
    context, reveal = before.get('focusContext', {}), before.get('focusReveal', {})
    stops = context.get('stops')
    pressed = [min(stops + 1, CONTEXT_STOPS) if isinstance(stops, int) else 0, reveal.get('tabs')]
    return [tabs for tabs in pressed if isinstance(tabs, int) and tabs > 0]


def recorded_walk_start(record):
    """`{scrollY}`, `earlierTabs` where probes pressed Tab before the walk (`recorded_earlier_tabs`), `reloaded` where the box loaded the page again, of the page one record's Tab walk started from, or None where the record does not say: the top where the worker loaded the page again before the walk (`walkStartReload`), else where the sweeps before it left
    the page (`sweepPageExtent.after`). The last mark of each counts: a retried capture adds a second."""
    marks = ((record or {}).get('capture') or {}).get('diagnostics') or []
    last = {mark.get('event'): mark for mark in marks}
    reloaded = last.get('walkStartReload', {}).get('reloaded')
    if reloaded is True: return {'scrollY': 0, 'reloaded': True}
    scroll_y = (last.get('sweepPageExtent', {}).get('after') or {}).get('scrollY')
    if reloaded is not False or not isinstance(scroll_y, (int, float)) or isinstance(scroll_y, bool) or scroll_y < 0: return None
    earlier = recorded_earlier_tabs(marks)
    return {'scrollY': scroll_y, **({'earlierTabs': earlier} if earlier else {})}


def walk_start_of(records):
    """The walk start every pass of a page recorded, or None where the passes differ, one does not say, or one is missing: neither of two that differ is known to be the right one. `reloaded` where any pass loaded the page again, `loadAgain` only where every pass did:
    passes that differ on that alone still give their `scrollY`.
    `earlierTabs` only where every pass has the same: a pass that loaded the page again has none, since that load comes after the probes and wipes out where they left the page."""
    found = [recorded_walk_start(record) for record in records]
    if len(found) != capture_fleet.PASSES or None in found or len({start['scrollY'] for start in found}) != 1: return None
    earlier = found[0].get('earlierTabs')
    return {'scrollY': found[0]['scrollY'], **({'reloaded': True} if any(start.get('reloaded') for start in found) else {}), **({'loadAgain': True} if all(start.get('reloaded') for start in found) else {}),
            **({'earlierTabs': earlier} if earlier and all(start.get('earlierTabs') == earlier for start in found) else {})}


def recorded_moments(record):
    """`{reads, lists, tabs, tabGap, escape, typing, reloadedBeforeEscape}` of one record: the page's age in ms since its latest load (two_readers/moments.py `loads`) at each step of the walk, each left out where the record
    holds no time for it. None where there is no capture. The Tabs are the walk's own presses, not the focus log: that log has no entry for a Tab that moved no focus."""
    capture = (record or {}).get('capture') or {}
    if not capture.get('diagnostics'): return None
    from two_readers import moments      # here and not above: it reads measure, which reads what reads this
    loads, marks, keys = moments.loads(capture), moments.marks(capture), moments.key_records(capture)

    def age(at):
        before = [load for load in loads if at is not None and load <= at]
        return round(at - max(before)) if before else None

    def first_key(channel, key):
        start, end = moments.part_of_answer(capture, channel)
        if start is None or end is None: return None
        return age(next((at for at, sent, _ in keys if sent == key and start <= at <= end), None))

    import sweep_plans      # here too: it reads this
    sweep = next((m for m in sweep_plans.last_attempt(capture['diagnostics']) if isinstance(m, dict) and m.get('event') == 'sweep' and 'prevMs' in m), None)
    presses = moments.tab_presses(capture)
    tabs = [age(at) for at in presses]
    found = {'reads': next(iter(sweep_plans.read_ages(record)), None),
             'lists': None if sweep is None else age(sweep['atMs'] - sweep['prevMs'] - sweep.get('nextMs', 0)),
             'tabs': tabs if tabs and None not in tabs else None,
             'tabGap': round(statistics.median(b - a for a, b in zip(presses, presses[1:]))) if len(presses) > 1 else None,
             'escape': first_key('escape', 'escape'), 'typing': first_key('field', 'typed')}
    returned = (measure.last_mark(capture, 'keyboardReturn') or {}).get('reload') or {}
    return {**{step: at for step, at in found.items() if at is not None}, **({'reloadedBeforeEscape': True} if returned.get('reloaded') is True else {})}


# which second load, if any, came before a step: the median of a step that has no time is of the pages that loaded alike
LOAD_BEFORE = {'lists': None, 'tabs': 'loadedBeforeWalk', 'tabGap': None, 'escape': 'reloadedBeforeEscape', 'typing': 'reloadedBeforeEscape'}


def with_median_moments(found):
    """[(moments or None, loaded before the walk)] of the pages, in order, with each step a page has no time for given the median over the pages that have it; None stays None."""
    pages = [None if moments is None else ({**moments, 'loadedBeforeWalk': True} if loaded else moments) for moments, loaded in found]
    held = [page for page in pages if page is not None]

    def median(step, page):
        alike = LOAD_BEFORE[step]
        values = [other[step][0] if step == 'tabs' else other[step] for other in held if step in other and (alike is None or other.get(alike) == page.get(alike))]
        if not values: return None
        value = round(statistics.median(values))
        return [value] if step == 'tabs' else value

    def filled(page):
        medians = {step: median(step, page) for step in LOAD_BEFORE if step not in page}
        return {**{step: at for step, at in medians.items() if at is not None}, **{key: value for key, value in page.items() if key != 'loadedBeforeWalk'}}

    return [None if page is None else filled(page) for page in pages]


def of_first_capture(records):
    """(the moments of one page's first capture, whether the box loaded the page again before its walk in it); (None, False) where the page has no record."""
    if not records: return None, False
    return recorded_moments(records[0]), bool((recorded_walk_start(records[0]) or {}).get('reloaded'))


def as_the_page_is_loaded(moments, of_first, walk_start):
    """`moments` without the Tabs where the first capture loaded the page again before its walk and the walk here does not (`walkStart` has no `loadAgain`: the passes differ): its ages count from a load that is not made."""
    loaded_before_walk = of_first[1]
    if moments is None or not loaded_before_walk or (walk_start or {}).get('loadAgain'): return moments
    return {step: at for step, at in moments.items() if step not in ('tabs', 'tabGap')}


def with_viewports(pages, records_of):
    """The pages file `{sample: [...]}` with what its records say of the box put on each page: `viewport`, `walkStart` (A11-971) and `moments` (A11-1230). `records_of(page)` is that page's records, in pass order. Where they give none, the page
    is left as it is, and so is a `viewport` or `walkStart` it already holds."""
    records_by_page = [records_of(page) for page in pages['sample']]
    of_first = [of_first_capture(of_page) for of_page in records_by_page]
    sample = []
    for page, of_page, first, moments in zip(pages['sample'], records_by_page, of_first, with_median_moments(of_first)):
        walk_start = walk_start_of(of_page)
        said = {'viewport': viewport_of(of_page), 'walkStart': walk_start, 'moments': as_the_page_is_loaded(moments, first, walk_start)}
        sample.append({**page, **{key: value for key, value in said.items() if value}})
    return {**pages, 'sample': sample}


def records_in_dir(directory):
    """`records_of` for the `<slug>.f<k>.json` files measure.py reads, which `frozen_pages.py collect` writes under the page's address, with the server's IP address written as `capture-host` (a page's real address is found by its name)."""
    def records_of(page):
        found = []
        address = page.get('url') or page['address']
        for k in range(1, capture_fleet.PASSES + 1):
            path = os.path.join(directory, capture_fleet.file_name(fc.named(address, [address]), k))
            if os.path.exists(path):
                with open(path, encoding='utf-8') as f: found.append(json.load(f))
        return found
    return records_of


def records_in_round(round_dir):
    """`records_of` for a committed round's `fleet-records.tar.gz`. A round with neither it nor a manifest (a pages file alone) gives no records; one with a manifest and no archive is refused (A11-1236)."""
    if not os.path.exists(os.path.join(round_dir, records.ARCHIVE)):
        if os.path.exists(os.path.join(round_dir, records.MANIFEST)): sys.exit(f'capture_viewport.py: {round_dir}: there is no {records.ARCHIVE}, though the round has {records.MANIFEST}')
        return lambda page: []
    held = records.records_in(round_dir)
    def records_of(page):
        names = [capture_fleet.file_name(page.get('url') or page['address'], k) for k in range(1, capture_fleet.PASSES + 1)]
        return [json.loads(held[name]) for name in names if name in held]
    return records_of


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('command', choices=['pages']); ap.add_argument('pages'); ap.add_argument('records'); ap.add_argument('out')
    a = ap.parse_args(argv)
    with open(a.pages, encoding='utf-8') as f: pages = json.load(f)
    records_of = records_in_dir(a.records)
    found = with_viewports(pages, records_of)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f: json.dump(found, f, indent=1, ensure_ascii=False); f.write('\n')
    print(f"{sum('viewport' in p for p in found['sample'])} of {len(found['sample'])} pages have a recorded viewport")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
