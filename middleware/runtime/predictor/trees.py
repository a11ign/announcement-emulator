"""The predictor (predictor.py): looking things up in a tree, changing its parts and comparing trees."""
import hashlib, json
import frame_tree
from node_facts import RENDERED_WITHOUT_TEXT

TEXT_NODES = ('inlineTextBox', 'lineBreak')
WRITTEN_EVEN_WHEN_EMPTY = ('splitter', 'cell', 'layoutTableCell', 'gridCell', 'columnHeader', 'rowHeader', 'unknown')      # a separator, a table cell and an unknown get a space with nothing in them (`gecko_ia2.cpp:1302-1324`)


def without_aria_hidden(nodes, focus_ix=None):
    """The nodes of a tree without those the page marks `aria-hidden` (axtree.py `ariaHidden`) and what is below them, as the page's tree was before the focus went among them: a screen reader lists a page it has
    just loaded, and the tree a sweep is made from is often the one the test's Tabs left. A part that holds the focus stays whole, as Chromium keeps it, and so does the root of the buffer."""
    if not any(n.get('ariaHidden') for n in nodes): return nodes
    holding = with_ancestors(nodes, focus_ix)
    kept = {None} | {n.get('ariaHidden') for n in nodes if n['ix'] in holding}      # the marks that stay: none, and those the focus is under
    gone = set()
    for n in nodes[1:]:      # depth first: a node is listed before what is below it
        if n['ix'] in gone or n.get('ariaHidden') not in kept: gone.update((n['ix'], *n.get('childrenIx', [])))
    return [without_children(n, gone) for n in nodes if n['ix'] not in gone]


def with_ancestors(nodes, ix):
    """The node `ix` and every node above it, by ix."""
    parent = {kid: n['ix'] for n in nodes for kid in n.get('childrenIx', [])}
    found = {ix}
    while ix in parent: ix = parent[ix]; found.add(ix)
    return found


def without_children(node, gone):
    if 'childrenIx' not in node: return node
    return {**node, 'childrenIx': [kid for kid in node['childrenIx'] if kid not in gone]}


def with_parts(snap, parts):
    """`snap` with more nodes in it. `parts` is, by the ix of a node of `snap`, the parts to put under it in turn: `(before, nodes, root)`, where `before` is the ix of the child of `snap`'s they go before (None: after
    the last), `root` the ix of the part's top node, and `nodes` the part's nodes by their ix, which are of a numbering of their own. The nodes are listed and numbered anew in the depth-first order the buffer is built
    from (emu/standin.py `build_platform_tree`), every reference to a node with them; `snap` and the parts are not changed."""
    return renumbered_tree(snap, parts) if parts else snap


def without_elements(snap, uids):
    """`snap` without the nodes of `uids` and what is under each, numbered anew as `with_parts` numbers a tree; `snap` is not changed."""
    gone = {n['ix'] for n in snap['nodes'] if n['uid'] in uids}
    return renumbered_tree(dict(snap, nodes=[without_children(n, gone) for n in snap['nodes']]), {})


BLANK_LINE_UID = -1      # no node of a browser's tree has it


def with_a_blank_last_line(snap, holder):
    """`snap` with a text of one blank as the last thing in the node of the uid `holder`, which NVDA's buffer gives a line of its own."""
    blank = {'ix': 0, 'depth': 1, 'uid': BLANK_LINE_UID, 'role': 'staticText', 'name': ' ', 'indexInParent': 0}
    return with_parts(snap, {by_uid(snap)[holder]['ix']: [(None, {0: blank}, 0)]})


def renumbered_tree(snap, parts):
    """The tree of what `snap` and `parts` (`with_parts`) reach from its first node, listed and numbered anew."""
    own = {n['ix']: n for n in snap['nodes']}
    ix_of_uid = {n['uid']: n['ix'] for n in snap['nodes']}
    order = []      # (where a node is from, the node, its depth, where its children are from and their ix)
    def walk(source, ix, depth):
        node = source[ix]
        kids = [(source, k) for k in node.get('childrenIx', []) if k in source]
        for before, part, root in parts.get(ix, ()) if source is own else ():
            place = next((i for i, (from_, k) in enumerate(kids) if from_ is own and k == before), len(kids))
            kids.insert(place, (part, root))
        order.append((source, node, depth, kids))
        for from_, kid in kids: walk(from_, kid, depth + 1)
    walk(own, snap['nodes'][0]['ix'], snap['nodes'][0]['depth'])
    number = {(id(source), node['ix']): i for i, (source, node, _, _) in enumerate(order)}
    def renumbered(source, ix):
        """The new number of the node a reference names, or None where that node is not in the tree."""
        if (id(source), ix) in number: return number[id(source), ix]
        uid = source.get(ix, {}).get('uid')      # a reference of a part's to a node that `snap` has its own of
        return number.get((id(own), ix_of_uid.get(uid)))
    out = []
    for i, (source, node, depth, kids) in enumerate(order):
        new = dict(node, ix=i, depth=depth)
        if source is own and any(writes_text(part) for _, part, _ in parts.get(node['ix'], ())): new.pop(RENDERED_WITHOUT_TEXT, None)      # NVDA renders it again with that part, and writes it
        for key, value in node.items():
            if not key.endswith('Ix') or key == 'childrenIx': continue
            if isinstance(value, list): new[key] = [-1 if found is None else found for found in (renumbered(source, ix) for ix in value)]      # -1: a target that is in no tree, as frame_tree.py keeps it
        if kids: new['childrenIx'] = [number[id(from_), k] for from_, k in kids]; new.pop('children', None)
        elif new.pop('childrenIx', None): new['children'] = []      # all it held is elsewhere in the tree
        out.append(new)
    for new in out:
        for place, kid in enumerate(new.get('childrenIx', [])): out[kid]['indexInParent'] = place
    focus = number.get((id(own), snap.get('focusIx')), -1)
    return dict({k: v for k, v in snap.items() if not k.startswith('_')}, nodes=out, focusIx=focus)      # not `index_children`'s lookups, which are of the nodes as they were


