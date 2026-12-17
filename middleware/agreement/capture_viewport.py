"""A11-644: the window a page was captured in, read from the fleet's records, so that Foresay reads it at the size the fleet did.

A record's `capture.environment` holds `innerWidth` and `innerHeight`: what the page was laid out at, which is not the window's size (`windowSize`) and, at 1920x1080 maximised, is 1920 x 1009 (control:docs/fleet-reading-1920x1080.md).
The old development set's records are not all one size: 107 of the 130 read 1008 x 729, 22 read 1000 x 676 and one has no environment. A fixed size was wrong for those pages before the fleet moved.

    python3 capture_viewport.py pages <pages.json> <records dir|round dir> <out.json>      the pages file with `viewport` on each page whose records give one

A page entry's `viewport` is `{ "width": W, "height": H }`: `corpus.spec.ts` sets it before the page is opened."""
import argparse, collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))      # q3 last: it has a measure.py of its own
import capture_fleet       # noqa: E402
import fleet_capture as fc  # noqa: E402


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


def with_viewports(pages, records_of):
    """The pages file `{sample: [...]}` with `viewport` put on each page whose records give one. `records_of(page)` is that page's records, in pass order. A page with none is left as it is, and so is a `viewport` it already
    holds where its records give none."""
    sample = []
    for page in pages['sample']:
        found = viewport_of(records_of(page))
        sample.append({**page, 'viewport': found} if found else page)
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
    import round2_records as records      # noqa: E402 (it reads q3's measure.py: only a round's records need it)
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
