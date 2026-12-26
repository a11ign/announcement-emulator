#!/usr/bin/env python3
"""A11-1001: how many pairs of the last 40 fixes to the files a step split (`moved_only.py`: by the base) changed one file, before the split and after it.

    python3 fix_pairs.py <base commit> [--subjects any|fix]

A fix is the commits of one ticket key that changed one of those files (a commit with no key counts alone). `--subjects fix` counts only the commits whose subject starts `fix`; the default counts them all. Each changed line is mapped to the
top-level name or method that held it at that commit, and the name to the file that holds it now. A line in no definition (an import, the header) is left out, as is a name that is gone. Two fixes meet where their
sets of files share one. Reads git and the files of this tree; prints counts, and for each new file the pairs that meet in it.
"""
import ast, collections, itertools, os, re, subprocess, sys, warnings

import glob

from moved_only import PARTS, ROOT, RUNTIME, split_of

warnings.simplefilter('ignore', SyntaxWarning)      # an earlier commit's docstrings

FIXES = 40
HUNK = re.compile(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', re.M)


def git(*args): return subprocess.run(['git', '-C', ROOT, *args], capture_output=True, text=True, check=True).stdout


def spans(text, whole, parts):
    """(first line, last line, name) of each definition, a method as `whole.method`."""
    def lines(node): return min([node.lineno, *(d.lineno for d in getattr(node, 'decorator_list', []))]), node.end_lineno
    for node in ast.parse(text).body:
        if isinstance(node, ast.ClassDef) and node.name in (whole, *parts):
            for each in node.body:
                if isinstance(each, ast.FunctionDef): yield (*lines(each), f'{whole}.{each.name}')
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)): yield (*lines(node), node.name)
        elif isinstance(node, ast.Assign): yield (*lines(node), ast.unparse(node.targets[0]))


def places(split):
    """{(old file, name): the file of this tree that holds it}."""
    found = {}
    for old, patterns in split.items():
        whole, parts = PARTS[old]
        for path in sorted(p for pattern in patterns for p in glob.glob(os.path.join(ROOT, RUNTIME, pattern))):
            with open(path, encoding='utf-8') as f:
                for _, _, name in spans(f.read(), whole, parts): found[old, name] = os.path.relpath(path, os.path.join(ROOT, RUNTIME))
    return found


def touched(sha, old):
    """The names of `old` that commit `sha` changed."""
    patch = git('show', '--unified=0', '--format=', sha, '--', f'{RUNTIME}/{old}')
    if not patch: return set()
    at = list(spans(git('show', f'{sha}:{RUNTIME}/{old}'), PARTS[old][0], []))
    changed = set()
    for first, count in HUNK.findall(patch):
        first, count = int(first), int(count or 1)
        for line in range(first, first + max(count, 1)): changed.update(name for start, end, name in at if start <= line <= end)
    return changed


def last_fixes(base, subjects, split):
    """[(key, {(old file, name)})], newest first."""
    paths = [f'{RUNTIME}/{old}' for old in split]
    fixes = collections.OrderedDict()
    for row in git('log', '--no-merges', '--format=%H%x09%s', base, '--', *paths).splitlines():
        sha, subject = row.split('\t', 1)
        if subjects == 'fix' and not subject.startswith('fix'): continue
        ticket = re.search(r'\ba11-\d+\b', subject, re.IGNORECASE)
        key = ticket.group().upper() if ticket else sha
        if key not in fixes and len(fixes) == FIXES: continue
        fixes.setdefault(key, set()).update((old, name) for old in split for name in touched(sha, old))
    return list(fixes.items())


def main(argv):
    base, subjects = argv[0], argv[argv.index('--subjects') + 1] if '--subjects' in argv else 'any'
    split = split_of(base)
    now = places(split)
    fixes = last_fixes(base, subjects, split)
    before = [{old for old, _ in names} for _, names in fixes]
    after = [{now[name] for name in names if name in now} for _, names in fixes]
    pairs = list(itertools.combinations(range(len(fixes)), 2))
    print(f'{len(fixes)} fixes, {len(pairs)} pairs')
    for label, files in (('before', before), ('after', after)): print(f'{label}: {sum(1 for a, b in pairs if files[a] & files[b])} pairs meet in one file')
    print('after, by file (fixes that changed it, pairs that meet in it):')
    changed = collections.Counter(path for files in after for path in files)
    for path, count in changed.most_common(): print(f'  {path}\t{count}\t{count * (count - 1) // 2}')


if __name__ == '__main__': main(sys.argv[1:])
