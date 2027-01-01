"""What the tree source asks the browser for, and what it reads out of the answers before a node is made: the two trees, the frames, the page's state, the page's own click listeners and a document's language (axtree.py)."""
import json

STYLES = ['display', 'color', 'background-color', 'font-family', 'font-size', 'font-weight', 'font-style', 'text-decoration-line', 'visibility', 'overflow-x', 'overflow-y', 'position', 'transform',
          'translate', 'rotate', 'scale', 'perspective', 'filter', 'backdrop-filter', 'contain', 'will-change', 'float', 'content-visibility',
          'transform-style', 'offset-path', 'offset-position']      # what says whether an element holds the fixed boxes in it (`holds_fixed`). A recording names no style, so a new one goes at the end
# What is asked of the page in the same moment as the two trees: where it is, how loaded, and the caret of the field that has the focus.
# A field of a type with no caret to ask (`number`, `email`: `selectionStart` is null) still has the text it selected when Tab reached it, which the document's selection gives: where that is the field's whole value, the value is
# selected (A11-809: NVDA says "selected 1" on a number field). A part of such a value cannot be placed, and is left unknown.
PAGE_JS = """JSON.stringify((() => { const a = document.activeElement, text = a && /^(INPUT|TEXTAREA)$/.test(a.tagName); let s = null; try { s = text ? [a.selectionStart, a.selectionEnd] : null; } catch (e) {} \
if (text && a.value && (!s || s[0] === null) && String(getSelection()) === a.value) s = [0, a.value.length]; \
return {url: location.href, title: document.title, readyState: document.readyState, lang: document.documentElement.lang || '', language: (navigator.languages || [])[0] || '', caret: s}; })())"""


# Asked ahead of the trees of a whole read (`fetch`).
READY_JS = 'document.readyState'


# PAGE_JS with the count of the pseudo-elements whose image was made anew since the load (LISTENER `__aeTakeRemadeCount`), which a whole read alone asks: it drops the page's note.
WHOLE_PAGE_JS = PAGE_JS.replace('return {url:', 'return {remade: globalThis.__aeTakeRemadeCount ? globalThis.__aeTakeRemadeCount() : 0, url:')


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
    and the page's own state are read in one round trip (the browser answers them in the order sent).
    The page runs on between those commands, so a `load` can end after the trees were read and before the state was. `document.readyState` is therefore also asked ahead of the trees, and a document that had not
    completed then is not said to be complete: NVDA builds its buffer of a loaded document (`virtualBuffers/__init__.py` `event_documentLoadComplete`, NVDA 2026.3.2), and Chromium sets `complete`, fires `load` and
    says the load complete in one call (`document.cc` `Document::CheckCompletedInternal`, 160.0.8195.19), so a tree asked for once it reads `complete` is of the loaded document."""
    ready, ax, dom, metrics, evaluated, frames, asked = call_many([
        ('Runtime.evaluate', {'expression': READY_JS, 'returnByValue': True}),
        ('Accessibility.getFullAXTree', {}),
        ('DOMSnapshot.captureSnapshot', {'computedStyles': STYLES}),      # without includeDOMRects: the rects it adds (offset, client, scroll) are read by nothing here, and cost a third of the call
        ('Page.getLayoutMetrics', {}),
        ('Runtime.evaluate', {'expression': WHOLE_PAGE_JS, 'returnByValue': True}),
        ('Page.getFrameTree', {}),
        ('Runtime.evaluate', {'expression': LISTENERS_JS, 'returnByValue': True, 'includeCommandLineAPI': True}),
    ])
    children = frame_ids(frames)
    inner = call_many([('Accessibility.getFullAXTree', {'frameId': f}) for f in children]) if children else []
    if 'value' not in evaluated.get('result', {}): raise ValueError('the page has no state to read (it is closing)')
    state = json.loads(evaluated['result']['value'])
    ready_ahead = ready.get('result', {}).get('value', 'complete')      # no value: the page is closing, and what the state says stands
    if ready_ahead != 'complete': state['readyState'] = ready_ahead
    try: (listeners, deaf), unheard = page_listeners(asked, dom), None
    except ValueError as error: listeners, deaf, unheard = [], [], f'{type(error).__name__}: {error}'
    return {'remade': remade(call_many) if state.get('remade') else [], 'ax': ax['nodes'], 'dom': dom, 'viewport': metrics.get('cssVisualViewport') or metrics.get('visualViewport'), 'page': state, 'frames': {f: r['nodes'] for f, r in zip(children, inner)},
            'listeners': listeners, 'deaf': deaf, 'unheard': unheard}      # a page that is gone has no value: KeyError, which the caller takes as one read lost


# DOMSnapshot's `isClickable` is `Node::WillRespondToMouseClickEvents` (inspector_dom_snapshot_agent.cc:542, 160.0.8195.19): a click listener, or editable content (node.cc:3768), or a drawn <object> or <embed>
# whatever listens (html_plugin_element.cc:192); and Blink's native controls carry listeners of the browser's own. The accessibility tree asks `AXNodeObject::IsClickable` (ax_node_object.cc:3273): a native clickable
# role, or a listener on the element. So for the tags below, and in editable content, the flag says nothing about the page's own listeners, and the page is asked.
NATIVE_CLICK_TAGS = {'a', 'area', 'label', 'input', 'button', 'summary', 'select', 'textarea', 'option'}
ASKED_TAGS = NATIVE_CLICK_TAGS | {'object', 'embed'}
# Asked of the page in the same round trip as the trees, with the console's own `getEventListeners`: of each element of the document that has one of those tags, carries `contenteditable` or is in editable content, by its place in `querySelectorAll('*')`,
# whether the page listens for a click on it (`event_util::MouseButtonEventTypes`).
LISTENERS_JS = """JSON.stringify((() => { const tags = new Set(%s), all = document.querySelectorAll('*'), asked = [];
const editable = element => { while (element && element.isContentEditable === undefined) element = element.parentElement; return !!element && element.isContentEditable; };
all.forEach((element, place) => { if (!tags.has(element.localName) && !element.hasAttribute('contenteditable') && !editable(element)) return; const on = getEventListeners(element); asked.push([place, ['click', 'mousedown', 'mouseup', 'DOMActivate'].some(type => (on[type] || []).length) ? 1 : 0]); });
return {count: all.length, asked}; })())""" % json.dumps(sorted(ASKED_TAGS))


def shadow_marked(nodes):
    """The numbers, in one document of a DOMSnapshot, of the nodes it marks as in a shadow tree (`shadowRootType` is of the tree a node is in)."""
    marks = nodes.get('shadowRootType', {})
    return {i for i, kind in zip(marks.get('index', []), marks.get('value', [])) if kind >= 0}


def document_elements(nodes):
    """The backend ids of the elements of one document of a DOMSnapshot in the order its `querySelectorAll('*')` lists them: not the pseudo-elements, and none in a shadow tree."""
    marked = shadow_marked(nodes)
    pseudo = set(nodes.get('pseudoType', {}).get('index', [])); parents = nodes['parentIndex']; inside = {}
    def in_shadow_tree(i):
        if i < 0: return False
        if i not in inside: inside[i] = i in marked or in_shadow_tree(parents[i])
        return inside[i]
    return [backend for i, backend in enumerate(nodes['backendNodeId']) if nodes['nodeType'][i] == 1 and i not in pseudo and not in_shadow_tree(i)]


def page_listeners(answer, snapshot):
    """(listeners, deaf): the backend ids of the elements LISTENERS_JS asked about that the page listens for a click on, and of those it does not. `answer` is its result, which sees the main document outside any shadow
    root: its places are matched to the snapshot's elements by their order, and by nothing if the two do not count the same (a page that changed between the two questions).
    An answer that cannot be read raises `ValueError`, and is never a page that listens for nothing: `fetch` says `unheard`, the DOM keeps the flag's word (page_dom.py) and the runtime tells the failure (cdp.py)."""
    if not snapshot['documents']: return [], []
    elements = document_elements(snapshot['documents'][0]['nodes'])
    try:
        told = json.loads(answer['result']['value']); count, asked = told['count'], told['asked']
        if isinstance(asked, str): asked = json.loads(asked)      # a page that gives arrays a `toJSON` of their own (Prototype.js 1.6) has the list written as a string
        if len(elements) != count: return [], []
        return [elements[place] for place, listens in asked if listens], [elements[place] for place, listens in asked if not listens]
    except (IndexError, KeyError, TypeError, ValueError) as error: raise ValueError(f'the page did not say what it listens for ({type(error).__name__}: {error})') from error


