"""Round one's committed misses of a page, held against a walk of it with the cookie banner open and one with it dismissed (A11-583).

Round one's fleet records were never committed. Its misses.json keeps the fleet's string of each unit a reading missed, and nothing of the units it agreed on. So all that can be said is which of those strings a
walk of the page lists today, word for word, in the same channel. It is not an agreement figure: it is blind to order and to how often a string is said, and the page has changed since.

    python3 round_one_misses.py <a round-one misses.json> <corpus report.json> <banner report.json> --out <file>

The two reports are Playwright JSON reports of the sample suite's `corpus` (banner open) and `banner` (dismissed) projects. $EMU_DOWNLOADS as for measure.py."""
import argparse, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import banner_state      # noqa: E402


def measure_module():
    spec = importlib.util.spec_from_file_location('agreement_measure', os.path.join(HERE, 'measure.py'))      # by path: q3 has a measure.py too
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def fleet_state(misses):
    """`open` or `dismissed` where one of the committed strings says so, else None: the agreed units are not committed, so finding nothing shows nothing."""
    units = [m['expected'] for m in misses if m['channel'] not in banner_state.NO_CONTROLS]
    if any(banner_state.shows_open_banner(u) for u in units): return banner_state.OPEN
    if any(banner_state.is_banner_region(u) for u in units): return banner_state.DISMISSED
    return None


def held_against(misses, walks):
    """One page's misses, each with the walks that list it (`walks`: {banner state: predicted channels}). A unit that only the walk in the fleet's own state lists was a difference of page state."""
    state = fleet_state(misses)
    held = []
    for miss in misses:
        listed_by = [walked for walked, channels in walks.items() if miss['expected'] in channels[miss['channel']]]
        held.append({**{key: miss[key] for key in ('channel', 'i', 'expected')}, 'cause': 'page state' if listed_by == [state] else miss['cause'], 'listedBy': listed_by})
    return {'fleetBannerState': state, 'misses': held}


def summary(address, page):
    """One line of counts for the terminal: how many of a page's misses each set of walks lists."""
    listings = {'both': [banner_state.OPEN, banner_state.DISMISSED], 'dismissed only': [banner_state.DISMISSED], 'open only': [banner_state.OPEN], 'neither': []}
    counts = ', '.join(f"{label} {sum(m['listedBy'] == listed for m in page['misses'])}" for label, listed in listings.items())
    return f"{address}: fleet banner {page['fleetBannerState'] or 'not shown'}; {len(page['misses'])} misses; {counts}"


def walk_predictions(measure, open_report, dismissed_report):
    """{banner state: {address: prediction}} of the two reports, refused when either says it was walked in the other's state: swapped arguments would turn every finding round."""
    def load(path):
        with open(path) as f: return json.load(f)
    predictions = {banner_state.OPEN: measure.passive_predictions(load(open_report)), banner_state.DISMISSED: measure.passive_predictions(load(dismissed_report))}
    for state, walked in predictions.items():
        if any(('bannerDismissed' in prediction) != (state == banner_state.DISMISSED) for prediction in walked.values()):
            sys.exit(f'round_one_misses.py: the report given as the walk with the banner {state} was not walked so: give the corpus report first, then the banner report')
    return predictions


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('misses'); ap.add_argument('open_report'); ap.add_argument('dismissed_report'); ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    measure = measure_module()
    predictions = walk_predictions(measure, a.open_report, a.dismissed_report)
    with open(a.misses) as f: misses = json.load(f)['misses']
    pages = {}
    for address in sorted(set.intersection(*(set(walked) for walked in predictions.values()))):
        walks = {state: measure.passive_channels(walked[address])[0] for state, walked in predictions.items()}
        pages[address] = held_against([m for m in misses if m['address'] == address], walks)
    with open(a.out, 'w') as f: json.dump(pages, f, indent=1); f.write('\n')
    for address, page in pages.items(): print(summary(address, page))


if __name__ == '__main__': main(sys.argv[1:])
