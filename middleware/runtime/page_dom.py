"""The page's elements (`Dom`), read from a DOMSnapshot, and what their boxes and styles say: off the screen, clipped, required, `aria-hidden` (axtree.py)."""
import collections, re, unicodedata

# `is_offscreen`, `shown_by_children` and `overflows` are kept as names of this module, which its callers and tests use
from predictor.off_screen import is_offscreen, shown_by_children, clips, overflows, box_off_screen, is_ignored
from page_raw import ASKED_TAGS, NATIVE_CLICK_TAGS, STYLES, document_elements, document_language, shadow_marked

REQUIRABLE_TAGS = ('input', 'select', 'textarea')      # the elements the `required` attribute is of
UNREQUIRABLE_INPUTS = ('hidden', 'range', 'color', 'submit', 'button', 'reset', 'image')      # and the kinds of <input> it means nothing to


# What makes an element hold the fixed boxes in it (`holds_fixed`)
# a `foreignObject` and a text control hold whatever their style says, and so does a `marquee`, whose shadow tree holds what is in it in a box with `will-change: transform`
HOLDING_TAGS = ('foreignobject', 'input', 'textarea', 'marquee')
PREFIXED_STYLES = ('filter', 'transform', 'transform-style', 'perspective')      # `will-change` takes these with `-webkit-` too
FILTER_STYLES = ('filter', 'backdrop-filter')
TRANSFORM_STYLES = ('transform', 'translate', 'rotate', 'scale', 'perspective', 'offset-path')      # any value but `none`
TRANSFORM_HINTS = {*TRANSFORM_STYLES, 'transform-style', 'offset-position'}      # and `will-change` of one of these
HOLDING_CONTAINMENTS = {'layout', 'paint', 'strict', 'content'}      # `contain` with one of these
INLINE_DISPLAYS = ('inline', 'inline list-item', 'ruby', 'ruby-text')      # laid out as an inline box, which takes no transform and no containment
UNCONTAINED_DISPLAYS = ('table-row', 'table-row-group', 'table-header-group', 'table-footer-group')      # which take a transform and no containment


def union(boxes):
    """The box round the boxes, or None where there are none."""
    if not boxes: return None
    left, top = min(box[0] for box in boxes), min(box[1] for box in boxes)
    return [left, top, max(box[0] + box[2] for box in boxes) - left, max(box[1] + box[3] for box in boxes) - top]


# the elements Blink draws as a box of their own whatever their `display` says (LayoutReplaced, and the form controls)
REPLACED_TAGS = frozenset(('audio', 'canvas', 'embed', 'iframe', 'img', 'input', 'meter', 'object', 'progress', 'select', 'svg', 'textarea', 'video'))


def is_inline_box(element):
    """Whether Blink lays the element out as a `LayoutInline`: its `display` is `inline`, and it is not one that is a box of its own."""
    return element.get('style', {}).get('display') == 'inline' and element.get('tag') not in REPLACED_TAGS


def cuts_off(element):
    """Whether nothing a block holds reaches out of it: it clips, or it contains its paint."""
    style = element.get('style', {})
    return clips(element) or bool(set((style.get('contain') or '').split()) & {'paint', 'strict', 'content'}) or style.get('content-visibility') in ('auto', 'hidden')


def passes_by(position, style):
    """Whether an element positioned `position` is placed past a box of the style `style` above it, which then neither holds nor clips it: an absolute one passes a box that is neither positioned nor transformed."""
    return position == 'absolute' and style.get('position') in (None, 'static') and style.get('transform') in (None, 'none')


def holds_fixed(element):
    """Whether an element is what the `position: fixed` boxes inside it are placed in, in place of the window, so that they scroll with it: Chromium's `LayoutObject::ComputeIsFixedContainer`
    (layout_object.cc:2025, 160.0.8195.19), as page_script.py `holdsFixed` and src/scroll-as-nvda.ts say it too. A style an older recording does not have counts as not set."""
    style = element.get('style', {}); tag = element.get('tag'); display = style.get('display')
    if display == 'contents': return False      # it has no box
    if tag in HOLDING_TAGS: return True
    hinted = {_unprefixed(name) for name in re.split(r'[,\s]+', style.get('will-change') or '')}
    if tag != 'html' and (_is_set(style, FILTER_STYLES) or hinted.intersection(FILTER_STYLES)): return True
    if display in INLINE_DISPLAYS and tag != 'fieldset': return False      # a fieldset is never an inline box
    if _is_transformed(style) or hinted & TRANSFORM_HINTS: return True
    return display not in UNCONTAINED_DISPLAYS and (_is_contained(style) or 'contain' in hinted)


