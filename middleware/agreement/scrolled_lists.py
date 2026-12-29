"""A11-1127: the list figure twice from one reading. A reading made with `scrollAsNvda` on holds, for a page, the `load` sweep (the lists without the option, which every script reads as ever) and an `asked` sweep (with it).

    python3 scrolled_lists.py copy <readings dir> <out readings dir> <chromium build> ...
    python3 scrolled_lists.py figure <out .json> <text file to add to> <left-out.json> <reading> (<off held-out> <off scored> <on held-out> <on scored>) ...

`copy` writes the readings again with each page's `asked` lists standing as its load sweep's, for the same scoring to run on, and <out readings dir>/left-out.json: {build: the pages with no whole `asked` sweep}. Such a page is
never filled in from the load's lists, and `figure` counts it on neither side."""
import base64, collections, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_loop as loop            # noqa: E402
import measure                     # noqa: E402
import only_pages                  # noqa: E402
import own_page                    # noqa: E402
import replay_pass as replay       # noqa: E402

PREDICTION = 'predicted-nvda-speech.json'
SIDES = ('off', 'on')
NAMES = {side: f'lists, scrollAsNvda {side}' for side in SIDES}
LEFT_OUT = 'left-out.json'
CUT_SHORT = ('budget', 'cap')      # a direction of a planned walk that ended on its steps (lists_as_scrolled.py): its list is not the whole of the kind
# what of a sweep a walk makes; the rest (its tree, its time, its address) is the load's, which the walk was made over
OF_THE_WALK = ('lists', 'counts', 'census', 'keysSent', 'notDelivered', 'runtimeMs', 'cutShort', 'readThrough', 'planned')


def as_the_fleet_walked(asked):
    """`asked` with, for each kind its walk under the fleet's step plan finished, that walk's list. The walks of a kind scroll the page for the ones after it, so where the fleet's NVDA stopped a walk on its budget, the
    lists after it are those of the walk that stopped there too, and not of the one that went on (A11-1127)."""
    planned = asked.get('planned') or {}
    finished = {f'{kind}s': planned['lists'][f'{kind}s'] for kind, walk in planned.get('walks', {}).items()
                if not {walk.get('prevStop'), walk.get('nextStop')} & set(CUT_SHORT) and f'{kind}s' in planned.get('lists', {})}
    return {**asked, 'lists': {**asked.get('lists', {}), **finished}}


def scrolled(prediction):
    """`prediction` with the lists of its `asked` sweep standing as the load's, or None where it has no such sweep of the page whose lists the load's are."""
    load = own_page.chosen_sweep(prediction)
    asked = next((sweep for sweep in prediction['sweeps'] if load and sweep['trigger'] == 'asked' and sweep.get('url') == load.get('url')), None)
    if asked is None: return None
    asked = as_the_fleet_walked(asked)
    kept = {name: value for name, value in load.items() if name not in OF_THE_WALK}
    instead = {**kept, **{name: asked[name] for name in OF_THE_WALK if name in asked}}
    return {**prediction, 'sweeps': [instead if sweep is load else sweep for sweep in prediction['sweeps']]}


def rewrite(report):
    """Stands the `asked` lists in for every prediction of `report`, in place. Returns the addresses of the pages with a prediction that has none."""
    without = set()
    for spec in replay.specs_of({'suites': report['suites']}):
        for test in spec.get('tests', []):
            for attachment in [a for result in test.get('results', []) for a in result.get('attachments', []) if a['name'] == PREDICTION]:
                changed = scrolled(measure.attached(attachment))
                if changed is None: without.add(spec.get('title', '').removeprefix(replay.WALK))
                else: attachment['body'] = base64.b64encode(json.dumps(changed).encode()).decode()
    return sorted(without)


def copy(readings, out, builds):
    """The readings of `builds` written under `out` with the `asked` lists standing as the load's. Returns {build: pages left out}, which is also written there."""
    left_out = {}
    for build in builds:
        os.makedirs(os.path.join(out, build), exist_ok=True)
        for name in ('run.json', 'times.json', 'served.json'):
            there = os.path.join(readings, build, name)
            if os.path.exists(there): shutil.copy(there, os.path.join(out, build, name))
        report = loop.load(os.path.join(readings, build, 'report.json'))
        left_out[build] = rewrite(report)
        loop.write_json(os.path.join(out, build, 'report.json'), report)
    loop.write_json(os.path.join(out, LEFT_OUT), left_out)
    return left_out


def page_figure(entry):
    """{kind: (agreed, units)} of one page of a scored side."""
    units = collections.Counter(channel for channel, _ in entry['units'] if channel in measure.LISTS)
    missed = collections.Counter(channel for channel, _ in entry['misses'] if channel in measure.LISTS)
    return {kind: (units[kind] - missed[kind], units[kind]) for kind in units}


def figures(off, on, left_out):
    """{build: {name: {kind: {agreed, units}}}} of the lists, `off` and `on` being {(build, address): a page as `only_pages.round_pages` gives it}. A page counts where both sides compared it and it is not left out."""
    found = {}
    for build, address in sorted(off):
        sides = {'off': off[build, address], 'on': on.get((build, address), {'not': 'not scored'})}
        if address in left_out.get(build, ()) or any('not' in entry for entry in sides.values()): continue
        of_build = found.setdefault(build, {name: {} for name in NAMES.values()})
        for side, entry in sides.items():
            for kind, (agreed, units) in page_figure(entry).items():
                total = of_build[NAMES[side]].setdefault(kind, {'agreed': 0, 'units': 0})
                total['agreed'] += agreed; total['units'] += units
    return found


def figure_lines(found, left_out):
    lines = ['The list figure twice, from one reading: the lists as read without the option (what a team gets by default) and with it.']
    for build, by_name in found.items():
        for name, kinds in by_name.items():
            total = {key: sum(kind[key] for kind in kinds.values()) for key in ('agreed', 'units')}
            each = ', '.join(f"{kind} {kinds[kind]['agreed']} of {kinds[kind]['units']}" for kind in measure.LISTS if kind in kinds)
            lines.append(f"  {build} {name}: {total['agreed']} of {total['units']} units ({each})")
    if not found: lines.append(f"  {NAMES['off']} and {NAMES['on']}: no page was compared on both sides")
    for build, pages in left_out.items():
        if pages: lines.append(f"  {build}: left out of both, with no whole `asked` sweep ({len(pages)}): {', '.join(pages)}")
    return lines


def scored_pages(held_out, scored, reading):
    builds = sorted(os.listdir(held_out))
    addresses = [page['url'] for page in loop.load(os.path.join(scored, 'held-out-pages.json'))['sample']]
    return only_pages.round_pages(held_out, scored, addresses, builds, reading)


def figure(out, text, left_out_file, reading, rounds):
    off, on = {}, {}
    for off_held, off_scored, on_held, on_scored in rounds:
        off.update(scored_pages(off_held, off_scored, reading)); on.update(scored_pages(on_held, on_scored, reading))
    left_out = loop.load(left_out_file)
    found = figures(off, on, left_out)
    loop.write_json(out, {'figures': found, 'leftOut': left_out})
    with open(text, 'a', encoding='utf-8') as f: f.write('\n' + '\n'.join(figure_lines(found, left_out)) + '\n')


def main(argv):
    if argv[0] == 'copy': copy(argv[1], argv[2], argv[3:])
    else: figure(*argv[1:5], [argv[i:i + 4] for i in range(5, len(argv), 4)])
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
