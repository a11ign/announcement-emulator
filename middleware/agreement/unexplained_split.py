"""A11-627: the development figure's `unexplained, stops`, split into what is the fleet's page state and what is ours, by evidence. The second exam of fresh pages is filed by this split, so it is made from the captures
and the readings by rule. A unit is `page state` only where a rule shows it, `unknown` where nothing can be seen, and `ours` otherwise. The measure is not changed: the units are round2_records' own.

    sh unexplained_split.sh <a pass's out folder> <its readings folder>      serves the saved pages under the host's lock, and prints the table

which runs `job` (the controls to press and the names to look for), `unexplained_split.mjs` (the browser that presses them) and `table`.

A unit is **unknown** where the test's browser had a dialog over the page that the fleet never says: a stop the test's walk made inside a dialog whose name is nowhere in the fleet's transcript or focus walk. That is every
unit of that page, as what the walk would say without the dialog cannot be seen. It is the fleet's page state where one of these holds:

* **the fleet had it open.** The fleet says the control `expanded`, and the test's walk says the same control `collapsed`: the fleet's probes pressed it before its walk.
* **behind what the fleet opened.** The name the fleet read is not shown when the saved page loads, and is shown after pressing what the fleet's probes pressed (the browser's proof)."""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_loop                    # noqa: E402
import measure                     # noqa: E402
import round2_records as records   # noqa: E402

GROUP = 'unexplained, stops'
UNKNOWN, HAD_OPEN, BEHIND = 'under a dialog the fleet never says', 'the fleet had it open', 'behind what the fleet opened'
ROLES = 'button|link|check box|radio button|edit|list item|combo box|menu button|toggle button|menu item|tab|document|section|graphic|article|slider'


def key(text): return re.sub(r'[^a-z0-9]', '', (text or '').lower())


CONTAINER = re.compile(r'.* landmark|list|with \d+ items?|grouping|region|article')      # a part NVDA says on the way into something, before the name of what took the focus


def label(phrase):
    """The name in what NVDA says of a focus, as it says it: what stands before the role, after the containers said on the way in. Empty where the stop has no name (`document, focused`, `link, focused`)."""
    parts = re.split(rf'(?:^|, )(?:{ROLES})\b', phrase)[0].split(', ')
    last = max((n for n, part in enumerate(parts) if CONTAINER.fullmatch(part)), default=-1)
    return ', '.join(parts[last + 1:])


def name_of(phrase): return key(label(phrase).rstrip('.'))      # without the dots of a name cut short


def interaction(capture): return capture.get('interaction') or {}


def opened_controls(capture):
    """The names of the controls the fleet's probes saw open: pressed from `collapsed` to `expanded`, or said `expanded` in its focus walk."""
    changed = [c['control'] for c in interaction(capture).get('stateChanges', []) if 'collapsed' in c['control'] and 'expanded' in c['after']]
    said = [stop for stop in interaction(capture).get('focusOrder', []) if ', expanded' in stop]
    names = [label(phrase) for phrase in changed + said]
    return list(dict.fromkeys(n for n in names if n))


def under_a_dialog(said, capture):
    """Whether the test's walk (`said`) made a stop inside a dialog that the fleet's records never name."""
    fleet = capture.get('transcript', []) + interaction(capture).get('focusOrder', [])
    dialogs = {stop.split(', dialog')[0].split(', ')[-1] + ', dialog' for stop in said if ', dialog, focused' in stop}
    return any(not any(dialog in line for line in fleet) for dialog in dialogs)


def why(expected, said, dialog, shown_on_pressing):
    """Why the unit is not counted as ours (`UNKNOWN`, or the rule that shows it to be page state), or None."""
    if dialog: return UNKNOWN
    name = name_of(expected)
    if ', expanded' in expected and any(name_of(stop) == name and ', collapsed' in stop for stop in said): return HAD_OPEN
    return BEHIND if name and name in shown_on_pressing else None


