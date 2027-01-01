"""A11-876: a few pages of the development set scored BEFORE and AFTER a change, so that a fix is checked on the pages it is for without a full pass. What it prints is of these pages only, never the figure: it writes no
dev-figure.json, no scored/ of a pass and no rate summed over the pages.

    python3 only_pages.py select   <ports | worst:<n> | cause:<name>> [--before <out dir>] [--out <out dir>]   three lines: the BEFORE pass's out dir, the ports asked for, the guard ports beside them
    python3 only_pages.py select   <selector> --replay <recordings dir> [--before <out dir>] [--out <out dir>]   one line: the ports asked for, checked before anything is replayed
    python3 only_pages.py count    <selector> [--before <out dir>]                how many pages `select` would name, asked and guard together
    python3 only_pages.py score    <out dir> --readings <dir> --only <ports | worst:<n> | cause:<name>> [--before <out dir>] [--replay <recordings dir>] [--final <out dir>]
    python3 only_pages.py remember <out dir>                                     names a full pass as the last one on this host, the default BEFORE

`score` reads nothing: both sides are scored now, by this working tree, from their readings (score_round.sh), over the pages asked for and the guard pages (guard-pages.txt). It writes <out dir>/only-pages.txt,
only-pages.json and pass.json, and its working files under <out dir>/only/. The files quote pages: they stay on the host (ADR 0047).

With --replay (replay_pass.sh), BEFORE is by default the recorded reading itself, so that both sides have the same browser input, and the guard is every other saved page of the recordings that were replayed."""
import argparse, collections, concurrent.futures, datetime, glob, json, os, shutil, subprocess, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_loop as loop            # noqa: E402
import host_rounds                 # noqa: E402
import late_kinds                  # noqa: E402
import measure                     # noqa: E402
import replay_pass as replay       # noqa: E402
import round2_records as records   # noqa: E402
import snapshot_homes              # noqa: E402

MW = os.path.dirname(HERE)
ROUNDS = os.path.join(MW, 'results', 'dev-loop', 'rounds.txt')
GUARD_PAGES = os.path.join(HERE, 'guard-pages.txt')
SCORE_ROUND = os.path.join(HERE, 'score_round.sh')
LAST_FULL = os.path.join('.local', 'share', 'a11ign', 'dev-loop-last-full.json')      # under HOME, beside the reading lock: a pass may have a DEV_LOOP_HOME of its own
HEADING = 'These pages only, not the figure'
SIDES = ('before', 'after')
WORST, CAUSE = 'worst:', 'cause:'


class Refused(Exception):
    """What was asked cannot be done: the message says why and, where there is one, what to do instead."""


def load_if_there(path): return loop.load(path) if os.path.exists(path) else {}


def port_of(address): return urllib.parse.urlsplit(address).port


# ---- the pages of the working tree

def set_rounds():
    """The rounds of rounds.txt that `--only` takes a port of: those that judge a fix, and every other round of saved pages (A11-1238)."""
    return [found for found in snapshot_homes.rounds(ROUNDS) if not found.secondary or host_rounds.is_saved(MW, found)]


def listed_pages(round_):
    """The pages of a round, from its committed pages file or, for a round kept on this host, its home's. A kept round whose pages file is not here has none."""
    if not round_.kept: return loop.load(loop.round_pages_file(os.path.join(MW, round_.dir)))
    path = host_rounds.pages_path(MW, round_)
    return loop.load(path) if os.path.exists(path) else {'sample': []}


def set_pages():
    """{sample}: every page of `set_rounds`, as its pages file lists it. No record is read: a caller wants addresses and ports."""
    return {'sample': [page for found in set_rounds() for page in listed_pages(found)['sample']]}


def primary_pages():
    """{sample}: the saved pages of the rounds that judge a fix, which are the ones a guard is chosen from."""
    return {'sample': [page for found in set_rounds() if not found.secondary for page in listed_pages(found)['sample']]}


def guard_ports():
    with open(GUARD_PAGES, encoding='utf-8') as f: return [int(line.split()[0]) for line in f if line.strip() and not line.startswith('#')]


def ports_of(text):
    try: return [int(port) for port in text.split(',')]
    except ValueError: raise Refused(f'{text!r} is neither a list of ports (18527,18521), worst:<n> nor cause:<name>') from None


# ---- which pass is BEFORE

def last_full_file(): return os.path.join(os.path.expanduser('~'), LAST_FULL)


def builds_read(readings):
    """The Chromium builds a readings directory holds a report of, the newest first."""
    return sorted((os.path.basename(os.path.dirname(path)) for path in glob.glob(os.path.join(readings, '*', 'report.json'))), key=lambda build: [int(n) if n.isdigit() else 0 for n in build.split('.')], reverse=True)


