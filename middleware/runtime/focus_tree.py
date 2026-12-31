"""The part of the browser's tree that holds an element, taken as the focus reached it (A11-663).

A menu that a page draws only while the focus is in it (`:focus-within`, or a `display: none` list that a `:focus` rule shows) has its links in the browser's accessibility tree only while one of them has the focus. The trees the
runtime reads come some time after a move, and a test that has tabbed on by then leaves no tree that holds them. `resolution.py` `Resolution` asks the browser for the small part that does, as the `focusin` arrives, and carries it on the
event (`focusTree`): `capture` makes it from the browser's answers, and `graft` places it in the tree that was in force at the move, so that the move is told from what the browser had at the time.

Nothing here reads a page. The tree it makes is the converter's own (`axtree.Converter`), with the DOM of what the browser described in place of a snapshot of the page: tags and attributes, and no boxes or styles."""
import zlib

import axtree, page_dom
from frame_tree import RELATIONS
from predictor.trees import index_children

FOCUS_TREE_LIMIT = 300      # the most AX nodes in the nearest list or menu that are taken: a page whose nearest list is most of the page is left to its trees

# The `ix` and `uid` of a grafted node: its DOM node's number added to one of these. A converted tree's own are small (0 up), so a grafted node never has the number of another, and the same element has the same number in every graft (live.py compares objects by `ix`).
GRAFTED_BASE = 1_000_000_000
UNNUMBERED_BASE = 1_500_000_000      # a node with no DOM node of its own (an inline text box): a number made of where it is

MENU_ROOT = 'ul, ol, menu, [role=list], [role=menu], [role=menubar], [role=listbox], [role=tree]'

PAGE = {'url': '', 'title': '', 'readyState': 'complete', 'lang': ''}      # what the converter reads of a page: a part of one has no document of its own


def menu_root_expression(seq, listener='window.__aeFocused'):
    """The page script that gives the nearest list or menu above the element the listener kept for event `seq`, or the element itself where it has none."""
    return f'(function () {{ var e = {listener} && {listener}.get({seq}); return e && ((e.parentElement && e.parentElement.closest("{MENU_ROOT}")) || e); }})()'


class Described(page_dom.Dom):
    """The elements of a `DOM.describeNode` answer (depth -1) by backend id, shaped as `page_dom.Dom` gives them: tag, attributes, parent and children, the words of its texts, and no box or style."""
    partial = True
    def __init__(self, described):
        self.by_backend = {}; self.frame_of_owner = {}; self.elements = []; self.shadowed = False
        self.add(described, None, None)

    def add(self, node, up, lang, form=None):
        attrs = node.get('attributes') or []
        attributes = dict(zip(attrs[0::2], attrs[1::2]))
        lang = attributes.get('lang') or lang      # the nearest lang attribute above that is not empty, as `Dom` reads it
        backend = node.get('backendNodeId')
        kind = node.get('nodeType')
        words = {key: node.get('nodeValue') or '' for key, of_kind in (('text', 3), ('comment', 8)) if kind == of_kind}      # what a formula's inner HTML is made of
        self.by_backend[backend] = {**words, 'backend': backend, 'name': node.get('nodeName') or '', 'tag': (node.get('nodeName') or '').lower(), 'type': kind, 'attrs': attributes, 'parent': -1, 'up': up, 'lang': None, 'base': '', 'clickable': False,
                                    'language': lang, 'form': form, 'children': [child.get('backendNodeId') for child in node.get('children') or []]}      # form: the nearest <form> above, as far as the subtree holds one (those over it are the same for all of it)
        if self.by_backend[backend]['tag'] == 'form': form = backend
        for child in node.get('children') or []: self.add(child, backend, lang, form)


def ax_nodes(answer): return (answer or {}).get('nodes') or []


def chain_of(element, *answers):
    """The AX nodes from the element up to the document, nearest first, by `parentId`, over the nodes of all the browser's `answers`; None where they do not hold the element."""
    by_id = {n['nodeId']: n for answer in answers for n in ax_nodes(answer)}
    here = next((n for n in by_id.values() if n.get('backendDOMNodeId') == element), None)
    chain = []
    while here is not None and here not in chain:
        chain.append(here); here = by_id.get(here.get('parentId'))
    return chain or None


