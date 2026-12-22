"""A frame of another site, in the tree of the page that holds it (A11-742, step 3).

A frame of another site is a process, and a target, of its own. The page's accessibility tree has the `Iframe` node and nothing under it, so a Tab that moves the focus into the frame (allbirds' signup dialog is such a
frame, over the whole page) has no node to be matched to and nothing is predicted for it. `cdp.py` reads the tree of the frame that holds the focus, with the same converter as the page's (`axtree.Converter`, read and not
edited), and `splice` makes it the child of the page's `Iframe` node, as the browser's own tree does for a frame it holds in the page's process.

The two trees are numbered from the start, each by its own converter, and the DOM nodes of the frame are those of another process: a frame's node gets its own numbers by `FRAME_BASE` (uid and `backendId`), and so does a
`focusin` the frame's listener tells of (`namespaced`). Nothing of the page's trees is changed: the reader of a page keeps its node lists from one read to the next, and a copy is made of what moves.
"""

FRAME_BASE = 1 << 40      # a frame's number times this is added to the uid and the DOM node of each of its nodes: no page has so many of either

RELATIONS = ('labelledByIx', 'detailsIx', 'labelForIx')      # the fields of a node that name other nodes by their place in the list, but `childrenIx`
IX_LISTS = ('childrenIx', *RELATIONS)      # all of them


def namespaced(backend, number):
    """The DOM node of a frame's element as the spliced tree holds it (`number` is the frame's, from 1)."""
    return backend + FRAME_BASE * number


def shifted(node, move):
    """A copy of `node` with the place of every node it names (and its own) moved by `move(ix)`; -1 stays."""
    out = {**node, 'ix': move(node['ix'])}
    for key in IX_LISTS:
        if key in node: out[key] = [move(i) if i >= 0 else i for i in node[key]]
    return out


def splice(page, frame, owner_backend, number):
    """`page` (a converted tree) with `frame` (the converted tree of the frame whose element is the DOM node `owner_backend`) under that element, or None where the page has no such element or the browser's tree already holds
    something under it. The frame's `number` (from 1, one for each frame of the page) keeps its nodes' numbers apart from the page's and from another frame's.

    The frame's nodes go straight after the element, in the order of the walk (depth first), so every place after it moves by the number of the frame's nodes. If the frame holds the focus (`focusIx` of its tree is at a node) the spliced tree's focus is
    there, and the `Iframe` node is no longer the focused one."""
    nodes, inside = page['nodes'], frame['nodes']
    at = next((i for i, n in enumerate(nodes) if n.get('backendId') == owner_backend), None)
    if at is None or not inside or nodes[at].get('childrenIx'): return None
    here, count = at + 1, len(inside)
    def move(ix): return ix if ix < here else ix + count
    out = [shifted(n, move) for n in nodes[:here]]
    owner = out[at]; owner.pop('children', None); owner['childrenIx'] = [here]
    if frame['focusIx'] >= 0 and owner.get('state', {}).get('focused'): owner['state'] = {k: v for k, v in owner['state'].items() if k != 'focused'}      # the focus is in the frame, not on the element that holds it
    for n in inside:
        grown = shifted(n, lambda ix: ix + here)
        grown['depth'] = n['depth'] + owner['depth'] + 1
        grown['uid'] = n['uid'] + FRAME_BASE * number
        if 'backendId' in n: grown['backendId'] = namespaced(n['backendId'], number)
        out.append(grown)
    out.extend(shifted(n, move) for n in nodes[here:])
    focus = frame['focusIx'] + here if frame['focusIx'] >= 0 else move(page['focusIx']) if page['focusIx'] >= 0 else -1
    tree = {**page, 'nodes': out, 'focusIx': focus}
    if page.get('topLinks'):      # their places are in the page's list, and the nodes they make are numbered after its last
        tree['topLinks'] = [{**t, 'parentIx': move(t['parentIx']), 'before': None if t['before'] is None else move(t['before']), 'nodes': [shifted(n, lambda ix: ix + count) for n in t['nodes']]} for t in page['topLinks']]
    return tree