def remade(call_many):
    """The backend ids of the `::before` and `::after` whose image Chromium has made anew since the load (LISTENER `__aeTakeRemadeElements`, asked only where the page's state counted one). None for an element that has gone since."""
    [answer] = call_many([('Runtime.evaluate', {'expression': 'globalThis.__aeTakeRemadeElements ? globalThis.__aeTakeRemadeElements() : []'})])
    if 'objectId' not in answer.get('result', {}): return []
    [properties] = call_many([('Runtime.getProperties', {'objectId': answer['result']['objectId'], 'ownProperties': True})])
    held = [p['value'] for p in sorted((p for p in properties['result'] if p['name'].isdigit()), key=lambda p: int(p['name']))]
    described = call_many([('DOM.describeNode', {'objectId': element['objectId']}) for element in held[0::2]])
    return [pseudo['backendNodeId'] for node, kind in zip(described, held[1::2]) for pseudo in node['node'].get('pseudoElements', ()) if pseudo.get('pseudoType') == kind['value']]


def document_language(nodes, string, content_language, browser_language):
    """The language of one document of a DOMSnapshot, as Chromium gives it (`AXObject::Language`): the `lang` of its `<html>`, else its content language, else the browser's first language, so that NVDA hears a change back from
    a part in another language on a page that says none (A11-995). None where there is none of them. `xml:lang` is not read, as Chromium does not. `string` is the snapshot's string by its number."""
    html = next((i for i, (parent, kind) in enumerate(zip(nodes['parentIndex'], nodes['nodeType'])) if parent == 0 and kind == 1), None)
    attributes = nodes['attributes'][html] if html is not None else []
    own = dict(zip(map(string, attributes[0::2]), map(string, attributes[1::2]))).get('lang')
    if own is not None: return own      # an empty one too: it ends the chain, as Chromium's does
    return (content_language or '').split(',')[0].strip() or browser_language or None
