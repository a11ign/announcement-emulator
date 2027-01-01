"""A11-1196: a page read whole again is converted again only where the browser's answer changed.

A whole read asks the browser what it asked before (`page_raw.fetch`), and on a page that only moved on a little most of the answer is the answer of the read before. `ConvertedAgain.again` compares the two, AX node by
AX node and element by element, makes again the nodes that differ (`Converter.remake`), writes the boxes that moved, works out again what follows from where boxes are (`off screen`, what clips a stop), and keeps the rest.
The tree it gives is the tree `Converter.convert` gives of the same answer. Where that is not known to be so it raises `Unpatchable` with the reason, and the page is converted whole: the cost of a wrong rule is then
time and not a wrong word. `AE_CHECK_CONVERSION` (incremental.py) holds the two against each other on real pages."""
import copy

import axtree, refused_frame
from axtree import INTERNAL, MATH_ROLES, SMALLEST_DESCRIBED_IMAGE, Unpatchable, is_white_space_without_box, self_and_above, with_left_out
from page_raw import prefix_frames

COSMETIC = ['color', 'background-color', 'font-family', 'font-size', 'font-weight', 'font-style', 'text-decoration-line']      # page_raw.py STYLES but `display`, `visibility` and what clips (`overflow-x`, `overflow-y`, `position`) or holds a fixed box (`transform` and the rest)
# of these the code that reads them (page_dom.py `holds_fixed`, `passes_by`, `_offset_container`) asks only whether one is `none`: where a box is drawn by it, which `off screen` and the clipping ask, is worked out again for every node
MOVING = ('transform', 'translate', 'rotate', 'scale', 'perspective', 'offset-path', 'filter', 'backdrop-filter')
PLACES = ('bounds', 'frame', 'parent', 'seq')      # of an element: where it is drawn or listed, which no field of its node says but the box, which is written apart
ID_FIELDS = ('nodeId', 'parentId', 'childIds')
RELATIONS = ('labelledby', 'details')      # the AX properties `Converter.relations` reads over the whole tree


def keyed(ax):
    """The AX nodes of an answer under ids that hold from one read to the next: the nodes with no element (an id below nought, the boxes a line of text is made of) are made again by the browser with other ids, and are
    known by their parent and their place in it. Two parts: {id: (parent, children, role, ignored, element)}, what the shape of the tree is, and {id: (node, the rest of what it says)}."""
    renamed = {child: f'{n["nodeId"]}#{place}' for n in ax.values() for place, child in enumerate(n.get('childIds', ())) if child.rpartition(':')[2].startswith('-')}
    shape, said = {}, {}
    for key, n in ax.items():
        key, children, parent = renamed.get(key, key), n.get('childIds', ()), n.get('parentId')
        shape[key] = (renamed.get(parent, parent), tuple([renamed.get(c, c) for c in children]), n.get('role'), n.get('chromeRole'), bool(n.get('ignored')), n.get('backendDOMNodeId'))
        content = dict(n)
        for field in ID_FIELDS: content.pop(field, None)
        said[key] = (n, content)
    return shape, said


def relations_of(node): return [p for p in node.get('properties', ()) if p['name'] in RELATIONS]


def focused(node): return any(p['name'] == 'focused' and p['value'].get('value') for p in node.get('properties', ()))


def box_of(bounds):
    """As `Converter.node` writes a node's box."""
    return {'left': round(bounds[0]), 'top': round(bounds[1]), 'width': round(bounds[2]), 'height': round(bounds[3])}


def with_box(node, element, clipping):
    """`node` with the box of its element now and, for a stop (`clipping`: (clippedBy, clippedShut) or None), what clips it; the node itself where neither changed."""
    box = box_of(element['bounds']) if 'bounds' in element else node.get('location')
    if box == node.get('location') and (node.get('clippedBy'), node.get('clippedShut')) == (clipping or (None, None)): return node
    new = dict(node)
    if box: new['location'] = new['unclippedLocation'] = box
    new.pop('clippedBy', None); new.pop('clippedShut', None)
    if clipping: new['clippedBy'], new['clippedShut'] = clipping
    return new


