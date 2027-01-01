"""The predictor (predictor.py): what a scroll shows, swaps or drops."""
import frame_tree
from .trees import with_ancestors, with_parts, without_elements, scrolled_to, by_uid, swept_nodes, node_of, TEXT_NODES


def stays_in_the_window(node, low, other):
    """Whether `node` of the tree `low` is fixed in the window and on screen there: the tree `other`, read at another depth, has it at the same place in the window. A recorded tree says nothing of an element's
    `position`, and this is what it shows of it."""
    def in_window(tree, found):
        box = (found or {}).get('location')
        return None if box is None else box['top'] - scrolled_to(tree)
    if other is None or scrolled_to(other) == scrolled_to(low): return False
    here, there = in_window(low, node), in_window(other, node_of(other, node['uid']))
    if here is None or there is None or abs(here - there) > SAME_PLACE: return False
    return here + node['location'].get('height', 0) > 0 and here < low['viewport'].get('clientHeight', float('inf'))      # a header slid above the window is not shown


def repeats_navigation(root, low_at, listed):
    """Whether the part of `low` under `root` is a navigation landmark all of whose links are among `listed`, names of links: a copy of the page's menu that follows the window. The fleet lists no second copy (18634 of the
    development set, A11-909)."""
    if root['role'] != 'navigation': return False
    links = []; waiting = [root]
    while waiting:
        node = waiting.pop()
        if node['role'] == 'link': links.append(node.get('name'))
        waiting.extend(low_at[k] for k in node.get('childrenIx', []))
    return bool(links) and listed.issuperset(links)


def removed_by_the_page(low, snap, at_top):
    """The `backendId`s of `at_top`, read before the page was scrolled, that a part of `low` must not bring back to `snap` (A11-1010, 18139): the ones it has, where `low` was read before `snap`, which then is the
    later word on what the page holds. A `low` read after `snap` may show what the scroll brought back (18153). The limit: an element the page shows at the top, hides, and shows again only while scrolled is left
    out too, where `low` is the older of the two."""
    if at_top is None or low['t'] >= snap['t']: return set()
    return {node['backendId'] for node in at_top['nodes'] if 'backendId' in node}


def pictures_kept_by_the_page(part, low_at, low, other):
    """Whether the part of `low` under `part` shows pictures and nothing else, and `other`, a tree read at another depth, has each of them as the same element at the same place in the document (A11-1003, 18514): the
    scroll drew them and they stayed from one depth to the other. An item of a carousel is drawn anew, or has moved, and so does not."""
    if other is None or scrolled_to(other) == scrolled_to(low): return False
    nodes = list(nodes_under(low_at, part['ix']))
    pictures = [node for node in nodes if node['role'] == 'image']
    if any(node['role'] not in ('image', 'genericContainer') or (node['role'] != 'image' and node.get('name')) for node in nodes): return False
    return bool(pictures) and all(same_place_in_the_document(node, node_of(other, node['uid'])) for node in pictures)


def same_place_in_the_document(node, there):
    """Whether two trees' nodes of one element say the same place in the document, which they both must say."""
    here, box = node.get('location'), (there or {}).get('location')
    return here is not None and box is not None and all(abs(here[side] - box[side]) <= SAME_PLACE for side in ('left', 'top'))


def says_nothing(node):
    """Whether NVDA's buffer holds no text for `node` itself: a text of blanks, or a box with no name and no description that takes neither the focus nor a click. An empty node that does is given a space, and so has a
    line (gecko_ia2.cpp:1308-1326, 18513)."""
    if node['role'] not in ('genericContainer', 'staticText', *TEXT_NODES) or (node.get('name') or '').strip(): return False
    return not (node.get('description') or node.get('state', {}).get('focusable') or node.get('defaultActionVerb') == 'click')


def last_that_says_something(nodes):
    """The `ix` of the last node of `nodes`, a tree's in document order, that says something (`says_nothing`): a part that goes after it is after everything NVDA reads."""
    return max((node['ix'] for node in nodes if not says_nothing(node)), default=0)