def units(scored):
    """(build, miss) for every unit of the group, in the listed readings of the scored round."""
    walks, listed = records.fleet_walks(scored), list(records.listed_misses(scored))
    missed = {}
    for build, reading, miss, _, _ in listed:
        if miss['channel'] == 'stops': missed.setdefault((build, reading, miss['address']), set()).add(miss['i'])
    return [(build, miss) for build, reading, miss, run, page in listed
            if miss['cause'] != 'page state' and records.group_of(miss, run, walks.get(miss['address'], []), missed.get((build, reading, miss['address']), set()), page) == GROUP]


def captures(scored):
    """{address: the first capture of the fleet's} for the pages of the round."""
    found = records.records_in(scored)
    return {address: json.loads(found[records.names_of(address)[0]])['capture'] for address in records.pages_of(scored) if records.names_of(address)[0] in found}


def stops_said(report):
    """{address: the stops the test's walk was told} of one build's reading."""
    return {address: measure.passive_channels(prediction)[0]['stops'] for address, prediction in measure.passive_predictions(dev_loop.load(report)).items()}


def port_of(address): return address.split(':')[2].split('/')[0]


def job(scored):
    """{port: {press, names}} for each page with a unit on it where the fleet opened something."""
    fleet, out = captures(scored), {}
    for _, miss in units(scored):
        press = opened_controls(fleet[miss['address']])
        if press: out.setdefault(port_of(miss['address']), {'press': press, 'names': set()})['names'].add(name_of(miss['expected']))
    return {port: {'press': page['press'], 'names': sorted(n for n in page['names'] if n)} for port, page in out.items()}


def table(scored, readings, proof, totals):
    """{build: {total, units, ours, unknown, state: {why: n}, pages: {port: n of ours}}}. `readings` is {build: its report}, `totals` the units of each build's figure."""
    fleet, out = captures(scored), {}
    said = {build: stops_said(report) for build, report in readings.items()}
    for build, miss in units(scored):
        row = out.setdefault(build, {'total': totals[build], 'units': 0, 'ours': 0, 'unknown': 0, 'state': {}, 'pages': {}})
        address = miss['address']; port = port_of(address); walk = said[build].get(address, [])
        found = why(miss['expected'], walk, under_a_dialog(walk, fleet[address]), set(proof.get(port, [])))
        row['units'] += 1
        if found == UNKNOWN: row['unknown'] += 1
        elif found: row['state'][found] = row['state'].get(found, 0) + 1
        else: row['ours'] += 1; row['pages'][port] = row['pages'].get(port, 0) + 1
    return out


def table_text(found):
    lines = [f'`{GROUP}`, as a share of all units. DEVELOPMENT figures on SEEN pages.']
    for build, row in sorted(found.items(), reverse=True):
        def told(count): return f"{count} ({dev_loop.share(count, row['total'])})"
        state = sum(row['state'].values())
        lines.append(f"\n{build}: {told(row['units'])} units; page state {told(state)}; unknown, {UNKNOWN}: {told(row['unknown'])}; ours {told(row['ours'])}; ours if the unknown are: {told(row['ours'] + row['unknown'])}")
        lines.extend(f'    page state, {reason}: {n}' for reason, n in sorted(row['state'].items(), key=lambda kv: -kv[1]))
        lines.append('    ours, by page (port): ' + ', '.join(f'{port} ({n})' for port, n in sorted(row['pages'].items(), key=lambda kv: -kv[1])[:10]))
    return '\n'.join(lines)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    j = sub.add_parser('job'); j.add_argument('out'); j.add_argument('scored')
    t = sub.add_parser('table'); t.add_argument('out'); t.add_argument('readings'); t.add_argument('proof')      # `out`: a pass's out folder
    a = parser.parse_args(argv)
    if a.command == 'job': return dev_loop.write_json(a.out, job(a.scored))
    figure = dev_loop.load(os.path.join(a.out, 'dev-figure.json'))
    totals = {r['build']: r['units'] for r in figure['readings'] if r['reading'] == dev_loop.LINUX}
    reports = {build: os.path.join(a.readings, build, 'report.json') for build in totals}
    print(table_text(table(os.path.join(a.out, 'scored', 'frozen-pages'), reports, dev_loop.load(a.proof), totals)))


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