def _unprefixed(name):
    bare = name.removeprefix('-webkit-')
    return bare if bare in PREFIXED_STYLES else name


def _is_set(style, names): return any((style.get(name) or 'none') != 'none' for name in names)


def _is_transformed(style):
    return _is_set(style, TRANSFORM_STYLES) or style.get('transform-style') == 'preserve-3d' or (style.get('offset-position') or 'normal') not in ('normal', 'auto')


def _is_contained(style):
    return bool(HOLDING_CONTAINMENTS.intersection((style.get('contain') or '').split())) or (style.get('content-visibility') or 'visible') != 'visible'


def is_required(properties, element):
    """Whether NVDA says `required` of the element: the protocol says it is, or it has the attribute and is of a kind the attribute means something to. The protocol leaves it off a searchbox, a select and a radio that have it, and NVDA on the fleet says it."""
    attrs = element.get('attrs', {})
    return bool(properties.get('required')) or ('required' in attrs and element.get('tag') in REQUIRABLE_TAGS and (attrs.get('type') or '').lower() not in UNREQUIRABLE_INPUTS)


def is_aria_hidden(element):
    """Whether the page marks an element (of DOMSnapshot) `aria-hidden="true"`. Chromium does not take the mark from <html> or <body>."""
    return element.get('tag') not in ('html', 'body') and (element.get('attrs', {}).get('aria-hidden') or '').lower() == 'true'      # an empty value is None here


# ------------------------------------------------------------------------------------------------ the page's elements

def editable_nodes(nodes, string):
    """The numbers, in one document of a DOMSnapshot, of the nodes a `contenteditable` attribute makes editable: the nearest one above a node, or its own, decides. `string` is the snapshot's string by its number.
    A document made editable by `designMode` has no attribute to read: only asking the page says so (page_raw.py `LISTENERS_JS`)."""
    editable = set()
    names = {name for attributes in nodes['attributes'] for name in attributes[0::2]}
    if 'contenteditable' not in map(string, names): return editable      # no element has the attribute, so there is nothing to ask each node
    for i, (attributes, parent) in enumerate(zip(nodes['attributes'], nodes['parentIndex'])):      # a node is listed after the one that holds it
        says = next(((string(value) or '').lower() for name, value in zip(attributes[0::2], attributes[1::2]) if string(name) == 'contenteditable'), None)
        if says in ('', 'true', 'plaintext-only') or (says != 'false' and parent in editable): editable.add(i)
    return editable


