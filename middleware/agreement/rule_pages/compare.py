"""Which cases of a set NVDA and Foresay answer differently (A11-1298). No family is known here: a case is its name in the set's manifest, and what is compared is what the pages' keys ask.

Cases are joined by name, never by place in a list. A phrase is a case's where what it names is the case, or the start or end link that stands beside it. The readers may space a name differently from the page ("w 100"
for "w100"), so a name is read with no spaces.

The figure of these pages is their own and is never added to a figure of real pages: this folder is no round."""
import collections, difflib, itertools, json, pathlib

from rule_pages import make

KEYS = {**{f'list:{name}': name for name in ('links', 'formFields', 'graphics', 'headings', 'landmarks', 'lists', 'frames')}, 'walk:tab': 'tab'}      # what of a reading answers each key that asks the whole page
NVDA, COMPARISON, FIGURE = 'nvda.json', 'comparison.json', 'figure.json'
OFF_SCREEN = ', off screen'


def squash(words): return ''.join(words.split()).lower()


def names_of(cases):
    """{what a phrase of a case begins with, squashed: the case's name}."""
    found = {}
    for name in cases:
        label = name.removeprefix(make.PREFIX)
        found.update({squash(said): name for said in (name, f'start {label}', f'end {label}')})
    return found


def case_of(phrase, names):
    """The case a phrase names, in whichever of its parts: a list says the name first, a line of browse mode the role first ("link, start w 0")."""
    return next((names[part] for part in map(squash, phrase.split(', ')) if part in names), None)


def without_the_first_link(foresay, nvda, first):
    """Foresay's Tab walk without the page's first link, where NVDA's walk has no stop on it: NVDA's starts on that link, so it never asks it, and Foresay's goes round and does. `first` is the first case's name.
    No other stop is dropped, so that a walk of NVDA's that was cut short shows as stops left out."""
    link = squash(f'start {first.removeprefix(make.PREFIX)}')
    def is_it(phrase): return squash(phrase.split(', ')[0]) == link
    return foresay if any(map(is_it, nvda)) else [phrase for phrase in foresay if not is_it(phrase)]


def kind_of(nvda, foresay):
    """How the phrases one case has on the two sides differ, or None where they do not."""
    if nvda == foresay: return None
    if len(nvda) != len(foresay): return 'left out'
    if [each.replace(OFF_SCREEN, '') for each in nvda] == [each.replace(OFF_SCREEN, '') for each in foresay]: return 'off screen'
    return 'words'


def moved(nvda, foresay):
    """The cases that stand elsewhere in one side's order than in the other's, given the case of each phrase of each side."""
    kept = difflib.SequenceMatcher(None, nvda, foresay, autojunk=False).get_matching_blocks()
    in_place = {number for block in kept for number in range(block.a, block.a + block.size)}
    return {case for number, case in enumerate(nvda) if number not in in_place}


def differences(channel, nvda, foresay, names):
    """[{case, key, kind, nvda, foresay}] of one list or walk of one page. A phrase of no case is the page's own (`case` None)."""
    sides = [collections.defaultdict(list), collections.defaultdict(list)]
    order = [[], []]
    for side, phrases in enumerate((nvda, foresay)):
        for phrase in phrases:
            case = case_of(phrase, names)
            sides[side][case].append(phrase)
            order[side].append(case)
    found = []
    every = list(dict.fromkeys([*sides[0], *sides[1]]))
    # order is asked of the cases both sides say as often: the others are differences already
    level = {case for case in every if len(sides[0].get(case, [])) == len(sides[1].get(case, []))}
    out_of_order = moved(*([case for case in side if case in level] for side in order))
    for case in every:
        one, two = sides[0].get(case, []), sides[1].get(case, [])
        kind = kind_of(one, two) or ('order' if case in out_of_order else None)
        if kind: found.append({'case': case, 'key': channel, 'kind': kind, 'nvda': one, 'foresay': two})
    return found


def of_page(keys, nvda, foresay, names, first=None):
    """(the differences of one page, the cases one side has nothing of). `first` is the page's first case where `foresay` is Foresay's reading, whose walk goes round (`without_the_first_link`). A case's own key is answered by `own`: {case: {key: phrases}}, which a reader that presses such keys keeps."""
    found, unread = [], set()
    for key in dict.fromkeys(entry['key'] for entry in keys if entry['key'].startswith(make.WHOLE_PAGE)):
        if key not in KEYS: raise ValueError(f'the comparison has no reading for the key {key}')
        one, two = nvda[KEYS[key]], foresay[KEYS[key]]
        if KEYS[key] == 'tab' and first: two = without_the_first_link(two, one, first)
        found += differences(key, one, two, names)
    for entry in keys:
        if entry['key'].startswith(make.WHOLE_PAGE): continue
        case, = entry['cases']
        one, two = (side.get('own', {}).get(case, {}).get(entry['key']) for side in (nvda, foresay))
        if one is None or two is None: unread.add(case)
        elif kind_of(one, two): found.append({'case': case, 'key': entry['key'], 'kind': kind_of(one, two), 'nvda': one, 'foresay': two})
    return found, unread