def parts_shown_by_scrolling(snap, low, other, at_top):
    """The parts of `low` that are added to `snap` (`with_what_scrolling_shows`), as `with_parts` takes them."""
    ix_of_uid = {n['uid']: n['ix'] for n in snap['nodes']}
    backends = {n['backendId'] for n in snap['nodes'] if 'backendId' in n} | removed_by_the_page(low, snap, at_top)      # what the page has removed is new nowhere in a part
    links = {n.get('name') for n in snap['nodes'] if n['role'] == 'link'}
    holds = {n['uid']: set(n.get('childrenIx', [])) for n in snap['nodes']}
    last = last_that_says_something(snap['nodes'])
    holds_the_last = with_ancestors(snap['nodes'], last)      # it and what it stands in: a part after all their children is after everything
    low_at = {n['ix']: n for n in low['nodes']}
    def is_new(node): return node['uid'] not in ix_of_uid and node.get('backendId') not in backends

    def as_added(node):
        """A node of `low` as it is added: not off the screen, and holding only what `snap` has not."""
        return dict(node, state={k: v for k, v in node['state'].items() if k != 'offscreen'}, childrenIx=[k for k in node.get('childrenIx', []) if is_new(low_at[k])])

    source = {ix: as_added(node) if is_new(node) else node for ix, node in low_at.items()}      # one for all the parts, so that a reference from one finds its node in another, or `snap`'s own of it
    parts = {}
    for node in low['nodes']:
        if node['uid'] not in ix_of_uid: continue
        under = ix_of_uid[node['uid']]
        kids = [low_at[k] for k in node.get('childrenIx', [])]
        for place, kid in enumerate(kids):
            if not (is_new(kid) and 'backendId' in kid): continue
            before = next((ix_of_uid[later['uid']] for later in kids[place + 1:] if ix_of_uid.get(later['uid']) in holds[node['uid']]), None)      # one that has moved elsewhere says nothing of the place
            after_everything = before > last if before is not None else under > last or under in holds_the_last
            shown = after_everything or stays_in_the_window(kid, low, other) or pictures_kept_by_the_page(kid, low_at, low, other)
            if shown and not repeats_navigation(source[kid['ix']], source, links):
                parts.setdefault(under, []).append((before, source, kid['ix']))
    return parts


def top_links_of(snap, merged, became={}):
    """`snap`'s `topLinks` as `merged`, made from it by `with_parts`, has them: their places are numbers of nodes. A link that `merged` has is left out. `became` is, by the uid of a node of `snap` that `merged` has
    no more, the uid of the one in its place."""
    number = {n['uid']: n['ix'] for n in merged['nodes']}
    shown = {n.get('backendId') for n in merged['nodes']}
    def renumbered(ix): return None if ix is None else number[became.get(snap['nodes'][ix]['uid'], snap['nodes'][ix]['uid'])]
    return [dict(found, parentIx=renumbered(found['parentIx']), before=renumbered(found['before'])) for found in snap['topLinks'] if found['nodes'][0].get('backendId') not in shown]


def with_what_scrolling_shows(snap, low, other=None, at_top=None):
    """`snap` with what `low`, a tree of the same document read further down, shows and it lacks, each part at its place (A11-909). The fleet's NVDA scrolls the page as it reads and lists the page as the reading left
    it, so a button a page shows only once it is scrolled, or a box it draws after its footer, is in the lists. Nothing is taken away here: what a page hides on the way down, NVDA reads again only where its walk goes on from the
    top. A walk that goes up from the end and reaches the top does not meet it (`unmet_walking_up`, A11-987).
    A part is an element the browser holds (`backendId`) that `snap` has no node for, under an element that it has; what has only moved is not added twice. Only what is fixed in the window (`stays_in_the_window`,
    told with `other`, a tree read at another depth), stands after everything in `snap`, or is pictures the page has kept (`pictures_kept_by_the_page`) is added: what else a tree read on the way down has and `snap` has not is mostly what the page has since taken away or drawn
    anew, such as the items of a carousel. Nor is what the page has removed since it showed it (`removed_by_the_page`, told with `at_top`), or a second copy of a menu (`repeats_navigation`). An added node is not `off screen`, and only the sweeps read one."""
    parts = parts_shown_by_scrolling(snap, low, other, at_top)
    if not parts: return snap
    merged = with_parts(snap, parts)
    if snap.get('topLinks'): merged['topLinks'] = top_links_of(snap, merged)
    return merged


