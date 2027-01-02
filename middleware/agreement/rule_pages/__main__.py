"""`python3 -m rule_pages make <family> --seed <n> --out <dir>` writes the pages and their keys; `python3 -m rule_pages check <dir> [--chrome <path>]` asks the browser whether each case is laid out as meant
(A11-1298).
`nvda` and `foresay` put what each reader said of the pages beside them, `fixtures` makes the reads Foresay is run on with no browser, and `compare` says which cases differ. From middleware/agreement."""
import argparse, pathlib

from rule_pages import check, make

FIGURE = pathlib.Path(__file__).resolve().parent / 'figure.json'


def arguments():
    parser = argparse.ArgumentParser(prog='rule_pages')
    commands = parser.add_subparsers(dest='command', required=True)
    making = commands.add_parser('make', help="write a family's pages and keys")
    making.add_argument('family')
    making.add_argument('--seed', type=int, required=True)
    making.add_argument('--out', required=True)
    checking = commands.add_parser('check', help='ask the browser whether each case is laid out as meant')
    checking.add_argument('out')
    checking.add_argument('--chrome', default=check.installed_chrome())
    for command, source, what in (('nvda', 'job', "keep what NVDA said in a fetched fleet job's captures"), ('foresay', 'report', "keep what Foresay said in the corpus project's report")):
        keeping = commands.add_parser(command, help=what)
        keeping.add_argument(source)
        if command == 'foresay': keeping.add_argument('--build', required=True)
        keeping.add_argument('--out', required=True)
    reading = commands.add_parser('fixtures', help='read each page over DevTools, for the test with no browser')
    reading.add_argument('pages')
    reading.add_argument('--out', required=True)
    reading.add_argument('--chrome', default=check.installed_chrome())
    comparing = commands.add_parser('compare', help='say which cases NVDA and Foresay answer differently')
    comparing.add_argument('results')
    comparing.add_argument('--pages', required=True)
    comparing.add_argument('--figure', default=str(FIGURE))
    return parser


def main(argv=None):
    asked = arguments().parse_args(argv)
    if asked.command in ('nvda', 'foresay'): return keep(asked)
    if asked.command == 'compare': return say(asked)
    if asked.command == 'make':
        written = make.make(asked.family, asked.seed, asked.out)
        print(f"{sum(name.endswith('.html') for name in written)} pages in {asked.out}")
        return
    if not asked.chrome: raise SystemExit('rule_pages: no Chrome found; name one with --chrome')
    if asked.command == 'fixtures':
        from rule_pages import fixtures
        print(f'{fixtures.make_fixtures(asked.pages, asked.chrome, asked.out)} read {asked.pages} into {asked.out}')
        return
    answer = check.check(asked.out, asked.chrome)
    print(f"{answer['browser']}: {answer['laidOut']} of {answer['cases']} cases are laid out as meant")
    for each in answer['notLaidOut']: print(f"not counted: {each['case']} ({each['page']}): {each['why']}")


def keep(asked):
    from rule_pages import heard     # the measure's own reading of both sides, which reads NVDA's source where there is one
    said = heard.nvda(asked.job) if asked.command == 'nvda' else heard.foresay(asked.report, asked.build)
    pathlib.Path(asked.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(asked.out).write_bytes(make.as_json(said).encode())
    print(f"{len(said['pages'])} pages into {asked.out}")


def say(asked):
    from rule_pages import compare
    for build, compared in compare.compare(asked.results, asked.pages, asked.figure).items():
        print(f"{build}: {', '.join(f'{name} {value}' for name, value in compare.counts(compared).items())}")
        print(f"smallest condition: {compared['condition']}")
        for each in compared['differences']: print(f"  {each['case'] or 'the page ' + each['page']} [{each['key']}] {each['kind']}: NVDA {each['nvda']} / Foresay {each['foresay']}")


if __name__ == '__main__': main()
