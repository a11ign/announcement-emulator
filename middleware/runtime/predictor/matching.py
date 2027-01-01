"""The predictor (predictor.py): which node an event is of."""
import focus_tree
from .trees import focus_node, holds_dom_nodes, trees_around, node_of_element, trees_since, tree_in_force, is_invisible
from .names import normal, squashed
from .as_at_focus import focused_on
from .control_note import indexed_with

UNANSWERED = ('timeout', 'no-element')      # how cdp.py's question of which element took the focus ended (`resolution`) where the browser was too busy to answer it (A11-959)


def unanswered(event, snap):
    """Whether the browser never said which element took the focus, of a tree that could have held it by its DOM node: a name is then no evidence, as a namesake has it too (A11-959)."""
    return event.get('resolution') in UNANSWERED and event.get('backendNodeId') is None and holds_dom_nodes(snap)


def tells_something(event):
    """Whether there is anything to say of an event. A page reports its dialogs and error messages when it loads even where it has none, and that report is not one a test can lose."""
    return event['e'] != 'observe' or bool(event['dialogs'] or event['errors'])      # what the dialog log (dialog_events.py) is told is not counted: an observe with only that is not an event a test can lose


def says_the_focus(tree, before):
    """Whether `tree` says where the focus was before `before`: its read had ended by then (one still being read can show the next move), and it has the focus on a node."""
    return tree is not None and tree['t'] + tree.get('ms', 0) <= before and focus_node(tree) is not None


def says_the_document(key, doc):
    """Whether the `keydown` `key` says the document of `doc` has the focus (`at`, `document.activeElement` as it is pressed: BODY). The key has to be of that document: a key heard inside a frame names none, and its
    BODY is the frame's (A11-982). No other tag names one node."""
    return (key.get('at') or {}).get('tag') == 'BODY' and key.get('doc') is not None and key['doc'] == doc


def may_show_the_focus_before(tree, tab, left_uid):
    """Whether `tree`, read for the Tab `tab`, may show the focus as it was before the key: it is of the key's millisecond or earlier, which does not say it was read after the key, and it has the focus on the element
    the Tab left (`left_uid`), not on the document, and not on the `body` element, which a key names as BODY while it keeps the focus. With the page's clock held, time stands while a tree is read, so a tree from before the focus moved carries the key's own millisecond (A11-1227, 18107)."""
    focused = focus_node(tree)
    return tree['t'] <= tab['t'] and focused is not None and focused is not tree['nodes'][0] and focused.get('htmlTag') != 'body' and focused['uid'] == left_uid


def with_live_title(snap, title):
    """`snap` with its document named `title`, the page's as the key was pressed: NVDA+Tab reads the name of what has the focus live, and the tree can be from before a script gave the page another title. A document its title does
    not name keeps its name, and so does one with no title now."""
    document = snap['nodes'][0]
    if not title or document.get('name') != document.get('docTitle') or title == document['name']: return snap
    return indexed_with(snap, document, dict(document, name=title, docTitle=title))


def document_the_key_says(trees, tab, key):
    """Where `key`, the `keydown` that ended the wait for the Tab `tab`, says the document has the focus (`says_the_document`), the newest of `trees` whose read had ended by then, as a copy with the focus on the
    document. Else None."""
    if not says_the_document(key, tab['doc']): return None
    snap = tree_in_force(trees, key['t'])
    if snap is None or of_another_document(key, snap): return None
    return with_live_title(focused_on(snap, snap['nodes'][0]), key['at'].get('title'))


CONTROL_ROLES = frozenset(('link', 'button', 'popUpButton', 'toggleButton', 'checkBox', 'radioButton', 'comboBoxSelect', 'textField', 'textFieldWithComboBox', 'searchBox', 'listBox', 'slider', 'spinButton',
                           'switch'))      # no `tab` or `menuItem`: of a list of those, Tab reaches one and the tree does not say which


def past_the_last_stop(snap, focus_uid):
    """The node the walk goes to where the Tab from `focus_uid` found nothing after it: the first focusable node of `snap`, where that element is the last one (A11-999). A headless browser parks the focus on the
    document there, and the fleet's Edge goes straight on to the first. None where the tree does not make it clear: the element is not the last, is the only one, or the first has no name or is no control (a
    `tabindex="-1"` container is focusable and no Tab stop, and the tree does not say which it is). A frame's document and an invisible node are neither first nor last."""
    stops = [n for n in snap['nodes'] if n.get('state', {}).get('focusable') and n['role'] != 'rootWebArea' and not is_invisible(n)]
    if not stops or stops[-1]['uid'] != focus_uid or stops[0] is stops[-1] or stops[0]['role'] not in CONTROL_ROLES or not normal(stops[0].get('name')): return None
    return stops[0]