WALKED_UP_ONCE = {'heading': 'heading', 'link': 'link', 'image': 'graphic'}      # by role, the sweeps that may walk up to their elements from the page's end and no further (q3/sweep.py `forward_walk_after`)


def needs_a_scroll(snap, node, low):
    """Whether the page must be scrolled down to bring `node` of `snap`, by its place in the document, to the middle of the window. One that is fixed in the window (`stays_in_the_window`, told with `low`) is
    shown without a scroll, and False too where the tree does not say the place."""
    box, height = node.get('location'), (snap.get('viewport') or {}).get('clientHeight')
    if box is None or height is None or stays_in_the_window(node, snap, low): return False
    return box['top'] + box.get('height', 0) / 2 > height / 2


def nodes_under(nodes_at, ix):
    """The node `ix` of `nodes_at` and everything under it."""
    waiting = [ix]
    while waiting:
        node = nodes_at[waiting.pop()]
        waiting.extend(node.get('childrenIx', []))
        yield node


def buttons_in_the_same_place(snap, low):
    """(the button of `snap`, the ix of its parent, the one of `low`) wherever the scroll to `low` drops a button and shows another as the same child of the same element, which holds as many buttons in both. They are
    paired by their place alone: two such buttons need not share a name (18689's header). One that holds the focus stays, and so does one whose other a sweep does not read (`swept_nodes`)."""
    held, own = ({n.get('backendId') for n in tree['nodes']} for tree in (low, snap))
    low_at = {n['ix']: n for n in low['nodes']}
    low_of = by_uid(low)
    read = {n['uid'] for n in swept_nodes(low)}
    holding_focus = with_ancestors(snap['nodes'], snap.get('focusIx'))
    for parent in snap['nodes']:
        if parent['uid'] not in low_of: continue
        kids = [snap['nodes'][k] for k in parent.get('childrenIx', [])]
        low_kids = [low_at[k] for k in low_of[parent['uid']].get('childrenIx', [])]
        if sum(n['role'] == 'button' for n in kids) != sum(n['role'] == 'button' for n in low_kids): continue
        for old, new in zip(kids, low_kids):
            if not (old['role'] == new['role'] == 'button' and 'backendId' in old and 'backendId' in new): continue
            if old['backendId'] in held or new['backendId'] in own or old['uid'] == new['uid']: continue
            if old['ix'] not in holding_focus and new['uid'] in read: yield old, parent['ix'], new


def swapped_walking_up(snap, low):
    """The pairs of `buttons_in_the_same_place` of which a walk up from the end of the page meets the one of `low`: the next button below that the scroll does not take needs a scroll (`needs_a_scroll`), so the page
    still shows what it swapped in as the walk goes on up (`unmet_walking_up` tells a dropped element the same way)."""
    pairs = {old['uid']: (old, under, new) for old, under, new in buttons_in_the_same_place(snap, low)}
    held = {n.get('backendId') for n in low['nodes']}
    below, met = None, []
    for node in reversed(swept_nodes(snap)):
        if node['role'] != 'button': continue
        if node.get('backendId') in held: below = node
        elif node['uid'] in pairs and below is not None and needs_a_scroll(snap, below, low): met.append(pairs[node['uid']])
    return met


def with_swapped_buttons(snap, low):
    """`snap` with the button of `low`, and what it holds, in the place of each one that a walk up meets swapped (`swapped_walking_up`, A11-996): the fleet lists the one the scrolled page shows. One that holds an
    element `snap` has elsewhere is not put in, so that nothing is listed twice. What is put in is not `off screen`, as no added node is."""
    source = {n['ix']: dict(n, state={k: v for k, v in n['state'].items() if k != 'offscreen'}) for n in low['nodes']}
    old_at = {n['ix']: n for n in snap['nodes']}
    own = {n.get('backendId') for n in snap['nodes']} - {None}
    parts, gone, became = {}, set(), {}
    for old, under, new in swapped_walking_up(snap, low):
        replaced = list(nodes_under(old_at, old['ix']))
        elsewhere = own - {n.get('backendId') for n in replaced}
        if any(n.get('backendId') in elsewhere for n in nodes_under(source, new['ix'])): continue
        parts.setdefault(under, []).append((old['ix'], source, new['ix']))
        gone.add(old['uid'])
        became.update({n['uid']: new['uid'] for n in replaced})
    if not parts: return snap
    swapped = without_elements(with_parts(snap, parts), gone)
    if snap.get('topLinks'): swapped['topLinks'] = top_links_of(snap, swapped, became)
    return swapped