def writes_text(part): return any(writes_when_empty(node) for node in part.values())


def writes_when_empty(node):
    """Whether NVDA writes something for a node it renders that holds no text: a name, a value, or the space of one that is interactive, described, a separator or a cell."""
    states = node.get('state', {})
    interactive = node.get('defaultActionVerb') == 'click' or node.get('restriction') == 'disabled' or any(states.get(state) for state in ('focusable', 'linked', 'editable'))
    return interactive or node['role'] in WRITTEN_EVEN_WHEN_EMPTY or any(node.get(key) for key in ('name', 'description', 'value'))


def scrolled_to(snap): return (snap.get('viewport') or {}).get('pageY', 0)


def by_uid(snap): return {n['uid']: n for n in snap['nodes']}


def focus_node(snap): return next((n for n in snap['nodes'] if n['ix'] == snap['focusIx']), None)


def alerts_of(snap):
    """The alerts of a tree that the browser's tree holds (not those the page marks `aria-hidden`), by the DOM node of each: a frame's nodes are numbered anew at each read (frame_listening.py `_read_frame`), their DOM nodes are not."""
    return {n.get('backendId', n['uid']): n for n in swept_nodes(snap) if n['role'] == 'alert'}


def frames_of(snap):
    """The frames whose nodes a tree holds, by the number frame_tree.py gave each; 0 is the page's own."""
    return {n['uid'] // frame_tree.FRAME_BASE for n in snap['nodes']}


def index_children(snap):
    """Lookups the dump does not carry: node by ix, children by ix, parent by ix (the dump lists a node's children by the ix of each)."""
    pos = {n['ix']: n for n in snap['nodes']}
    snap['_pos'] = pos
    snap['_index'] = {n['ix']: [pos[c] for c in n.get('childrenIx', []) if c in pos] for n in snap['nodes']}
    snap['_parent'] = {c['ix']: pos[ix] for ix, kids in snap['_index'].items() for c in kids}
    return snap


def swept_nodes(snap):
    """The nodes of a tree that a sweep of it reads: without what the page hides (`without_aria_hidden`), a part that holds the focus kept."""
    return without_aria_hidden(snap['nodes'], snap.get('focusIx'))


def tree_signature(snap):
    """What a screen reader reads of a state: roles, names and which links are visited, in order. Two states with the same signature are one state to a sweep: a document loaded again, with a link that is now visited, is
    listed again (A11-1164)."""
    rows = [(n['role'], n.get('name') or '', n.get('value') or '', *(('visited',) if n.get('state', {}).get('visited') else ())) for n in swept_nodes(snap) if n['role'] not in ('inlineTextBox', 'lineBreak')]
    return hashlib.sha1(json.dumps(rows).encode()).hexdigest()[:16]


def sweep_key(snap):
    """What `Page.swept` holds a state under: by its own tree's address, as the page may be at its next one when the state ends (A11-640)."""
    return address_of(snap), tree_signature(snap)


CAPTURE_FIELDS = ('t', 'seq', 'ms', 'why', 'doc')      # of the capture of a tree, not of the tree: they differ between any two (`doc`: which document it was read of, which a reload with the same content changes)
DIAGNOSTIC_FIELDS = ('viewport', 'rooted')      # of a tree, for the table of units (A11-645) and for the sweep's record (A11-1064): no walk reads them, so that two trees that differ in them alone are one tree to sweep


def tree_digest(snap):
    """Everything a walk can read of a tree, the states, levels and positions the signature leaves out included."""
    read = {k: v for k, v in snap.items() if k not in CAPTURE_FIELDS + DIAGNOSTIC_FIELDS and not k.startswith('_')}      # `_pos` and the like are index_children's, made from the nodes
    return hashlib.sha1(json.dumps(read, sort_keys=True).encode()).hexdigest()


def content_nodes(snap):
    """How many nodes of a tree are there for a screen reader to read: the ones `tree_signature` reads."""
    return sum(1 for n in swept_nodes(snap) if n['role'] not in TEXT_NODES)


LISTED_ROLES = frozenset(('heading', 'link', 'button', 'popUpButton', 'checkBox', 'radioButton', 'comboBoxSelect', 'textField', 'textFieldWithComboBox', 'searchBox', 'listBox', 'slider', 'spinButton', 'switch',
                          'image', 'list', 'banner', 'complementary', 'contentInfo', 'main', 'navigation', 'search', 'form', 'region', 'iframe', 'embeddedObject'))      # what the sweep's seven kinds list, by Chromium's names for the roles


def listed_signature(snap):
    """What a sweep of a tree would list, as a set of (role, name): two trees with the same one give the same lists, whatever else on the page was said or drawn again. Prose is not in it, nor is a node's place."""
    return frozenset((n['role'], n.get('name') or '') for n in swept_nodes(snap) if n['role'] in LISTED_ROLES)


def root_children(snap):
    """The nodes under the document's root. A tree that has been through `index_children` has them looked up; one that has not (the sweeper's process is sent the nodes alone) is read for them."""
    if '_index' in snap: return snap['_index'][snap['nodes'][0]['ix']]
    wanted = set(snap['nodes'][0].get('childrenIx', []))
    return [n for n in snap['nodes'] if n['ix'] in wanted]


def is_invisible(node): return bool(node.get('state', {}).get('invisible'))


def holding(snap, node):
    """`node` and every node that holds it, up to the root."""
    while node is not None:
        yield node
        node = snap['_parent'].get(node['ix'])


def without_fragment(url): return (url or '').split('#')[0]


def moved_to(event, address): return dict(event, url=address, pageUrl=address)


def holds_dom_nodes(snap): return any(node.get('backendId') is not None for node in snap['nodes'])


def address_of(snap):
    """The address of the document as of this tree: the document's own (`docUrl`: the tree data's, which follows a pushState), else the web area's."""
    root = snap['nodes'][0]
    return root.get('docUrl') or root.get('url') or snap['url']


def subtree(snap, node):
    """`node` and every node it holds, in tree order."""
    waiting = [node]
    while waiting:
        each = waiting.pop(); yield each
        waiting.extend(reversed(snap['_index'].get(each['ix'], [])))


SCROLL_LIMIT_MS = 1500      # the longest a focus move waits for the page to stop scrolling toward the element, on the browser's clock (the time of the trees)


def same_view(a, b):
    """Whether two trees were read with the page scrolled to the same place (a tree recorded before A11-645 has no viewport, and says nothing of it)."""
    va, vb = a.get('viewport') or {}, b.get('viewport') or {}
    return all(va.get(key) == vb.get(key) for key in ('pageX', 'pageY'))


def trees_around(trees, t, settle=0):
    """(the tree in force at `t`, the tree that shows the page after the move): None for a side that no tree is on. A tree is in force once its read is over. With `settle`, the page after the move is the first tree read `settle` ms or more after
    `t` that the page was scrolled to the same place in as in the tree after it (or as in the tree before the move): the browser scrolls a focused element into view smoothly, and a tree read in the middle of that shows the element where the scroll had come to by the time the read
    was made, which was the host's load and not the page's (18111, A11-740). A page that is still scrolling in the last tree read `SCROLL_LIMIT_MS` after the move has that tree taken, and until then none is, and the move waits."""
    kept = trees_since(trees, t)
    before = kept[0] if kept and kept[0]['t'] + kept[0].get('ms', 0) <= t else None
    later = [snap for snap in kept if snap['t'] >= t + settle]
    if not settle or before is None or not later: return before, (later[0] if later else None)
    if same_view(before, later[0]): return before, later[0]      # the page was not scrolled
    for snap, next_one in zip(later, later[1:]):
        if same_view(snap, next_one): return before, snap      # it had come to rest by this tree
    return before, (later[-1] if later[-1]['t'] >= t + SCROLL_LIMIT_MS else None)


def node_of(snap, uid): return next((n for n in snap['nodes'] if n['uid'] == uid), None)


def node_of_element(snap, event):
    """The node of the very DOM element the browser says took the focus (`backendNodeId`, resolution.py `Resolution`), where the tree holds it (the DevTools source: `backendId`)."""
    backend = event.get('backendNodeId')
    return None if backend is None else next((n for n in snap['nodes'] if n.get('backendId') == backend), None)


def read_by(snap, t):
    """Whether the read of the tree had ended by `t`. A tree is dated when its read began, so one dated before `t` can show what happened after it; one of a recording of before says no length, and counts as read at its date."""
    return snap['t'] + snap.get('ms', 0) <= t


def trees_since(trees, t):
    """Of trees in the order they were read, the one in force at `t` (the newest that had been read by then, `read_by`) and every one after it."""
    in_force = next((i for i in reversed(range(len(trees))) if read_by(trees[i], t)), 0)
    return trees[in_force:]


def tree_in_force(trees, t):
    """The newest of the trees whose read had ended by `t`, or None."""
    return next((snap for snap in reversed(trees) if read_by(snap, t)), None)
