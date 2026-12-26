"""The tree source: the accessibility tree a page's browser gives through its DevTools port, on every operating system and in any Playwright Chromium (A11-229: it is the only source; no extension is loaded).

The browser's DevTools port says what the renderer's accessibility tree holds (`Accessibility.getFullAXTree`), and what the page's elements are (`DOMSnapshot.captureSnapshot`): this puts the two
together into the node list the rest of the runtime (`predictor/`, and the emulator under it) reads, which is the node list `emu/ext2/tree.js` makes from chrome.automation for the spike's own emulator (`emu/session.py`).

What the DevTools protocol does not say is worked out here from what it does:
  * the roles are exact (`chromeRole` is Chromium's own number, roles.json names it; the two numbers Chromium 156 adds that matter are named in ADDED_ROLES);
  * a text's line starts are those of its inline text boxes, which Chromium makes one for each line; its word and sentence starts are found with a regular expression and not with ICU's rules;
  * the table model (where a cell is, what it spans, `aria-rowindex` / `aria-colindex`, its header cells), the position in a set and the size of one are worked out from the tree and the page's attributes by Chromium's own rules
    (AXTableInfo; AXTree::ComputeSetSizePosInSet, AXNode::GetOrderedSet), and not read from the AXNode that Chromium holds. A11-229 held each to the tree the companion extension gave for the same pages, recorded before the extension was removed (fixtures/structure);
  * the default action verb is Chromium's `AXObject::Action`: a page's own click listener (DOMSnapshot's `isClickable` less what the browser does itself, and, for a <label>, the console's `getEventListeners`) makes a node `click`;
  * `visited`, `default`, `offscreen` beyond the viewport, the document's text selection and the node's `nameFrom` beyond the first source are not known, or are guessed (each is marked below).
Not forced, because the protocol does not give it (A11-229, listed with the units it costs in the write-up): ICU's word and sentence starts; the names of the parts inside a date or time field (the protocol computes "Day Day" where the extension has
"Day When"); the value of a colour field and the file field's "No file chosen"; ARIA radio buttons outside a radio group (Chromium groups them); the `relevant` a live region has by default; a label's listener in a frame; and, for a node with no
action at all, the extension's `none` where this says `clickAncestor` (a listener on the document is not one DOMSnapshot sees, and neither is spoken).
The write-up measures what that costs (docs/playwright-middleware-spike.md, Q2).

A page is not converted whole at each change (A11-229, step 2): `convert(raw, retain=True)` keeps what `patch` needs to bring the node list it made up to date when only the focus, the look of some elements, the names of some
nodes and the page's state changed, and incremental.py reads the nodes that can have changed. `patch` gives the list `convert` gives, or says it cannot (`Unpatchable`) and the page is converted whole.
"""
import collections, json, os, re, unicodedata
from urllib.parse import urljoin, urlsplit

import media_notice

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'roles.json'))).items()}      # Chromium's Role enum: number -> chrome.automation's name
# Roles that Chromium 156 numbers beyond roles.json (made from 155's ax_enums.mojom), as the companion extension names them for the same elements in Playwright 1.64.1's Chromium (156.0.8078.4): a native <select> and a grid cell.
# A number is taken for the role only where the protocol's own name for the node is the one it had there, so that a build that numbers something else 209 or 212 is not misread.
# 210: the <summary> of a <details name=...> (an exclusive accordion), which Chromium 159 and 160 number beyond roles.json too and which the protocol names `DisclosureTriangleGrouped` (A11-740).
ADDED_ROLES = {(209, 'combobox'): 'comboBoxSelect', (210, 'DisclosureTriangleGrouped'): 'disclosureTriangleGrouped', (212, 'gridcell'): 'gridCell'}
# What Chromium makes of the first <img> a page does not name, when a screen reader runs and it has not been told to describe images, in the words of the fleet's Edge (its British English). The DevTools tree
# never has it: the browser adds it where it speaks to the screen reader. One image of a page gets it, so that the reader is told of the menu once.
IMAGE_PROMPT, UNLABELLED_GRAPHIC = 'To get missing image descriptions, open the context menu.', 'Unlabelled graphic'
NAMING_ATTRIBUTES = ('alt', 'aria-label', 'aria-labelledby', 'title')      # an image with one of these is named, or said to need no name (`alt=""`)
SMALLEST_DESCRIBED_IMAGE = 16      # pixels a side: a smaller one (a spacer, a tracking dot) is not offered a description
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
    """Whether a box of neither width nor height is on the screen through what it holds: Blink places a node with an empty box where its children are (`AXTree::RelativeToTreeBoundsInternal`, the union of their boxes, Chromium
    159 and 160), so a link of 0x0 around an image is where the image is, and is not off screen. A node whose children have no box either is left as `is_offscreen` says of it, and so is one whose own element
    (`element`, of DOMSnapshot) cuts off what it holds: the visually hidden button of 0x0 with its overflow hidden (A11-740). A `pinned` node's children are judged as it is (`is_offscreen`)."""
    box = node.get('location')
    if not box or box['width'] > 0 or box['height'] > 0 or clips(element): return False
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


def role_of(ax):
    """chrome.automation's name for the role of a DevTools AX node: its `chromeRole` number in roles.json, else one of ADDED_ROLES, else `unknown`."""
    number = (ax.get('chromeRole') or {}).get('value')
    return ROLES.get(number) or ADDED_ROLES.get((number, (ax.get('role') or {}).get('value')), 'unknown')

