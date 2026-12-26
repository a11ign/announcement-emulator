#!/usr/bin/env python3
"""A11-1001: `predict.py` and `cdp.py` were split, and no code changed.

    python3 moved_only.py <base commit>

Every function, method and constant of the two files at <base commit> is in the new files once, and no name is new. Each is compared by `ast.dump`, without its docstring (those that changed are printed: they name a new
file). The allowed differences in code are: a read of `time` is of `clock.time`, `HERE` is one folder further up, `Predictor` and `Cdp` are made of parts, and the imports. The two scripts the page runs are the same
bytes, and no new file has 500 lines. Exits 1 on any other difference.
"""
import ast, glob, hashlib, os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
RUNTIME = 'middleware/runtime'
OLD = {'predict.py': ['predictor/*.py'], 'cdp.py': ['cdp.py', 'page_script.py', 'frame_listening.py', 'resolution.py']}
PARTS = {'predict.py': ('Predictor', 'Snapshots Speaking Alerts PageEvents LostEvents FocusMoves Answers Tabs PageStates Sweeps'.split()), 'cdp.py': ('Cdp', ['FrameListening'])}
NEW_HERE = "os.path.dirname(os.path.dirname(os.path.abspath(__file__)))"
LONGEST = 500


class AsBefore(ast.NodeTransformer):
    """`clock.time` read back as `time`."""
    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name) and node.value.id == 'clock' and node.attr == 'time': return ast.Name('time', node.ctx)
        return self.generic_visit(node)


def without_docstrings(node):
    """The node without any docstring in it, and the docstrings it had."""
    said = []
    for each in ast.walk(node):
        if isinstance(each, (ast.FunctionDef, ast.ClassDef)) and isinstance(each.body[0], ast.Expr) and isinstance(each.body[0].value, ast.Constant) and isinstance(each.body[0].value.value, str):
            said.append(each.body.pop(0).value.value)
    return node, said


def definitions(sources, whole, parts):
    """{name: (dump, docstrings)} of `sources` (path: text), a method as `whole.method` whichever part holds it; and the names given twice."""
    found, twice = {}, []
    def add(name, node):
        node, said = without_docstrings(AsBefore().visit(node))
        if name in found: twice.append(name)
        found[name] = (ast.dump(node), said)
    for path, text in sources.items():
        for node in ast.parse(text, path).body:
            if isinstance(node, ast.ClassDef) and node.name in (whole, *parts):
                for each in node.body:
                    if isinstance(each, (ast.FunctionDef, ast.ClassDef)): add(f'{whole}.{each.name}', each)
                    elif isinstance(each, ast.Assign): add(f'{whole}.{each.targets[0].id}', each)
            elif isinstance(node, (ast.FunctionDef, ast.ClassDef)): add(node.name, node)
            elif isinstance(node, ast.Assign): add(ast.unparse(node.targets[0]), node)
            elif isinstance(node, (ast.For, ast.Expr)) and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)): add(ast.unparse(node), node)
    return found, twice


def script(text, name):
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == name: return hashlib.sha256(node.value.value.encode()).hexdigest()


def of_base(base, old): return subprocess.run(['git', '-C', ROOT, 'show', f'{base}:{RUNTIME}/{old}'], capture_output=True, text=True, check=True).stdout


def of_this_tree(patterns):
    """{path: text} of the files that `patterns` name in the runtime."""
    after = {}
    for path in sorted(path for pattern in patterns for path in glob.glob(os.path.join(ROOT, RUNTIME, pattern))):
        with open(path, encoding='utf-8') as f: after[os.path.relpath(path, ROOT)] = f.read()
    return after


def code_faults(old, before, after):
    """What differs in the code of `old` beyond what is allowed; the allowed differences are printed."""
    whole, parts = PARTS[old]
    was, _ = definitions({old: before}, whole, [])
    now, twice = definitions(after, whole, parts)
    faults = [f'{old}: {name} is given twice' for name in twice]
    faults += [f'{old}: {name} is gone' for name in sorted(set(was) - set(now))]
    faults += [f'{old}: {name} is new' for name in sorted(set(now) - set(was))]
    for name in sorted(set(was) & set(now)):
        if was[name][0] != now[name][0]:
            if name == 'HERE' and ast.dump(ast.parse(f'HERE = {NEW_HERE}').body[0]) == now[name][0]: print(f'allowed: {name} is one folder further up')
            else: faults.append(f'{old}: the code of {name} changed')
        elif was[name][1] != now[name][1]: print(f'docstring: {name}')
    print(f'{old}: {len(was)} definitions compared, in {len(after)} files')
    return faults


def script_faults(before, after):
    """The scripts the page runs that are not the bytes they were."""
    faults = []
    for name in ('LISTENER', 'PAGE_FACTS_JS'):
        if script(before, name) != script(after[f'{RUNTIME}/page_script.py'], name): faults.append(f'{name} is not the same bytes')
        else: print(f'same bytes: {name} {script(before, name)[:16]}')
    return faults


def main(base):
    faults = []
    for old, patterns in OLD.items():
        before, after = of_base(base, old), of_this_tree(patterns)
        faults += code_faults(old, before, after)
        faults += [f'{path} has {len(text.splitlines())} lines' for path, text in after.items() if len(text.splitlines()) >= LONGEST]
        if old == 'cdp.py': faults += script_faults(before, after)
    for fault in faults: print('FAULT', fault)
    print('moved only' if not faults else f'{len(faults)} faults')
    return 1 if faults else 0


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
