"""The tree source: the accessibility tree a page's browser gives through its DevTools port, on every operating system and in any Playwright Chromium (A11-229: it is the only source; no extension is loaded).

The browser's DevTools port says what the renderer's accessibility tree holds (`Accessibility.getFullAXTree`), and what the page's elements are (`DOMSnapshot.captureSnapshot`): this puts the two
together into the node list the rest of the runtime (`predictor/`, and the emulator under it) reads, which is the node list `emu/ext2/tree.js` makes from chrome.automation for the spike's own emulator (`emu/session.py`).

What the DevTools protocol does not say is worked out here from what it does:
  * the roles are exact (`chromeRole` is Chromium's own number, roles.json names every one of them);
  * a text's line starts are those of its inline text boxes, which Chromium makes one for each line; its word and sentence starts are found with a regular expression and not with ICU's rules;
  * the table model (where a cell is, what it spans, `aria-rowindex` / `aria-colindex`, its header cells), the position in a set and the size of one are worked out from the tree and the page's attributes by Chromium's own rules
    (AXTableInfo; AXTree::ComputeSetSizePosInSet, AXNode::GetOrderedSet), and not read from the AXNode that Chromium holds. A11-229 held each to the tree the companion extension gave for the same pages, recorded before the extension was removed (fixtures/structure);
  * the default action verb is Chromium's `AXObject::Action`: a page's own click listener (DOMSnapshot's `isClickable`, and, where that flag does not say what the page listens for, the console's `getEventListeners`) makes a node `click`, unless it is disabled;
  * `visited`, `default`, `offscreen` beyond the viewport, the document's text selection and the node's `nameFrom` beyond the first source are not known, or are guessed (each is marked below).
Not forced, because the protocol does not give it (A11-229, listed with the units it costs in the write-up): ICU's word and sentence starts; the names of the parts inside a date or time field (the protocol computes "Day Day" where the extension has
"Day When"); the value of a colour field and the file field's "No file chosen"; ARIA radio buttons outside a radio group (Chromium groups them); the `relevant` a live region has by default; a native control's, an <object>'s or editable content's listener in a frame or a shadow tree; and, for a node with no
action at all, the extension's `none` where this says `clickAncestor` (a listener on the document is not one DOMSnapshot sees, and neither is spoken).
The write-up measures what that costs (docs/playwright-middleware-spike.md, Q2).

A page is not converted whole at each change (A11-229, step 2): `convert(raw, retain=True)` keeps what `patch` needs to bring the node list it made up to date when only the focus, the look of some elements, the names of some
nodes and the page's state changed, and incremental.py reads the nodes that can have changed. `patch` gives the list `convert` gives, or says it cannot (`Unpatchable`) and the page is converted whole.

This file holds the conversion. What is asked of the browser is in page_raw.py, the page's elements and their boxes in page_dom.py, what a node's role and attributes say in node_facts.py, where words and sentences start
in node_words.py, and tables and sets, a part of `Converter`, in tree_sets.py.
"""
from urllib.parse import urljoin, urlsplit

import media_notice, refused_frame
from node_facts import ACTION_VERB, CHECKABLE, CLICK_INPUTS, RANGE_ROLES, REMADE, ROW_GROUP_TAGS, TABLE_ROLES, TEXT_FIELDS, XML_ROLE_NODES, argb, description_from, edge_words, name_from, px, role_of, title_under_empty_label
from node_words import sentence_starts, word_bounds
from page_dom import Dom, is_aria_hidden, is_required
from page_raw import prefix_frames
from tree_sets import TreeSets

# What Chromium makes of the first <img> a page does not name, when a screen reader runs and it has not been told to describe images, in the words of the fleet's Edge (its British English). The DevTools tree
# never has it: the browser adds it where it speaks to the screen reader. One image of a page gets it, so that the reader is told of the menu once.
IMAGE_PROMPT, UNLABELLED_GRAPHIC = 'To get missing image descriptions, open the context menu.', 'Unlabelled graphic'
NAMING_ATTRIBUTES = ('alt', 'aria-label', 'aria-labelledby', 'title')      # an image with one of these is named, or said to need no name (`alt=""`)
SMALLEST_DESCRIBED_IMAGE = 16      # pixels a side: a smaller one (a spacer, a tracking dot) is not offered a description
HTML_WHITE_SPACE = ' \t\n\f\r'      # what HTML calls white space: not a no-break space, which is drawn


# ------------------------------------------------------------------------------------------------ the conversion

def sets_contenteditable(attrs):
    """Whether the element's own attribute makes it editable, whichever kind of editing it allows (AXNodeObject::HasContentEditableAttributeSet, ax_node_object.cc:5239 at 160)."""
    return 'contenteditable' in attrs and (attrs['contenteditable'] or '').lower() in ('', 'true', 'plaintext-only')


def is_non_atomic_text_field_root(role, d, attrs, editable):
    """Chromium's `kNonAtomicTextFieldRoot` (AXObject::Serialize, ax_object.cc:1331-1338 at 160, 1272-1279 at 159): a text field whose children the platform gives a screen reader. It is one by being an ARIA text field
    (`IsARIATextField`, :3457) or the root of what is editable (`AXNodeObject::IsEditableRoot`, ax_node_object.cc:5205: a contenteditable host, `plaintext-only` too, or the body of an editable document), not by
    which kind of editing it allows. An `<input>` and a `<textarea>` never are one."""
    tag = d.get('tag')
    if d.get('type') != 1 or tag in ('input', 'textarea'): return False
    if role in ('textField', 'searchBox'): return True
    return bool(editable) and (sets_contenteditable(attrs) or tag == 'body')


class Unpatchable(Exception):
    """A list of nodes cannot be brought up to date from the nodes that changed: the page is converted whole."""


MISSING = object()
INTERNAL = ('_props', '_dom', '_submit')      # what `node` leaves for the passes after it, and they take away
PATCHABLE = {'state', 'color', 'backgroundColor', 'fontFamily', 'fontSize', 'bold', 'italic', 'underline', 'lineThrough', 'textSelStart', 'textSelEnd', 'docLoaded', 'docLoadingProgress', 'docUrl', 'url',
             'name', 'nameFrom', 'description', 'descriptionFrom', 'mathContent'}      # what `patch` takes from a node made again
