"""Which element of Foresay's buffer is which of the box's: by frame, role, tag, attributes, ancestors, the text and the place among their like, scored together. Never by ID, and never by the words a reader was expected to say.
No NVDA.

The frame is among the ancestors: a frame's document is a control inside its `iframe`'s, in the one buffer."""
import dataclasses

from box_tree import inputs

# NVDA's speech drops the focused state from what it says of an element (source/controlTypes/processAndLabelStates.py:66), and a buffer holds it as of whenever the element was last rendered: `browser's tree` compares the focus.
# NVDA's speech reads of an element's actions only `click` and `showlongdesc` (source/virtualBuffers/gecko_ia2.py:146-149), and Chromium and Edge give the rest differently.
UNREAD = tuple(f'IAccessibleAction_{name}' for name in ('clickAncestor', 'doDefault', 'scrollBackward', 'scrollDown', 'scrollForward', 'scrollLeft', 'scrollRight', 'scrollUp')) + ('IAccessible::state_4', 'IAccessible2::attribute_class', 'IAccessible2::attribute_id', 'IAccessible2::attribute_text-align', 'IAccessible2::attribute_link-target', 'IAccessibleAction_showContextMenu')      # read by no speech rule of NVDA's
NOT_A_PROPERTY = ('isBlock', 'isHidden')      # what `fillVBuf` derives (box_tree/inputs.py `DERIVED`), not what the browser gave
CONTEXT = 40      # characters of the buffer's text on each side of an element: its place
ABSENT, AMBIGUOUS = 'not in the buffer', 'cannot tell which element'


@dataclasses.dataclass(frozen=True, eq=False)
class Node:
    element: inputs.Element
    parent: object              # the `Node` it is in, or None
    before: str                 # the buffer's text before and after it
    after: str

    @property
    def kind(self): return (self.element.role, self.element.tag)

    @property
    def ancestors(self):
        node, found = self.parent, []
        while node is not None: found.append(node); node = node.parent
        return found

    @property
    def path(self): return tuple(node.kind for node in self.ancestors)

    @property
    def properties(self): return {name: value for name, value in self.element.properties if name not in UNREAD + NOT_A_PROPERTY}

    @property
    def label(self): return f'{self.element.tag or "?"} (role {self.element.role or "?"})'


def _flat(text): return ' '.join(text.split())


def nodes(buffer):
    """Every control of the buffer in document order, the empty ones too: NVDA's markup leaves one out, and Foresay's buffer may hold it empty."""
    whole = buffer.all_text() if buffer.root is not None else ''
    found = []

    def walk(control, start, parent):
        properties = inputs._properties(control)
        texts = [kid for kid in control.kids if hasattr(kid, 'text')]
        element = inputs.Element(role=properties.get('IAccessible::role', ''), tag=properties.get('IAccessible2::attribute_tag', ''), own=''.join(kid.text for kid in texts), whole=inputs._whole(control),
                                 properties=tuple(sorted(properties.items())), span=(start, start + control.length), id=control.id)
        node = Node(element, parent, _flat(whole[max(0, start - CONTEXT):start]), _flat(whole[start + control.length:start + control.length + CONTEXT]))
        found.append(node)
        for kid in control.kids:
            if not hasattr(kid, 'text'): walk(kid, start, node)
            start += kid.length

    if buffer.root is not None: walk(buffer.root, 0, None)
    return found


def score(a, b):
    """How alike two nodes of one role and tag are: their ancestors from the nearest, their attributes, their text and what stands round them."""
    shared = 0
    for x, y in zip(a.path, b.path):
        if x != y: break
        shared += 1
    mine, theirs = a.properties, b.properties
    alike = sum(theirs.get(name) == value for name, value in mine.items())
    return (2 * shared + alike + 2 * (_flat(a.element.own) == _flat(b.element.own)) + 2 * (_flat(a.element.whole) == _flat(b.element.whole))
            + 3 * (a.before == b.before) + 3 * (a.after == b.after))


def _placed(a, b):
    """Whether anything but the role and tag says where `b` is: without it a node of that kind elsewhere on the page would stand for one that is not there."""
    return a.path[:1] == b.path[:1] or ((a.before, a.after) == (b.before, b.after) and bool(a.before or a.after))      # no text on either side says nothing of a place


def _is_anothers(target, node, box):
    """Whether `node` has the words of another of the box's elements of its kind and not the target's: it is that one's, and the target is not there for it."""
    words = _flat(node.element.whole)
    return bool(words) and words != _flat(target.element.whole) and any(_flat(other.element.whole) == words for other in box if other.kind == target.kind)


def match(target, box, ours, taken=()):
    """(Foresay's node of the box's `target`, None), or (None, why not). `box` and `ours` are the two buffers' nodes, and `taken` those of ours that stand for another of the box's already."""
    candidates = [node for node in ours if node.kind == target.kind and _placed(target, node) and not _is_anothers(target, node, box)]
    if not candidates: return None, ABSENT
    scored = [(score(target, node), node) for node in candidates]
    best = max(points for points, _ in scored)
    winners = [node for points, node in scored if points == best]
    if len(winners) == 1: return (None, ABSENT) if winners[0] in taken else (winners[0], None)
    # Alike in everything: the n-th of the box's like stands for the n-th of ours, where both have as many.
    like = [node for node in box if node.kind == target.kind and (node.path, node.properties, node.element.own, node.before, node.after) == (target.path, target.properties, target.element.own, target.before, target.after)]
    if len(like) == len(winners) and winners[like.index(target)] not in taken: return winners[like.index(target)], None
    return None, AMBIGUOUS