def match_focus(snap, event, last_resort=True):
    """The node of the tree the page's `focusin` is about. In the order of how exactly each says it:
    1. the DOM node the browser says took the focus (`node_of_element`);
    2. an element of that tag (and id) whose name is the one the browser computed for it (`axName`): only in a tree that holds no DOM node (the recordings the extension made have none), and its name is Chromium's too. Where the browser named the DOM node and the tree has DOM nodes but not that one, there is no match: a namesake is another element;
    3. an element of that tag (and id) whose accessible name is one of the strings the page script could make it from: a guess, so only when `last_resort`, or when the browser could say nothing of the element.
    An element the browser leaves out of the accessibility tree (`axIgnored`) is in a tree under its DOM node or not at all, so it is never matched by a name.
    The node the tree itself has focused if several fit. None if the tree does not have it (yet)."""
    exact = node_of_element(snap, event)
    if exact is not None: return exact
    if 'axIgnored' in event: return None
    backend = event.get('backendNodeId')
    if backend is not None and any('backendId' in n for n in snap['nodes']): return None      # the browser named the DOM node and this tree has DOM nodes and not that one: an element of the same name is another element (A11-659)
    fits = [n for n in snap['nodes'] if n.get('htmlTag') == event['tag'] and (not event.get('id') or n.get('htmlId') == event['id'])]
    if event.get('axName') is not None:
        named = [n for n in fits if normal(n.get('name')) == normal(event['axName']) and (not event.get('axRole') or n['role'] == event['axRole'])]
        if named: return focused_of(snap, named)
        if not last_resort: return None      # the browser has named it and this tree does not have it yet: the next tree may
    names = {normal(n) for n in event.get('names', [])}
    if not names and event.get('pictured'):      # an element of pictures only (a logo link) is named by their `alt` words; where no node has them, it is guessed as one with no name
        drawn = [n for n in fits if squashed(n.get('name')) == squashed(event['pictured'])]
        if drawn: return focused_of(snap, drawn)
    guessed = [n for n in fits if normal(n.get('name')) in names or (not names and not normal(n.get('name')))]
    if not guessed:      # the tree puts a space where Chromium broke a line between two elements (a hidden span, a block), and the element's own text has none
        squashed_names = {squashed(n) for n in names}
        guessed = [n for n in fits if squashed(n.get('name')) in squashed_names]
    if guessed: return focused_of(snap, guessed)
    return focused_of(snap, fits) if event.get('role') and fits else None      # an element with a role of its own: of that tag, whatever it is called


def acts_on_the_focus(event):
    """A key the test sends to the browser's focus whatever NVDA's caret is: a printable key, Enter or Space. Tab, Escape, the arrows and a modifier alone do not."""
    key = event.get('key') or ''
    return not (event.get('ctrl') or event.get('alt') or event.get('meta')) and (len(key) == 1 or key == 'Enter')


def of_another_document(event, snap):
    """Whether the page script says the event is of one document and the tree says it is of another: it takes both to say it, and where either is silent the event is taken to be of the tree's."""
    return event.get('doc') is not None and snap.get('doc') is not None and event['doc'] != snap['doc']


def held_before(page, event):
    """The newest earlier tree of the page's document that has the very DOM node of `event`'s element, and its node; (None, None) without one. By the DOM node only: an element of the same name under another
    node is another element (the Close of the dialog before). And no further back than the tree in force when the focus moved: one before that shows a page the move never happened in. Where no tree was in force
    it looks in all of them: what it finds says the element was there and has gone, and does not answer (`answer_focus`)."""
    for snap in reversed(trees_since(page.trees, event['t'])):
        node = None if snap is page.last else node_of_element(snap, event)
        if node is not None: return snap, node
    return None, None


def focused_within(event):
    """`event`, told of the element inside its element that the browser says has the focus. The page script is told only the host of a closed shadow root (page_script.py); NVDA is told the element by the browser itself. An element that
    can take the focus is left as it is: it is what has it, or what names the descendant that does (`aria-activedescendant`). The page's reading of the move is of the host's boxes, so the element told in its place has
    none, and none is waited for."""
    backend = event.get('backendNodeId')
    nodes = (event.get('focusTree') or {}).get('nodes') or []
    element = None if backend is None else next((n for n in nodes if n.get('backendId') == backend), None)
    if element is None or element.get('state', {}).get('focusable'): return event
    by_ix = {n['ix']: n for n in nodes}
    below = list(element.get('childrenIx', []))
    while below:
        node = by_ix[below.pop()]
        if node.get('state', {}).get('focused') and node.get('backendId') is not None:
            of_the_host = ('reading', 'stop', 'control', 'atFocus')
            return dict({k: v for k, v in event.items() if k not in of_the_host}, backendNodeId=node['backendId'], tag=node.get('htmlTag') or event.get('tag'), id=node.get('htmlId'), axName=node.get('name', ''), axRole=node['role'])
        below.extend(node.get('childrenIx', []))
    return event


def grafted_focus(page, event):
    """(the tree in force at the move with the event's `focusTree` placed in it, the element's node there), or (None, None): where the event carries none, where no tree was in force (a tree read after the move never answers it: A11-597's Decisions), or where
    no ancestor of the element is in that tree."""
    before = trees_around(page.trees, event['t'])[0]
    grafted = None if before is None else focus_tree.graft(before, event)
    node = None if grafted is None else node_of_element(grafted, event)
    return (grafted, node) if node is not None else (None, None)


def focused_of(snap, fits):
    """Of several nodes that fit, the one the tree itself has focused, else the first in tree order."""
    return next((n for n in fits if n['ix'] == snap['focusIx']), fits[0])


def focus_facts(e):
    """What a `lost` record says of a focus move beyond its cause: `resolution`, how the runtime's question to the browser ended (`resolution.py` `Resolution`; `none` for an event recorded without one, such as the extension's), and `element`, `{tag, id, name}` of the element the page script named: the name is the browser's own (`axName`) where it gave one, else the page script's first, cut to 80 characters."""
    name = e.get('axName') or (e.get('names') or [''])[0] or ''
    return {'resolution': e.get('resolution') or 'none', 'element': {'tag': e.get('tag'), 'id': e.get('id') or None, 'name': name[:80]}}