def unmet_walking_up(snap, low, at_top):
    """By sweep, the uids of the elements of `snap` that a walk up from the end of the page does not meet (A11-987, 18521): `at_top`, read before the page was scrolled, has them, `low`, the tree read furthest
    down, has none, and `snap`, read after the scroll, has drawn them again. The walk meets such an element all the same where the next one of its kind below it needs no scroll: the page is then
    drawn as it was when the walk goes on up (18128). The limit: a tree does not say at what depth a page drops an element, so one dropped only far down, above an element that needs a short scroll, is left out wrongly."""
    held = {node.get('backendId') for node in low['nodes']}
    dropped = {node['backendId'] for node in at_top['nodes'] if 'backendId' in node} - held
    below, unmet = {}, {}      # `below`: the nearest element of each role, after the one at hand, that the scroll does not take
    for node in reversed(swept_nodes(snap)):
        role = node['role']
        if role not in WALKED_UP_ONCE: continue
        if node.get('backendId') not in dropped: below[role] = node
        elif role in below and needs_a_scroll(snap, below[role], low): unmet.setdefault(WALKED_UP_ONCE[role], []).append(node['uid'])
    return unmet


FORM_FIELD_ROLES = ('button', 'popUpButton', 'checkBox', 'radioButton', 'comboBoxSelect', 'textField', 'textFieldWithComboBox', 'searchBox', 'listBox', 'slider', 'spinButton', 'switch')
ROLES_OF_SWEEP = {'heading': ('heading',), 'link': ('link',), 'graphic': ('image',), 'formField': FORM_FIELD_ROLES}
SWEEPS_OF_SHRUNK = {'formField': FORM_FIELD_ROLES, 'list': ('list',)}


def subtree_of(tree, ix):
    """The node `ix` of `tree` and everything under it, itself first."""
    return nodes_under({node['ix']: node for node in tree['nodes']}, ix)


def elements_under(tree, banner):
    """The `backendId`s of the headings, links, graphics and form fields that a sweep reads under `banner` of `tree`."""
    roles = {role for of_sweep in ROLES_OF_SWEEP.values() for role in of_sweep}
    read = {node['uid'] for node in swept_nodes(tree)}
    return {node['backendId'] for node in subtree_of(tree, banner['ix']) if node['role'] in roles and node['uid'] in read and 'backendId' in node}


def banners_of(tree):
    """The banners of a tree, by `backendId`."""
    return {node['backendId']: node for node in tree['nodes'] if node['role'] == 'banner' and 'backendId' in node}


def further_swapped(old, tree, than):
    """Whether a banner of `tree` has been swapped further from `old`'s than the one of `than`: it keeps fewer of the elements (`elements_under`) of `old`'s, over the banners all three have (A11-1023, 18128). A tree read
    in the middle of a swap has the old header still, or both, however far down it was read. A tree whose banners draw no element that `old`'s lack has swapped nothing, as one that has emptied its header has not, and
    one with none of `old`'s banners neither."""
    of_old, here, there = banners_of(old), banners_of(tree), banners_of(than)
    if not any(elements_under(tree, here[number]) - elements_under(old, of_old[number]) for number in of_old.keys() & here.keys()): return False
    if not of_old.keys() & there.keys(): return True
    def kept(banners, of): return sum(len(elements_under(old, of_old[number]) & elements_under(of, banners[number])) for number in of_old.keys() & here.keys() & there.keys())
    return kept(here, tree) < kept(there, than)


def tree_of_the_redrawn_banner(snap, low, passed):
    """The scrolled tree that `redrawn_banner` takes the banner of: `passed`, where it too was read further down `snap`'s document and its banner is swapped further than `low`'s (`further_swapped`), else `low`. A `low` with none of `snap`'s banners is taken too: the page has removed the header that far down."""
    if passed is None or not banners_of(snap).keys() & banners_of(low).keys() or scrolled_to(passed) <= scrolled_to(snap) or passed['nodes'][0]['uid'] != snap['nodes'][0]['uid']: return low
    return passed if further_swapped(snap, passed, low) else low