STYLES = ['display', 'color', 'background-color', 'font-family', 'font-size', 'font-weight', 'font-style', 'text-decoration-line', 'visibility', 'overflow-x', 'overflow-y', 'position', 'transform',
          'translate', 'rotate', 'scale', 'perspective', 'filter', 'backdrop-filter', 'contain', 'will-change']      # these, and `transform`, say whether an element holds the fixed boxes in it (`holds_fixed`)
# What is asked of the page in the same moment as the two trees: where it is, how loaded, and the caret of the field that has the focus.
# A field of a type with no caret to ask (`number`, `email`: `selectionStart` is null) still has the text it selected when Tab reached it, which the document's selection gives: where that is the field's whole value, the value is
# selected (A11-809: NVDA says "selected 1" on a number field). A part of such a value cannot be placed, and is left unknown.
PAGE_JS = """JSON.stringify((() => { const a = document.activeElement, text = a && /^(INPUT|TEXTAREA)$/.test(a.tagName); let s = null; try { s = text ? [a.selectionStart, a.selectionEnd] : null; } catch (e) {} \
if (text && a.value && (!s || s[0] === null) && String(getSelection()) === a.value) s = [0, a.value.length]; \
return {url: location.href, title: document.title, readyState: document.readyState, lang: document.documentElement.lang || '', language: (navigator.languages || [])[0] || '', caret: s}; })())"""


def frame_ids(tree):
    """The ids of the frames below the main one in a `Page.getFrameTree` answer, each before the ones it holds."""
    out = []
    def collect(t):
        for child in t.get('childFrames', []): out.append(child['frame']['id']); collect(child)
    collect(tree['frameTree'])
    return out


def prefix_frames(frames):
    """The nodes of each frame's tree with their ids made their own by a prefix (a frame's node ids are numbered from the start, as the main tree's are): {id: node}, and the root of each frame's tree."""
    nodes, roots = {}, {}
    for frame, frame_nodes in (frames or {}).items():
        for n in frame_nodes:
            renamed = dict(n, nodeId=f'{frame}:{n["nodeId"]}', childIds=[f'{frame}:{c}' for c in n.get('childIds', [])])
            if 'parentId' in n: renamed['parentId'] = f'{frame}:{n["parentId"]}'
            else: roots[frame] = renamed
            nodes[renamed['nodeId']] = renamed
    return nodes, roots


def fetch(call_many):
    """What a conversion needs from one page. `call_many([(method, params), ...])` sends DevTools commands of that page together and answers with their results in order: the AX tree, the DOM, the viewport
    and the page's own state are read in one round trip (the browser answers them in the order sent)."""
    ax, dom, metrics, evaluated, frames, labels = call_many([
        ('Accessibility.getFullAXTree', {}),
        ('DOMSnapshot.captureSnapshot', {'computedStyles': STYLES}),      # without includeDOMRects: the rects it adds (offset, client, scroll) are read by nothing here, and cost a third of the call
        ('Page.getLayoutMetrics', {}),
        ('Runtime.evaluate', {'expression': PAGE_JS, 'returnByValue': True}),
        ('Page.getFrameTree', {}),
        ('Runtime.evaluate', {'expression': LABELS_JS, 'returnByValue': True, 'includeCommandLineAPI': True}),
    ])
    children = frame_ids(frames)
    inner = call_many([('Accessibility.getFullAXTree', {'frameId': f}) for f in children]) if children else []
    if 'value' not in evaluated.get('result', {}): raise ValueError('the page has no state to read (it is closing)')
    return {'ax': ax['nodes'], 'dom': dom, 'viewport': metrics.get('cssVisualViewport') or metrics.get('visualViewport'), 'page': json.loads(evaluated['result']['value']), 'frames': {f: r['nodes'] for f, r in zip(children, inner)},
            'listeners': label_listeners(labels, dom)}      # a page that is gone has no value: KeyError, which the caller takes as one read lost


# DOMSnapshot says an element is clickable when a script listens for a click on it and also when the browser itself acts on a click there: a link, a form control, a <label>. Chromium's accessibility tree
# counts only the first as a click handler (`AXObject::Action` gives a plain <label> no verb), so for the tags below the flag says nothing about the page's own listeners.
NATIVE_CLICK_TAGS = {'a', 'area', 'label', 'input', 'button', 'summary', 'select', 'textarea', 'option'}
# Asked of the page in the same round trip as the trees, with the console's own `getEventListeners`: for each <label> of the document, in document order, whether the page listens for a click on it.
LABELS_JS = """JSON.stringify([...document.querySelectorAll('label')].map(label => { const on = getEventListeners(label); return ['click', 'mousedown', 'mouseup', 'DOMActivate'].some(type => (on[type] || []).length) ? 1 : 0; }))"""