def capture(element, relatives, subtree, described):
    """What goes on a `focusin` as `focusTree`: `{ancestors, nodes}`, or None where there is nothing to carry.
    `element`: the DOM node that took the focus; `relatives`: the browser's `getPartialAXTree` of the menu root with `fetchRelatives`, which holds the nodes above it; `subtree`: `queryAXTree` of the menu root; `described`: `describeNode` of the root with `depth: -1`.
    `ancestors` are the DOM nodes above the element, nearest first. `nodes` are the converter's nodes of the chain from the topmost ancestor below the document down to the menu root, and of the root's subtree, in tree order, with `ix` and `depth` of their own (0 for
    the topmost) and `childrenIx` among themselves. None for a subtree of more than FOCUS_TREE_LIMIT AX nodes, and for an answer that does not hold the element or the root."""
    chain = chain_of(element, subtree, relatives)
    root = ((described or {}).get('node') or {}).get('backendNodeId')
    below = ax_nodes(subtree)
    if chain is None or root is None or not below or len(below) > FOCUS_TREE_LIMIT: return None
    above = next((i for i, n in enumerate(chain) if n.get('backendDOMNodeId') == root), None)
    if above is None: return None
    kept = chain[above:-1]      # the root and what is above it, not the document
    if not kept: return None
    held = {n['nodeId'] for n in kept} | {n['nodeId'] for n in below}
    chain_top_down = [dict(n) for n in reversed(kept)]
    chain_top_down[0].pop('parentId', None)
    for n in chain_top_down: n['childIds'] = [kid for kid in n.get('childIds', []) if kid in held]
    made_up_document = {'nodeId': 'focus-tree-root', 'ignored': False, 'role': {'type': 'role', 'value': 'RootWebArea'}, 'name': {'type': 'computedString', 'value': ''}, 'childIds': [chain_top_down[0]['nodeId']], 'backendDOMNodeId': -1}
    in_chain = {n['nodeId'] for n in chain_top_down}
    raw = {'ax': [made_up_document, *chain_top_down, *[n for n in below if n['nodeId'] not in in_chain]], 'dom': None, '_dom': Described(described['node']), 'page': PAGE, 'viewport': {}, 'frames': {}}
    converted = axtree.Converter().convert(raw)['nodes']
    nodes = [dict(n, ix=n['ix'] - 1, depth=n['depth'] - 1) for n in converted[1:]]      # the made-up document is left out
    partial = {n.get('backendDOMNodeId') for n in kept}      # a node above the menu root has only the one child that leads to it here: its place and its set's size are not the browser's
    for n in nodes:
        if n.get('backendId') in partial: n.pop('posInSet', None)
        if n.get('backendId') in partial - {root}: n.pop('setSize', None)
    for n in nodes:
        n['childrenIx'] = [i - 1 for i in n.get('childrenIx', [])]
        for key in RELATIONS:
            if key in n: n[key] = [i - 1 for i in n[key] if i > 0]
        if not n['childrenIx']: n.pop('childrenIx')
        n.pop('uid', None)
    return {'ancestors': [n['backendDOMNodeId'] for n in chain[1:] if 'backendDOMNodeId' in n], 'nodes': nodes}


def numbered(node, parent_key, place):
    """`(key, number)` of a grafted node: its DOM node's number, or for a node with none, one made of its parent's and its place among that parent's children."""
    if node.get('backendId') is not None: return ('backend', node['backendId']), GRAFTED_BASE + node['backendId']
    key = ('child', parent_key, place)
    return key, UNNUMBERED_BASE + (zlib.crc32(repr(key).encode()) & 0x0FFFFFFF)


def _renumber_relations(nodes, placed):
    """Makes the relations of `nodes`, which name nodes by the focus tree's `ix`, name them by their `ix` in the new tree (`placed`). One to a node that is in neither is dropped."""
    for node in nodes:
        for key in RELATIONS:
            if key in node: node[key] = [placed[i] for i in node[key] if i in placed]


def graft(snap, event):
    """A new tree: `snap` with the event's `focusTree` placed in it, or None where that cannot be done (the event has none, or no tree node holds an ancestor of the element). The anchor is the nearest of the event's ancestors that `snap` holds; the nodes of
    the focus tree below it are appended as its last children. A node `snap` already holds is not grafted again, and what is below it goes under that node. Each grafted node has an `ix` and a `uid` of its DOM node (`numbered`), and the same element has the same in
    every graft. `snap` is not changed."""
    ft = event.get('focusTree')
    if not isinstance(ft, dict) or not ft.get('nodes'): return None
    held = {n['backendId']: n for n in snap['nodes'] if n.get('backendId') is not None}
    ancestors = ft.get('ancestors') or []
    anchor = next((a for a in ancestors if a in held), None)
    if anchor is None: return None
    skipped = set(ancestors[ancestors.index(anchor):])      # the anchor and what is above it
    by_ix = {n['ix']: n for n in ft['nodes']}
    top = [n for n in ft['nodes'] if n['depth'] == 0]
    out = {n['ix']: dict(n) for n in snap['nodes']}; order = [n['ix'] for n in snap['nodes']]
    added = []; placed = {}      # the focus tree's `ix` of a node to its `ix` in the new tree

    def place(node, parent, parent_key, place_in):
        """Walks the focus tree: a node that is held, or at or above the anchor, is passed through, and what is below it goes under the held one."""
        backend = node.get('backendId')
        children = [by_ix[i] for i in node.get('childrenIx', []) if i in by_ix]
        if backend in skipped or backend in held:
            if backend in held: placed[node['ix']] = held[backend]['ix']
            under = out[(held[backend] if backend in held else held[anchor])['ix']]
            for i, child in enumerate(children): place(child, under, ('backend', backend), i)
            return
        key, number = numbered(node, parent_key, place_in)
        made = dict(node, ix=number, uid=number, depth=parent['depth'] + 1)
        made.pop('childrenIx', None)
        made['indexInParent'] = len(parent.get('childrenIx', []))
        parent['childrenIx'] = [*parent.get('childrenIx', []), number]; parent.pop('children', None)
        if not made.get('language'): made['language'] = parent.get('language', '')
        out[number] = made; added.append(number); placed[node['ix']] = number
        for i, child in enumerate(children): place(child, made, key, i)

    root = out[held[anchor]['ix']]
    for i, node in enumerate(top): place(node, root, ('backend', anchor), i)
    if not added: return None
    _renumber_relations([out[number] for number in added], placed)      # only now has every node its place: a relation may name a node placed after it
    grafted = {**snap, 'nodes': in_tree_order(out, order + added)}
    for key in ('_pos', '_index', '_parent'): grafted.pop(key, None)
    return index_children(grafted)



def in_tree_order(nodes, order):
    """The nodes (by `ix`) in the order of the tree, depth first from the first of `order`, which is how a converted tree lists them; any that no node leads to follow in the order they had."""
    walked = []; seen = set(); stack = [order[0]]
    while stack:
        ix = stack.pop()
        if ix in seen or ix not in nodes: continue
        seen.add(ix); walked.append(nodes[ix]); stack.extend(reversed(nodes[ix].get('childrenIx', [])))
    return walked + [nodes[ix] for ix in order if ix not in seen]
