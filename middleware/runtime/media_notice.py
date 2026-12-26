"""What the fleet's browser says of a video or audio that cannot be played, put back into the tree of a browser that no longer says it (A11-962).

Up to Chromium 159 such an element is named `Unable to play media.` (`AccessibilityMediaElement::TextAlternative`), and so every name made from contents that holds it has that text. Chromium 160 deleted the function and the string: no flag brings
them back. It still marks the element disabled, on the same test (`IsUnplayable`: `error`, or `networkState` EMPTY or NO_SOURCE), and that mark is what this goes by.

This holds only while the agreement is measured against an older Edge (156): NVDA on a browser with Chromium's change hears no such name. When the fleet's Edge is 160 or later, check whether NVDA still says it there, and remove this module if not
(`test_a11_962_media_notice.py` fails then, to say so).

Not reached: a failed video under `aria-disabled` (the tree cannot tell it from a playable one; a playable one under a custom element that is out of the tree and disabled by its `ElementInternals` is taken for failed) or inside `aria-hidden`; a name or description taken from a <label>, `aria-labelledby`, `aria-describedby` or `axName`
(predictor/names.py `named_on_focus`) of what holds one."""
import re

NOTICE = 'Unable to play media.'
MEDIA_TAGS = ('video', 'audio')
NOT_FROM_CONTENTS = ('attribute', 'relatedElement', 'caption', 'value', 'placeholder')      # a name given by these is the author's, whatever the element holds
SPACES = re.compile(r'[ \t\n\f\r]+')      # what a browser collapses in a name: a no-break space stays


def squash(text):
    return SPACES.sub(' ', text).strip(' ')


def is_aria_disabled(element):
    return (element.get('attrs', {}).get('aria-disabled') or '').lower() == 'true'


def under_aria_disabled(i, nodes, parent_of, dom):
    """Whether something other than its own failure may have disabled a media element: `aria-disabled="true"` on it or above it in the document, or a node above it in the tree that is disabled with no `disabled` attribute of its own
    (an owner by `aria-owns`, a custom element's `ElementInternals`, and, in a focus tree, an element whose attributes were not described). Each disables a video that plays."""
    element = dom.get(nodes[i].get('backendId'))
    while element:
        if is_aria_disabled(element): return True
        element = dom.get(element.get('up'))
    while (i := parent_of[i]) >= 0:
        element = dom.get(nodes[i].get('backendId'))
        if is_aria_disabled(element) or (nodes[i].get('restriction') == 'disabled' and 'disabled' not in element.get('attrs', {})): return True
    return False


def is_unplayable(i, nodes, parent_of, dom):
    """Whether a node is a video or audio that failed and lacks the notice."""
    node = nodes[i]
    if node.get('htmlTag') not in MEDIA_TAGS or node.get('restriction') != 'disabled' or node.get('name') == NOTICE: return False
    return not under_aria_disabled(i, nodes, parent_of, dom)


def parts(i, nodes, kids, failed):
    """What a node gives to a name made from contents, in order: `(text, whether it is a failed media element)`."""
    node = nodes[i]
    if node['role'] == 'listMarker': return      # a list's bullet or number is no part of the name of what holds the list
    is_leaf = node['role'] == 'staticText' or node.get('htmlTag') in MEDIA_TAGS or not kids.get(i) or (node.get('name') and node['nameFrom'] in NOT_FROM_CONTENTS)
    if i in failed or is_leaf: yield node.get('name', ''), i in failed
    else:
        for child in kids[i]: yield from parts(child, nodes, kids, failed)


def with_notices(name, found_parts):
    """`name` with the notice at each failed element's place, or None where a part is not found in it, so that a name made some other way is left as it is."""
    out, taken, at = [], 0, 0
    for text, is_failed in found_parts:
        text = squash(text)
        start = name.find(text, at) if text else at
        if start < 0: return None
        at = start + len(text)
        if is_failed: out += [name[taken:start], f' {NOTICE} ']; taken = at
    return squash(''.join(out) + name[taken:])


def is_named_from_contents(node, sources):
    """Whether the element is of a kind that is named by what it holds (the protocol lists `contents` among the name's sources) and no name of the author's stands in its place."""
    return any(source.get('type') == 'contents' for source in sources or ()) and not (node.get('name') and node['nameFrom'] in NOT_FROM_CONTENTS)


def renamed_from_contents(i, nodes, kids, failed):
    """Node `i` with the notices in the name it takes from its contents, or None where that name stays."""
    node = nodes[i]
    titled = node['nameFrom'] == 'title'      # contents that are empty leave the name to the title, which is then what describes the element
    name = squash('' if titled else node.get('name', ''))
    name_with_notices = with_notices(name, (part for child in kids.get(i, ()) for part in parts(child, nodes, kids, failed)))
    if name_with_notices is None or name_with_notices == name: return None
    new = dict(node, name=name_with_notices, nameFrom='contents')
    if titled: describe_by_title(new, node['name'])
    return new


def named_by_notice(node):
    """The failed element as the older browser names it: by the notice, its title left to describe it."""
    new = dict(node, name=NOTICE, nameFrom='none')
    if node['nameFrom'] == 'title': describe_by_title(new, node['name'])
    return new


def describe_by_title(node, title):
    if not node.get('description'): node.update(description=title, descriptionFrom='title')


def all_above(numbers, parent_of):
    """The numbers of every node above any of these."""
    above = set()
    for i in numbers:
        while (i := parent_of[i]) >= 0 and i not in above: above.add(i)
    return above


def restore(nodes, kids, parent_of, sources, dom):
    """Puts the notice into the list of a page's nodes, in place. `sources`: each node's name sources as the protocol lists them. Returns the numbers of the failed elements and of every node above one: their names depend on the rule,
    also where it changed nothing (a section is named only while it has the focus)."""
    failed = {i for i in range(len(nodes)) if is_unplayable(i, nodes, parent_of, dom)}
    above = all_above(failed, parent_of)
    holders = [i for i in above - failed if is_named_from_contents(nodes[i], sources[i])]
    renamed = {i: renamed_from_contents(i, nodes, kids, failed) for i in holders}      # every name is made from the names the browser gave, before any is changed
    changed = {i: node for i, node in renamed.items() if node is not None}
    changed.update({i: named_by_notice(nodes[i]) for i in failed})
    for i, node in changed.items(): nodes[i] = node
    return failed | above
