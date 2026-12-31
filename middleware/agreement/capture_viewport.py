"""A11-644: the window a page was captured in, read from the fleet's records, so that Foresay reads it at the size the fleet did.

A record's `capture.environment` holds `innerWidth` and `innerHeight`: what the page was laid out at, which is not the window's size (`windowSize`) and, at 1920x1080 maximised, is 1920 x 1009 (control:docs/fleet-reading-1920x1080.md).
The old development set's records are not all one size: 107 of the 130 read 1008 x 729, 22 read 1000 x 676 and one has no environment. A fixed size was wrong for those pages before the fleet moved.

    python3 capture_viewport.py pages <pages.json> <records dir> <out.json>      the pages file with `viewport` on each page whose records give one

A page entry's `viewport` is `{ "width": W, "height": H }`: `corpus.spec.ts` sets it before the page is opened.
Its `walkStart` is `{ "scrollY": N }`, where the box's sweeps left the page, where every pass says the same (A11-971, `sample-suite/tests/corpus/walk-start.ts`), with `"loadAgain": true` where every pass says the box loaded
a feed again before that walk (A11-991), and with `"reloaded": true` where any pass says the box loaded the page again, a feed or not: what its sweeps had scrolled inside the page was not so for that walk (A11-1149).
`"earlierTabs": [8, 8]` says that probes of the box pressed Tab between those sweeps and its walk, which then started where those Tabs left the page: `earlier_probes.mjs` measures that place and writes it as `scrollY`
before the pages are read (A11-1173)."""
import argparse, collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))      # q3 last: it has a measure.py of its own
import capture_fleet       # noqa: E402
import fleet_capture as fc  # noqa: E402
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


def is_feed_loaded_again(marks):
    """Whether one record's box loaded the page again before its Tab walk and the page was a feed: it added links while it was swept (`sweepPageExtent`), which a page that only draws itself in does not."""
    extent = marks.get('sweepPageExtent', {})
    before, after = ((extent.get(at) or {}).get('link') for at in ('before', 'after'))
    return marks.get('walkStartReload', {}).get('reloaded') is True and isinstance(before, int) and isinstance(after, int) and after > before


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
    """`{scrollY}`, `earlierTabs` where probes pressed Tab before the walk (`recorded_earlier_tabs`), `reloaded` where the box loaded the page again, and `loadAgain` where that page was a feed (`is_feed_loaded_again`), of the page one record's Tab walk started from, or None where the record does not say: the top where the worker loaded the page again before the walk (`walkStartReload`), else where the sweeps before it left
    the page (`sweepPageExtent.after`). The last mark of each counts: a retried capture adds a second."""
    marks = ((record or {}).get('capture') or {}).get('diagnostics') or []
    last = {mark.get('event'): mark for mark in marks}
    reloaded = last.get('walkStartReload', {}).get('reloaded')
    if reloaded is True: return {'scrollY': 0, 'reloaded': True, **({'loadAgain': True} if is_feed_loaded_again(last) else {})}
    scroll_y = (last.get('sweepPageExtent', {}).get('after') or {}).get('scrollY')
    if reloaded is not False or not isinstance(scroll_y, (int, float)) or isinstance(scroll_y, bool) or scroll_y < 0: return None
    earlier = recorded_earlier_tabs(marks)
    return {'scrollY': scroll_y, **({'earlierTabs': earlier} if earlier else {})}


def walk_start_of(records):
    """The walk start every pass of a page recorded, or None where the passes differ, one does not say, or one is missing: neither of two that differ is known to be the right one. `loadAgain` only where every pass says it,
    and passes that differ on it alone still give their `scrollY`.
    `earlierTabs` only where every pass has the same, and no pass loaded the page again."""
    found = [recorded_walk_start(record) for record in records]
    if len(found) != capture_fleet.PASSES or None in found or len({start['scrollY'] for start in found}) != 1: return None
    reloaded = any(start.get('reloaded') for start in found)      # that load comes after the probes, and wipes out where they left the page
    earlier = found[0].get('earlierTabs')
    return {'scrollY': found[0]['scrollY'], **({'reloaded': True} if reloaded else {}), **({'loadAgain': True} if all(start.get('loadAgain') for start in found) else {}),
            **({'earlierTabs': earlier} if earlier and not reloaded and all(start.get('earlierTabs') == earlier for start in found) else {})}


def with_viewports(pages, records_of):
    """The pages file `{sample: [...]}` with what its records say of the box put on each page: `viewport`, and `walkStart` (A11-971). `records_of(page)` is that page's records, in pass order. Where they give none, the page
    is left as it is, and so is a `viewport` or `walkStart` it already holds."""
    sample = []
    for page in pages['sample']:
        of_page = records_of(page)
        said = {'viewport': viewport_of(of_page), 'walkStart': walk_start_of(of_page)}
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
    """`records_of` for a committed round's `fleet-records.tar.gz`, where it has one. A round with none (a pages file alone) gives no records."""
    if not os.path.exists(os.path.join(round_dir, records.ARCHIVE)): return lambda page: []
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