def label_listeners(answer, snapshot):
    """The backend ids of the <label> elements of the page's main document that carry a click listener of the page's own. A label is the one native element whose "clickable" is spoken (it has no role verb to hide it),
    and DOMSnapshot cannot tell the page's listener from the label's own behaviour. `answer` is the result of LABELS_JS, which sees the main document's labels outside any shadow root: they are matched to the snapshot's by
    their order, and by nothing if the two do not count the same (a page that changed between the two questions)."""
    try: asked = json.loads(answer['result']['value'])
    except (KeyError, TypeError, ValueError): return []
    if not asked or not snapshot['documents']: return []
    strings = snapshot['strings']; nodes = snapshot['documents'][0]['nodes']; parents = nodes['parentIndex']
    in_shadow = {i for i, kind in zip(nodes.get('shadowRootType', {}).get('index', []), nodes.get('shadowRootType', {}).get('value', [])) if kind >= 0}
    def shadowed(i):
        while i >= 0:
            if i in in_shadow: return True
            i = parents[i]
        return False
    labels = [nodes['backendNodeId'][i] for i in range(len(parents)) if (strings[nodes['nodeName'][i]] or '').lower() == 'label' and not shadowed(i)]
    return [backend for backend, listens in zip(labels, asked) if listens] if len(labels) == len(asked) else []


# ------------------------------------------------------------------------------------------------ the page's elements

