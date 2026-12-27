"""The page's elements (`Dom`), read from a DOMSnapshot, and what their boxes and styles say: off the screen, clipped, required, `aria-hidden` (axtree.py)."""
import collections, re, unicodedata

from page_raw import NATIVE_CLICK_TAGS, STYLES, document_language

UNCLIPPING_DISPLAYS = ('inline', 'contents', 'table-row', 'table-row-group', 'table-header-group', 'table-footer-group')      # `overflow` does not apply to such a box
REQUIRABLE_TAGS = ('input', 'select', 'textarea')      # the elements the `required` attribute is of
UNREQUIRABLE_INPUTS = ('hidden', 'range', 'color', 'submit', 'button', 'reset', 'image')      # and the kinds of <input> it means nothing to


MOVING_STYLES, FILTER_STYLES = ('transform', 'translate', 'rotate', 'scale', 'perspective'), ('filter', 'backdrop-filter')      # a value of one of these makes an element hold the fixed boxes in it (`holds_fixed`)
HOLDING_CONTAINMENTS = {'layout', 'paint', 'strict', 'content'}      # and so does `contain` with one of these


def is_point_box(bounds):
    """Whether a box has neither width nor height."""
    return bounds[2] <= 0 and bounds[3] <= 0


def is_offscreen(bounds, viewport, focusable=False, pinned=False):
    """Whether a box (DOMSnapshot's, in page coordinates) lies wholly outside the viewport the page is scrolled to, or, for a node that can take the focus, is a point: a box of neither width nor height (a visually hidden button of 0x0 is off screen wherever it stands; the fleet does not say it of a box that has one side, and nothing is known of a node the focus cannot reach, A11-740).
    Above and left of the viewport is judged by the page's start: a box there is off the screen. A `pinned` box, which no scroll moves (`Dom.is_pinned`), is judged by the window the page is scrolled to on all four sides (A11-902)."""
    if not (bounds and viewport): return False
    if focusable and is_point_box(bounds): return True
    page_x, page_y = viewport.get('pageX', 0), viewport.get('pageY', 0)
    left, top = (page_x, page_y) if pinned else (0, 0)
    return bounds[1] + bounds[3] < top or bounds[1] > page_y + viewport.get('clientHeight', 1e9) or bounds[0] + bounds[2] < left or bounds[0] > page_x + viewport.get('clientWidth', 1e9)


def union(boxes):
    """The box round the boxes, or None where there are none."""
    if not boxes: return None
    left, top = min(box[0] for box in boxes), min(box[1] for box in boxes)
    return [left, top, max(box[0] + box[2] for box in boxes) - left, max(box[1] + box[3] for box in boxes) - top]


def shown_by_children(node, element, children, viewport, pinned=False):
    """Whether a box of no width or no height is on the screen through what it holds: Blink places a node with an empty box where its children are (`AXTree::RelativeToTreeBoundsInternal`, the union of their boxes, Chromium
    159 and 160), so a link of 0x0 around an image is where the image is, and is not off screen. A node whose children have no box either is left as `is_offscreen` says of it, and so is one whose own element
    (`element`, of DOMSnapshot) cuts off what it holds: the visually hidden button of 0x0 with its overflow hidden (A11-740). A `pinned` node's children are judged as it is (`is_offscreen`)."""
    box = node.get('location')
    if not box or (box['width'] > 0 and box['height'] > 0) or clips(element): return False
    boxes = [b for b in (child.get('location') for child in children) if b and b['width'] > 0 and b['height'] > 0]
    if not boxes: return False
    left, top = min(b['left'] for b in boxes), min(b['top'] for b in boxes)
    return not is_offscreen([left, top, max(b['left'] + b['width'] for b in boxes) - left, max(b['top'] + b['height'] for b in boxes) - top], viewport, pinned=pinned)


def passes_by(position, style):
    """Whether an element positioned `position` is placed past a box of the style `style` above it, which then neither holds nor clips it: an absolute one passes a box that is neither positioned nor transformed."""
    return position == 'absolute' and style.get('position') in (None, 'static') and style.get('transform') in (None, 'none')