# The HTML standard's "serializing HTML fragments", as Blink writes it (it escapes < and > in an attribute too)
TEXT_ESCAPES = str.maketrans({'&': '&amp;', '\xa0': '&nbsp;', '<': '&lt;', '>': '&gt;'})
ATTRIBUTE_ESCAPES = str.maketrans({'&': '&amp;', '\xa0': '&nbsp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})
VOID_ELEMENTS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
RAW_TEXT_PARENTS = {'STYLE', 'SCRIPT', 'XMP', 'IFRAME', 'NOEMBED', 'NOFRAMES', 'PLAINTEXT', 'NOSCRIPT'}      # in capitals: an HTML element; a <style> in a formula is MathML's and its text is escaped


class Dom:
    """The elements of a DOMSnapshot by backendNodeId: tag, attributes, computed style and the box."""
    partial = False      # whether it holds only a part of the page (focus_tree.py `Described`)

    @classmethod
    def of(cls, raw):
        """The elements of what `fetch` read."""
        return cls(raw['dom'], raw.get('listeners', ()), raw['page'].get('language', ''), raw.get('deaf', ()), bool(raw.get('unheard')))

    @classmethod
    def of_reading(cls, elements):
        """The elements of a reading the page took (page_script.py `LISTENER`), each under its place in the list, with only what `predictor/off_screen.py` `box_off_screen` asks of: tag, attributes, style, box, the
        element it is in (`up`), what it holds where that was read (`children`), whether it is of the top document (`main`) and the frame it is in (`frame`)."""
        dom = cls.__new__(cls); dom.by_backend = {}
        for number, element in enumerate(elements):
            info = {'tag': element.get('tag'), 'attrs': element.get('attrs', {}), 'style': element.get('style', {}), 'up': element.get('up'), 'children': element.get('children', [])}
            if element.get('box'): info['bounds'] = element['box']
            if element.get('main'): info['seq'] = number
            if element.get('frame'): info['frame'] = tuple(element['frame'])
            for name in ('inlineOnly', 'siblings', 'unscaled'):
                if name in element: info[name] = element[name]
            if 'siblings' not in element: info['unsaid'] = True
            dom.by_backend[number] = info
        return dom

    def __init__(self, snapshot, listeners=(), browser_language='', deaf=(), unheard=False):      # `listeners` and `deaf`: what the page answered (page_raw.py `page_listeners`); `unheard`: its answer could not be read
        strings = snapshot['strings']; table = strings + [None]; s = table.__getitem__      # a string by its number; -1, which the snapshot gives for none, is the last of the table
        listeners, deaf = set(listeners), set(deaf)
        self.by_backend = {}; self.frame_of_owner = {}      # frame_of_owner: the backend id of an iframe element -> the id of the frame it holds
        self.elements = []      # the backend ids of the main document's elements in document order, as the page's `querySelectorAll('*')` lists them: not the pseudo-elements, and none in a shadow tree (the numbers cdp.py's probe gives)
        self.shadowed = False      # whether the page has a shadow tree (the numbers above do not hold for it)
        owners = {}      # the number of a frame's document -> the backend id of the element that holds it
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
            editable = editable_nodes(nodes, s)
            shadowed = shadow_marked(nodes)
            lang = document_language(nodes, s, s(doc.get('contentLanguage', -1)), browser_language)
            for i, backend in enumerate(backends):
                attrs = attributes[i]; parent = parents[i]
                tag = (s(names[i]) or '').lower()
                info = {'backend': backend, 'tag': tag, 'name': s(names[i]) or '', 'type': kinds[i], 'attrs': dict(zip(map(s, attrs[0::2]), map(s, attrs[1::2]))) if attrs else {}, 'parent': parent,
                        'up': backends[parent] if parent >= 0 else None,      # the backend id of the parent node
                        'lang': lang if parent == -1 else None, 'base': base,
                        # the page's own click listener, which is what makes a node `click`: the flag, but where it does not say (page_raw.py `ASKED_TAGS`), what the page answered.
                        # With no answer to read, the flag's word stands for all but the native controls, on which it is the browser's own listeners it tells of
                        'clickable': i in clickable and (backend in listeners or (tag not in NATIVE_CLICK_TAGS if unheard else backend not in deaf and tag not in ASKED_TAGS and i not in editable))}
                if number == 0: info['seq'] = i      # where the node is in the main document, which the snapshot lists in document order: what a node the browser's tree leaves out is placed by (`Converter.top_links`)
                if kinds[i] == 3 and i < len(node_values): info['text'] = s(node_values[i]) or ''
                if kinds[i] == 8 and i < len(node_values): info['comment'] = s(node_values[i]) or ''
                if i in shadowed: info['shadow'] = True
                if i in contents:
                    self.frame_of_owner[backend] = snapshot['documents'][contents[i]].get('frameId') and strings[snapshot['documents'][contents[i]]['frameId']]
                    owners[contents[i]] = backend
                if number in owners: info['frame'] = (owners[number], doc.get('scrollOffsetX', 0), doc.get('scrollOffsetY', 0))      # the frame element it is in, and how far that frame's document is scrolled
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
        self.shadowed = bool(shadow_marked(nodes))
        self.elements += document_elements(nodes)

    def get(self, backend): return self.by_backend.get(backend) or {}

    def inner_html(self, backend):
        """What the page's `innerHTML` says of an element, which is what Chromium gives of a formula (`AXObject::SerializeMathContent`, ax_object.cc, `GetInnerHTMLString`): the HTML standard's serialization of
        its children, with no pseudo-element and no shadow tree."""
        element = self.get(backend)
        raw = element.get('name') in RAW_TEXT_PARENTS
        out = []
        for child in element.get('children', []):
            node = self.get(child)
            if 'pseudo' in node or (node.get('shadow') and not element.get('shadow')): continue
            kind = node.get('type')
            if kind == 3: out.append(node.get('text', '') if raw else node.get('text', '').translate(TEXT_ESCAPES))
            elif kind == 8: out.append(f'<!--{node.get("comment", "")}-->')
            elif kind == 1: out.append(self.outer_html(node))
        return ''.join(out)

    def outer_html(self, node):
        written = node['name']
        name = written.lower() if written.isupper() else written      # an HTML element's name is given in capitals, one of MathML or SVG as it is written
        attrs = ''.join(f' {key}="{(value or "").translate(ATTRIBUTE_ESCAPES)}"' for key, value in node.get('attrs', {}).items())
        if written.isupper() and name in VOID_ELEMENTS: return f'<{name}{attrs}>'
        return f'<{name}{attrs}>{self.inner_html(node["backend"])}</{name}>'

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

    def screen_box(self, backend, focusable):
        """The box an element is on or off the screen by: its own, and for an inline element the focus can reach Blink's box of it, which holds the boxes of what is in it too
        (`LayoutInline::LocalBoundingBoxRectForAccessibility`, layout_inline.cc:942-950, 160): a link round blocks (A11-902), or round a picture far taller than its line."""
        element = self.get(backend); box = element.get('bounds')
        if not (focusable and box and is_inline_box(element)): return box
        return union([each for each in (box, *self.child_outlines(backend)) if each[2] and each[3]]) or box

    def child_outlines(self, backend):
        """`LayoutBoxModelObject::AddOutlineRectsForNormalChildren` (layout_box_model_object.cc:380-440, 160): the box of each element in the flow that is in this one, and of what is in that one where it cuts off
        nothing (`LayoutBlock::AddOutlineRects`). Text adds nothing of its own, nor does an inline element that is not moved: the line boxes of the element asked about cover them. What is positioned out of the flow is not
        looked into."""
        for child in self.get(backend).get('children', []):
            element = self.get(child)
            if element.get('tag') == '#text' or element.get('style', {}).get('position') in ('absolute', 'fixed'): continue
            if not is_inline_box(element):
                box = element.get('bounds')
                if box: yield box
                if box and (element.get('tag') in REPLACED_TAGS or cuts_off(element)): continue
            elif element.get('bounds') and element.get('style', {}).get('position') in ('relative', 'sticky'):
                yield element['bounds']      # one with a paint layer of its own gives its lines itself (layout_box_model_object.cc:407-415): moved, it is outside the lines it was in
            yield from self.child_outlines(child)

    def is_pinned(self, backend):
        """Whether no scroll of the page moves the element: it is `position: fixed`, or inside such a box, and no element above that box holds it (`holds_fixed`), which would scroll with it. Only of the main
        document: the boxes of a frame's are the frame's own, which the page's scroll says nothing of."""
        if 'seq' not in self.get(backend): return False
        def says(_, element):
            if element.get('style', {}).get('position') == 'fixed': return True
            return False if holds_fixed(element) else None
        return self._highest_says('_pinned', backend, says) is True

    def _highest_says(self, name, backend, says):
        """What `says(number, element)` answers of the highest element at or above `backend` of which it is not None. Kept under `name` for each element on the way (until `forget_answers`): every node of a tree
        is asked, and each would walk to the root again (A11-1192)."""
        known = self.__dict__.setdefault(name, {}); path = []
        while backend not in known and (element := self.get(backend)):
            path.append((backend, element)); backend = element.get('up')
        answer = known.get(backend)
        for number, element in reversed(path):
            if answer is None: answer = says(number, element)
            known[number] = answer
        return answer

    # `off screen` is decided in `predictor/off_screen.py`
    def is_offscreen(self, backend, viewport, focusable):
        """Whether the element of a node is off the screen. A node the focus can reach is judged by the rule (`predictor/off_screen.py` `box_off_screen`), which is all NVDA's words hang on: it says `off screen` of
        a stop alone. Any other is judged by its own box against the window, which only tells whether the page moved between two trees."""
        box = self.screen_box(backend, focusable)
        if focusable and box and viewport: return box_off_screen(self, backend, viewport)
        return is_offscreen(box, viewport, self.is_pinned(backend))

    def shown_by_children(self, node, backend, children, viewport):
        """Whether the children of a node whose box has no size put it on the screen (`shown_by_children`). A node the focus can reach has had its children asked already (`box_off_screen`)."""
        return not node['state'].get('focusable') and shown_by_children(node, self.get(backend), children, viewport, self.is_pinned(backend))

    def offset_container(self, backend):
        """`_offset_container`, asked once a node: the rule of `off screen` walks the chain of them for every link of a page."""
        known = self.__dict__.setdefault('_containers', {})
        if backend not in known: known[backend] = self._offset_container(backend)
        return known[backend]

    def _offset_container(self, backend):
        """The box Chromium measures an element's box from (`AXObject::GetRelativeBounds`): the nearest box above it that its tree does not ignore and that scrolls or has a paint layer, and for an absolute element a positioned one. None where
        that is the document, which a fixed element is measured from, unless a box above it holds fixed boxes (`holds_fixed`, A11-1129)."""
        position = self.get(backend).get('style', {}).get('position'); above = self.get(backend).get('up')
        if 'popover' in self.get(backend).get('attrs', {}): return None      # in the top layer: no box above it holds it
        while above is not None:
            holder = self.get(above); style = holder.get('style', {})
            if holder.get('tag') in ('html', 'body'): break
            if position == 'fixed':
                if not holds_fixed(holder):
                    above = holder.get('up'); continue
                position = None      # held: from here as any box inside it
            positioned = style.get('position') not in (None, 'static')
            layered = positioned or clips(holder) or any(style.get(name) not in (None, 'none') for name in ('transform', 'translate', 'rotate', 'scale'))
            if holder.get('bounds') and style.get('display') not in ('inline', 'contents') and layered and (positioned or position != 'absolute') and not self.is_ignored(above): return above
            above = holder.get('up')
        return None

    def is_ignored(self, backend):
        """Whether Chromium's accessibility tree ignores the element (`predictor/off_screen.py` `is_ignored`), asked once a node. A reading says what only the page can, `inlineOnly` and `siblings`; one taken before
        it did (`unsaid`) holds no box to be ignored."""
        known = self.__dict__.setdefault('_ignored', {})
        if backend not in known:
            element = self.get(backend)
            known[backend] = not element.get('unsaid') and is_ignored(element, lambda: element['inlineOnly'] if 'inlineOnly' in element else self.holds_only_inline(backend),
                                                                      lambda: element['siblings'] if 'siblings' in element else self.elements_held(element.get('up')))
        return known[backend]

    def elements_held(self, backend):
        """How many elements an element holds in the DOM: no text, and no pseudo-element. Asked once a node."""
        known = self.__dict__.setdefault('_held', {})
        if backend not in known:
            children = (self.get(child) for child in self.get(backend).get('children', ()))
            known[backend] = sum(1 for child in children if not child.get('tag', '#').startswith('#') and 'pseudo' not in child)
        return known[backend]

    def holds_only_inline(self, backend):
        """Whether what an element lays out in itself is inline, and there is something (`LayoutBlockFlow::ChildrenInline` with a first child)."""
        blocks = list(self.laid_out(backend))
        return bool(blocks) and not any(blocks)

    def laid_out(self, backend):
        """For each thing laid out in an element, whether it is a block in the flow: what floats or is positioned out of the flow is not one. An element with no box is passed through, as `display: contents` is,
        which a snapshot gives no style (under `display: none` nothing has a box)."""
        for child in self.get(backend).get('children', ()):
            element = self.get(child)
            if element.get('tag') == '#text':
                if element.get('bounds') and element.get('text', '').strip(): yield False
            elif not element.get('bounds'): yield from self.laid_out(child)
            else:
                style = element.get('style', {})
                out_of_flow = style.get('position') in ('absolute', 'fixed') or style.get('float') not in (None, 'none')
                yield not (out_of_flow or (style.get('display') or '').startswith(('inline', 'ruby')))

    def forget_answers(self):
        """What was answered of each node from attributes and styles that have since changed (`incremental.py`)."""
        for name in ('_containers', '_ignored', '_pinned', '_hidden'): self.__dict__.pop(name, None)

    def clips_contents(self, backend):
        """Whether the element's box cuts off what it holds (`clips`)."""
        return clips(self.get(backend))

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

    def hidden_by(self, backend):
        """The outermost element at or above the node `backend` that the page marks `aria-hidden`, or None. Read up the DOM and not up the browser's tree, which may not have the marked element at all."""
        return self._highest_says('_hidden', backend, lambda number, element: number if is_aria_hidden(element) else None)