def document_language(nodes, string, content_language, browser_language):
    """The language of one document of a DOMSnapshot, as Chromium gives it (`AXObject::Language`): the `lang` of its `<html>`, else its content language, else the browser's first language, so that NVDA hears a change back from
    a part in another language on a page that says none (A11-995). None where there is none of them. `xml:lang` is not read, as Chromium does not. `string` is the snapshot's string by its number."""
    html = next((i for i, (parent, kind) in enumerate(zip(nodes['parentIndex'], nodes['nodeType'])) if parent == 0 and kind == 1), None)
    attributes = nodes['attributes'][html] if html is not None else []
    own = dict(zip(map(string, attributes[0::2]), map(string, attributes[1::2]))).get('lang')
    if own is not None: return own      # an empty one too: it ends the chain, as Chromium's does
    return (content_language or '').split(',')[0].strip() or browser_language or None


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
            def form_owner(i):      # the nearest <form> above an element: the scope of a radio button's group
                i = nodes['parentIndex'][i]
                while i >= 0:
                    if self.by_backend[index_of[i]]['tag'] == 'form': return index_of[i]
                    i = nodes['parentIndex'][i]
                return None
            for i, backend in enumerate(nodes['backendNodeId']):
                if self.by_backend[backend]['tag'] == 'input': self.by_backend[backend]['form'] = form_owner(i)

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
        roots = {i for i, kind in zip(nodes.get('shadowRootType', {}).get('index', []), nodes.get('shadowRootType', {}).get('value', [])) if kind >= 0}
        pseudo = set(nodes.get('pseudoType', {}).get('index', [])); parents = nodes['parentIndex']; inside = {}
        def in_shadow_tree(i):
            if i < 0: return False
            if i not in inside: inside[i] = i in roots or in_shadow_tree(parents[i])
            return inside[i]
        self.shadowed = bool(roots)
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
        So is a node the focus can reach whose clipping boxes leave nothing of it in the window (`left_outside`)."""
        if focusable and self.left_outside(backend, viewport): return True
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
        """Whether Chromium gives a side to the box of an element that has neither width nor height, so that it does not call it off screen for having no size (`AXTree::RelativeToTreeBoundsInternal`, Chromium
        159 and 160). For each box above that clips what it holds, a position at or past one of its edges is given 1 pixel there, and a box with one side is not a point (18116's links at the top of a
        carousel, 18659's radios past the height of their section). With both sides given, the box lies outside the clipping box and is off screen. The position is compared as Chromium compares it:
        measured from where that box is measured from, against the box's own size. The document's own edges are left out: its width holds a scroll bar that the snapshot does not give (18608)."""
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
        return across != down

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


# ------------------------------------------------------------------------------------------------ text

WORD = re.compile(r'\w+|[^\w\s]', re.UNICODE)      # a run of word characters, or one mark of punctuation: each starts a word as ICU breaks them (measured against chrome.automation's wordStarts, 'Pick a section.' -> 0 5 7 14)
SENTENCE_END = re.compile(r'[.!?]+["\')\]]*\s+')


MARKS = {}      # a container holds the text of what is in it, so that text is marked once for each distinct string and not once for each level of the tree
MARKED = [0]      # the characters of the strings in MARKS: the table is emptied when they are more than MARKED_LIMIT, and a long text (a whole page's) is not kept
MARKED_LIMIT = 2_000_000
MARKED_LONGEST = 2000


def remember(key, text, found):
    if len(text) > MARKED_LONGEST: return
    if MARKED[0] + len(text) > MARKED_LIMIT: MARKS.clear(); MARKED[0] = 0
    MARKS[key] = found; MARKED[0] += len(text)


def word_bounds(text):
    """Where the words of a text start and end, by `WORD`: ICU's rules (which Chromium uses) differ at hyphens, apostrophes and numbers with separators. NOT PORTED: ICU's."""
    found = MARKS.get(('words', text))
    if found is None:
        ms = list(WORD.finditer(text)); found = ([m.start() for m in ms], [m.end() for m in ms]); remember(('words', text), text, found)
    return list(found[0]), list(found[1])


def sentence_starts(text):
    """Where the sentences of a text start: the start, and after each full stop, question mark or exclamation mark followed by a space. NOT PORTED: ICU's rules."""
    if not text.strip(): return []
    found = MARKS.get(('sentences', text))
    if found is None:
        found = [0] + [m.end() for m in SENTENCE_END.finditer(text) if m.end() < len(text)]; remember(('sentences', text), text, found)
    return list(found)


# ------------------------------------------------------------------------------------------------ the conversion

# The default action verb Chromium gives a node (AXObject::Action, ax_object.cc): a text field activates, a checkable control checks (or unchecks), and the roles below have their own verb. Anything else is `click` when
# the node itself is what a click acts on (a listener the page put on it, or a native control of the kinds in CLICK_INPUTS), and `clickAncestor` when it is something above it. NVDA says "clickable" for `click` only.
ACTION_VERB = {'button': 'press', 'disclosureTriangle': 'press', 'disclosureTriangleGrouped': 'press', 'link': 'jump', 'listBoxOption': 'select', 'menuItem': 'select', 'menuListOption': 'select',
               'comboBoxMenuButton': 'open', 'comboBoxSelect': 'open', 'popUpButton': 'open', 'textField': 'activate', 'searchBox': 'activate', 'textFieldWithComboBox': 'activate'}
RANGE_ROLES = {'slider', 'spinButton', 'progressIndicator', 'meter', 'scrollBar', 'splitter'}
CHECKABLE = {'checkBox', 'menuItemCheckBox', 'menuItemRadio', 'radioButton', 'switch', 'toggleButton'}
CLICK_INPUTS = {'color', 'date', 'datetime-local', 'month', 'week', 'time'}      # <input> types that Chromium gives a verb of their own kind: the default, `click`
# Which roles are ordered sets and which are their items, and which a set looks through to find them (ui/accessibility/ax_role_properties.cc IsSetLike, IsItemLike; AXNode::IsIgnoredContainerForOrderedSet, SetRoleMatchesItemRole in ax_node.cc).
SET_LIKE = {'comboBoxSelect', 'descriptionList', 'docBibliography', 'feed', 'group', 'list', 'listBox', 'listGrid', 'menu', 'menuBar', 'menuListPopup', 'popUpButton', 'radioGroup', 'tabList', 'tree', 'treeGrid'}
# the roles whose `xml-roles` the stand-in makes (emu/standin.py `XML_ROLES`); only these nodes carry the attribute's words
XML_ROLE_NODES = {'article', 'figure', 'region', 'switch', 'main', 'navigation', 'header', 'footer', 'banner', 'treeGrid', 'gridCell', 'complementary', 'contentInfo', 'form', 'search', 'tabPanel', 'dialog', 'alertDialog'}
ITEM_LIKE = {'article', 'comment', 'disclosureTriangle', 'disclosureTriangleGrouped', 'listItem', 'menuItem', 'menuItemRadio', 'tab', 'menuItemCheckBox', 'treeItem', 'listBoxOption', 'menuListOption', 'radioButton', 'term'}
SET_TRANSPARENT = {'cell', 'details', 'labelText', 'layoutTableCell', 'layoutTableRow', 'listItem', 'genericContainer', 'gridCell', 'row', 'scrollView', 'unknown'}
ITEMS_OF = {'feed': {'article'}, 'list': {'listItem'}, 'group': {'comment', 'listItem', 'menuItem', 'menuItemRadio', 'menuItemCheckBox', 'listBoxOption', 'treeItem'}, 'menu': {'menuItem', 'menuItemRadio', 'menuItemCheckBox'},
            'menuBar': {'menuItem', 'menuItemRadio', 'menuItemCheckBox'}, 'tabList': {'tab'}, 'tree': {'treeItem'}, 'treeItem': {'treeItem'}, 'listBox': {'listBoxOption'},
            'menuListPopup': {'menuListOption', 'menuItem', 'menuItemRadio', 'menuItemCheckBox'}, 'radioGroup': {'radioButton'}, 'descriptionList': {'term'}, 'comboBoxSelect': {'menuListPopup'}}


def item_matches(set_role, item_role):
    return item_role in ('disclosureTriangle', 'disclosureTriangleGrouped') or item_role in ITEMS_OF.get(set_role, ())


CELL_ROLES = {'cell', 'gridCell', 'columnHeader', 'rowHeader'}
ROW_GROUP_TAGS = {'thead', 'tbody', 'tfoot'}
MAX_COLSPAN = 1000
TABLE_ROLES = {'table', 'grid', 'treeGrid'}
SELECTING_CONTAINERS = ('comboBoxGrouping', 'comboBoxMenuButton', 'grid', 'listBox', 'listGrid', 'menu', 'menuBar', 'menuListPopup', 'radioGroup', 'tabList', 'toolbar', 'tree', 'treeGrid')      # `ui::IsContainerWithSelectableChildren`
TEXT_FIELDS = ('textField', 'searchBox', 'textFieldWithComboBox', 'spinButton')


COLOURS = {}      # the colours and sizes a page uses are few and each is asked about for every node


def argb(css):
    if css not in COLOURS:
        m = re.match(r'rgba?\(\s*(\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?', css or '')
        if not m: COLOURS[css] = None
        else:
            r, g, b = (int(x) for x in m.groups()[:3]); a = 255 if m.group(4) is None else round(float(m.group(4)) * 255)
            COLOURS[css] = (a << 24) | (r << 16) | (g << 8) | b
    return COLOURS[css]


SIZES = {}


def px(css):
    if css not in SIZES:
        m = re.match(r'([\d.]+)px', css or ''); SIZES[css] = float(m.group(1)) if m else None
    return SIZES[css]


def description_from(attributes):
    """What an element's description is from, as chrome.automation's `descriptionFrom` says it, by the element's attributes."""
    return 'relatedElement' if attributes.get('aria-describedby') else 'title' if attributes.get('title') else 'ariaDescription'


def name_from(sources):
    """Which of the name's sources gave it: the first that has a value and was not superseded."""
    for src in sources or []:
        if src.get('superseded') or not src.get('value', {}).get('value'): continue
        if src['type'] == 'contents': return 'contents'
        if src['type'] == 'attribute': return {'title': 'title', 'value': 'value'}.get(src.get('attribute'), 'attribute')
        if src['type'] == 'relatedElement': return 'caption' if src.get('nativeSource') == 'tablecaption' else 'relatedElement'
        if src['type'] == 'placeholder': return 'placeholder'
        return 'attribute'
    return 'none'


LABEL_SOURCES = ('label', 'labelfor', 'labelwrapped')      # the protocol's `nativeSource` of a name taken from an element's <label>


def title_under_empty_label(sources):
    """The title of a field whose <label> has no words, as the protocol lists it: `superseded`, after the label that emptied the name (A11-781). chrome.automation, the tree a screen reader is given, names the field by that title
    (`Search for:`, `nameFrom: title`). A name from `aria-labelledby` or `aria-label`, a label with words and a placeholder are none of this: they are left as the protocol gave them (a placeholder alone names nothing there)."""
    sources = sources or []
    for i, src in enumerate(sources):
        if src.get('nativeSource') in LABEL_SOURCES and src.get('type') == 'relatedElement' and 'value' in src and not src['value'].get('value'):
            if any(before.get('value', {}).get('value') for before in sources[:i]): return None
            return next((later['value']['value'] for later in sources[i + 1:] if later.get('type') == 'attribute' and later.get('attribute') == 'title' and later.get('value', {}).get('value')), None)
    return None


class Unpatchable(Exception):
    """A list of nodes cannot be brought up to date from the nodes that changed: the page is converted whole."""


MISSING = object()
INTERNAL = ('_props', '_dom', '_submit')      # what `node` leaves for the passes after it, and they take away
PATCHABLE = {'state', 'color', 'backgroundColor', 'fontFamily', 'fontSize', 'bold', 'italic', 'underline', 'lineThrough', 'textSelStart', 'textSelEnd', 'docLoaded', 'docLoadingProgress', 'docUrl', 'url',
             'name', 'nameFrom', 'description', 'descriptionFrom'}      # what `patch` takes from a node made again
TEXTUAL = ('staticText', 'inlineTextBox', 'lineBreak')      # the name of these is the text of the page, and the text marks of every node above are made of it: a node of another role has a name that is no one's text


def with_top_links(snap, top):
    """`snap` with the links that `Converter.top_links` found under `topLinks`, where there are any: a tree that has none is the tree it was."""
    if top: snap['topLinks'] = top
    return snap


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


class Retained:
    """What a conversion leaves for `patch`: the order of the nodes, where each is in the tree, the list made, what `node` made of each, and the links seen."""
    def __init__(self, order, parent_of, roles, keys, ix_of, ix_of_backend, nodes, base, linked, viewport, focus, dom):
        self.order, self.parent_of, self.roles, self.keys, self.ix_of, self.ix_of_backend = order, parent_of, roles, keys, ix_of, ix_of_backend
        self.nodes, self.base, self.linked, self.viewport, self.focus, self.dom = nodes, base, set(linked), viewport, focus, dom
        self.url = ''      # the page's address when it was made: a link to the top is one to the page's own
        self.restored = set()      # the failed videos and every node above one (`media_notice.restore`): `patch` does not take the browser's words for them
        self.top_links = []      # `Converter.top_links` of the page: the DOM does not change while a conversion is patched, and these hang on nodes that `patch` does not move


class Converter:
    """Makes the node list of one page from `fetch`'s answer. It keeps the ids it gave to nodes, so that a node is the same node in the next tree (`uid`)."""
    def __init__(self): self.uids = {}; self.next_uid = 0; self.context = None

    def uid(self, key):
        if key not in self.uids: self.uids[key] = self.next_uid; self.next_uid += 1
        return self.uids[key]

    def convert(self, raw, retain=False):
        """The node list of a page. With `retain` it keeps what `patch` needs to bring that list up to date from the few AX nodes that changed."""
        self.context = None
        ax = {n['nodeId']: n for n in raw['ax']}
        if not ax: return {'nodes': [], 'focusIx': -1}
        self.linked = set()
        dom, page, viewport = raw.get('_dom') or Dom.of(raw), raw['page'], raw['viewport'] or {}      # `_dom`: the elements of a page that has not changed (incremental.py)
        root = next((n for n in raw['ax'] if 'parentId' not in n), raw['ax'][0])
        frame_nodes, frame_root = prefix_frames(raw.get('frames'))      # a frame's id -> the root of its tree, whose node ids are made its own by a prefix
        ax.update(frame_nodes)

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
        def visit(n, depth, parent):
            order.append((n, depth, parent)); here = len(order) - 1
            for child in unignored_children(n): visit(child, depth + 1, here)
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
        restored = media_notice.restore(nodes, kids, parent_of, [n.get('name', {}).get('sources') for n, _, _ in order], dom)      # before the image prompt: a link that has the notice is not unnamed
        self.offer_image_description(nodes)
        if not dom.partial: self.tabs_selected_by_focus(nodes, roles, parent_of)      # a part of a tree does not hold every tab of a list; before `counts`, which takes `_dom` away
        self.counts(nodes, kids, roles)
        self.defaults(nodes, parent_of)
        self.title_refused_frames(nodes, order, parent_of, roles, dom, page)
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
        if retain: self.context = Retained(order, parent_of, roles, keys, ix_of, ix_of_backend, nodes, base, self.linked, viewport, focus, dom); self.context.top_links = top; self.context.url = page['url']; self.context.restored = restored
        return with_top_links({'nodes': nodes, 'focusIx': focus, 'url': page['url'], 'title': page['title'], 'viewport': viewport, 'sel': {'anchorIx': -1, 'anchorOffset': 0, 'focusIx': -1, 'focusOffset': 0}}, top)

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
        """The link and its graphic as `node` makes them from what the browser's tree would say of them. A node made here is not in the tree: `linked` does not take it."""
        linked = set(self.linked)
        link = {'nodeId': f'top-link:{backend}', 'role': {'value': 'link'}, 'name': {'value': name, 'sources': [{'type': 'contents', 'value': {'value': name}}]}, 'backendDOMNodeId': backend,
                'description': {'value': element['attrs']['title']} if element['attrs'].get('title') else {},
                'properties': [{'name': 'url', 'value': {'value': urljoin(element.get('base') or page['url'], element['attrs']['href'])}}, {'name': 'focusable', 'value': {'value': True}}]}
        image = {'nodeId': f'top-link:{graphic}', 'role': {'value': 'image'}, 'name': {'value': element_name(dom, graphic) or name, 'sources': [{'type': 'relatedElement', 'value': {'value': name}}]}, 'backendDOMNodeId': graphic}
        parents = {ix: -1, ix + 1: ix}; roles = {ix: 'link', ix + 1: 'image'}
        out = [self.node(ix, link, depth, -1, 'link', dom, page, viewport, ('backend', backend), parents, roles), self.node(ix + 1, image, depth + 1, ix, 'image', dom, page, viewport, ('backend', graphic), parents, roles, None, 'link')]
        self.linked = linked
        for node in out:
            for key in INTERNAL: node.pop(key, None)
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
        self.linked = set(c.linked)
        nodes = list(c.nodes); base = list(c.base)
        for i in sorted(dirty): nodes[i], base[i] = self.remake(c, i, nodes, base[i], ax, dom, page, viewport)
        flagged = [i for i in sorted(dirty) if nodes[i]['state'].get('focused')]      # the one that has the focus is the last, the deepest, as `convert` has it
        focus = flagged[-1] if flagged else -1
        for i in flagged[:-1]: nodes[i]['state'].pop('focused')
        if viewport != c.viewport: self.scroll(c, nodes, ax, dom, viewport)
        c.nodes, c.base, c.linked, c.viewport, c.focus = nodes, base, self.linked, viewport, focus
        return with_top_links({'nodes': nodes, 'focusIx': focus, 'url': page['url'], 'title': page['title'], 'viewport': viewport, 'sel': {'anchorIx': -1, 'anchorOffset': 0, 'focusIx': -1, 'focusOffset': 0}}, c.top_links)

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

    def node(self, i, n, depth, parent, role, dom, page, viewport, key, parent_of, roles, parent_lang=None, parent_role=None):
        props = {p['name']: p['value'].get('value') for p in n.get('properties', [])}
        backend = n.get('backendDOMNodeId')
        d = dom.get(backend) if backend is not None else {}
        attrs = d.get('attrs', {}); style = d.get('style', {})
        name = n.get('name', {}).get('value', '') if isinstance(n.get('name'), dict) else ''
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
        if attrs.get('id'): out['htmlId'] = attrs['id']
        if attrs.get('role') and role in XML_ROLE_NODES: out['authorRole'] = attrs['role']      # the role attribute as written: Chromium's `xml-roles` is that string, whether or not NVDA knows a word of it (emu/standin.py `ia2_attrs`)
        if backend is not None: out['backendId'] = backend      # the DOM node the browser holds for this one: what the page's focus is matched to (predictor/matching.py `match_focus`)
        if d.get('tag') == 'input': out['inputType'] = (attrs.get('type') or 'text').lower()
        if style.get('display') and d.get('type') == 1: out['display'] = style['display']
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
        if props.get('multiline') or (editable == 'richtext' and attrs.get('contenteditable') in ('', 'true') and attrs.get('aria-multiline') != 'false' and role in ('genericContainer', 'textField')): state['multiline'] = True      # an editing host of the page's own is a block of lines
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
        if dom.screen_box(backend, focusable) != b: out['boxFromContents'] = True      # its own box is a point, and a scroll still brings it onto the screen (predictor/off_screen.py `is_point`)
        clipper = dom.clipped_by(backend) if state.get('focusable') else None
        if clipper is not None: out['clippedBy'], out['clippedShut'] = clipper, dom.is_shut(clipper)      # read for a focus move alone (predictor/off_screen.py `stays_off_screen`)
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
        out['_dom'] = {'attrs': attrs, 'tag': d.get('tag'), 'form': d.get('form')}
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
        if d.get('clickable') or (tag == 'input' and (attrs.get('type') or '').lower() in CLICK_INPUTS) or (Converter.native_action(tag, attrs) and not props.get('disabled')):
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

    @staticmethod
    def number(attrs, name, minimum=1):
        """An integer attribute of the page, or None when it is absent, not a number or less than `minimum`."""
        try: v = int(str(attrs.get(name)).strip())
        except ValueError: return None
        return v if v >= minimum else None

    @staticmethod
    def span(attrs, name, zero):
        """HTML's number of rows or columns a cell spans: the digits the attribute starts with (so `2px` is 2), `zero` where it is 0, None where there are none."""
        found = re.match(r'\s*\+?(\d+)', attrs.get(name) or '')
        return None if not found else int(found.group(1)) or zero

    def table(self, t, nodes, kids, roles):
        """AXTableInfo: where each cell of a table is and which header cells go with it."""
        cells = self.table_grid(t, nodes, kids, roles)
        by_column, by_row = {}, {}
        for c in cells:
            nd = nodes[c]
            for dc in range(nd['tableCellColumnSpan']):
                if roles[c] == 'columnHeader': by_column.setdefault(nd['tableCellColumnIndex'] + dc, []).append(c)
            for dr in range(nd['tableCellRowSpan']):
                if roles[c] == 'rowHeader': by_row.setdefault(nd['tableCellRowIndex'] + dr, []).append(c)
        for c in cells:      # the column headers of the first column a cell covers and the row headers of its first row, in the order they appear (a header cell lists itself)
            nd = nodes[c]
            if by_column.get(nd['tableCellColumnIndex']): nd['tableCellColumnHeadersIx'] = list(by_column[nd['tableCellColumnIndex']])
            if by_row.get(nd['tableCellRowIndex']): nd['tableCellRowHeadersIx'] = list(by_row[nd['tableCellRowIndex']])

    def table_grid(self, t, nodes, kids, roles):
        """The rows of a table (through generic containers) and the grid its cells fill: a cell spanning rows or columns keeps the slots below and beside it. Sets each cell's row, column, spans and `aria-rowindex` /
        `aria-colindex` (a cell without one follows the one before it), and the table's counts. Returns the cells."""
        rows = []; stack = list(reversed(kids.get(t, [])))
        while stack:
            c = stack.pop()
            if roles[c] == 'row': rows.append(c)
            elif roles[c] == 'genericContainer': stack.extend(reversed(kids.get(c, [])))
        last_row = {}      # the last row of each row group; of a row in none, of the table
        for r, row in enumerate(rows): last_row[nodes[row]['_dom'].get('group')] = r
        if None in last_row: last_row[None] = len(rows) - 1
        taken = set(); cells = []; columns = 0; aria_row = 0
        for r, row in enumerate(rows):
            aria_row = self.number(nodes[row]['_dom']['attrs'], 'aria-rowindex') or aria_row + 1
            col = 0; aria_col = 1
            for c in kids.get(row, []):
                if roles[c] not in CELL_ROLES: continue
                attrs = nodes[c]['_dom']['attrs']
                end = last_row[nodes[row]['_dom'].get('group')]
                rs = self.span(attrs, 'rowspan', end - r + 1) or self.number(attrs, 'aria-rowspan') or 1; cs = self.span(attrs, 'colspan', 1) or self.number(attrs, 'aria-colspan') or 1
                rs = min(rs, end - r + 1); cs = min(cs, MAX_COLSPAN)      # a span ends at the row group's last row (HTML clamps it there; rowspan 0 means "to there"), and a column span is at most 1000
                while (r, col) in taken: col += 1
                aria_col = self.number(attrs, 'aria-colindex') or aria_col
                nodes[c].update(tableCellRowIndex=r, tableCellColumnIndex=col, tableCellRowSpan=rs, tableCellColumnSpan=cs, tableCellAriaRowIndex=aria_row, tableCellAriaColumnIndex=aria_col)
                for dr in range(rs):
                    for dc in range(cs): taken.add((r + dr, col + dc))
                cells.append(c); col += cs; aria_col += cs
            columns = max(columns, col)
        nodes[t]['tableRowCount'] = len(rows); nodes[t]['tableColumnCount'] = columns
        return cells

    def sets(self, nodes, kids, roles):
        """AXTree::ComputeSetSizePosInSet: an item's position in the ordered set that holds it, and a set's size. The set is the nearest ancestor that is not an ignored container (`AXNode::GetOrderedSet`), its items are the
        descendants of the role it takes (`SetRoleMatchesItemRole`) seen through ignored containers, and `aria-posinset` / `aria-setsize` on an item or on the set say what the page means: the size is the largest of
        the items counted, the numbers the page gave and the last position."""
        parent = {c: p for p, cs in kids.items() for c in cs}
        def ordered_set(i):
            p = parent.get(i)
            while p is not None and roles[p] in SET_TRANSPARENT: p = parent.get(p)
            return p
        def level(i): return nodes[i].get('hierarchicalLevel')
        def runs_of(s):
            """The items of `s` as Chromium keeps them apart (AXTree::PopulateOrderedSetItemsMap): a run for each level, one level's run ending where a sibling of a higher level follows. An item with no level has the
            set's lowest when it is its own child, else none: a summary in a list item is not counted with the items."""
            lowest = min((level(k) for k in (s, *kids.get(s, ())) if level(k)), default=None)
            runs, running = [], {}
            def visit(at, before):
                for c in kids.get(at, ()):
                    own = level(c)
                    if item_matches(roles[s], roles[c]):
                        own = own or (lowest if at == s else None)
                        if own not in running: running[own] = []; runs.append((own, running[own]))
                        running[own].append(c)
                    if roles[c] in SET_TRANSPARENT: visit(c, own)
                    if item_matches(roles[s], roles[c]) and (own or 0) < (before or 0): running.pop(before, None)
                    before = own
            visit(s, None)
            return lowest, runs
        measured = {}
        def measure(s):
            if s not in measured:
                lowest, runs = runs_of(s); said = self.number(nodes[s]['_dom']['attrs'], 'aria-setsize', 0) or 0; size_of_set = said; items = {}
                for own, run in runs:
                    size = said if own == lowest else 0; last = 0; positions = {}
                    for c in run:
                        attrs = nodes[c]['_dom']['attrs']
                        last = self.number(attrs, 'aria-posinset') or last + 1; positions[c] = last
                        size = max(size, self.number(attrs, 'aria-setsize', 0) or 0, last)
                    size = max(size, len(run))
                    if own == lowest: size_of_set = size
                    items.update((c, (positions[c], size)) for c in run)
                measured[s] = (size_of_set, items)
            return measured[s]
        for i, nd in enumerate(nodes):
            if roles[i] in SET_LIKE and roles[i] != 'comboBoxSelect':
                size = measure(i)[0]
                if size: nd['setSize'] = size
            if roles[i] == 'comboBoxSelect': self.select_position(i, nodes, kids, roles)
            if roles[i] in ITEM_LIKE:
                s = ordered_set(i)
                if s is None or not item_matches(roles[s], roles[i]): continue
                items = measure(s)[1]
                if i in items: nd['posInSet'], nd['setSize'] = items[i]
        self.radio_groups(nodes, roles, parent)
        self.details_groups(nodes, roles, parent)

    @staticmethod
    def tabs_selected_by_focus(nodes, roles, parent):
        """Marks (`selectsOnFocus`) each `tab` that Chromium calls selected only while it has the focus (`AXNodeObject::IsSelected` and `MaybeDisallowImplicitSelectionWithCleanLayout`, read at 160.0.8195.19; A11-971, 18139): its nearest container of
        selectable items is not multiselectable, and no tab of that container has `aria-selected` or `aria-expanded`. A tree read after the focus moved on calls it not selected, so predictor/as_at_focus.py selects it at the focus."""
        def container(i):
            i = parent.get(i)
            while i is not None and roles[i] not in SELECTING_CONTAINERS: i = parent.get(i)
            return i
        tabs_of = {}
        for i, role in enumerate(roles):
            if role == 'tab': tabs_of.setdefault(container(i), []).append(i)
        for holder, tabs in tabs_of.items():
            if holder is None or nodes[holder]['state'].get('multiselectable'): continue
            if any(said in nodes[i]['_dom'].get('attrs', {}) for i in tabs for said in ('aria-selected', 'aria-expanded')): continue
            for i in tabs: nodes[i]['selectsOnFocus'] = True

    @staticmethod
    def details_groups(nodes, roles, parent):
        """The summaries of the <details name=...> of one document that share a name are one exclusive group, and give their position in it and its size, whatever list holds them (the fleet says `1 of 4` for four such menu buttons in a list of six items, A11-740)."""
        def document(i):
            while i is not None and roles[i] != 'rootWebArea': i = parent.get(i)
            return i
        groups = {}
        for i, role in enumerate(roles):
            details = parent.get(i)
            name = nodes[details]['_dom']['attrs'].get('name') if role == 'disclosureTriangleGrouped' and details is not None and nodes[details]['_dom'].get('tag') == 'details' else None
            if name: groups.setdefault((document(i), name), []).append(i)
        for group in groups.values():
            for k, i in enumerate(group): nodes[i]['posInSet'] = k + 1; nodes[i]['setSize'] = len(group)

    @staticmethod
    def radio_groups(nodes, roles, parent):
        """A native radio button's group is the radios of its document and form (or of no form) with its name, in the order of the tree; it gives the numbers whatever set holds the button."""
        def document(i):
            while i is not None and roles[i] != 'rootWebArea': i = parent.get(i)
            return i
        groups = {}
        for i, nd in enumerate(nodes):
            dom = nd['_dom']
            if roles[i] == 'radioButton' and dom['tag'] == 'input' and dom['attrs'].get('name'): groups.setdefault((document(i), dom['form'], dom['attrs']['name']), []).append(i)
        for group in groups.values():
            for k, i in enumerate(group): nodes[i]['posInSet'] = k + 1; nodes[i]['setSize'] = len(group)

    @staticmethod
    def select_position(i, nodes, kids, roles):
        """A native select holds its options below a popup node, and gives the size of the set they make and, for itself, the position of the selected option (measured against the extension's tree)."""
        options = []; stack = list(reversed(kids.get(i, [])))
        while stack:
            c = stack.pop()
            if roles[c] == 'menuListOption': options.append(c)
            else: stack.extend(reversed(kids.get(c, [])))
        if options: nodes[i]['setSize'] = len(options); nodes[i]['posInSet'] = next((k + 1 for k, c in enumerate(options) if nodes[c].get('selected')), 1)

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