def holds_fixed(element):
    """Whether an element is what the `position: fixed` boxes inside it are placed in, in place of the window, so that they scroll with it. A filter on <html> does not make it one."""
    style = element.get('style', {})
    placing = MOVING_STYLES if element.get('tag') == 'html' else MOVING_STYLES + FILTER_STYLES
    if any(style.get(name) not in (None, 'none') for name in placing): return True
    if set((style.get('contain') or '').split()) & HOLDING_CONTAINMENTS: return True
    return bool(set(re.split(r'[,\s]+', style.get('will-change') or '')) & set(MOVING_STYLES + FILTER_STYLES))


def clips(element):
    """Whether an element's box cuts off what it holds: its `overflow` is not visible, and `overflow` applies to it (it does to an <svg>, which is replaced, though its box be an inline one)."""
    style = element.get('style', {})
    applies = element.get('tag') == 'svg' or style.get('display') not in UNCLIPPING_DISPLAYS
    return applies and any(overflows(style))


def overflows(style):
    """For `overflow-x` and `overflow-y`, whether the value cuts off what overflows that way."""
    return [style.get(axis) not in (None, 'visible') for axis in ('overflow-x', 'overflow-y')]


def clips_both_ways(element): return all(overflows(element.get('style', {})))


def common_area(boxes):
    """(left, top, right, bottom) of what every box (left, top, width, height) covers: empty where right <= left or bottom <= top."""
    return (max(x for x, _, _, _ in boxes), max(y for _, y, _, _ in boxes), min(x + w for x, _, w, _ in boxes), min(y + h for _, y, _, h in boxes))


def is_required(properties, element):
    """Whether NVDA says `required` of the element: the protocol says it is, or it has the attribute and is of a kind the attribute means something to. The protocol leaves it off a searchbox, a select and a radio that have it, and NVDA on the fleet says it."""
    attrs = element.get('attrs', {})
    return bool(properties.get('required')) or ('required' in attrs and element.get('tag') in REQUIRABLE_TAGS and (attrs.get('type') or '').lower() not in UNREQUIRABLE_INPUTS)


def is_aria_hidden(element):
    """Whether the page marks an element (of DOMSnapshot) `aria-hidden="true"`. Chromium does not take the mark from <html> or <body>."""
    return element.get('tag') not in ('html', 'body') and (element.get('attrs', {}).get('aria-hidden') or '').lower() == 'true'      # an empty value is None here


# ------------------------------------------------------------------------------------------------ the page's elements

def shadow_marked(nodes):
    """The numbers, in one document of a DOMSnapshot, of the nodes it marks as in a shadow tree (`shadowRootType` is of the tree a node is in)."""
    marks = nodes.get('shadowRootType', {})
    return {i for i, kind in zip(marks.get('index', []), marks.get('value', [])) if kind >= 0}