def pass_of(out_dir):
    """What a BEFORE is named by: {out, pass, commit, ended, readings} of the pass, or replay, that wrote `out_dir`."""
    told = load_if_there(os.path.join(out_dir, 'pass.json'))
    readings = told.get('readings')
    if not readings: raise Refused(f'{out_dir} has no pass.json that names its readings: it cannot be BEFORE')
    if not builds_read(readings): raise Refused(f'the readings of {out_dir} are gone ({readings}): name another pass with --before <out dir>')
    remembered = load_if_there(last_full_file())
    if remembered.get('out') != out_dir: remembered = {}
    commit = told.get('commit') or load_if_there(os.path.join(readings, 'recordings.json')).get('commit') or remembered.get('commit') or 'unknown'
    ended = remembered.get('endedAt') or ended_at(os.path.join(out_dir, 'pass.json'))
    return {'out': out_dir, 'pass': told.get('pass') or '', 'commit': commit, 'ended': ended, 'readings': readings}


def ended_at(path): return datetime.datetime.fromtimestamp(os.path.getmtime(path), datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def before_of(named):
    """The pass `--before` names, or else the last full one on this host."""
    if named: return pass_of(os.path.abspath(named))
    out = load_if_there(last_full_file()).get('out')
    if not out: raise Refused(f'no full pass is named on this host ({last_full_file()}): give --before <out dir>, or name one with `only_pages.py remember <out dir>`')
    return pass_of(out)


def recorded_pass(recordings):
    """The reading that was recorded, as a BEFORE: it needs no out dir, since both sides are scored now."""
    if not builds_read(recordings): raise Refused(f'{recordings} holds no reading to be BEFORE: name a pass with --before <out dir>')
    index = os.path.join(recordings, replay.RECORDINGS)
    if not os.path.exists(index): raise Refused(f'{recordings} was not read with dev_loop.sh --record: it has no {replay.RECORDINGS}')
    name = os.path.basename(recordings).removeprefix('pass-')
    return {'out': recordings, 'pass': name, 'commit': load_if_there(index).get('commit') or 'unknown', 'ended': ended_at(index), 'readings': recordings}


PREDICTOR_PATHS = [*(f':/middleware/runtime/{name}' for name in replay.PREDICTOR_SIDE), ':/emu', ':/q3', ':(top,exclude,glob)**/test_*']      # what decides a prediction, for git


def listed(names, most=5):
    """The first few names, and how many more there are: a warning is one line a worker reads."""
    return ', '.join(names[:most]) + (f' and {len(names) - most} more' if len(names) > most else '')


def not_main_warnings(commit):
    """Why the recorded reading may not be what `main` predicts: then the difference holds other tickets' changes too."""
    def git(*args): return subprocess.run(['git', '-C', HERE, *args], capture_output=True, text=True)
    sha = commit.partition('+')[0]
    base = git('merge-base', 'HEAD', 'origin/main')
    found = git('diff', '--name-only', sha, base.stdout.strip(), '--', *PREDICTOR_PATHS) if base.returncode == 0 else base
    remedy = 'for a BEFORE of main, run the same --only replay from a checkout of main and give its out dir as --before'
    if found.returncode: return [f'warning: whether the predictor of the recorded reading is main\'s cannot be told ({found.stderr.strip()}); {remedy}']
    changed = found.stdout.split()
    if not changed: return []
    return [f"warning: the predictor differs between the recorded commit and main ({listed(changed)}): the difference below holds those changes too; {remedy}"]


def commit_warnings(commit):
    """Why the BEFORE pass may not be the code this change started from, a line each."""
    sha, _, changes = commit.partition('+')
    if sha == 'unknown': return ['warning: the commit of BEFORE is not known']
    ancestor = subprocess.run(['git', '-C', HERE, 'merge-base', '--is-ancestor', sha, 'HEAD'], capture_output=True).returncode == 0
    return [*([] if ancestor else [f'warning: BEFORE was read at {sha[:10]}, which is not an ancestor of HEAD']), *(['warning: BEFORE was read with uncommitted changes'] if changes else [])]


# ---- which pages

def figure_of(before):
    """The dev-figure.json that `worst:` and `cause:` choose from: BEFORE's where it is a full pass, else the last full pass's."""
    for out in (before['out'], load_if_there(last_full_file()).get('out')):
        if out and os.path.exists(os.path.join(out, 'dev-figure.json')): return loop.load(os.path.join(out, 'dev-figure.json'))
    raise Refused('worst: and cause: choose from a full pass, and neither --before nor the last full pass has a dev-figure.json')


def linux_classes(figure): return [c for r in figure['readings'] if r['reading'] == loop.LINUX for c in r['classes']]


def worst_ports(figure, n):
    """The n pages with the most misses, summed over the builds and the primary rounds; a tie goes to the lower port."""
    misses = collections.Counter()
    for c in linux_classes(figure):
        for address, count in c['pages'].items(): misses[port_of(address)] += count
    misses.pop(None, None)
    return sorted(misses, key=lambda port: (-misses[port], port))[:n]


def cause_ports(figure, name):
    """Every page with the cause `name`: a whole group (`unexplained, stops`), or the part before its comma (`unexplained`)."""
    found = [c for c in linux_classes(figure) if name in (c['group'], c['group'].split(', ')[0])]
    if not found: raise Refused(f"no miss of the pass has the cause {name!r}; its causes are: {'; '.join(sorted({c['group'] for c in linux_classes(figure)}))}")
    return sorted({port_of(address) for c in found for address in c['pages']} - {None})


def chosen_from_figure(selector, before):
    """The pages `worst:<n>` or `cause:<name>` choose. None chosen is refused: a report with no page asked for would read as a clean one."""
    if selector.startswith(WORST):
        n = selector[len(WORST):]
        if not n.isdigit() or int(n) < 1: raise Refused(f'{selector!r}: worst:<n> takes a number of pages')
        chosen = worst_ports(figure_of(before), int(n))
    else: chosen = cause_ports(figure_of(before), selector[len(CAUSE):])
    if not chosen: raise Refused(f'{selector!r} chooses no page: the figure it is chosen from has no Linux miss on a saved page')
    return chosen


def asked_ports(selector, before):
    return chosen_from_figure(selector, before) if selector.startswith((WORST, CAUSE)) else ports_of(selector)


def pages_on(ports):
    """{port: address} of the set's pages served on `ports`; a port the set does not hold is refused."""
    try: narrowed = loop.only_ports(set_pages(), ports)
    except ValueError as refused: raise Refused(str(refused)) from None
    return {port_of(page['address']): page['address'] for page in narrowed['sample']}


def selection(selector, named_before):
    """(before, asked ports, guard ports not asked for). Every page named is one of the set's."""
    before = before_of(named_before)
    asked = asked_ports(selector, before)
    guard = [port for port in guard_ports() if port not in asked]
    pages_on([*asked, *guard])
    return before, asked, guard


def page_count(selector, named_before):
    """How many pages `--only` reads, the asked and the guard ones, each once: the lease is sized by it before it is asked for (A11-947). A list of ports needs no BEFORE; `selection` refuses what is wrong with it later."""
    before = before_of(named_before) if selector.startswith((WORST, CAUSE)) else None
    return len({*asked_ports(selector, before), *guard_ports()})


# ---- a replay (replay_pass.sh): the pages of whole recordings, the recorded reading BEFORE

def replay_selection(selector, recordings, named_before):
    """(before, asked ports). The recorded reading, and a named BEFORE, must hold every page asked for: a page that neither can give is refused before anything of the out dir is touched."""
    recorded = recorded_pass(os.path.abspath(recordings))
    before = before_of(named_before) if named_before else recorded
    asked = asked_ports(selector, before)
    addresses = pages_on(asked)
    hold_every_page(recorded, asked, addresses, why='it holds no recording of it')
    if named_before: hold_every_page(before, asked, addresses, why='it cannot be BEFORE')
    return before, asked


def hold_every_page(of, asked, addresses, why):
    held = ports_tested(of['readings'], builds_read(of['readings']), addresses)
    missing = [port for port in asked if port not in held]
    if missing: raise Refused(f"{of['out']} does not hold the page on port {', '.join(map(str, missing))}: {why}")


def addresses_tested(readings, builds):
    """The addresses that a readings directory's reports hold a test of, in any build."""
    return {spec.get('title', '').removeprefix(replay.WALK) for build in builds for spec in replay.specs_of({'suites': loop.load(os.path.join(readings, build, 'report.json'))['suites']})}


def replayed_guard(readings, builds, asked):
    """(the ports of every other saved page of the replayed reading, how many pages of it are not saved pages of the set and so are not scored)."""
    tested = addresses_tested(readings, builds)
    saved = {page['address']: port_of(page['address']) for page in set_pages()['sample']}
    return sorted(saved[a] for a in tested if a in saved and saved[a] not in asked), sum(a not in saved for a in tested)


def builds_holding(ports, addresses, builds, readings):
    """{port: the builds in which both sides hold a test of its page}: the two builds' workers share the pages out differently, so a guard page can be in one build's replayed recordings alone."""
    tested = {(side, build): ports_tested(readings[side], [build], addresses) for side in SIDES for build in builds}
    return {port: [build for build in builds if all(port in tested[side, build] for side in SIDES)] for port in ports}


# ---- scoring the two sides

def narrowed_rounds(addresses, into):
    """[(round folder, its pages file's entries of `addresses`)], the rounds with none of them left out. The folder of a round kept on this host is made under `into`."""
    found = []
    for round_ in set_rounds():
        listed = listed_pages(round_)
        sample = [page for page in listed['sample'] if page['url'] in addresses]
        if not sample: continue
        folder = os.path.join(MW, round_.dir)
        if round_.kept:
            folder = os.path.join(into, host_rounds.name_of(round_))
            try: host_rounds.make(MW, round_, folder)
            except host_rounds.Refused as refused: raise Refused(str(refused)) from None
        found.append((folder, {**listed, 'sample': sample}))
    return found


def score_side(work, readings, rounds, builds):
    """The rounds scored from `readings` into <work>/work and <work>/scored."""
    for folder, pages in rounds:
        pages_file = os.path.join(work, f'pages-{loop.round_name(folder)}.json')
        loop.write_json(pages_file, pages)
        environment = {name: value for name, value in os.environ.items() if name != 'LINUX_READINGS'}      # one the caller's shell holds is another run's
        done = subprocess.run(['sh', SCORE_ROUND, os.path.abspath(folder), pages_file, os.path.abspath(readings), loop.LINUX, work, *builds], capture_output=True, text=True, env=environment)
        if done.returncode: raise Refused(f'{loop.round_name(folder)} of {readings} was not scored:\n{done.stdout}{done.stderr}')


def misses_of(scored):
    """{(build, address): {(channel, i): the miss}} of a scored round, each miss in the group `round2_records.causes` puts it in. A `page state` entry is outside the figure and no miss."""
    walks, listed = records.fleet_walks(scored), list(records.listed_misses(scored))
    missed = collections.defaultdict(set)
    for build, _, miss, _, _ in listed:
        if miss['channel'] == 'stops': missed[build, miss['address']].add(miss['i'])
    found = collections.defaultdict(dict)
    for build, _, miss, run, page in listed:
        if miss['cause'] == 'page state': continue
        address = miss['address']
        group = records.group_of(miss, run, walks.get(address, []), missed.get((build, address), set()), page)
        found[build, address][miss['channel'], miss['i']] = {'channel': miss['channel'], 'i': miss['i'], 'cause': group, 'expected': miss['expected'], 'predicted': miss['predicted']}
    return found


def round_pages(held_out, scored, addresses, builds, reading):
    """{(build, address): {units, misses} or {not: why}} of the pages of one scored round: `held_out` holds its agreement.json a build, `scored` its records of the misses."""
    found, misses = {}, misses_of(scored)
    for build in builds:
        agreement = loop.load(os.path.join(held_out, build, reading, 'agreement.json'))
        units = collections.defaultdict(set)
        for row in agreement['rows']:
            if row['kind'] == 'fleet-vs-passive': units[row['address']].add((row['channel'], row['i']))
        for address in addresses:
            status = agreement['status'][address]['status']
            found[build, address] = {'units': units[address], 'misses': misses[build, address]} if status == 'comparable' else {'not': status}
    return found


def side_pages(work, rounds, builds):
    """`round_pages` of every page of a scored side."""
    found = {}
    for folder, pages in rounds:
        name = loop.round_name(folder)
        found.update(round_pages(os.path.join(work, 'work', name, 'held-out'), os.path.join(work, 'scored', name), [page['url'] for page in pages['sample']], builds, loop.LINUX))
    return found


def changed_records(before_out, rounds):
    """{address: why} of the pages whose BEFORE cannot be set against this tree's fleet records: A11-872 replaces records, and the units of a page are its record's."""
    found = {}
    for folder, pages in rounds:
        name = loop.round_name(folder)
        kept = next((path for path in (os.path.join(before_out, sub, 'scored', name) for sub in ('', os.path.join('only', 'after'))) if os.path.exists(os.path.join(path, records.MANIFEST))), None)
        then, now = records.manifest_of(kept) if kept else {}, records.manifest_of(folder)
        for page in pages['sample']:
            names = records.names_of(page['url'])
            if not kept: found[page['url']] = 'not comparable, that pass kept no list of the fleet records it was scored against'
            elif any(then.get(n) != now.get(n) for n in names): found[page['url']] = 'not comparable, the fleet record changed'
    return found


# ---- what the pages are scored against

def reader_of(record):
    """(reader, NVDA version, worker code) of a fleet record, each as the record says it: an old record names no reader, only the guidepup that read it."""
    environment = (record.get('capture') or {}).get('environment') or {}
    backend, guidepup = environment.get('screenReaderBackend'), environment.get('guidepupVersion')
    reader = backend or ('guidepup' if guidepup not in (None, '', 'none') else None)
    return reader, environment.get('screenReaderVersion'), environment.get('workerCode')


def fleet_readers(rounds):
    """[{reader, nvda, workerCode, records}] of the fleet records of the pages in `rounds`, the kind with the most records first."""
    found = collections.Counter()
    for folder, pages in rounds:
        held = records.records_in(folder)
        found.update(reader_of(json.loads(held[name])) for page in pages['sample'] for name in records.names_of(page['url']) if name in held)
    return [{'reader': reader, 'nvda': nvda, 'workerCode': code, 'records': count} for (reader, nvda, code), count in sorted(found.items(), key=lambda kind: (-kind[1], str(kind[0])))]


def reader_text(kind):
    reader = f"{kind['reader']} reader" if kind['reader'] else 'reader not said'
    return f"{reader}, NVDA {kind['nvda'] or 'not said'}, worker code {kind['workerCode'] or 'not said'} ({kind['records']} records)"


# ---- before against after

def counts_of(side):
    if 'not' in side: return side
    return {'agreed': len(side['units']) - len(side['misses']), 'units': len(side['units']), 'causes': dict(sorted(collections.Counter(m['cause'] for m in side['misses'].values()).items()))}


def unit_entry(key, miss): return miss or {'channel': key[0], 'i': key[1]}


def compared(before, after):
    """One page in one build: the counts of each side, the misses gained and lost among the units both sides have, and, apart, the units that entered or left the figure (a miss that left it is not a miss fixed)."""
    out = {'before': counts_of(before), 'after': counts_of(after), 'gained': [], 'lost': [], 'entered': [], 'left': []}
    if 'not' in before or 'not' in after: return out
    was, now, both = before['misses'], after['misses'], before['units'] & after['units']
    out['gained'] = [now[key] for key in sorted(now) if key in both and key not in was]
    out['lost'] = [was[key] for key in sorted(was) if key in both and key not in now]
    out['entered'] = [unit_entry(key, now.get(key)) for key in sorted(after['units'] - before['units'])]
    out['left'] = [unit_entry(key, was.get(key)) for key in sorted(before['units'] - after['units'])]
    return out


def compare_pages(builds_of, addresses, sides):
    """One entry a page of `builds_of` ({port: builds}), in its order."""
    return [{'port': port, 'address': addresses[port], 'builds': {build: compared(sides['before'][build, addresses[port]], sides['after'][build, addresses[port]]) for build in builds}} for port, builds in builds_of.items()]


def unchanged(page):
    """Whether a guard page has nothing to show: compared on both sides in every build, no miss gained and the same units in the figure."""
    return all('not' not in c['before'] and 'not' not in c['after'] and not (c['gained'] or c['entered'] or c['left']) for c in [*page['builds'].values(), *page.get('scrolled', {}).values()])


# ---- the report

def side_text(counts): return f"not compared: {counts['not']}" if 'not' in counts else f"{counts['agreed']} of {counts['units']} units"


def miss_text(miss):
    if 'cause' not in miss: return f"{miss['channel']} #{miss['i']}: agreed"
    return f"{miss['channel']} #{miss['i']} ({miss['cause']}): expected {miss['expected']!r}, predicted {miss['predicted']!r}"


def build_lines(build, found):
    before, after = found['before'], found['after']
    lines = [f"  {build}: before {side_text(before)}; after {side_text(after)}"]
    was, now = before.get('causes', {}), after.get('causes', {})
    for cause in sorted({*was, *now}):
        lines.append(f"    {cause}: {'-' if 'not' in before else was.get(cause, 0)} -> {'-' if 'not' in after else now.get(cause, 0)}")
    for key, title in (('gained', 'misses gained'), ('lost', 'misses lost'), ('entered', 'units that entered the figure'), ('left', 'units that left the figure (not fixed)')):
        if found[key]: lines.extend([f'    {title}:', *(f'      {miss_text(miss)}' for miss in found[key])])
    return lines


def page_lines(page):
    scrolled = [line for build, found in page.get('scrolled', {}).items() for line in build_lines(build, found)]
    return [f"{page['port']} {page['address']}", *(line for build, found in page['builds'].items() for line in build_lines(build, found)),
            *(['  with scrollAsNvda on (BEFORE against the same reading\'s `asked` lists):', *(f'  {line}' for line in scrolled)] if scrolled else [])]


def late_lines(readings, builds):
    """The kinds of list each build's walks began later than the box did (late_kinds.py, A11-1230); none where the reading walked at no age."""
    said = {build: late_kinds.said(loop.load(os.path.join(readings, build, 'report.json'))) for build in builds}
    return [line for build, text in said.items() if text for line in ('', f'{build}: {text}')]


def list_lines(lists):
    import scrolled_lists
    return ['', *scrolled_lists.figure_lines(lists['figures'], lists['leftOut'])] if lists else []


def guard_lines(guard, not_read):
    lines = []
    changed = [page for page in guard if not unchanged(page)]
    if guard and not changed: lines.append(f"Guard pages ({', '.join(str(p['port']) for p in guard)}): no miss gained, the same units in the figure (one reading each side).")
    if changed: lines.extend(['Guard pages that changed or were not compared (one reading each side: a page can move by a miss with nothing changed):', *(line for page in changed for line in page_lines(page))])
    if not_read: lines.append(f"Guard pages not read, so not checked: {', '.join(map(str, not_read))}")
    return lines


def report_text(result):
    before = result['before']
    lines = [HEADING, '', f"BEFORE: pass {before['pass'] or '(unnamed)'}, ended {before['ended']}, commit {before['commit'][:10]}, {before['out']}", *result['warnings'], f"AFTER: readings {result['after']}", f"FLEET RECORDS: {'; '.join(map(reader_text, result['fleetRecords']))}", '']
    lines.extend(line for page in result['asked'] for line in page_lines(page))
    lines.extend(['', *guard_lines(result['guard'], result['guardNotRead']), *list_lines(result.get('lists')), *result.get('late', [])])
    return '\n'.join(lines).rstrip()


# ---- the commands

def refuse_a_pass_folder(out_dir):
    if os.path.exists(out_dir) and not os.path.isdir(out_dir): raise Refused(f'{out_dir} is not a directory')
    if any(os.path.exists(os.path.join(out_dir, name)) for name in ('dev-figure.json', 'scored')): raise Refused(f'{out_dir} holds a pass with a figure: give an out dir of its own, so that a few pages are never taken for it')


def ports_tested(readings, builds, addresses):
    """The ports of the pages that a readings directory's reports hold a test of, in any build. A test that failed and left no prediction counts: that page was read, and is shown as not compared."""
    tested = set()
    for build in builds:
        report = loop.load(os.path.join(readings, build, 'report.json'))
        tested.update(port for port, address in addresses.items() if loop.split_report(report, [address])['suites'])
    return tested


def common_builds(before_readings, after_readings):
    """(the builds both sides read, a warning for each build one side alone read): one build is never set against two, since the `chromium build` cause compares the builds with each other."""
    was, now = builds_read(before_readings), builds_read(after_readings)
    both = [build for build in now if build in was]
    if not both: raise Refused(f'BEFORE and AFTER have no build in common (before: {", ".join(was) or "none"}; after: {", ".join(now) or "none"})')
    return both, [f'warning: {build} was read on one side only, and is compared on neither' for build in sorted({*was, *now} - {*both})]


def scored_sides(out_dir, readings_of, rounds, builds):
    """{side: side_pages}, the two sides scored side by side under <out dir>/only/."""
    works = {side: os.path.join(out_dir, 'only', side) for side in SIDES}
    for work in works.values(): shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    # a round no page of which a side read has nothing to score there: a BEFORE pass made before the round was in the set, or without --also (A11-1238)
    held = {side: held_rounds(readings_of[side], rounds, builds) for side in SIDES}
    with concurrent.futures.ThreadPoolExecutor() as pool:
        for done in [pool.submit(score_side, works[side], readings_of[side], held[side], builds) for side in SIDES]: done.result()
    sides = {side: side_pages(works[side], held[side], builds) for side in SIDES}
    for side in SIDES:
        for _, pages in rounds:
            for page in pages['sample']:
                for build in builds: sides[side].setdefault((build, page['url']), {'not': 'not read'})
    return sides


def held_rounds(readings, rounds, builds):
    """The rounds to score from these readings: every committed one, and a kept one where they hold a test of some page of it."""
    tested = set()
    for build in builds:
        report = loop.load(os.path.join(readings, build, 'report.json'))
        tested.update(folder for folder, pages in rounds if loop.split_report(report, [page['url'] for page in pages['sample']])['suites'])
    return [(folder, pages) for folder, pages in rounds if folder in tested or not is_made(folder)]


def is_made(folder):
    """Whether the folder is one made of links for a round kept on this host (host_rounds.py)."""
    return os.path.islink(os.path.join(folder, records.ARCHIVE))


def scored_scrolled(out_dir, readings, rounds, builds):
    """(the pages of the readings scored with their `asked` lists standing as the load's, {build: the pages with no `asked` sweep}) (A11-1127). Nothing is scored where no page has one."""
    import scrolled_lists      # it reads a scored side as this script does
    work = os.path.join(out_dir, 'only', 'scrolled')
    shutil.rmtree(work, ignore_errors=True)
    addresses = {page['url'] for _, pages in rounds for page in pages['sample']}
    left_out = scrolled_lists.copy(readings, os.path.join(work, 'readings'), builds)
    left_out = {build: [address for address in pages if address in addresses] for build, pages in left_out.items()}
    if all(set(pages) >= addresses for pages in left_out.values()): return {}, left_out
    score_side(work, os.path.join(work, 'readings'), rounds, builds)
    return side_pages(work, rounds, builds), left_out


def with_scrolled(result, sides, on, left_out):
    """Adds to `result` what `scrollAsNvda` gives from the same AFTER reading: both list figures, and each page's units against BEFORE with the option on."""
    import scrolled_lists
    result['lists'] = {'figures': scrolled_lists.figures(sides['after'], on, left_out), 'leftOut': left_out}
    for page in [*result['asked'], *result['guard']]:
        page['scrolled'] = {build: compared(sides['before'][build, page['address']], on[build, page['address']]) for build in page['builds']
                            if (build, page['address']) in on and page['address'] not in left_out.get(build, ())}
    return result


def refuse_out_dir(out_dir, before):
    refuse_a_pass_folder(out_dir)
    # <out dir>.unfinished is where a run into <out dir> works (A11-874): it is removed as the run starts
    if os.path.realpath(before['out']) in (os.path.realpath(out_dir), os.path.realpath(out_dir + '.unfinished')): raise Refused(f'{out_dir} is the BEFORE pass itself: give an out dir of its own, so that nothing of BEFORE is written over')


def chosen_to_score(readings, selector, named_before):
    """(before, asked ports, guard ports, builds, warnings) of a score of readings: the guard is guard-pages.txt."""
    before, asked, guard = selection(selector, named_before)
    return before, asked, guard, *common_builds(before['readings'], readings)


def chosen_of_a_replay(readings, selector, named_before, recordings):
    """The same of a replay of `recordings`: the guard is every other saved page that was replayed."""
    before, asked = replay_selection(selector, recordings, named_before)
    builds, warnings = common_builds(before['readings'], readings)
    guard, unscored = replayed_guard(readings, builds, asked)
    if unscored: warnings.append(f'warning: {unscored} pages of the replayed recordings are not saved pages of the set, and are not scored')
    return before, asked, guard, builds, warnings


def score(out_dir, readings, selector, named_before=None, recordings=None, final=None):
    """Scores both sides, writes the report under `out_dir` and returns its text. `recordings` marks the readings as a replay of them. `final` is the folder `out_dir` is moved into (A11-874): the report names the readings where they will be."""
    out_dir, readings = os.path.abspath(out_dir), os.path.abspath(readings)
    refuse_a_pass_folder(out_dir)
    before, asked, guard, builds, warnings = chosen_of_a_replay(readings, selector, named_before, recordings) if recordings else chosen_to_score(readings, selector, named_before)
    refuse_out_dir(out_dir, before)
    addresses = pages_on([*asked, *guard])
    # a replay's builds do not all hold the same pages: the two builds' workers share them out differently, and a cut recording (A11-970) has lost its last ones
    recorded = recordings and not named_before      # the recorded reading is scored against the same records as its replay, over the same browser input: there is no earlier scoring to differ from
    sources = {'before': before['readings'], 'after': readings}
    if recorded: sources['before'] = replay.recorded_to_the_cut(before['readings'], readings, os.path.join(out_dir, 'replayed-before'))      # A11-970
    def holding(ports):
        return builds_holding(ports, addresses, builds, sources) if recordings else {port: builds for port in ports}
    asked_builds, guard_builds = holding(asked), holding(guard)
    tested = ports_tested(readings, builds, addresses)
    guard_not_read = [port for port in guard if port not in tested or not guard_builds[port]]
    guard = [port for port in guard if port not in guard_not_read]
    os.makedirs(out_dir, exist_ok=True)
    rounds = narrowed_rounds({addresses[port] for port in [*asked, *guard]}, os.path.join(out_dir, 'only', 'rounds'))
    for name in ('only-pages.txt', 'only-pages.json'):      # an earlier run's report must not stand for this one, where this one is refused
        if os.path.exists(os.path.join(out_dir, name)): os.remove(os.path.join(out_dir, name))
    sides = scored_sides(out_dir, sources, rounds, builds)
    for address, why in ({} if recorded else changed_records(before['out'], rounds)).items():
        for build in builds:
            if sides['before'][build, address] != {'not': 'not read'}: sides['before'][build, address] = {'not': why}
    earlier = not_main_warnings(before['commit']) if recorded else []
    named = os.path.join(os.path.abspath(final), os.path.relpath(readings, out_dir)) if final else readings
    result = {'note': HEADING, 'before': before, 'after': named, 'builds': builds, 'warnings': [*commit_warnings(before['commit']), *earlier, *warnings], 'fleetRecords': fleet_readers(rounds),
              'asked': compare_pages(asked_builds, addresses, sides), 'guard': compare_pages({port: guard_builds[port] for port in guard}, addresses, sides), 'guardNotRead': guard_not_read, 'late': late_lines(readings, builds)}
    on, left_out = scored_scrolled(out_dir, readings, rounds, builds)
    return write_report(out_dir, with_scrolled(result, sides, on, left_out) if on else result)      # readings made without the option are reported as before


def write_report(out_dir, result):
    text = report_text(result)
    loop.write_json(os.path.join(out_dir, 'only-pages.json'), result)
    with open(os.path.join(out_dir, 'only-pages.txt'), 'w', encoding='utf-8') as f: f.write(text + '\n')
    told = load_if_there(os.path.join(out_dir, 'pass.json'))
    loop.write_json(os.path.join(out_dir, 'pass.json'), {**told, 'only': ','.join(str(page['port']) for page in result['asked']), 'readings': result['after'], 'before': result['before']['out']})
    return text


def unscored_builds(out_dir, readings, figure):
    """The builds a pass set out to read (it wrote read-<build>.log), recorded or kept a reading of, that its figure has no Linux reading of."""
    tried = {os.path.basename(path)[len('read-'):-len('.log')] for path in glob.glob(os.path.join(out_dir, 'read-*.log'))}
    recorded = load_if_there(os.path.join(readings, 'recordings.json')).get('builds', {})
    scored = {r['build'] for r in figure['readings'] if r['reading'] == loop.LINUX}
    return sorted({*tried, *recorded, *builds_read(readings)} - scored)


def remember(out_dir):
    """Names the full pass in `out_dir` as the last one on this host."""
    out_dir = os.path.abspath(out_dir)
    told = load_if_there(os.path.join(out_dir, 'pass.json'))
    figure = load_if_there(os.path.join(out_dir, 'dev-figure.json'))
    if not told or not figure: raise Refused(f'{out_dir} holds no pass with a figure')
    if told.get('only') or told.get('replay') or told.get('scoreOnly'): raise Refused(f'{out_dir} is not a full pass that read its pages (an --only run, a replay or a score-only run)')
    readings = told.get('readings') or ''
    if not builds_read(readings): raise Refused(f'the readings of {out_dir} are gone ({readings})')
    unscored = unscored_builds(out_dir, readings, figure)
    if unscored: raise Refused(f"{out_dir} did not read and score every build: no figure of {', '.join(unscored)}")
    commit = told.get('commit') or load_if_there(os.path.join(readings, 'recordings.json')).get('commit') or 'unknown'
    path = last_full_file()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = f'{path}.{os.getpid()}.new'      # a name of its own: two full passes may end at once (A11-1197)
    loop.write_json(new, {'out': out_dir, 'pass': told.get('pass') or '', 'commit': commit, 'endedAt': ended_at(os.path.join(out_dir, 'dev-figure.json')), 'reason': told.get('full') or ''})
    os.replace(new, path)
    return f'{out_dir} is the last full pass on this host ({path})'


def command_line():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    s = sub.add_parser('select'); s.add_argument('selector'); s.add_argument('--before'); s.add_argument('--replay'); s.add_argument('--out')
    c = sub.add_parser('score'); c.add_argument('out'); c.add_argument('--readings', required=True); c.add_argument('--only', required=True); c.add_argument('--before')
    c.add_argument('--replay', help='the recordings that the readings are a replay of')
    c.add_argument('--final', help='the folder the out folder is moved into')
    n = sub.add_parser('count'); n.add_argument('selector'); n.add_argument('--before')
    sub.add_parser('remember').add_argument('out')
    return ap


def main(argv):
    a = command_line().parse_args(argv)
    try:
        if a.command == 'select' and a.replay:
            before, asked = replay_selection(a.selector, a.replay, a.before)
            if a.out: refuse_out_dir(os.path.abspath(a.out), before)
            print(','.join(map(str, asked)))
        elif a.command == 'select':
            before, asked, guard = selection(a.selector, a.before)
            if a.out: refuse_out_dir(os.path.abspath(a.out), before)
            print(f'--only: {len(asked)} pages asked for, {len(guard)} guard pages beside them', file=sys.stderr)
            print('\n'.join([before['out'], ','.join(map(str, asked)), ','.join(map(str, guard))]))
        elif a.command == 'count': print(page_count(a.selector, a.before))
        elif a.command == 'score': print(score(a.out, a.readings, a.only, a.before, a.replay, a.final))
        else: print(remember(a.out))
    except (Refused, OSError, ValueError) as refused:      # ValueError: a file that is not the JSON it should be
        print(f'only_pages.py: {refused}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