class Answer:
    """The AX nodes of a new answer of the browser matched to those the list held was made from. Raises `Unpatchable` where they are not the same nodes in the same places."""
    def __init__(self, held, raw):
        """`held`: what `keyed` made of the answer the list was made from."""
        frames, roots = prefix_frames(raw.get('frames'))
        if any(refused_frame.is_error_page(root) for root in roots.values()): raise Unpatchable('a frame was refused')
        self.ax = {**{n['nodeId']: n for n in raw['ax']}, **frames}
        (held_shape, self.held), self.keyed = held, keyed(self.ax)
        shape, self.now = self.keyed
        if held_shape != shape: raise Unpatchable('the shape of the tree changed')
        self.changed = {k for k, (_, content) in self.held.items() if content != self.now[k][1]}
        if any(relations_of(self.held[k][0]) != relations_of(self.now[k][0]) for k in self.changed): raise Unpatchable('what names or details a node changed')
        self.order = []      # the ids of the nodes of the tree, in the order of the list

    def taken_by(self, context, blank, dom):
        """A copy of what a conversion left (`axtree.Retained`) that holds these nodes and `dom`, and `blank` with these nodes: what is held is taken over only once nothing can refuse the page any more."""
        keys_by_id = {node['nodeId']: key for key, (node, _) in self.held.items()}
        if any(n['nodeId'] not in keys_by_id for n, _, _ in context.order): raise Unpatchable('a frame was refused')      # the list holds the nodes made for it
        self.order = [keys_by_id[n['nodeId']] for n, _, _ in context.order]
        taken = copy.copy(context)
        taken.order = [(self.now[key][0], depth, parent) for key, (_, depth, parent) in zip(self.order, context.order)]
        taken.ix_of = {n['nodeId']: i for i, (n, _, _) in enumerate(taken.order)}
        taken.dom = dom
        return taken, [(self.now[keys_by_id[child['nodeId']]][0], parent, after) for child, parent, after in blank]