class Dom:
    """The elements of a DOMSnapshot by backendNodeId: tag, attributes, computed style and the box."""
    partial = False      # whether it holds only a part of the page (focus_tree.py `Described`)

    @classmethod
    def of(cls, raw):
        """The elements of what `fetch` read."""
        return cls(raw['dom'], raw.get('listeners', ()), raw['page'].get('language', ''))

    def __init__(self, snapshot, listeners=(), browser_language=''):
        strings = snapshot['strings']; table = strings + [None]; s = table.__getitem__      # a string by its number; -1, which the snapshot gives for none, is the last of the table
        listeners = set(listeners)
        self.by_backend = {}; self.frame_of_owner = {}      # frame_of_owner: the backend id of an iframe element -> the id of the frame it holds
        self.elements = []      # the backend ids of the main document's elements in document order, as the page's `querySelectorAll('*')` lists them: not the pseudo-elements, and none in a shadow tree (the numbers cdp.py's probe gives)
        self.shadowed = False      # whether the page has a shadow tree (the numbers above do not hold for it)
        for number, doc in enumerate(snapshot['documents']):
            nodes = doc['nodes']
            layout = {}
            for row, node in enumerate(doc['layout']['nodeIndex']): layout[node] = row
            texts = collections.Counter(node for node, text in zip(doc['layout']['nodeIndex'], doc['layout']['text']) if text >= 0)      # a pseudo-element has a box of its own, and one for each piece of text in it
            clickable = set(nodes.get('isClickable', {}).get('index', []))
            pseudos = {i for i, kind in zip(nodes.get('pseudoType', {}).get('index', []), nodes.get('pseudoType', {}).get('value', [])) if strings[kind] in ('before', 'after')}
            contents = dict(zip(nodes.get('contentDocumentIndex', {}).get('index', []), nodes.get('contentDocumentIndex', {}).get('value', [])))
            backends, parents, names, kinds, attributes = nodes['backendNodeId'], nodes['parentIndex'], nodes['nodeName'], nodes['nodeType'], nodes['attributes']; base = s(doc.get('baseURL'))
            node_values = nodes.get('nodeValue') or []
            lang = document_language(nodes, s, s(doc.get('contentLanguage', -1)), browser_language)
            for i, backend in enumerate(backends):
                attrs = attributes[i]; parent = parents[i]
                tag = (s(names[i]) or '').lower()
                info = {'backend': backend, 'tag': tag, 'type': kinds[i], 'attrs': dict(zip(map(s, attrs[0::2]), map(s, attrs[1::2]))) if attrs else {}, 'parent': parent,
                        'up': backends[parent] if parent >= 0 else None,      # the backend id of the parent node
                        'lang': lang if parent == -1 else None, 'base': base,
                        'clickable': i in clickable and (tag not in NATIVE_CLICK_TAGS or backend in listeners)}      # the page's own click listener, which is what makes a node `click`
                if number == 0: info['seq'] = i      # where the node is in the main document, which the snapshot lists in document order: what a node the browser's tree leaves out is placed by (`Converter.top_links`)
                if kinds[i] == 3 and i < len(node_values): info['text'] = s(node_values[i]) or ''
                if i in contents: self.frame_of_owner[backend] = snapshot['documents'][contents[i]].get('frameId') and strings[snapshot['documents'][contents[i]]['frameId']]
                row = layout.get(i)
                if row is not None:
                    values = [s(x) for x in doc['layout']['styles'][row]]
                    info['style'] = dict(zip(STYLES, values)) if values else {}
                    info['bounds'] = doc['layout']['bounds'][row]
                    if parent >= 0 and i in pseudos and texts[i] == 1: info['drawn'] = s(doc['layout']['text'][row])
                self.by_backend[backend] = info
            # the language a node is in is the nearest lang attribute above it, else the document's (`document_language`)
            index_of = {i: backend for i, backend in enumerate(nodes['backendNodeId'])}
            known = {}
            def language(i):
                path = []
                while i >= 0 and i not in known:
                    a = self.by_backend[index_of[i]]
                    if a['attrs'].get('lang'): known[i] = a['attrs']['lang']; break      # Chromium skips an empty one
                    path.append(i); i = a['parent']
                value = known[i] if i >= 0 else lang
                for j in path: known[j] = value
                return value
            for i, backend in enumerate(nodes['backendNodeId']): self.by_backend[backend]['language'] = language(i)
            pseudo = dict(zip(nodes.get('pseudoType', {}).get('index', []), (strings[v] for v in nodes.get('pseudoType', {}).get('value', []))))
            for i, backend in enumerate(nodes['backendNodeId']):      # what is below each node, and which nodes the page does not number (incremental.py)
                self.by_backend[backend]['children'] = []
                if i in pseudo: self.by_backend[backend]['pseudo'] = pseudo[i]      # 'before', 'after', 'marker': the pseudo-element this node is
            for i, backend in enumerate(nodes['backendNodeId']):
                if nodes['parentIndex'][i] >= 0: self.by_backend[nodes['backendNodeId'][nodes['parentIndex'][i]]]['children'].append(backend)
            for backend in nodes['backendNodeId']: self.keep_icon_glyph(backend)
            if number == 0: self.list_elements(nodes)
            self.record_radio_group_bounds(nodes)

    def record_radio_group_bounds(self, nodes):
        """`form` and `scope` of each `input` of one document of a DOMSnapshot, which bound a radio button's group: the nearest <form> above it, and for one in a shadow tree the host it is under. The snapshot marks
        every node of a shadow tree, has none for its root and hangs what the tree holds on the host, so the first unmarked node above is the outermost host: trees nested under it are not told apart."""
        backends, parents, marked = nodes['backendNodeId'], nodes['parentIndex'], shadow_marked(nodes)
        def nearest_above(i, found):
            i = parents[i]
            while i >= 0 and not found(i): i = parents[i]
            return backends[i] if i >= 0 else None
        for i, backend in enumerate(backends):
            element = self.by_backend[backend]
            if element['tag'] != 'input': continue
            element['form'] = nearest_above(i, lambda j: self.by_backend[backends[j]]['tag'] == 'form')
            element['scope'] = nearest_above(i, lambda j: j not in marked) if i in marked else None

    def keep_icon_glyph(self, backend):
        """`glyph` of a `::before` or `::after` that draws one icon glyph (a private-use character, in one box) in a link that has words: what NVDA reads in the page there, where the browser's tree has the content's
        alternative text (A11-809, quebec.ca's external links). Other generated text is left as the tree has it: what NVDA says of it is not measured."""
        element = self.by_backend[backend]; drawn = element.pop('drawn', None) or ''
        if len(drawn) != 1 or unicodedata.category(drawn) != 'Co': return
        above = element['up']
        while above is not None and self.by_backend[above]['tag'] != 'a': above = self.by_backend[above]['up']
        if above is not None and self.holds_words(above): element['glyph'] = drawn

    def holds_words(self, backend):
        """Whether an element has text of its own, a pseudo-element's apart."""
        stack = list(self.by_backend[backend]['children'])
        while stack:
            node = self.by_backend[stack.pop()]
            if 'pseudo' in node: continue
            if node.get('text', '').strip(): return True
            stack.extend(node['children'])
        return False

    def list_elements(self, nodes):
        marked = shadow_marked(nodes)
        pseudo = set(nodes.get('pseudoType', {}).get('index', [])); parents = nodes['parentIndex']; inside = {}
        def in_shadow_tree(i):
            if i < 0: return False
            if i not in inside: inside[i] = i in marked or in_shadow_tree(parents[i])
            return inside[i]
        self.shadowed = bool(marked)
        for i, backend in enumerate(nodes['backendNodeId']):
            if nodes['nodeType'][i] == 1 and i not in pseudo and not in_shadow_tree(i): self.elements.append(backend)

    def get(self, backend): return self.by_backend.get(backend) or {}

    def by_id(self):
        """The elements of the main document by their `id` (the first of each), made once."""
        if getattr(self, '_by_id', None) is None:
            self._by_id = {}
            for element in self.by_backend.values():
                if 'seq' in element and element['attrs'].get('id'): self._by_id.setdefault(element['attrs']['id'], element)
        return self._by_id

    def is_shut(self, backend):
        """Whether an element's box has no width or no height: if it clips, it can show nothing of what it holds, however that is scrolled."""
        box = self.get(backend).get('bounds')
        return bool(box) and not (box[2] and box[3])

    def extent(self, backend):
        """The box the browser gives an element's object: its own, and for an inline element what is laid out in it too, since an inline box is one line high whatever it holds (a link round an image). What is positioned out of
        the line (a screen reader's hidden words, an overlay) is not in it; an element with no box of its own (`display: contents`) stands for what it holds."""
        element = self.get(backend); boxes = [element.get('bounds')]
        if element.get('style', {}).get('display') == 'inline' or not element.get('bounds'):
            boxes += [self.extent(child) for child in element.get('children', []) if self.get(child).get('style', {}).get('position') not in ('absolute', 'fixed')]
        return union([box for box in boxes if box and box[2] and box[3]])

    def held_boxes(self, backend):
        """The boxes of what is laid out inside an element: of each element below it that has a width and a height, looked for through those that have not and do not clip (a block that holds only floats has no
        height). What is positioned out of the line is not counted, as in `extent`."""
        boxes = []
        for child in self.get(backend).get('children', []):
            element = self.get(child); box = element.get('bounds')
            if element.get('style', {}).get('position') in ('absolute', 'fixed'): continue
            if box and box[2] and box[3]: boxes.append(box)
            elif not clips(element): boxes += self.held_boxes(child)
        return boxes

    def screen_box(self, backend, focusable):
        """The box an element is on or off the screen by: its own, but for an inline element the focus can reach whose own box is a point, the box round what it holds, where it holds any (a link round blocks, A11-902)."""
        element = self.get(backend); box = element.get('bounds')
        if not (focusable and box and is_point_box(box) and element.get('style', {}).get('display') == 'inline') or clips(element): return box      # an <svg> of 0x0 is inline and shows nothing of what it holds
        return union(self.held_boxes(backend)) or box

    def is_pinned(self, backend):
        """Whether no scroll of the page moves the element: it is `position: fixed`, or inside such a box, and no element above that box holds it (`holds_fixed`), which would scroll with it. Only of the main
        document: the boxes of a frame's are the frame's own, which the page's scroll says nothing of."""
        element = self.get(backend)
        if 'seq' not in element: return False
        pinned = False
        while element:
            style = element.get('style', {})
            if holds_fixed(element): pinned = False
            if style.get('position') == 'fixed': pinned = True
            element = self.get(element.get('up'))
        return pinned

    def is_offscreen(self, backend, viewport, focusable):
        """Whether the element of a node is off the screen (`is_offscreen`, of the box and the pinning it has). A point that a box above it gives a side to (`widened_by_clipper`) is judged by where it stands.
        So is a node the focus can reach whose clipping boxes leave nothing of it in the window (`left_outside`), and one whose box has one side and stands at an edge of a box that clips it (`cut_at_edge`)."""
        if focusable and (self.left_outside(backend, viewport) or self.cut_at_edge(backend)): return True
        box = self.screen_box(backend, focusable)
        if focusable and box and is_point_box(box) and self.widened_by_clipper(backend): focusable = False
        return is_offscreen(box, viewport, focusable, self.is_pinned(backend))

    def offset_container(self, backend):
        """The box Chromium measures an element's box from (`AXObject::GetRelativeBounds`): the nearest box above it that scrolls or has a paint layer, and for an absolute element a positioned one. None where
        that is the document, which a fixed element is measured from."""
        position = self.get(backend).get('style', {}).get('position'); above = self.get(backend).get('up')
        while position != 'fixed' and above is not None:
            holder = self.get(above); style = holder.get('style', {})
            if holder.get('tag') in ('html', 'body'): break
            positioned = style.get('position') not in (None, 'static')
            layered = positioned or clips(holder) or style.get('transform') not in (None, 'none')
            if holder.get('bounds') and style.get('display') not in ('inline', 'contents') and layered and (positioned or position != 'absolute'): return above
            above = holder.get('up')
        return None

    def widened_by_clipper(self, backend):
        """Whether Chromium gives a side to the box of an element that has neither width nor height, so that it does not call it off screen for having no size (`sides_given`): a box with one side is not a point
        (18116's links at the top of a carousel, 18659's radios past the height of their section). With both sides given, the box lies outside the clipping box and is off screen."""
        across, down = self.sides_given(backend)
        return across != down

    def cut_at_edge(self, backend):
        """Whether Chromium gives an element's box the one side it lacks (`sides_given`): it is then not empty and still meets no part of the box that clips it, so it is off screen wherever the page is scrolled
        (19090's links of 1080x0, flush with the top of their slide's track)."""
        box = self.get(backend).get('bounds')
        if not box or (box[2] > 0) == (box[3] > 0): return False
        across, down = self.sides_given(backend)
        return down if box[2] > 0 else across

    def sides_given(self, backend):
        """For the width and the height, whether Chromium would give the side to an empty box of this element (`AXTree::RelativeToTreeBoundsInternal`, Chromium 159 and 160): for each box above that clips what it
        holds, a position at or past one of its edges is given 1 pixel there. The position is compared as Chromium compares it: measured from where that box is measured from, against the box's own size. The
        document's own edges are left out: its width holds a scroll bar that the snapshot does not give (18608)."""
        x, y = self.get(backend)['bounds'][:2]
        across = down = False
        number = self.offset_container(backend)
        while number is not None:
            holder, outer = self.get(number), self.offset_container(number)
            if clips(holder):
                left, top = self.get(outer)['bounds'][:2] if outer is not None else (0, 0)
                width, height = holder['bounds'][2:]
                across = across or not 0 < x - left < width
                down = down or not 0 < y - top < height
            number = outer
        return across, down

    def clipped_by(self, backend):
        """The box that wholly cuts off the element's, or None: one of the boxes that contain it and clip what they hold, such as a drawer of no height or a sub-menu that is shut. Chromium calls such an object off screen
        wherever in the viewport its own box is (`AXTree::RelativeToTreeBounds`). The boxes that contain it are not all those above it: a positioned element leaves the ones that do not place it, and one in the top layer
        (`popover`) leaves them all."""
        box = self.clipped_extent(backend)
        if box is None: return None
        left, top, right, bottom = box
        for number, (x, y, width, height) in self.clippers(backend):
            left, top, right, bottom = max(left, x), max(top, y), min(right, x + width), min(bottom, y + height)
            if right <= left or bottom <= top: return number
        return None

    def clipped_extent(self, backend):
        """(left, top, right, bottom) of what a clipping box can cut of the element, or None where there is nothing to cut."""
        box = self.extent(backend) or self.screen_box(backend, True)      # a link round floats has no extent: what it holds is what a box above it cuts off
        if not box or not (box[2] and box[3]) or 'popover' in self.get(backend).get('attrs', {}): return None
        return box[0], box[1], box[0] + box[2], box[1] + box[3]

    def shown_by_children(self, node, backend, children, viewport):
        """Whether the children of a node whose box has no size put it on the screen (`shown_by_children`), which they do not where the boxes that clip it leave nothing in the window."""
        if node['state'].get('focusable') and self.left_outside(backend, viewport): return False
        return shown_by_children(node, self.get(backend), children, viewport, self.is_pinned(backend))

    def clippers(self, backend):
        """The boxes that contain the element and clip what they hold, the innermost first: (backend, bounds) of each."""
        element = self.get(backend)
        position = element.get('style', {}).get('position'); above = element.get('up')
        while above is not None and position != 'fixed':
            number, holder = above, self.get(above); above = holder.get('up')
            if holder.get('tag') in ('html', 'body'): return      # what they clip is the viewport's to say
            style = holder.get('style', {}); bounds = holder.get('bounds')      # a style that was not read (no box, an older recording) is the one an element has by default
            if passes_by(position, style): continue
            position = style.get('position')
            if bounds is not None and clips(holder): yield number, bounds
            if 'popover' in holder.get('attrs', {}): return

    def left_outside(self, backend, viewport):
        """Whether the boxes that clip the element leave nothing of it in the window: the part of its box inside them, or, where there is no such part, the part of the page they show, lies outside the window or only
        touches its edge (18145: links behind a box of 1x1 at (-1, -1)). False for an element nothing clips, and for one with no width or height, which `is_offscreen` judges by its own box. False too where a box above it
        has no width or height (`clippedBy` says of it) or clips one way only."""
        box = self.clipped_extent(backend)
        found = list(self.clippers(backend)) if box and viewport else []
        if not found or not all(width and height and clips_both_ways(self.get(number)) for number, (_, _, width, height) in found): return False
        shown = common_area([bounds for _, bounds in found])
        part = max(shown[0], box[0]), max(shown[1], box[1]), min(shown[2], box[2]), min(shown[3], box[3])
        left, top, right, bottom = part if part[2] > part[0] and part[3] > part[1] else shown
        page_x, page_y = viewport.get('pageX', 0), viewport.get('pageY', 0)
        start_x, start_y = (page_x, page_y) if self.is_pinned(backend) else (0, 0)
        return right <= start_x or bottom <= start_y or left >= page_x + viewport.get('clientWidth', 1e9) or top >= page_y + viewport.get('clientHeight', 1e9)

    def hidden_by(self, backend):
        """The outermost element at or above the node `backend` that the page marks `aria-hidden`, or None. Read up the DOM and not up the browser's tree, which may not have the marked element at all."""
        found = None
        while backend is not None:
            element = self.get(backend)
            if is_aria_hidden(element): found = backend
            backend = element.get('up')
        return found
