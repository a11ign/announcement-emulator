"""The predictor (predictor.py): modal dialogs."""
import collections
from .trees import swept_nodes, root_children

NOTICE_BEFORE_THE_READ_MS = 10000      # a modal dialog that opens within this long of a state's start is what the fleet's NVDA reads, and replaces the page as the state's tree: its earliest structure sweep began 12.3 s after the page landed (100 records of rounds 2 and 4, results/round-2-causes/a11-686-notice-before-the-read.md; A11-686), and this keeps a margin under it
DIALOG_ROLES = ('dialog', 'alertDialog')
TYPING_ROLES = ('textField', 'searchBox', 'textFieldWithComboBox', 'comboBoxGrouping', 'comboBoxMenuButton', 'comboBoxSelect', 'spinButton', 'application')
TEXT_ENTRY_TYPES = ('', 'text', 'search', 'email', 'url', 'tel', 'password', 'number')


def behind_a_modal_dialog(snap):
    """Whether a tree is a dialog and nothing else. Chromium leaves every node outside an open modal dialog (`showModal()`) out of its accessibility tree (DevTools' `activeModalDialog`, a reason a node is ignored),
    so a page that opens one, a consent notice, is read as the dialog alone from then on. The fleet's NVDA reads the same: only the dialog, as the buffer of a web dialog that is rooted at it (`WebDialog`,
    NVDA's `behaviors.py`; the records are in results/round-2-causes/a11-614-modal-at-load.md). A `load` is swept from the page's own tree, before the notice, where the notice opened after the fleet's NVDA reads (`keep_in_state`, NOTICE_BEFORE_THE_READ_MS; A11-686), and a tree that is the dialog alone is swept from the dialog (`rooted_at_the_dialog`)."""
    nodes = swept_nodes(snap)
    children = root_children(snap if nodes is snap['nodes'] else {'nodes': nodes})
    return len(children) == 1 and children[0]['role'] in DIALOG_ROLES


def rooted_at_the_dialog(nodes, uid=None):
    """The nodes of the dialog `uid` (of a tree that is a dialog alone, that dialog), as a buffer of the dialog has them: the dialog is the root (NVDA gives a web dialog a tree interceptor of its own, whose root is the dialog, and lists what is in it),
    with no address, so no link in it is "same page". NVDA 2026.3.2 decides that by the buffer's `documentURL` (`browseMode.py:309-311`), which is the value of the buffer's root object (`virtualBuffers/gecko_ia2.py:338` and `:619-623`); Chromium 160.0.8195.19 gives an address as the value of a document or a link alone
    (`AXPlatformNodeWin::GetValueAttributeAsBstr`, `ax_platform_node_win.cc:8389-8408`), so a dialog's is empty, and `getLinkType` says nothing of a link for an empty root address (`utils/urlUtils.py:21-23`) (A11-1040). A dialog that is not the root of its buffer is an embedded application with no children (`gecko_ia2.cpp`, `emu/standin.py`), and every kind would find nothing."""
    if uid is None: dialog = next(n for n in nodes if n['ix'] == nodes[0]['childrenIx'][0])
    else: dialog = next(n for n in nodes if n['uid'] == uid)      # not by its `ix`: a tree with parts added to it is numbered anew (`with_parts`)
    inside = set(dialog.get('childrenIx', []))
    below = []
    for n in nodes:      # depth first: a node is listed before what is below it
        if n['ix'] not in inside: continue
        inside.update(n.get('childrenIx', []))
        below.append(dict(n, depth=n['depth'] - dialog['depth'] + nodes[0]['depth']))
    return [dict(dialog, url='', depth=nodes[0]['depth']), *below]


def dialog_with_the_focus(snap):
    """The innermost `dialog` or `alertDialog`, modal or not, that holds the focus of a tree, else None. NVDA gives it a buffer of its own as the focus enters it (`ia2Web.py` gives a dialog `WebDialog`, whose
    `_get_shouldCreateTreeInterceptor` is true in a page that has one; NVDA's `behaviors.py`), so its sweeps read the dialog and not the page. Whether a load is swept from it is `Predictor.dialog_read_from`'s."""
    nodes = {n['ix']: n for n in snap['nodes']}
    parents = {kid: n['ix'] for n in snap['nodes'] for kid in n.get('childrenIx', [])}
    ix = snap.get('focusIx')
    while ix in nodes:
        if nodes[ix]['role'] in DIALOG_ROLES: return nodes[ix]
        ix = parents.get(ix)
    return None


def ix_under(nodes, top_ix):
    """The `ix` of the node `top_ix` and of every node under it."""
    inside = {top_ix}
    for n in nodes:      # depth first: a node is listed before what is below it
        if n['ix'] in inside: inside.update(n.get('childrenIx', []))
    return inside


