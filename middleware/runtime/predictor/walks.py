"""The predictor (predictor.py): one sweep of a tree, and what its record says."""
import collections
from .trees import tree_digest, content_nodes, swept_nodes
from .modals import behind_a_modal_dialog, notice_opened_over_the_page, ix_under

NEAR_EMPTY_ITEMS = 1      # a sweep that lists no more than this many items of any kind altogether has found next to nothing (agreement/round2_records.py calls a `load` sweep empty at none)
PAGE_CONTENT_NODES = 50      # a tree with more nodes than this (text boxes and line breaks not counted) is of a page with content: a sweep that finds next to nothing in one is not a prediction of it


def describe_tree(snap):
    """What a sweep record says of the tree it was made from, so that a sweep that found nothing can be read against the tree (A11-606): its size, which read it was, and whether the document had loaded."""
    described = {'nodes': len(snap['nodes']), 'content': content_nodes(snap), 'seq': snap.get('seq'), 't': snap['t'], 'docLoaded': snap['nodes'][0].get('docLoaded', True), 'why': snap.get('why'), 'dialogOnly': behind_a_modal_dialog(snap) or 'rootedAt' in snap or None, 'rooted': snap.get('rooted')}
    return {k: v for k, v in described.items() if v is not None}


def nearly_empty(found, about):
    """`{treeNodes}` for a sweep that found next to nothing on a page that had content, else None: the page is the fullest tree of its state or the one that was swept, whichever had more of it. A page that is only a
    modal dialog is not told: NVDA reads only the dialog, and the sweep lists it (A11-614), so what it lists is the reading and not a miss of one."""
    if found['tree'].get('dialogOnly'): return None      # a notice that replaced the page in its state (A11-686) is what NVDA reads, whatever page the state had before it
    items = sum(len(kind) for kind in found['lists'].values())
    content = max(found['tree']['content'], about.get('fullest', {}).get('content', 0))
    if items > NEAR_EMPTY_ITEMS or content <= PAGE_CONTENT_NODES: return None
    return {'treeNodes': content}


OUTSIDE_ROLES = {      # by the list of a sweep that would hold them, the roles of a tree that are of it
    'headings': ('heading',),
    'landmarks': ('banner', 'complementary', 'contentInfo', 'main', 'navigation', 'search', 'form', 'region'),      # as the census counts them (q3/livepage.py `census`)
    'links': ('link',),
    'formFields': ('button', 'popUpButton', 'toggleButton', 'checkBox', 'radioButton', 'switch', 'comboBoxSelect', 'comboBoxGrouping', 'comboBoxMenuButton', 'textField', 'textFieldWithComboBox', 'searchBox', 'listBox', 'slider', 'spinButton'),
    'lists': ('list',),
    'graphics': ('image', 'graphicsSymbol'),
}


def outside_the_dialog(snap, uid):
    """How many of each kind a sweep of the whole tree would walk (`swept_nodes`) that are not the dialog `uid` or in it."""
    nodes = swept_nodes(snap)
    inside = ix_under(nodes, next((n['ix'] for n in nodes if n['uid'] == uid), None))
    outside = [n['role'] for n in nodes if n['ix'] not in inside]
    return {kind: sum(role in roles for role in outside) for kind, roles in OUTSIDE_ROLES.items()}


def rooted_record(snap, uid, pressed, seen):
    """`seenBeforeKeys`: whether a tree whose read ended before the first key (of `pressed`) had the focus in the dialog `uid`, `seen` being when the first tree that had it there had been read. It is worked out from
    the trees alone, and not from the focus moves, so that it does not repeat the reasoning it is there to check. `outside`: what the page holds beside the dialog (`outside_the_dialog`)."""
    return {'seenBeforeKeys': not pressed or (seen is not None and seen < min(pressed)), 'outside': outside_the_dialog(snap, uid)}


def about_state(state, swept, ended_by):
    """What the record of a state's sweep says of the state (A11-606): the fullest of its trees, how many it had, what ended it, and its last tree where that is not the one swept."""
    about = {'fullest': describe_tree(state['fullest']), 'trees': state['trees'], 'endedBy': ended_by}
    if state['last'] is not swept: about['last'] = describe_tree(state['last'])
    if state.get('late'): about['late'] = state['late']
    if state['trigger'] == 'load' and notice_opened_over_the_page(state, swept): about['noticeAfterMs'] = swept['t'] - state['t']
    return about


Request = collections.namedtuple('Request', 'trigger t tree_at about', defaults=({},))      # one asking for a tree to be swept: what asked, the time it asked about, the time of the tree, and what its record says of the state it asks for (`about_state`)


class Walk:
    """One sweep of one tree of a page, and the names it is recorded under. A load and a route are states of the page and a dialog is not, so a tree walked for a dialog alone is still owed to the state it is
    (A11-582: a page with a dialog open as it loads had no `load` sweep). The state takes the dialog's walk only of the very same tree: a record's lists are what a walk of the tree at its `treeAt` says."""
    def __init__(self, page, snap, request, key, fullest=None, fallback=None):
        self.page, self.page_uid, self.url, self.snap, self.digest = page, page.uid, snap['url'], snap, tree_digest(snap)      # the page itself, and not its number: a runtime that is restarted numbers its pages again
        self.tree = describe_tree(snap)      # what its records say of the tree
        self.key = key      # what `Page.swept` holds it under
        self.fullest = fullest      # the fullest tree of the state a `load` is swept for, where it is not the one walked: it is walked in its place if this finds next to nothing (`retried`). Dropped with the result
        self.fallback = fallback      # for the sweep of a fuller tree that `retried` asked for: what the first sweep found and the request it was for, told if this one is not made
        self.requests = [request]      # one record is made for each
        self.found = None      # what the sweep found, once the tree has been walked
        self.not_made = None      # why the tree will never be walked, once that is known

    def owes(self, trigger): return trigger != 'dialog' and all(request.trigger == 'dialog' for request in self.requests)


class Retell:
    """A walk asked for before, told once more in its turn: it waits behind every walk asked for before now, so that its record is the last of them in the report (A11-935). What `fail_walk` reads of a `Walk`, it has."""
    def __init__(self, walk, request):
        self.walk, self.page_uid, self.url, self.requests = walk, walk.page_uid, walk.url, [request]
        self.not_made = self.fallback = None

    found = property(lambda self: self.walk.found)      # one that has been made is not lost with the sweeper
