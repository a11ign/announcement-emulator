"""The two readers on every development page (A11-1050).

    python3 -m two_readers design  <out.json> [--jobs <dir> --bind <address> --boxes <names> --trial <package@version>]
    python3 -m two_readers check   <jobs dir> --code <worker code> ... --homes <page home> ... [--retries <job id> ...]
    python3 -m two_readers compare <jobs dir> --code <worker code> ... --homes <page home> ... [--retries <job id> ...] [--sides reader|code [--reader <reader>]] --out <report.json> --detail <words.json> [--a-side <n>] [--records <dir>] [--reasons <reasons.json>] [--keys]
    python3 -m two_readers reason  <reasons.json> --report <report.json> --page <port> [--unit <channel> <number>] --by <role> --why <text> --evidence <capture> ...
    python3 -m two_readers records <jobs dir> --code <worker code> ... --homes <page home> ... [--retries <job id> ...] --out <records.json> --detail <words.json> [--assigned <left-over.json>] [--banner-ports <ports.json>]

`compare` gives a reason for every page and unit that is not alike (two_readers.reasons). `reason` stores a person's beside them, with the captures it rests on, and `compare --reasons` carries it into the report; its `--why` goes into the public report, so it holds no page text.
`compare` also runs `explain` (two_readers.explain) on every unit that separates the readers, into `explain/` beside `--detail`.
`--keys` also presses each side's own keys on the saved page in plain Chromium (two_readers.keys), for every unit that separates the sides and follows key presses: it opens a browser on this host.
`--code` takes every worker version whose captures count. `--sides code` sets two versions of one reader against each other in place of the two readers: exactly two codes, and `--reader` where the jobs hold both readers.
Run from middleware/agreement. `<jobs dir>` holds the folders `fleet job fetch` wrote. What `--out` writes names a unit by port, channel and number and holds no page text; `--detail` holds the words and stays on the host (ADR 0047)."""
import argparse, json, os, sys

import served_by

from two_readers import captures, channels, check, compare, design, reasons, records


def read(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write(path, value):
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f, indent=1, ensure_ascii=False); f.write('\n')


def counted_of(a, current):
    logs = [served_by.read_log(os.path.join(home, served_by.LOG)) for home in a.homes]
    found = captures.load(captures.job_folders(a.jobs))
    if not found: sys.exit(f'two_readers: no fetched job under {a.jobs}')
    return check.check(found, a.code, current, logs, set(a.retries))


def do_design(a):
    plan = design.design(design.development_pages())
    write(a.out, plan)
    print(f"{len(plan['compared'])} pages compared, {len(plan['batches'])} batches in {plan['batches'][-1]['part']} parts")
    if a.jobs:
        if not (a.bind and a.boxes and a.trial): sys.exit('two_readers design: --jobs needs --bind, --boxes and --trial')
        print('\n'.join(design.job_files(plan, a.jobs, a.bind, a.boxes, a.trial)))


def do_check(a):
    counted, refused, retries = counted_of(a, records.current())
    for row in refused: print(f"{row['capture'].name}: {'; '.join(map(reasons.public_refusal, row['reasons']))}")
    print(f'{sum(len(c) for by_reader in counted.values() for c in by_reader.values())} captures count, {len(refused)} do not; {len(retries)} to try again on the same box:')
    for retry in retries: print(f"  {retry['port']} {retry['reader']} {retry['box']}")
    print(f'refused for the Edge notice, by reader: {check.edge_notice_count(refused)}')


def sides_of(a, counted):
    """What is compared: the two readers, or two worker versions of one reader. Exits where `--sides code` cannot name them."""
    if a.sides == 'reader':
        if a.reader: sys.exit('two_readers compare: --reader goes with --sides code')
        return captures.Sides()
    if len(a.code) != 2: sys.exit(f'two_readers compare: --sides code takes exactly two codes, not {len(a.code)}')
    held = sorted({reader for by_reader in counted.values() for reader, found in by_reader.items() if found})
    if not a.reader and len(held) != 1: sys.exit(f"two_readers compare: --sides code compares one reader, and the counted captures are of {' and '.join(held) or 'none'}: name one with --reader")
    return captures.Sides(tuple(sorted(a.code)), a.reader or held[0])


def do_compare(a):
    stored = read(a.reasons) if a.reasons else []
    counted, refused, _ = counted_of(a, records.current())
    sides = sides_of(a, counted)
    counted = sides.split(counted)
    plan = design.design(design.development_pages())
    from two_readers import keys, page_code      # these read pace, which reads this module
    homes = [*a.homes, *page_code.known_homes()]
    pressed = keys.Keys(homes) if a.keys else None
    report, words = compare.compare(counted, plan['compared'], a_side=a.a_side, refused=refused, sides=sides, pressed=pressed)
    report['refused for the Edge notice'] = check.edge_notice_count(refused)
    reasons.carry(report, stored)
    write(a.out, report); write(a.detail, words)
    explain_apart(a, report, counted, sides, homes, pressed)
    print(json.dumps({key: report[key] for key in ('verdicts', 'units', 'failed probes', 'read again', 'how often', 'worker codes')}, indent=1))
    print_left_out(report)