def redrawn_in(snap, low, removed, at_top=None):
    """(the banner of `snap`, the same element of `low`, whether the scroll only takes away) for the first banner in which the scroll drops an element (`elements_under`) and draws another, else for the first in which
    it drops one and keeps one, else None. What is only dropped was there before the page was scrolled (`at_top`): else the page added it after `low` was read. A banner that only gains elements is left to
    `with_what_scrolling_shows` (18627), and one left with none has been put away, not redrawn. Not one in which what `low` draws has been removed by the page since (`removed`, `removed_by_the_page`): `low` then holds
    the older banner, and no scroll redrew it. Nor one whose other holds an element `snap` has outside it, which would be listed twice."""
    low_banners = banners_of(low)
    had = None if at_top is None else {node.get('backendId') for node in at_top['nodes']}
    shrunk = None
    for banner in snap['nodes']:
        there = low_banners.get(banner.get('backendId'))
        if there is None: continue
        old, new = elements_under(snap, banner), elements_under(low, there)
        only_takes = not new - old
        if not (old - new and new) or (new - old) & removed or only_takes and had is not None and old - new - had: continue
        own = {node.get('backendId') for node in subtree_of(snap, banner['ix'])}
        elsewhere = {node.get('backendId') for node in snap['nodes']} - own - {None}
        if any(node.get('backendId') in elsewhere for node in subtree_of(low, there['ix'])): continue
        if not only_takes: return banner, there, False
        shrunk = shrunk or (banner, there, True)
    return shrunk


def kinds_meeting_redrawn(snap, low, banner, sweeps):
    """The sweeps of `sweeps` (their roles) whose walk meets `banner` of `snap` as `low` has it: those whose first element below it that the scroll keeps needs a scroll (`needs_a_scroll`)."""
    inside = {node['uid'] for node in subtree_of(snap, banner['ix'])}
    order = swept_nodes(snap)
    end = max(place for place, node in enumerate(order) if node['uid'] in inside)
    held = {node.get('backendId') for node in low['nodes']}
    kinds = []
    for kind, roles in sweeps.items():
        below = next((node for node in order[end + 1:] if node['role'] in roles and node.get('backendId') in held), None)
        if below is not None and needs_a_scroll(snap, below, low): kinds.append(kind)
    return kinds


def redrawn_banner(snap, low, at_top=None):
    """The banner a scroll redraws, as a walk up from the end of the page meets it (A11-1010, 18128), else None: `uid`, the banner's in `snap`; `nodes`, the banner of `low` and what is under it, itself first
    and none `off screen`; `kinds`, the sweeps whose walk up meets it (`kinds_meeting_redrawn`): where the first element of a kind below the banner needs a scroll, the page is still scrolled when the walk goes on
    up. Where it needs none, or there is none, the page is back at its top by then, and the banner is the one `snap` has. A banner the scroll only takes elements out of is met so by the walks of the form fields and
    of the lists alone (`SWEEPS_OF_SHRUNK`, A11-1043): NVDA counts a list's items among those its buffer holds then (`childControlCount`, storage.cpp; `getControlFieldSpeech`, speech.py), and the walks of the headings,
    links and graphics leave out what is gone by `unmet_walking_up`."""
    found = redrawn_in(snap, low, removed_by_the_page(low, snap, at_top), at_top)
    if found is None: return None
    banner, there, only_takes = found
    kinds = kinds_meeting_redrawn(snap, low, banner, SWEEPS_OF_SHRUNK if only_takes else ROLES_OF_SWEEP)
    if not kinds: return None
    nodes = [dict(node, state={k: v for k, v in node['state'].items() if k != 'offscreen'}) for node in subtree_of(low, there['ix'])]
    return {'uid': banner['uid'], 'nodes': nodes, 'kinds': kinds}


def first_landed_on(snap):
    """The node of `snap` that NVDA's Control+Home puts the caret on: the first in the document that its buffer holds something of, a text, a picture or a control with a name and no text or picture under it."""
    nodes = {node['ix']: node for node in snap['nodes']}
    def says_something(node): return node['role'] not in TEXT_NODES and (node['role'] == 'image' or bool((node.get('name') or '').strip()))
    return next((node for node in swept_nodes(snap) if says_something(node) and not any(says_something(under) for under in nodes_under(nodes, node['ix']) if under is not node)), None)


