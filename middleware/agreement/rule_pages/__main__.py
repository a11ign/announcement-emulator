"""`python3 -m rule_pages make <family> --seed <n> --out <dir>` writes the pages and their keys; `python3 -m rule_pages check <dir> [--chrome <path>]` asks the browser whether each case is laid out as meant
(A11-1298). From middleware/agreement."""
import argparse

from rule_pages import check, make


def main(argv=None):
    parser = argparse.ArgumentParser(prog='rule_pages')
    commands = parser.add_subparsers(dest='command', required=True)
    making = commands.add_parser('make', help="write a family's pages and keys")
    making.add_argument('family')
    making.add_argument('--seed', type=int, required=True)
    making.add_argument('--out', required=True)
    checking = commands.add_parser('check', help='ask the browser whether each case is laid out as meant')
    checking.add_argument('out')
    checking.add_argument('--chrome', default=check.installed_chrome())
    asked = parser.parse_args(argv)
    if asked.command == 'make':
        written = make.make(asked.family, asked.seed, asked.out)
        print(f"{sum(name.endswith('.html') for name in written)} pages in {asked.out}")
        return
    if not asked.chrome: raise SystemExit('rule_pages: no Chrome found; name one with --chrome')
    answer = check.check(asked.out, asked.chrome)
    print(f"{answer['browser']}: {answer['laidOut']} of {answer['cases']} cases are laid out as meant")
    for each in answer['notLaidOut']: print(f"not counted: {each['case']} ({each['page']}): {each['why']}")


if __name__ == '__main__': main()
