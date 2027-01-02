"""Writes a family's pages, and beside each the keys both readers press on it (A11-1298). The same family and seed give the same bytes. No family is known here: a family is one file in `families/`, found by its name.

A family gives `PROPERTIES` (name -> values), `page_of(case)`, `words(case)` (what names the case), `markup(case, name)` with its element under test marked `data-subject`, `keys(case)`, `CSS`, and for check.py `MEASURE` and
`laid_out(case, measured)`. A case is one value of each property."""
import importlib.util, itertools, json, pathlib, random

FAMILIES = pathlib.Path(__file__).resolve().parent / 'families'
VIEWPORT = {'width': 1920, 'height': 1009}      # what the fleet's boxes lay a page out at (capture_viewport.py)
PREFIX = 'case '
WHOLE_PAGE = ('list:', 'walk:')      # a key of these asks the whole page, so it is pressed once for all the cases that ask it; any other is its case's own
MANIFEST, LAYOUT = 'cases.json', 'layout.json'

CSS = """body { margin: 0; font: 14px sans-serif; }
main { display: flex; flex-wrap: wrap; width: 1900px; }
.cell { width: 380px; height: 240px; }
.cell > a { display: block; height: 20px; line-height: 20px; white-space: nowrap; }"""


def load(name, families=FAMILIES):
    path = pathlib.Path(families) / f'{name}.py'
    if not path.is_file(): raise SystemExit(f'rule_pages: there is no family {name} in {families}')
    spec = importlib.util.spec_from_file_location(f'rule_pages_family_{name}', path)
    family = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(family)
    return family


def cases(family):
    return [dict(zip(family.PROPERTIES, values)) for values in itertools.product(*family.PROPERTIES.values())]


def name_of(family, case): return PREFIX + ' '.join(family.words(case))


def pages(family, seed):
    """{page: [(name, case)]}: the cases of each page, in the order the seed gives."""
    every = cases(family)
    names = [name_of(family, case) for case in every]
    if len(set(names)) != len(names): raise ValueError('two cases of the family have one name')
    made = {}
    for name, case in zip(names, every): made.setdefault(family.page_of(case), []).append((name, case))
    for page, on_page in made.items(): random.Random(f'{seed}/{page}').shuffle(on_page)
    return made


def keys_of(family, on_page):
    """The page's keys in order, each with the cases it belongs to: each case's own keys first, case by case, then what is asked of the whole page."""
    own, whole = [], {}
    for name, case in on_page:
        for key in family.keys(case):
            if key.startswith(WHOLE_PAGE): whole.setdefault(key, []).append(name)
            else: own.append({'key': key, 'cases': [name]})
    return own + [{'key': key, 'cases': of} for key, of in whole.items()]


def cell(family, name, case):
    label = name.removeprefix(PREFIX)
    slug = label.replace(' ', '-')
    return (f'<div class="cell" data-case="{name}"><a href="/to/start-{slug}">start {label}</a>{family.markup(case, name)}'
            f'<a href="/to/end-{slug}">end {label}</a></div>')


def html(family, title, on_page):
    cells = '\n'.join(cell(family, name, case) for name, case in on_page)
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>\n{CSS}\n{family.CSS}\n</style></head>\n'
            f'<body><main>\n{cells}\n</main></body></html>\n')


def as_json(value): return json.dumps(value, indent=1) + '\n'


def files(family, family_name, seed):
    """{file name: text} of the whole set: each page, its keys, and the manifest that says which case is on which page."""
    made, listed = {}, []
    for page, on_page in pages(family, seed).items():
        made[f'{page}.html'] = html(family, f'{family_name} {page}', on_page)
        made[f'{page}.keys.json'] = as_json(keys_of(family, on_page))
        listed.append({'page': page, 'cases': [{'name': name, 'values': case} for name, case in on_page]})
    made[MANIFEST] = as_json({'family': family_name, 'seed': seed, 'viewport': VIEWPORT, 'pages': listed})
    return made


def make(family_name, seed, out, families=FAMILIES):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    made = files(load(family_name, families), family_name, seed)
    (out / LAYOUT).unlink(missing_ok=True)      # what a browser said of other pages
    for name, text in made.items(): (out / name).write_bytes(text.encode())
    return made
