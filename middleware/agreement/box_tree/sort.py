"""The sorting of a missed unit (plan A11-1139-0001, "Sort"), and the form of what is committed about it. No NVDA.

| what was found | sorted as | what is named |
| the box said nothing that can be paired, or the key was not run here | not sorted: `check` fails it, and a person reads it | why |
| the box's words are no longer those the pass was scored against, or another tree of our own recording gives them | the page had moved on | what changed |
| the swap gives the box's words and an input differs | wrong information | the property |
| the swap gives the box's words and every input is equal | wrong rule | our function, outside NVDA's code |
| the swap gives other words than the box said | wrong rule | the function; "changed in another way" where they are not ours either |
"""
import sweep

MOVED_ON, WRONG_INFORMATION, WRONG_RULE = 'page moved on', 'wrong information', 'wrong rule'
CLASSES = (MOVED_ON, WRONG_INFORMATION, WRONG_RULE)
UNSORTED = 'not sorted'
OUTSIDE, INSIDE, ANOTHER_WAY = 'outside NVDA', 'still wrong', 'changed in another way'
# What a committed row may hold: ports, channels, numbers, classes, names of properties and functions, roles and counts, and no words of a page (ADR 0047).
FIELDS = ('port', 'channel', 'i', 'class', 'kind', 'named', 'roles', 'evidence')


def same(a, b):
    """Whether two phrases say one element: NVDA puts the words of the containers in front, and which differs with where it came from (q3/sweep.py `same_element`)."""
    return a is not None and b is not None and sweep.same_element(a, b)


def sort_unit(pass_words, box_words, swap_words, our_words, inputs, another_tree=False):
    """(class, kind). `pass_words`: what the pass was scored against; `box_words`: what the box said of the element in the trial, None where it said nothing of it; `swap_words` and `our_words`: Foresay on the box's tree and on its own;
    `inputs`: the names of the inputs that differ at the element and that our buffer loses it by (none where
    Foresay's walk of our own buffer holds the unit: what the buffer holds is then not what lost it); `another_tree`: whether another tree of our own recording gives the box's words."""
    if another_tree: return MOVED_ON, None
    if box_words is None: return UNSORTED, 'the box said nothing that pairs with the unit'
    if not same(box_words, pass_words): return MOVED_ON, None
    if swap_words is None: return UNSORTED, 'the key was not run on the box\'s tree'
    if same(swap_words, box_words):
        return (WRONG_INFORMATION, None) if inputs else (WRONG_RULE, OUTSIDE)
    return WRONG_RULE, INSIDE if swap_words == our_words else ANOTHER_WAY


def check(rows, units):
    """The faults of committed rows against `units`, [(port, channel, i)], each of which must be sorted: [] where there are none."""
    faults = []
    held = {(r.get('port'), r.get('channel'), r.get('i')) for r in rows}
    faults += [f'{unit}: not sorted' for unit in units if unit not in held]
    for row in rows:
        unit = (row.get('port'), row.get('channel'), row.get('i'))
        extra = sorted(set(row) - set(FIELDS))
        if extra: faults.append(f'{unit}: holds {", ".join(extra)}')
        if row.get('class') not in CLASSES: faults.append(f'{unit}: no class')
        if not row.get('named'): faults.append(f'{unit}: names no property, function or change')
    return faults
