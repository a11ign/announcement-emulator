"""The two readers on every development page (A11-1050).

    python3 -m two_readers design  <out.json> [--jobs <dir> --bind <address> --boxes <names> --trial <package@version>]
    python3 -m two_readers check   <jobs dir> --code <worker code> --homes <page home> ... [--retries <job id> ...]
    python3 -m two_readers compare <jobs dir> --code <worker code> --homes <page home> ... [--retries <job id> ...] --out <report.json> --detail <words.json> [--a-side <n>] [--records <dir>]
    python3 -m two_readers records <jobs dir> --code <worker code> --homes <page home> ... [--retries <job id> ...] --out <records.json> --detail <words.json> [--assigned <left-over.json>] [--banner-ports <ports.json>]

`compare` also runs `explain` (two_readers.explain) on every unit that separates the readers, into `explain/` beside `--detail`.
Run from middleware/agreement. `<jobs dir>` holds the folders `fleet job fetch` wrote. What `--out` writes names a unit by port, channel and number and holds no page text; `--detail` holds the words and stays on the host (ADR 0047)."""
import argparse, json, os, sys

import served_by

from two_readers import captures, check, compare, design, records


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
    print(f"{len(plan['compared'])} pages compared, {len(plan['apart'])} apart, {len(plan['batches'])} batches in {plan['batches'][-1]['part']} parts")
    if a.jobs:
        if not (a.bind and a.boxes and a.trial): sys.exit('two_readers design: --jobs needs --bind, --boxes and --trial')
        print('\n'.join(design.job_files(plan, a.jobs, a.bind, a.boxes, a.trial)))


def do_check(a):
    counted, refused, retries = counted_of(a, records.current())
    for row in refused: print(f"{row['capture'].name}: {'; '.join(row['reasons'])}")
    print(f'{sum(len(c) for by_reader in counted.values() for c in by_reader.values())} captures count, {len(refused)} do not; {len(retries)} to try again on the same box:')
    for retry in retries: print(f"  {retry['port']} {retry['reader']} {retry['box']}")
    print(f'refused for the Edge notice, by reader: {check.edge_notice_count(refused)}')


def do_compare(a):
    counted, refused, _ = counted_of(a, records.current())
    plan = design.design(design.development_pages())
    report, words = compare.compare(counted, plan['compared'], plan['apart'], a_side=a.a_side)
    report['refused for the Edge notice'] = check.edge_notice_count(refused)
    write(a.out, report); write(a.detail, words)
    explain_apart(a, report, counted)
    print(json.dumps({key: report[key] for key in ('verdicts', 'units', 'failed probes', 'read again', 'how often')}, indent=1))


def explain_apart(a, report, counted):
    """The first step for every unit that separates the readers, before anyone asks for box time."""
    from two_readers import explain, page_code      # explain reads pace, which reads this module
    out = os.path.join(os.path.dirname(os.path.abspath(a.detail)), 'explain')
    failed = explain.of_comparison(report.get('differences', []), counted, a.jobs, a.records or explain.RECORDS, [*a.homes, *page_code.known_homes()], out)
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
        c = commands.add_parser(name); c.add_argument('jobs'); c.add_argument('--code', required=True); c.add_argument('--homes', nargs='+', required=True); c.add_argument('--retries', nargs='+', default=[], help='the jobs that are second tries'); c.set_defaults(run=run)
        if name != 'check': c.add_argument('--out', required=True); c.add_argument('--detail', required=True)
        if name == 'compare': c.add_argument('--a-side', type=int, default=compare.CAPTURES_A_SIDE, help='counted captures a reader a page needs')
        if name == 'compare': c.add_argument('--records', help="the folder of kept captures that `explain` takes further evidence from")
        if name == 'records': c.add_argument('--assigned'); c.add_argument('--banner-ports')
    a = ap.parse_args(argv)
    a.run(a)


if __name__ == '__main__': main(sys.argv[1:])