def smallest_condition(differing, agreeing):
    """The fewest properties whose values hold for all of `differing` and for no case of `agreeing`, as {property: value}; where there is none, {'nearest': [a differing case, an agreeing one]} of the two that
    share the most values. None where nothing differs. Each case is {property: value}."""
    if not differing: return None
    shared = [name for name in differing[0] if all(case[name] == differing[0][name] for case in differing)]
    for size in range(len(shared) + 1):
        for chosen in itertools.combinations(shared, size):
            if not any(all(case[name] == differing[0][name] for name in chosen) for case in agreeing): return {name: differing[0][name] for name in chosen}
    return {'nearest': list(min(itertools.product(differing, agreeing), key=lambda pair: sum(pair[0][name] != pair[1][name] for name in pair[0])))}


def unsteady_cases(keys, passes, names):
    """The cases of a page that NVDA's passes do not say alike. A difference that is no one case's makes every case of the page one."""
    first, *others = passes
    if not others: raise ValueError('a page NVDA read once cannot be told to be steady: read it with two passes')
    changed = [each for other in others for each in of_page(keys, first, other, names)[0]]
    return {case for each in changed for case in ([each['case']] if each['case'] else names.values())}


def unheard_cases(keys, said, names):
    """The cases NVDA said nothing of in anything the keys ask of the whole page. Every case has its two links, so silence is a reading that failed and is not agreement."""
    channels = {KEYS[entry['key']] for entry in keys if entry['key'] in KEYS}
    return set(names.values()) - {case_of(phrase, names) for channel in channels for phrase in said[channel]}


def status_of(name, unlaid, unread, unsteady, differing):
    for status, cases in (('not laid out', unlaid), ('not read', unread), ('not steady', unsteady), ('differs', differing)):
        if name in cases: return status
    return 'agrees'


def compare_build(pages, manifest, nvda, foresay):
    """{cases: {name: status}, differences, condition} of one build's reading of the set in `pages`."""
    layout = json.loads((pages / make.LAYOUT).read_text())
    unlaid = {each['case'] for each in layout['notLaidOut']}
    values = {entry['name']: entry['values'] for page in manifest['pages'] for entry in page['cases']}
    found, unsteady, unread = [], set(), set()
    for page in manifest['pages']:
        name = page['page']
        names = names_of(entry['name'] for entry in page['cases'])
        keys = json.loads((pages / f'{name}.keys.json').read_text())
        passes = nvda['pages'][name]
        unsteady |= unsteady_cases(keys, passes, names)
        differs, missing = of_page(keys, passes[0], foresay['pages'][name], names, first=page['cases'][0]['name'])
        found += [{**each, 'page': name} for each in differs]
        unread |= missing | unheard_cases(keys, passes[0], names)
    uncounted = unlaid | unread | unsteady
    found = [each for each in found if each['case'] not in uncounted]
    differing = {each['case'] for each in found if each['case']}
    status = {name: status_of(name, unlaid, unread, unsteady, differing) for name in values}
    agreeing = [values[name] for name in values if status[name] == 'agrees']
    return {'cases': status, 'differences': found, 'condition': smallest_condition([values[name] for name in values if name in differing], agreeing)}


def counts(compared):
    tally = collections.Counter(compared['cases'].values())
    return {'cases': len(compared['cases']), 'agree': tally['agrees'], 'differ': tally['differs'], 'notSteady': tally['not steady'], 'notRead': tally['not read'], 'notLaidOut': tally['not laid out'],
            'ofNoCase': sum(each['case'] is None for each in compared['differences'])}


def compare(results, pages, figure):
    """Compares `<results>/nvda.json` with each `<results>/foresay-<build>.json`, writes `<results>/comparison.json`, and puts the family's counts into the figure file `figure`."""
    results, pages, figure = pathlib.Path(results), pathlib.Path(pages), pathlib.Path(figure)
    manifest = json.loads((pages / make.MANIFEST).read_text())
    nvda = json.loads((results / NVDA).read_text())
    readings = [json.loads(path.read_text()) for path in sorted(results.glob('foresay-*.json'))]
    if not readings: raise ValueError(f'there is no reading of Foresay in {results}')
    compared = {reading['build']: compare_build(pages, manifest, nvda, reading) for reading in readings}
    (results / COMPARISON).write_bytes(make.as_json(compared).encode())
    figures = json.loads(figure.read_text()) if figure.exists() else {}
    figures[manifest['family']] = {'nvda': {'job': nvda['job'], 'date': nvda['date'], **nvda['versions']},
                                   'builds': {reading['build']: {'foresayDate': reading['date'], **counts(compared[reading['build']])} for reading in readings}}
    figure.write_bytes(make.as_json(figures).encode())
    return compared