def print_left_out(report):
    """Each page that is not compared with its reason and the captures it rests on, and each stored reason that no longer fits. No page text."""
    for port, page in report['pages'].items():
        if page['verdict'] != 'not compared': continue
        print(f"page {port} not compared: {page['reason']['why']}")
        for one in page['reason']['evidence']: print(f"  {one['capture']}: {one['why']}")
    for entry in report.get(reasons.NOT_APPLIED, []): print(f"a reason of {entry['role']} was not applied: {entry['why not']}", file=sys.stderr)


def do_reason(a):
    unit = None
    if a.unit:
        channel, number = a.unit
        if channel not in channels.CHANNELS or not number.isdigit(): sys.exit(f"two_readers reason: --unit takes a channel ({', '.join(channels.CHANNELS)}) and a number")
        unit = (channel, int(number))
    stored = read(a.reasons) if os.path.exists(a.reasons) else []
    try: entry = reasons.of_a_person(read(a.report), a.page, unit, a.by, a.why, a.evidence)
    except ValueError as e: sys.exit(f'two_readers reason: {e}')
    write(a.reasons, [*stored, entry])


def explain_apart(a, report, counted, sides, homes, pressed):
    """The first step for every unit that separates the sides, before anyone asks for box time."""
    from two_readers import explain      # explain reads pace, which reads this module
    out = os.path.join(os.path.dirname(os.path.abspath(a.detail)), 'explain')
    failed = explain.of_comparison(report.get('differences', []), counted, a.jobs, a.records or explain.RECORDS, homes, out, sides, pressed)
    for line in failed: print(line, file=sys.stderr)


def do_records(a):
    current = records.current()
    counted, _, _ = counted_of(a, current)
    report = records.report(counted, current, read(a.assigned) if a.assigned else None, read(a.banner_ports) if a.banner_ports else None)
    write(a.out, records.public(report)); write(a.detail, report)
    print(json.dumps(report['to replace by what was left over']))


def main(argv):
    ap = argparse.ArgumentParser(prog='two_readers', description=__doc__.split('\n\n')[0])
    commands = ap.add_subparsers(dest='command', required=True)
    d = commands.add_parser('design'); d.add_argument('out'); d.add_argument('--jobs'); d.add_argument('--bind'); d.add_argument('--boxes'); d.add_argument('--trial'); d.set_defaults(run=do_design)
    for name, run in (('check', do_check), ('compare', do_compare), ('records', do_records)):
        c = commands.add_parser(name); c.add_argument('jobs'); c.add_argument('--code', nargs='+', action='extend', required=True); c.add_argument('--homes', nargs='+', required=True); c.add_argument('--retries', nargs='+', default=[], help='the jobs that are second tries'); c.set_defaults(run=run)
        if name != 'check': c.add_argument('--out', required=True); c.add_argument('--detail', required=True)
        if name == 'compare': c.add_argument('--a-side', type=int, default=compare.CAPTURES_A_SIDE, help='counted captures a reader a page needs')
        if name == 'compare': c.add_argument('--records', help="the folder of kept captures that `explain` takes further evidence from")
        if name == 'compare': c.add_argument('--reasons', help="the file of persons' reasons that `reason` wrote")
        if name == 'compare': c.add_argument('--keys', action='store_true', help="press each side's keys in plain Chromium")
        if name == 'compare': c.add_argument('--sides', choices=('reader', 'code'), default='reader', help='what is set against what')
        if name == 'compare': c.add_argument('--reader', choices=design.READERS, help='with --sides code, the reader whose versions are compared')
        if name == 'records': c.add_argument('--assigned'); c.add_argument('--banner-ports')
    r = commands.add_parser('reason'); r.add_argument('reasons'); r.add_argument('--report', required=True); r.add_argument('--page', type=int, required=True); r.add_argument('--unit', nargs=2, metavar=('CHANNEL', 'NUMBER'))
    r.add_argument('--by', required=True, help='the role of who gives it'); r.add_argument('--why', required=True, help='goes into the public report: no page text'); r.add_argument('--evidence', nargs='+', required=True, help="captures by name, as the report lists them"); r.set_defaults(run=do_reason)
    a = ap.parse_args(argv)
    if 'code' in a: a.code = set(a.code)
    a.run(a)


if __name__ == '__main__': main(sys.argv[1:])