def dom_nodes_under(snap, top):
    """The browser's numbers of the DOM nodes of `top` and of what is under it, as a focus move names the node it went to."""
    inside = ix_under(snap['nodes'], top['ix'])
    return {n.get('backendId') for n in snap['nodes'] if n['ix'] in inside} - {None}


def takes_typing(node):
    """Whether a key pressed on the node with the focus would reach the page as text: what the fleet's worker asks before it holds its Escape (`focusTypesIntoPage`, screenreader-worker's browse-mode-guard.ts)."""
    if node.get('state', {}).get('editable'): return True
    if 'htmlTag' not in node: return False      # a part of a native control, in a shadow root the snapshot does not hold (the spin buttons of a date field): the page's own focus is on the input, which takes none
    if node['role'] in TYPING_ROLES or node['htmlTag'] in ('textarea', 'select'): return True
    if node['htmlTag'] == 'input': return node.get('inputType') in TEXT_ENTRY_TYPES
    return node['role'] == 'slider'      # one the page made: the worker passes a key through by its authored role, and a native range input has none


def still_shows(snap, uid):
    """Whether the node `uid` is among those a tree has to sweep."""
    return any(n['uid'] == uid for n in swept_nodes(snap))


def left_the_dialog(snap, uid):
    """Whether the dialog `uid`, which held the focus, is still in `snap` with the focus on the document: the walk takes it there before its first Tab, and NVDA had read the dialog by then. A focus that the page
    put on another element is the page's to be read."""
    return snap.get('focusIx') == snap['nodes'][0]['ix'] and still_shows(snap, uid)


def focused_dialog_uid(snap):
    dialog = dialog_with_the_focus(snap)
    return dialog and dialog['uid']


def not_the_dialog_s_reading(snap, dialog, held, began):
    """Whether a tree is not what NVDA read of a state that began `began`, with `dialog` the uid of the one the tree before was read from (`Predictor.dialog_read_from`) and `held` of the one that held the focus in it, either None: the page of that dialog with the focus taken out of
    it, or another dialog that took the focus after the fleet's NVDA reads (as a modal notice that late is, A11-686)."""
    if dialog is not None and left_the_dialog(snap, dialog): return True
    return focused_dialog_uid(snap) not in (None, held) and opened_after_the_read(snap, began)      # whatever it is read as: a late notice is not what was read, `aria-modal` or not


def not_what_nvda_reads(snap, quiet):
    """Whether a tree after the quiet of a `load` is not one the fleet's NVDA read: a modal dialog, or one that took the focus, more than NOTICE_BEFORE_THE_READ_MS after the `load` (A11-686), or the page of a
    dialog that held the focus, with the focus gone from it."""
    if behind_a_modal_dialog(snap) and not quiet.modal and opened_after_the_read(snap, quiet.t): return True
    return not_the_dialog_s_reading(snap, quiet.dialog, quiet.held, quiet.t)


def opened_after_the_read(snap, began):
    """Whether a tree is of a time past NOTICE_BEFORE_THE_READ_MS from `began`, the start of its state (both in milliseconds, the clock of a tree's `t`): later than the fleet's NVDA reads (A11-686)."""
    return snap['t'] - began > NOTICE_BEFORE_THE_READ_MS


def dialog_over_a_larger_page(snap, kept):
    """Whether `snap` is a dialog and nothing else, and `kept` a page that has more nodes to sweep than it."""
    return behind_a_modal_dialog(snap) and not behind_a_modal_dialog(kept) and len(swept_nodes(kept)) > len(swept_nodes(snap))


def hides_the_page(snap, kept, began):
    """Whether `snap`, a tree that is a dialog and nothing else, is a page that a modal dialog hides, and not the page's reading: the tree `kept` is a page it has fewer nodes than (else a page that is a dialog, after
    a tree with nothing drawn yet, is the dialog's), and it came more than NOTICE_BEFORE_THE_READ_MS after the state began `began`. A notice that opened sooner is open when the fleet's NVDA reads, and is the tree (A11-686);
    one that opens later (amtrak's and nationwide's, at the end of the test) is not, and the page is (A11-606)."""
    return dialog_over_a_larger_page(snap, kept) and opened_after_the_read(snap, began)


def notice_opened_over_the_page(state, swept):
    """Whether the tree swept is a dialog alone that came after a larger page tree: one of the state's own, or the one the `load` was swept from before the state was opened again (`late`) (A11-686)."""
    if dialog_over_a_larger_page(swept, state['fullest']): return True
    return behind_a_modal_dialog(swept) and state.get('late', {}).get('quietNodes', 0) > len(swept['nodes'])


ModalReport = collections.namedtuple('ModalReport', 'holds_focus t')      # of a page's last report of its dialogs: whether an open `aria-modal` one is among them that the focus went into, and when it was said
NO_MODAL_REPORT = ModalReport(False, None)