MATH_ROLES = ('math', 'mathMLMath')      # Chromium serializes the inner HTML of these (`AXObject::SerializeMathContent`)
TEXTUAL = ('staticText', 'inlineTextBox', 'lineBreak')      # the name of these is the text of the page, and the text marks of every node above are made of it: a node of another role has a name that is no one's text


def with_left_out(snap, top, breaks):
    """`snap` with what the converter found and kept out of it: the links of `Converter.top_links` under `topLinks`, and the line breaks of `Converter.hidden_line_breaks` under `hiddenLineBreaks`. A tree with neither is the tree it was."""
    if top: snap['topLinks'] = top
    if breaks: snap['hiddenLineBreaks'] = breaks
    return snap


def self_and_above(dom, backend):
    """An element of the page and every one above it."""
    while backend is not None:
        element = dom.get(backend)
        yield element
        backend = element.get('up')


def is_inert(dom, backend):
    """Whether an element, or one above it, has the `inert` attribute. Chromium ignores every inert node (`AXObject::ShouldIgnoreForHiddenOrInert`, `AXObject::ComputeIsInertViaStyle`, ax_object.cc), however far the page is scrolled."""
    return any('inert' in element.get('attrs', {}) for element in self_and_above(dom, backend))


def is_in_canvas(dom, backend):
    """Whether an element is inside a <canvas>: what is there is never rendered, and is not waiting to be."""
    return any(element.get('tag') == 'canvas' for element in self_and_above(dom, backend))


def element_name(dom, backend):
    """What an element of the page names itself, as far as a link's graphic needs: its `aria-label`, an <img>'s `alt`, an <svg>'s <title>, else what is written in it (an element the page marks `aria-hidden` is not read)."""
    element = dom.get(backend)
    if element.get('type') == 3: return element.get('text', '')
    if element.get('type') != 1: return ''
    attrs = element.get('attrs', {})
    if attrs.get('aria-label'): return attrs['aria-label']
    if element.get('tag') == 'img': return attrs.get('alt') or ''
    kids = [k for k in element.get('children', []) if not is_aria_hidden(dom.get(k))]
    if element.get('tag') == 'svg': kids = [k for k in kids if dom.get(k).get('tag') == 'title']
    return ' '.join(' '.join(element_name(dom, k) for k in kids).split())


def is_white_space_without_box(dom, backend):
    """Whether a DOM node is a text of white space only that has no box (A11-1010, 18602): it is kept out of the tree, as the read-through of a page has had the browser render it by then. Where the browser lists it,
    it is in content not rendered yet (`content-visibility`), which `AXObject::ShouldIgnoreForHiddenOrInert` (ax_object.cc) exempts from "Hide nodes that are whitespace": `Converter.hidden_line_breaks` keeps what
    NVDA would read of it. A part of a page (`Dom.partial`) says nothing of boxes."""
    element = dom.get(backend)
    if dom.partial or element.get('type') != 3 or 'bounds' in element or 'text' not in element: return False
    return not element['text'].strip(HTML_WHITE_SPACE)


class Retained:
    """What a conversion leaves for `patch`: the order of the nodes, where each is in the tree, the list made, what `node` made of each, and the links seen."""
    def __init__(self, order, parent_of, roles, keys, ix_of, ix_of_backend, nodes, base, linked, viewport, focus, dom):
        self.order, self.parent_of, self.roles, self.keys, self.ix_of, self.ix_of_backend = order, parent_of, roles, keys, ix_of, ix_of_backend
        self.nodes, self.base, self.linked, self.viewport, self.focus, self.dom = nodes, base, set(linked), viewport, focus, dom
        self.url = ''      # the page's address when it was made: a link to the top is one to the page's own
        self.restored = set()      # the failed videos and every node above one (`media_notice.restore`): `patch` does not take the browser's words for them
        self.top_links = []      # `Converter.top_links` of the page: the DOM does not change while a conversion is patched, and these hang on nodes that `patch` does not move
        self.hidden_breaks = []      # `Converter.hidden_line_breaks` of the page, which name the nodes they hang on by uid