class ConvertedAgain(axtree.Converter):
    """A `Converter` that can bring its last list up to date from a whole new answer of the browser (`again`)."""
    def __init__(self):
        super().__init__()
        self.made_from = None      # the page's state the list held was made with
        self.blank = []      # the white space with no box of the last conversion, which is no node of the tree
        self.made = 0      # the nodes the last `again` made
        self.answered = None      # what `keyed` made of the answer the list was made from, where `again` took it, so that it is made once an answer
        self.patched = False      # whether an incremental read has brought the list up to date since a conversion made it

    def convert(self, raw, retain=False):
        self.blank = []
        converted = super().convert(raw, retain)
        if retain: self.made_from, self.patched, self.answered = raw['page'], False, None
        return converted

    def patch(self, ax, ids, backends, dom, page, viewport):
        converted = super().patch(ax, ids, backends, dom, page, viewport)
        self.made_from, self.patched = page, True
        return converted

    def hidden_line_breaks(self, blank, *rest):
        self.blank = blank
        return super().hidden_line_breaks(blank, *rest)

    def again(self, held_ax, held_dom, raw):
        """The tree of `raw` (`page_raw.fetch`, with its `_dom`), made from the list held and the differences between `raw` and what that list was made from: the AX nodes `held_ax` (a frame's under their prefixed
        ids) and the elements `held_dom`. Raises `Unpatchable` where the page has to be converted whole; the list held is as it was then."""
        dom, page, viewport = raw['_dom'], raw['page'], raw['viewport'] or {}
        if self.context is None or self.context.dom is not held_dom: raise Unpatchable('there is no conversion to bring up to date')
        if self.patched: raise Unpatchable('an incremental read had patched the list')      # what `patch` does not work out again, the held answer no longer shows
        self.refuse_another_page(page, raw)
        answer = Answer(self.answered or keyed(held_ax), raw)
        elements, moved = changed_elements(held_dom, dom)
        context, blank = answer.taken_by(self.context, self.blank, dom)
        focus_now = {i for i, (n, _, _) in enumerate(context.order) if focused(n)}
        dirty = self.nodes_to_make(context, answer, elements, focus_now, page)
        refuse_what_others_are_made_from(context, dom, elements, blank)
        nodes, base = list(context.nodes), list(context.base)
        if moved or elements: move_boxes(nodes, base, dom, moved)
        self.linked = set(context.linked)
        for i in sorted(dirty): self.make_again(context, i, nodes, base, answer.ax, dom, page, viewport)
        self.made = len(dirty)
        focus = keep_one_focused(nodes, focus_now)
        anything = bool(dirty or elements or answer.changed) or moved or viewport != context.viewport
        if anything: self.scroll(context, nodes, answer.ax, dom, viewport)
        context.nodes, context.base, context.linked, context.viewport, context.focus = nodes, base, self.linked, viewport, focus
        if anything: self.look_outside_the_tree(context, blank, dom, page, viewport)
        self.context, self.made_from, self.blank, self.answered = context, page, blank, answer.keyed
        return with_left_out({'nodes': nodes, 'focusIx': focus, 'url': page['url'], 'title': page['title'], 'viewport': viewport, 'sel': {'anchorIx': -1, 'anchorOffset': 0, 'focusIx': -1, 'focusOffset': 0}},
                             context.top_links, context.hidden_breaks)

    def nodes_to_make(self, context, answer, elements, focus_now, page):
        """The numbers of the nodes to make again: those whose AX node or element differs, and, where the focus or the caret moved, those the browser has the focus on."""
        dirty = {i for i, key in enumerate(answer.order) if key in answer.changed} | {context.ix_of_backend[b] for b in elements if b in context.ix_of_backend}
        focus_was = {i for i, key in enumerate(answer.order) if focused(answer.held[key][0])}
        if focus_now != focus_was or focus_now & dirty or page.get('caret') != self.made_from.get('caret'):
            dirty |= focus_now      # the last of them alone says `focused`, and a field's node says where its caret is
        return dirty

    def refuse_another_page(self, page, raw):
        """What every node may be made of: the page's address, title, language and load state, and which pseudo-elements have an image made anew."""
        if raw.get('remade') or self.remade: raise Unpatchable('the image of a pseudo-element was made anew')
        was, now = ({k: v for k, v in state.items() if k not in ('caret', 'remade')} for state in (self.made_from, page))
        if was != now: raise Unpatchable('the address, title, language or load state of the page changed')

    def make_again(self, context, i, nodes, base, ax, dom, page, viewport):
        """Node `i` made again, into `nodes` and `base`. `remake` refuses a change the passes after `node` work from; here also one in what such a pass wrote over, or made another node's words from."""
        was, kept = nodes[i], base[i]
        new, fresh = self.remake(context, i, nodes, kept, ax, dom, page, viewport)
        changed = [k for k in kept.keys() | fresh.keys() if k not in (*INTERNAL, 'state') and kept.get(k) != fresh.get(k)]
        if any(kept.get(k) != was.get(k) for k in changed): raise Unpatchable('a pass over the tree wrote over what changed')
        if 'name' in changed and (context.restored or any(node.get('unnamedImage') for node in nodes)): raise Unpatchable('a name changed where other names are made of names')
        if context.roles[i] == 'image' and bool(kept.get('url')) != bool(fresh.get('url')): raise Unpatchable('an image got or lost its address')      # only one with an address is offered a description
        nodes[i], base[i] = was if new == was else new, fresh

    def look_outside_the_tree(self, context, blank, dom, page, viewport):
        """The nodes a conversion keeps beside the tree (the links to the top of the page, the line breaks of content not rendered yet), which are made anew: they are few, and hang on elements the tree does not have."""
        kids = {}
        for i, parent in context.parent_of.items(): kids.setdefault(parent, []).append(i)
        context.top_links = self.top_links(context.nodes, kids, context.parent_of, context.ix_of_backend, dom, page, viewport)
        context.hidden_breaks = self.hidden_line_breaks(blank, context.nodes, context.parent_of, context.roles, dom, page, viewport)