def scrolls_back_to_the_top(snap, low):
    """Whether NVDA's Control+Home takes the page read down to `low` back to the top, where `snap` was read. It brings the first element into view (`first_landed_on`; NVDA's `_set_selection` calls
    `scrollIntoView`), and one that is fixed in the window (`stays_in_the_window`) needs no scroll for that: the page stays as the walk up had it (18627). False too where a tree does not say the place."""
    first = first_landed_on(snap)
    if first is None or first.get('location') is None or (snap.get('viewport') or {}).get('clientHeight') is None: return False
    there = node_of(low, first['uid'])
    if there is not None and there.get('location') is None: return False
    return not stays_in_the_window(first, snap, low)


def unmet_from_the_top(snap, low, walked):
    """By sweep, the uids of the elements of `walked` that a walk down from the top of the page does not meet (A11-1004, 18686): the page goes back to its top (`scrolls_back_to_the_top`), `snap`, the tree there,
    has no node for them, so that only a scroll shows them (`with_what_scrolling_shows`, `with_swapped_buttons`), and no element of their kind before them needs a scroll (`needs_a_scroll`). Where a tree does
    not say a place, of the element or of one of its kind before it, the element is met."""
    if not scrolls_back_to_the_top(snap, low): return {}
    at_top = by_uid(snap)
    scrolled, unmet = set(), {}      # `scrolled`: the roles of which an element before the one at hand has had the page scroll down
    for node in swept_nodes(walked):
        role = node['role']
        if role not in WALKED_UP_ONCE: continue
        if node['uid'] in at_top:
            if node.get('location') is None or needs_a_scroll(snap, at_top[node['uid']], low): scrolled.add(role)
        elif role not in scrolled and node.get('location') is not None: unmet.setdefault(WALKED_UP_ONCE[role], []).append(node['uid'])
    return unmet


def shown_only_by_a_scroll(snap, low, walked):
    """The nodes of `walked` that a scroll shows and the page at its top does not have (`snap`, the tree there), where the graphics' walk presses Control+End with the page at its top: the walk of the frames before it began
    with Control+Home (q3/sweep.py `WORKER_ORDER`), which takes the page to its top (`scrolls_back_to_the_top`), unless it then went to a frame that needs a scroll. None where a frame does not say its place."""
    if not scrolls_back_to_the_top(snap, low): return []
    if any(node.get('location') is None or needs_a_scroll(snap, node, low) for node in swept_nodes(snap) if node['role'] == 'iframe'): return []
    at_top = by_uid(snap)
    parent = {child: node for node in walked['nodes'] for child in node.get('childrenIx', ())}
    return [node for node in walked['nodes'] if node['uid'] not in at_top and node['ix'] in parent and parent[node['ix']]['uid'] in at_top]


def shown_after_the_end(snap, walked, scroll_only):
    """The uids of those of `scroll_only` (`shown_only_by_a_scroll`) that Control+End does not meet: the ones after everything the page at its top has NVDA say. It moves to the last line of the buffer as it stands
    (cursorManager.py `script_bottomOfDocument`) and scrolls after that, so the walk back from there meets the others in their places."""
    at_top = by_uid(snap)
    last = last_that_says_something([node for node in walked['nodes'] if node['uid'] in at_top])
    return [node['uid'] for node in scroll_only if node['ix'] > last]


def holder_of_a_blank_line(walked, scroll_only):
    """The uid of the node NVDA's last line is a blank one of with the page at its top, or None. A scroll showed one of `scroll_only` (`shown_only_by_a_scroll`) and the page hid it again, and it is a link or button
    whose element is a child of the page's body (`heldByBody`, axtree.py), wherever in the body: the line is the last of what held it in the tree, the body where the tree has one (18153, whose body takes a click and is
    not entered again). Measured on NVDA 2026.3.2, with no line of its source found for it (rules.md `sweep-scroll`)."""
    held = {node['ix'] for node in scroll_only if node.get('heldByBody') and node['uid'] < frame_tree.FRAME_BASE}
    return next((node['uid'] for node in walked['nodes'] if held.intersection(node.get('childrenIx', ()))), None)


SAME_PLACE = 3      # how many pixels a fixed element's place in the window may differ between two trees: whole pixels, as the browser rounds them