class Converter(TreeSets):
    """Makes the node list of one page from `fetch`'s answer. It keeps the ids it gave to nodes, so that a node is the same node in the next tree (`uid`)."""
    def __init__(self): self.uids = {}; self.next_uid = 0; self.context = None; self.remade = set()

    def uid(self, key):
        if key not in self.uids: self.uids[key] = self.next_uid; self.next_uid += 1
        return self.uids[key]

    def convert(self, raw, retain=False):
        """The node list of a page. With `retain` it keeps what `patch` needs to bring that list up to date from the few AX nodes that changed."""
        self.context = None
        ax = {n['nodeId']: n for n in raw['ax']}
        if not ax: return {'nodes': [], 'focusIx': -1}
        self.linked = set(); self.remade = set(raw.get('remade') or ())
        dom, page, viewport = raw.get('_dom') or Dom.of(raw), raw['page'], raw['viewport'] or {}      # `_dom`: the elements of a page that has not changed (incremental.py)
        root = next((n for n in raw['ax'] if 'parentId' not in n), raw['ax'][0])
        frame_nodes, frame_root = prefix_frames(raw.get('frames'))      # a frame's id -> the root of its tree, whose node ids are made its own by a prefix
        ax.update(frame_nodes)
        edge_blocks = refused_frame.fill(ax, frame_root, dom)

        row_group = {}      # a row's node id -> the node id of the row group (<thead>, <tbody>, <tfoot>) it was in: a row span ends there
        def unignored_children(n, group=None):
            for child_id in n.get('childIds', []):
                child = ax.get(child_id)
                if child is None: continue
                is_group = role_of(child) == 'rowGroup' or (child.get('ignored') and dom.get(child.get('backendDOMNodeId')).get('tag') in ROW_GROUP_TAGS)
                if child.get('ignored') or is_group: yield from unignored_children(child, child['nodeId'] if is_group else group)      # a row group is not in the tree chrome.automation gives: its rows are the table's
                else:
                    if group is not None: row_group[child['nodeId']] = group
                    yield child
            held = frame_root.get(dom.frame_of_owner.get(n.get('backendDOMNodeId')))      # an iframe holds the document of its frame, which the browser's tree reads as its child
            if held is not None: yield held

        order = []      # [(ax node, depth, parent index)] depth first, as emu/ext2/tree.js `walk` makes it
        blank = []      # [(ax node, parent index, the index the node after it takes)] of the white space with no box, which is no node of the tree
        def visit(n, depth, parent):
            order.append((n, depth, parent)); here = len(order) - 1
            for child in unignored_children(n):
                if is_white_space_without_box(dom, child.get('backendDOMNodeId')): blank.append((child, here, len(order)))
                else: visit(child, depth + 1, here)
        visit(root, 0, -1)

        kids = {}; parent_of = {}
        for i, (n, depth, p) in enumerate(order):
            parent_of[i] = p
            if p >= 0: kids.setdefault(p, []).append(i)
        ix_of = {n['nodeId']: i for i, (n, _, _) in enumerate(order)}
        ix_of_backend = {n['backendDOMNodeId']: i for i, (n, _, _) in enumerate(order) if 'backendDOMNodeId' in n}
        roles = [role_of(n) for n, _, _ in order]

        nodes = []; keys = []; seen = {}; base = []
        for i, (n, depth, p) in enumerate(order):
            if 'backendDOMNodeId' in n: key = ('backend', n['backendDOMNodeId'])
            else: seen[p] = seen.get(p, 0) + 1; key = ('child', keys[p] if p >= 0 else None, seen[p])      # an inline text box has no element: it is its parent's nth child
            keys.append(key)
            nodes.append(self.node(i, n, depth, p, roles[i], dom, page, viewport, key, parent_of, roles, nodes[p]['language'] if p >= 0 and 'backendDOMNodeId' not in n else None, roles[p] if p >= 0 else None))
            if retain: base.append({**nodes[-1], 'state': dict(nodes[-1]['state'])})      # what `node` made, before the passes below add to it
        for i, (n, _, _) in enumerate(order):
            if n['nodeId'] in row_group: nodes[i]['_dom']['group'] = row_group[n['nodeId']]
            mark = dom.hidden_by(n.get('backendDOMNodeId'))      # such a node is in the browser's tree only once the focus has been among what hid it: a sweep leaves it out (predictor/trees.py `without_aria_hidden`)
            if mark is not None: nodes[i]['ariaHidden'] = mark
        self.relations(nodes, order, ix_of, ix_of_backend)
        restored = media_notice.restore(nodes, kids, parent_of, [n for n, _, _ in order], dom)      # before the image prompt: a link that has the notice is not unnamed
        self.offer_image_description(nodes)
        if not dom.partial: self.tabs_selected_by_focus(nodes, roles, parent_of)      # a part of a tree does not hold every tab of a list; before `counts`, which takes `_dom` away
        self.counts(nodes, kids, roles)
        self.defaults(nodes, parent_of)
        self.title_refused_frames(nodes, order, parent_of, roles, dom, page)
        for i, (n, _, _) in enumerate(order):
            if n['nodeId'] in edge_blocks: nodes[i].update(htmlTag='div', display='block')      # as the page's own elements say it
        for i, nd in enumerate(nodes):
            backend = order[i][0].get('backendDOMNodeId')
            if nd['state'].get('offscreen') and dom.shown_by_children(nd, backend, [nodes[k] for k in kids.get(i, ())], viewport): del nd['state']['offscreen']
        for i, nd in enumerate(nodes):      # a node with no box of its own (a line of text, a pseudo-element) is where its parent is
            if 'location' not in nd and parent_of[i] >= 0 and nodes[parent_of[i]]['state'].get('offscreen'): nd['state']['offscreen'] = True
        self.text_marks(nodes, kids, roles)
        self.containers(nodes, parent_of)
        flagged = [i for i, nd in enumerate(nodes) if nd['state'].get('focused')]      # the document says it is focused while a field in it is: the node that has the focus is the last of them, the deepest
        focus = flagged[-1] if flagged else -1
        for i in flagged[:-1]: del nodes[i]['state']['focused']
        top = self.top_links(nodes, kids, parent_of, ix_of_backend, dom, page, viewport)
        breaks = self.hidden_line_breaks(blank, nodes, parent_of, roles, dom, page, viewport)
        if retain:
            self.context = Retained(order, parent_of, roles, keys, ix_of, ix_of_backend, nodes, base, self.linked, viewport, focus, dom)
            self.context.top_links, self.context.hidden_breaks, self.context.url, self.context.restored = top, breaks, page['url'], restored
        return with_left_out({'nodes': nodes, 'focusIx': focus, 'url': page['url'], 'title': page['title'], 'viewport': viewport, 'sel': {'anchorIx': -1, 'anchorOffset': 0, 'focusIx': -1, 'focusOffset': 0}}, top, breaks)

    def hidden_line_breaks(self, blank, nodes, parent_of, roles, dom, page, viewport):
        """The line breaks of content the page has not rendered yet (`content-visibility`): Chromium keeps every text of it in its tree (`IsHiddenTextNodeRelevantForAccessibility`, ax_object_cache_impl.cc), white space
        included, NVDA keeps white space that holds a line feed (`GeckoVBufBackend_t::fillVBuf`, gecko_ia2.cpp 816 to 828), and a line feed ends a line (`VBufStorage_buffer_t::getLineOffsets`, storage.cpp). NVDA reports a
        landmark it goes to by its first line, before it moves there and the page renders it (`BrowseModeTreeInterceptor._quickNavScript`, browseMode.py). Each is `{'parent', 'before', 'node'}`: the uid of the node it goes under,
        and of the child of that one it goes before (None: last), and the text. The tree itself has none of them: `sweeper.py` puts them in for the words of the landmarks."""
        if not blank: return []
        parents, kinds = dict(parent_of), dict(enumerate(roles))
        found = []
        for child, parent, after in blank:
            backend = child.get('backendDOMNodeId')
            name = child.get('name', {}).get('value', '')
            if '\n' not in name or is_in_canvas(dom, backend): continue
            ix = len(nodes) + len(found)
            parents[ix], kinds[ix] = parent, 'staticText'
            node = self.node_outside_the_tree(ix, child, nodes[parent]['depth'] + 1, parent, 'staticText', dom, page, viewport, ('backend', backend), parents, kinds, None, roles[parent])
            starts, ends = word_bounds(name)
            node.update(wordStarts=starts, wordEnds=ends, sentenceStarts=sentence_starts(name), sentenceEnds=[], lineStartOffsets=[0], children=[])
            if nodes[parent]['state'].get('offscreen'): node['state']['offscreen'] = True
            before = nodes[after]['uid'] if after < len(nodes) and parent_of[after] == parent else None
            found.append({'parent': nodes[parent]['uid'], 'before': before, 'node': node})
        return found

    def node_outside_the_tree(self, *made_from):
        """`node` for one that is not in the tree: `linked` does not take it, and none of the passes over the tree takes away what `node` leaves for them."""
        linked = set(self.linked)
        node = self.node(*made_from)
        self.linked = linked
        for key in INTERNAL: node.pop(key, None)
        return node

    def top_links(self, nodes, kids, parent_of, ix_of_backend, dom, page, viewport):
        """The links to the top of the page that the page has and the browser's tree leaves out: `<a href="#top">` with a graphic in it that is `aria-hidden` or not drawn (`display: none`) until the page is scrolled, as the "back to
        top" control of noaa.gov (not drawn) and epa.gov (`aria-hidden`, clear) is. NVDA's reading scrolls the page, the page shows the control, and it is a link in what NVDA lists (A11-689); a passive read scrolls nothing, and the
        browser's tree has no node for it. Each is `{'parentIx', 'before', 'nodes'}`: the nodes the browser's tree has for such a link (the link and its graphic, the numbers after the last of the tree's), the node they go under, and
        the node of that one's children they go before (None: last), by where the element is in the document. The tree itself is not changed: `sweeper.py` `with_top_links_shown` puts them in, for the sweep of a page read to its bottom.
        A link to the top is one whose address is the page's own and whose fragment is empty or `top` or names `html`, `body` or an element that comes before the page's first node. One whose container is not drawn is a hidden
        menu's, not this, and one with no graphic in it is left (what a screen reader says of such a link is not known to be this)."""
        first = dom.get(nodes[1].get('backendId')).get('seq', -1) if len(nodes) > 1 else -1      # the first node of the page under the document
        found = []
        for backend, element in dom.by_backend.items():
            if element.get('tag') != 'a' or 'seq' not in element or backend in ix_of_backend or element['attrs'].get('href') is None: continue
            if (dom.get(element.get('up')).get('style') or {}).get('display') in (None, 'none'): continue      # the container is what the page does not draw
            if is_inert(dom, backend): continue
            if not self.goes_to_the_top(element, dom.by_id, first, page): continue
            graphic = next((k for k in element.get('children', []) if dom.get(k).get('tag') in ('svg', 'img') and not is_aria_hidden(dom.get(k))), None)
            name = element['attrs'].get('aria-label') or (graphic is not None and element_name(dom, graphic)) or element['attrs'].get('title') or ''
            above = element.get('up')
            while above is not None and above not in ix_of_backend: above = dom.get(above).get('up')
            if graphic is None or not name or above is None: continue
            parent = ix_of_backend[above]
            before = next((k for k in kids.get(parent, []) if dom.get(nodes[k].get('backendId')).get('seq', -1) > element['seq']), None)
            found.append({'parentIx': parent, 'before': before, 'nodes': self.top_link_nodes(len(nodes) + 2 * len(found), nodes[parent]['depth'] + 1, backend, graphic, name, element, dom, page, viewport)})
        return found

    @staticmethod
    def goes_to_the_top(element, elements_by_id, first, page):
        """Whether a link's address is the page's own, and its fragment is empty, `top`, or names `html`, `body` or an element that comes before the page's first node."""
        try: address, _, fragment = urljoin(element.get('base') or page['url'], element['attrs']['href']).partition('#')
        except ValueError: return False      # an address that is none (`http://[x`): the page's script gave it, and it goes nowhere
        target = elements_by_id().get(fragment) if fragment.lower() not in ('', 'top') else None
        names_the_top = target is not None and (target['tag'] in ('html', 'body') or target.get('seq', first + 1) <= first)
        return address == page['url'].partition('#')[0] and (fragment.lower() in ('', 'top') or names_the_top)

    def top_link_nodes(self, ix, depth, backend, graphic, name, element, dom, page, viewport):
        """The link and its graphic as `node` makes them from what the browser's tree would say of them. A node made here is not in the tree (`node_outside_the_tree`)."""
        link = {'nodeId': f'top-link:{backend}', 'role': {'value': 'link'}, 'name': {'value': name, 'sources': [{'type': 'contents', 'value': {'value': name}}]}, 'backendDOMNodeId': backend,
                'description': {'value': element['attrs']['title']} if element['attrs'].get('title') else {},
                'properties': [{'name': 'url', 'value': {'value': urljoin(element.get('base') or page['url'], element['attrs']['href'])}}, {'name': 'focusable', 'value': {'value': True}}]}
        image = {'nodeId': f'top-link:{graphic}', 'role': {'value': 'image'}, 'name': {'value': element_name(dom, graphic) or name, 'sources': [{'type': 'relatedElement', 'value': {'value': name}}]}, 'backendDOMNodeId': graphic}
        parents = {ix: -1, ix + 1: ix}; roles = {ix: 'link', ix + 1: 'image'}
        out = [self.node_outside_the_tree(ix, link, depth, -1, 'link', dom, page, viewport, ('backend', backend), parents, roles),
               self.node_outside_the_tree(ix + 1, image, depth + 1, ix, 'image', dom, page, viewport, ('backend', graphic), parents, roles, None, 'link')]
        for node in out:
            node.update(wordStarts=[], wordEnds=[], sentenceStarts=[], sentenceEnds=[], lineStartOffsets=[])
        out[0]['childrenIx'] = [ix + 1]; out[1]['children'] = []; out[1]['depth'] = depth + 1
        return out

    def patch(self, ax, ids, backends, dom, page, viewport):
        """The node list of the last conversion (`retain`) brought up to date when only the nodes in `ids` (AX node ids) and `backends` (DOM nodes whose style changed) can have changed, and the viewport and the page's state: the nodes
        are made again as `convert` makes them, and one that differs from what was made before in more than the focus, the look and the page's address is not something this knows the effect of (a name is in the text marks of the
        nodes above it): `Unpatchable`, and the page is converted whole. The result is the list `convert` makes of the same page."""
        c = self.context
        if c is None or c.dom is not dom: raise Unpatchable('there is no conversion to bring up to date')
        if page['url'].partition('#')[0] != c.url.partition('#')[0]: raise Unpatchable('the page is at another address: which links go to the top of it is not what was found')
        dirty = {0, *(c.ix_of[i] for i in ids if i in c.ix_of), *(c.ix_of_backend[b] for b in backends if b in c.ix_of_backend)}
        if c.focus >= 0: dirty.add(c.focus)
        for backend in backends:      # a formula's inner HTML holds what changed below it
            while backend is not None:
                i = c.ix_of_backend.get(backend)
                if i is not None and c.roles[i] in MATH_ROLES: dirty.add(i)
                backend = dom.get(backend).get('up')
        self.linked = set(c.linked)
        nodes = list(c.nodes); base = list(c.base)
        for i in sorted(dirty): nodes[i], base[i] = self.remake(c, i, nodes, base[i], ax, dom, page, viewport)
        flagged = [i for i in sorted(dirty) if nodes[i]['state'].get('focused')]      # the one that has the focus is the last, the deepest, as `convert` has it
        focus = flagged[-1] if flagged else -1
        for i in flagged[:-1]: nodes[i]['state'].pop('focused')
        if viewport != c.viewport: self.scroll(c, nodes, ax, dom, viewport)
        c.nodes, c.base, c.linked, c.viewport, c.focus = nodes, base, self.linked, viewport, focus
        return with_left_out({'nodes': nodes, 'focusIx': focus, 'url': page['url'], 'title': page['title'], 'viewport': viewport, 'sel': {'anchorIx': -1, 'anchorOffset': 0, 'focusIx': -1, 'focusOffset': 0}}, c.top_links, c.hidden_breaks)

    def remake(self, c, i, nodes, kept, ax, dom, page, viewport):
        """Node `i` made again as `convert` makes it, taken into the list made before: the new node, and what `node` made of it (the next `kept`). Only what may change in a node is taken from the new one; the rest stays as the passes after
        `node` left it. A change in anything else is `Unpatchable`."""
        n = ax[c.order[i][0]['nodeId']]; depth, p = c.order[i][1], c.parent_of[i]
        fresh = self.node(i, n, depth, p, c.roles[i], dom, page, viewport, c.keys[i], c.parent_of, c.roles, nodes[p]['language'] if p >= 0 and 'backendDOMNodeId' not in n else None, c.roles[p] if p >= 0 else None)
        changed = [k for k in fresh.keys() | kept.keys() if k not in INTERNAL and fresh.get(k, MISSING) != kept.get(k, MISSING)]
        for k in changed:
            if i in c.restored and k in ('name', 'nameFrom', 'description', 'descriptionFrom'): raise Unpatchable('the words for a failed video, or for what holds one, changed')
            if k == 'state':
                now, was = fresh['state'], kept['state']
                if any(now.get(x) != was.get(x) for x in now.keys() | was.keys() if x not in ('focused', 'offscreen')): raise Unpatchable('the state of a node changed')
            elif k not in PATCHABLE: raise Unpatchable(f'{k} of a node changed')
            elif k in ('name', 'nameFrom') and c.roles[i] in TEXTUAL: raise Unpatchable('the text of a node changed')
            elif k in ('name', 'nameFrom') and c.roles[i] == 'image': raise Unpatchable('the name of an image changed')      # which image is the first unlabelled one may change with it
        new = dict(nodes[i])
        for k in changed:
            if k == 'state': continue
            if k in fresh: new[k] = fresh[k]
            else: new.pop(k, None)
        new['state'] = {**nodes[i]['state'], **({'focused': True} if fresh['state'].get('focused') else {})}
        if not fresh['state'].get('focused'): new['state'].pop('focused', None)
        return new, {**fresh, 'state': dict(fresh['state'])}

    @staticmethod
    def scroll(c, nodes, ax, dom, viewport):
        """The page was scrolled: which nodes are off the screen again. A node is when its own box is (or, where that is empty, its children's: `shown_by_children`), and a node with no box of its own (a line of text, a pseudo-element) when its parent is."""
        kids = {}
        for i, p in c.parent_of.items(): kids.setdefault(p, []).append(i)
        for i, node in enumerate(nodes):
            backend = c.order[i][0].get('backendDOMNodeId')
            off = dom.is_offscreen(backend, viewport, bool(node['state'].get('focusable'))) if backend is not None else False
            if off and dom.shown_by_children(node, backend, [nodes[k] for k in kids.get(i, ())], viewport): off = False
            if 'location' not in node and c.parent_of[i] >= 0 and nodes[c.parent_of[i]]['state'].get('offscreen'): off = True
            if bool(node['state'].get('offscreen')) != off:
                nodes[i] = node = dict(node, state={k: v for k, v in node['state'].items() if k != 'offscreen'} | ({'offscreen': True} if off else {}))

    @staticmethod
    def in_media(i, parent_of, roles):
        """Whether node `i` is a video or an audio, or is in one."""
        while i >= 0 and roles[i] not in ('video', 'audio'): i = parent_of[i]
        return i >= 0

    def node(self, i, n, depth, parent, role, dom, page, viewport, key, parent_of, roles, parent_lang=None, parent_role=None):
        props = {p['name']: p['value'].get('value') for p in n.get('properties', [])}
        backend = n.get('backendDOMNodeId')
        d = dom.get(backend) if backend is not None else {}
        attrs = d.get('attrs', {}); style = d.get('style', {})
        name = n.get('name', {}).get('value', '') if isinstance(n.get('name'), dict) else ''
        if backend is not None and not d and self.in_media(parent, parent_of, roles): name = edge_words(name)      # the browser's own controls are in the accessibility tree and not in the DOM snapshot
        value = n.get('value', {}).get('value') if isinstance(n.get('value'), dict) else None
        if role == 'staticText' and 'glyph' in d: name = d['glyph']      # the icon's text in the tree is its CSS alternative text (`content: "x" / "alt"`): a link's name has it, the text NVDA reads in the page does not (A11-809)
        if attrs.get('aria-valuetext') and role in RANGE_ROLES: value = attrs['aria-valuetext']      # a range's words (aria-valuetext) are what it holds, as chrome.automation's `value`: the protocol's own `valuetext` property is empty
        title = title_under_empty_label(n.get('name', {}).get('sources')) if not name and isinstance(n.get('name'), dict) else None
        if title: name = title      # the field's own title, which an empty wrapping <label> hid from the protocol's name
        out = {'depth': depth, 'ix': i, 'uid': self.uid(key), 'role': role, 'nameFrom': 'title' if title else 'contents' if role in ('staticText', 'inlineTextBox') else name_from(n.get('name', {}).get('sources')),
               'value': '' if value is None else str(value), 'indexInParent': 0, 'standardActions': ['doDefault'] if role not in ('inlineTextBox',) else [], 'hasPopup': '' if props.get('hasPopup') in (None, 'false') else props['hasPopup']}
        if name: out['name'] = name
        description = n.get('description', {}).get('value')
        repeats_title = bool(title) and description == title      # build 160 repeats the title as the description of a field it names by it
        if description and not repeats_title: out['description'] = description; out['descriptionFrom'] = description_from(attrs)
        if d.get('tag') and d['tag'] != '#text': out['htmlTag'] = '#document' if d['tag'] == '#document' else d['tag']
        if backend is None and role in ('image', 'genericContainer'): out['axId'] = n['nodeId']      # the image of a pseudo-element, and the box Chromium makes round it, have no element: Chromium's own id is all that tells one from the one that replaced it (`read_again.identity`)
        if backend in self.remade: out[REMADE] = True
        if attrs.get('id'): out['htmlId'] = attrs['id']
        if attrs.get('role') and role in XML_ROLE_NODES: out['authorRole'] = attrs['role']      # the role attribute as written: Chromium's `xml-roles` is that string, whether or not NVDA knows a word of it (emu/standin.py `ia2_attrs`)
        if backend is not None: out['backendId'] = backend      # the DOM node the browser holds for this one: what the page's focus is matched to (predictor/matching.py `match_focus`)
        if role in MATH_ROLES and backend is not None: out['mathContent'] = dom.inner_html(backend)
        if d.get('tag') == 'input': out['inputType'] = (attrs.get('type') or 'text').lower()
        if style.get('display') and d.get('type') == 1: out['display'] = style['display']
        if role in ('link', 'button') and 'seq' in d and dom.get(d.get('up')).get('tag') == 'body': out['heldByBody'] = True      # the element's parent, not the node's, and in the page's own document (`seq`): predictor/scrolling.py `holder_of_a_blank_line`
        out['language'] = (d['language'] if d.get('language') is not None else None) or (parent_lang if parent_lang is not None else page.get('lang') or '')
        if props.get('level') is not None: out['hierarchicalLevel'] = props['level']
        if props.get('invalid') is not None: out['invalidState'] = str(props['invalid'])
        if props.get('checked') is not None: out['checked'] = str(props['checked']).lower()
        elif props.get('pressed') is not None: out['checked'] = str(props['pressed']).lower()
        if props.get('selected') is not None: out['selected'] = bool(props['selected'])
        if props.get('disabled'): out['restriction'] = 'disabled'
        elif props.get('readonly'): out['restriction'] = 'readOnly'
        if props.get('roledescription'): out['roleDescription'] = props['roledescription']
        if props.get('autocomplete') and props['autocomplete'] != 'none': out['autoComplete'] = props['autocomplete']
        if attrs.get('placeholder'): out['placeholder'] = attrs['placeholder']
        if attrs.get('accesskey'): out['accessKey'] = attrs['accesskey']
        if attrs.get('aria-keyshortcuts'): out['keyShortcuts'] = attrs['aria-keyshortcuts']
        if attrs.get('aria-current') not in (None, ''): out['ariaCurrentState'] = attrs['aria-current']
        if attrs.get('aria-sort'): out['sortDirection'] = {'none': 'unsorted'}.get(attrs['aria-sort'], attrs['aria-sort'])
        if props.get('url'): out['url'] = props['url']
        elif role == 'image' and attrs.get('src'): out['url'] = urljoin(d.get('base') or page['url'], attrs['src'])
        out['defaultActionVerb'] = self.action_verb(role, d, attrs, out.get('checked'), props)
        if role == 'rootWebArea':
            top = parent < 0      # a frame's document is not the page: it has its own address and title
            loaded = page['readyState'] == 'complete' if top else True
            out.update(docTitle=page['title'] if top else name, docUrl=page['url'] if top else props.get('url', ''), docLoaded=loaded, docLoadingProgress=1 if loaded else 0.5, htmlTag='#document', url=page['url'] if top else props.get('url', ''),
                       scrollable=False, scrollX=0, scrollXMax=0, scrollXMin=0, scrollY=0, scrollYMax=0, scrollYMin=0)
            if top and not name: out['name'] = page['title']
        # the box and the look
        b = d.get('bounds')
        if b: out['location'] = out['unclippedLocation'] = {'left': round(b[0]), 'top': round(b[1]), 'width': round(b[2]), 'height': round(b[3])}      # whole pixels, as chrome.automation gives them
        if style:
            out['fontFamily'] = style.get('font-family', '').strip('"'); out['fontSize'] = px(style.get('font-size')) or 16.0
            out['color'] = argb(style.get('color')); out['backgroundColor'] = argb(style.get('background-color'))
            out['bold'] = int((style.get('font-weight') or '400') if (style.get('font-weight') or '400').isdigit() else 400) >= 600
            out['italic'] = style.get('font-style') == 'italic'
            out['underline'] = 'underline' in (style.get('text-decoration-line') or ''); out['lineThrough'] = 'line-through' in (style.get('text-decoration-line') or '')
            out = {k: v for k, v in out.items() if v is not None}
        # state
        state = {}
        if props.get('focusable'): state['focusable'] = True
        if props.get('focused'): state['focused'] = True
        editable = props.get('editable')
        if editable in ('plaintext', 'richtext'): state['editable'] = True
        if editable == 'richtext': state['richlyEditable'] = True
        if is_non_atomic_text_field_root(role, d, attrs, state.get('editable')): out['nonAtomicTextFieldRoot'] = True
        if props.get('multiline') or (state.get('editable') and d.get('tag') != 'input' and sets_contenteditable(attrs) and attrs.get('aria-multiline') != 'false' and role in ('genericContainer', 'textField')): state['multiline'] = True      # an editing host of the page's own is a block of lines
        if is_required(props, d): state['required'] = True
        if props.get('multiselectable'): state['multiselectable'] = True
        if props.get('orientation') in ('vertical', 'horizontal'): state[props['orientation']] = True
        if props.get('expanded') is True: state['expanded'] = True
        elif props.get('expanded') is False: state['collapsed'] = True
        if d.get('tag') == 'input' and out.get('inputType') == 'password': state['protected'] = True
        if props.get('hidden') or style.get('visibility') in ('hidden', 'collapse'): state['invisible'] = True
        if role == 'menuListPopup': state['invisible'] = True; out['htmlTag'] = 'div'; out['display'] = 'none'      # a select's popup is in a closed shadow root, not in the snapshot: Chromium holds it hidden, with its options not selected
        if role == 'menuListOption':
            out['display'] = 'block'
            if not out.get('selected'): state['invisible'] = True
        focusable = bool(state.get('focusable'))
        if dom.is_offscreen(backend, viewport, focusable): state['offscreen'] = True
        clipper = dom.clipped_by(backend) if state.get('focusable') else None
        if role == 'iframe' and dom.is_pinned(backend): out['pinned'] = True      # no scroll of the page moves it (predictor/off_screen.py `frame_document_off`)
        if clipper is not None: out['clippedBy'], out['clippedShut'] = clipper, dom.is_shut(clipper)      # read for a focus move alone (predictor/off_screen.py `out_of_view`)
        if d.get('tag') == 'a' and d.get('name') == 'a': out['svgAnchor'] = True      # an HTML element's name is given in capitals: an SVG `<a>` marks nothing in it linked (emu/standin.py `is_linked`)
        if role == 'link' and (props.get('url') or 'href' in attrs): self.linked.add(i); state['linked'] = True      # a link that goes somewhere (an anchor with no href, or a role=link, does not), and its text, and nothing else below it (measured against chrome.automation)
        elif role == 'staticText' and any(j in self.linked for j in self.ancestors(i, parent_of)): state['linked'] = True
        if role == 'link' and self.refers_to_its_own_document(d.get('tag'), attrs): state['visited'] = True
        if role == 'genericContainer' and not d and parent_role in TEXT_FIELDS: out['htmlTag'] = 'div'; out['display'] = 'flow-root'      # the editor Chromium puts inside a text field is in a closed shadow root: not in the snapshot
        if (d.get('tag') == 'button' and attrs.get('type', 'submit') == 'submit') or (d.get('tag') == 'input' and out.get('inputType') in ('submit', 'image')): out['_submit'] = True
        out['state'] = state
        in_words = attrs.get('type') == 'number' and attrs.get('aria-valuetext')      # the field says words, and the digits selected in it are not a place in them
        if state.get('focused') and page.get('caret') and role in TEXT_FIELDS and not in_words: out['textSelStart'], out['textSelEnd'] = page['caret']
        elif role in TEXT_FIELDS: out['textSelStart'] = out['textSelEnd'] = 0
        # live regions: the node's own, and the nearest above it
        live = props.get('live') or ('off' if (attrs.get('aria-live') or '').strip().lower() == 'off' else None)      # the protocol gives `live` for an active region only; NVDA on Windows gets `off` too (A11-845)
        if live: out['liveStatus'] = live
        if props.get('atomic'): out['liveAtomic'] = True
        if props.get('relevant'): out['liveRelevant'] = props['relevant']
        if props.get('busy'): out['liveBusy'] = True
        out['_props'] = props
        out['_dom'] = {'attrs': attrs, 'tag': d.get('tag'), 'form': d.get('form'), 'scope': d.get('scope')}
        return out

    @staticmethod
    def refers_to_its_own_document(tag, attrs):
        """Whether a link's `href` is written empty. Blink takes such a link for visited, whatever the history holds (`VisitedLinkState`), so NVDA says so. An `href` that resolves to the same address (`/`, the
        full address) is not such a link (A11-866)."""
        return tag in ('a', 'area') and 'href' in attrs and not attrs['href']

    @staticmethod
    def native_action(tag, attrs):
        """A native control a click acts on: what Chromium takes for the element a node's action is, with no script."""
        if tag in ('a', 'area'): return 'href' in attrs
        if tag == 'input': return (attrs.get('type') or 'text').lower() not in ('hidden', 'range')
        return tag in ('button', 'select', 'textarea', 'summary', 'option')

    @staticmethod
    def action_verb(role, d, attrs, checked, props):
        """Chromium's `AXObject::Action` for a node, from its role and its element."""
        tag = d.get('tag')
        editable_root = attrs.get('contenteditable') in ('', 'true', 'plaintext-only') and role not in ('staticText', 'inlineTextBox')
        if role in ('textField', 'searchBox', 'textFieldWithComboBox') or (role == 'spinButton' and tag == 'input'): return 'activate'
        if role in CHECKABLE: return 'uncheck' if checked == 'true' else 'check'
        if role in ACTION_VERB: return ACTION_VERB[role]
        if editable_root: return 'activate'
        clickable = d.get('clickable') or (tag == 'input' and (attrs.get('type') or '').lower() in CLICK_INPUTS) or Converter.native_action(tag, attrs)
        if clickable and not props.get('disabled'):      # `AXNodeObject::IsClickable`: "Disabled nodes are never considered clickable", with a listener or without
            return 'click' if role not in ('rootWebArea', 'staticText', 'inlineTextBox') else 'clickAncestor'
        return 'clickAncestor'

    @staticmethod
    def ancestors(i, parent_of):
        while parent_of[i] >= 0:
            i = parent_of[i]; yield i

    def relations(self, nodes, order, ix_of, ix_of_backend):
        for i, (n, _, _) in enumerate(order):
            for prop, key in (('labelledby', 'labelledByIx'), ('details', 'detailsIx')):      # the two relations chrome.automation gives as nodes; the others (error message, controls, described by) it does not, and the emulator does not read them
                related = [p['value'].get('relatedNodes') or [] for p in n.get('properties', []) if p['name'] == prop]
                targets = [ix_of_backend.get(r.get('backendDOMNodeId'), -1) for r in (related[0] if related else [])]
                if any(t >= 0 for t in targets): nodes[i][key] = targets
        for i, nd in enumerate(nodes):
            for target in nd.get('labelledByIx', []):
                if target >= 0: nodes[target].setdefault('labelForIx', []).append(i)
        for nd in nodes: nd.pop('_props', None)
        for i, nd in enumerate(nodes):
            nd['childrenIx'] = []
        for i, (n, depth, p) in enumerate(order):
            if p >= 0: nodes[p]['childrenIx'].append(i); nodes[i]['indexInParent'] = len(nodes[p]['childrenIx']) - 1
        for nd in nodes:
            if not nd['childrenIx']: del nd['childrenIx']; nd['children'] = []

    @staticmethod
    def is_offered_a_description(nd):
        """Whether an image is one Chromium offers to describe: an <img> the page shows, large enough, and does not name. One the page hides is in the tree only once the focus has been among what hid it, and a sweep leaves it out."""
        if nd['role'] != 'image' or nd.get('htmlTag') != 'img' or not nd.get('url') or nd.get('name') or 'ariaHidden' in nd: return False
        box = nd.get('location') or {}
        return not any(a in nd['_dom']['attrs'] for a in NAMING_ATTRIBUTES) and min(box.get('width', 0), box.get('height', 0)) >= SMALLEST_DESCRIBED_IMAGE

    def offer_image_description(self, nodes):
        """Marks the images Chromium offers to describe as it does to NVDA on the fleet: each is an `Unlabelled graphic`, and the page's first is named by the offer. A link that has no name takes that one, as Edge
        makes a link's name of what it holds, and NVDA says the link's name on its focus."""
        offered = [nd for nd in nodes if self.is_offered_a_description(nd)]
        if not offered: return
        for image in offered: image['roleDescription'] = UNLABELLED_GRAPHIC
        offered[0].update(name=IMAGE_PROMPT, nameFrom='attribute', unnamedImage=True)      # `unnamedImage`: the name is the browser's, the page gave none
        parent = {c: p for p, nd in enumerate(nodes) for c in nd.get('childrenIx', ())}
        p = parent.get(next(i for i, nd in enumerate(nodes) if nd is offered[0]))
        while p is not None and nodes[p]['role'] != 'link': p = parent.get(p)
        if p is not None and not nodes[p].get('name'): nodes[p].update(name=IMAGE_PROMPT, nameFrom='contents', unnamedImage=True)

    def title_refused_frames(self, nodes, order, parent_of, roles, dom, page):
        """A frame that was refused holds the browser's own error page, which Edge titles with the host it was refused from (18712: `play dot vidyard dot com, document`); Chromium's headless shell gives it no title."""
        for i, nd in enumerate(nodes):
            holder = parent_of[i]
            if holder < 0 or roles[i] != 'rootWebArea' or nd.get('name') or not nd['url'].startswith('chrome-error://'): continue
            element = dom.get(order[holder][0].get('backendDOMNodeId'))
            src = (element.get('attrs') or {}).get('src')
            try: host = urlsplit(urljoin(element.get('base') or page['url'], src)).hostname if src else None
            except ValueError: continue      # an address that is no address (`http://[x`), which the page can set after the frame was refused
            if host: nd['name'] = nd['docTitle'] = host

    def defaults(self, nodes, parent_of):
        """A form's default button is its first submit button: Chromium marks it `default`. (A form-associated button outside the form, by the `form` attribute, is not found.)"""
        seen = set()
        for i, nd in enumerate(nodes):
            if not nd.pop('_submit', False): continue
            form = next((a for a in self.ancestors(i, parent_of) if nodes[a].get('htmlTag') == 'form'), None)
            if form is not None and form not in seen: seen.add(form); nd['state']['default'] = True

    def counts(self, nodes, kids, roles):
        """Position in a set, size of a set, and the table model: where each cell is, what it spans, and its header cells. Worked out from the tree and the page's attributes as Chromium does, and not read from the AXNode."""
        self.sets(nodes, kids, roles)
        for t, nd in enumerate(nodes):
            if nd['role'] in TABLE_ROLES: self.table(t, nodes, kids, roles)
        for nd in nodes: nd.pop('_dom', None)

    def text_marks(self, nodes, kids, roles):
        """Word, sentence and line starts of the nodes that hold text. A text field's are its value's, a static text's lines are those of its inline text boxes (Chromium makes one for each line it laid out),
        and any other node's are those of the text it holds (the static texts below it, joined)."""
        inner = {}
        def text_of(i):
            if i in inner: return inner[i]
            role = nodes[i]['role']
            if role in ('inlineTextBox', 'staticText', 'lineBreak'): t = nodes[i]['name']
            elif role in TEXT_FIELDS: t = nodes[i]['value']
            else: t = ''.join(text_of(c) for c in kids.get(i, []) if roles[c] != 'inlineTextBox')
            inner[i] = t; return t
        for i, nd in enumerate(nodes):
            text = text_of(i)
            starts, ends = word_bounds(text)
            nd['wordStarts'], nd['wordEnds'] = starts, ends
            nd['sentenceStarts'] = sentence_starts(text); nd['sentenceEnds'] = []
            lines = [0] if text else []
            if nd['role'] == 'staticText':
                pos = 0
                for c in [c for c in kids.get(i, []) if roles[c] == 'inlineTextBox'][:-1]: pos += len(nodes[c]['name']); lines.append(pos)
            nd['lineStartOffsets'] = lines

    def containers(self, nodes, parent_of):
        """The live region a node is in: the nearest ancestor-or-self that sets one. A node that is `off` sets none."""
        region = []      # the node that is the live region each node is in: itself if it sets one, else the one its parent is in (a parent comes before its children)
        for i, nd in enumerate(nodes):
            a = i if nd.get('liveStatus') not in (None, 'off') else (region[parent_of[i]] if parent_of[i] >= 0 else None)
            region.append(a)
            if a is not None:
                nd['containerLiveStatus'] = nodes[a]['liveStatus']; nd['containerLiveAtomic'] = bool(nodes[a].get('liveAtomic')); nd['containerLiveBusy'] = bool(nodes[a].get('liveBusy'))
                if nodes[a].get('liveRelevant'): nd['containerLiveRelevant'] = nodes[a]['liveRelevant']