def large_enough(bounds):
    """Whether an image of these bounds is one the browser offers to describe (`Converter.is_offered_a_description`)."""
    box = box_of(bounds)
    return min(box['width'], box['height']) >= SMALLEST_DESCRIBED_IMAGE


def refuse_change_of_element(was, now):
    """Refuses what a change of one element can do to other nodes than its own."""
    if (was.get('tag'), was.get('children'), was.get('up')) != (now.get('tag'), now.get('children'), now.get('up')): raise Unpatchable('the elements of the page are not the ones it had')
    old, new = was.get('bounds'), now.get('bounds')
    if (old is None) != (new is None): raise Unpatchable('a box came or went')
    if now.get('tag') == 'img' and old and large_enough(old) != large_enough(new): raise Unpatchable('an image became, or is no longer, large enough to be described')
    old, new = was.get('style', {}), now.get('style', {})
    for name in old.keys() | new.keys():
        if name in COSMETIC or old.get(name) == new.get(name) or (name in MOVING and 'none' not in (old.get(name, 'none'), new.get(name, 'none'))): continue
        raise Unpatchable(f'the {name} of an element changed')
    old, new = was.get('attrs', {}), now.get('attrs', {})
    for name in old.keys() | new.keys():
        if name not in ('class', 'style') and not name.startswith('data-') and (name not in old or name not in new or old[name] != new[name]): raise Unpatchable('an attribute of an element changed')


def changed_elements(held, dom):
    """(the elements that differ in more than where they are drawn, those whose box or frame's scroll moved) between two snapshots of the same elements. Raises `Unpatchable` where they are not."""
    if held.by_backend.keys() != dom.by_backend.keys() or held.frame_of_owner != dom.frame_of_owner: raise Unpatchable('the elements of the page are not the ones it had')
    changed, moved = set(), set()
    for backend, was in held.by_backend.items():
        now = dom.by_backend[backend]
        if was == now: continue
        refuse_change_of_element(was, now)
        if was.get('bounds') != now.get('bounds') or was.get('frame') != now.get('frame'): moved.add(backend)
        placed_as_before = dict(now)
        for field in PLACES:
            if field in was: placed_as_before[field] = was[field]
        if placed_as_before != was: changed.add(backend)
    return changed, moved


def refuse_what_others_are_made_from(context, dom, elements, blank):
    """A change in a formula, whose inner HTML its node holds, and a text that is now, or no longer, the white space with no box that is kept out of the tree."""
    formulas = {context.order[i][0].get('backendDOMNodeId') for i, role in enumerate(context.roles) if role in MATH_ROLES}
    if formulas and any(element.get('backend') in formulas for backend in elements for element in self_and_above(dom, backend)): raise Unpatchable('a formula changed')
    left_out = {child.get('backendDOMNodeId') for child, _, _ in blank}
    if any(is_white_space_without_box(dom, b) != (b in left_out) for b in elements if b in left_out or b in context.ix_of_backend): raise Unpatchable('white space with no box came or went')


def move_boxes(nodes, base, dom, moved):
    """Writes where each node's element is drawn now, and what clips a stop, into the list held and into what `node` made of it."""
    for i, node in enumerate(nodes):
        backend = node.get('backendId')
        if backend is None or not (backend in moved or node['state'].get('focusable')): continue      # what clips a stop can move when its own box does not
        clipper = dom.clipped_by(backend) if node['state'].get('focusable') else None
        clipping = None if clipper is None else (clipper, dom.is_shut(clipper))
        element = dom.get(backend)
        nodes[i], base[i] = with_box(node, element, clipping), with_box(base[i], element, clipping)


def keep_one_focused(nodes, focus_now):
    """As `convert` has it: of the nodes the browser has the focus on, the last (the deepest) alone says so. Returns its number, or -1."""
    flagged = [i for i in sorted(focus_now) if nodes[i]['state'].get('focused')]
    for i in flagged[:-1]: nodes[i] = dict(nodes[i], state={k: v for k, v in nodes[i]['state'].items() if k != 'focused'})
    return flagged[-1] if flagged else -1
