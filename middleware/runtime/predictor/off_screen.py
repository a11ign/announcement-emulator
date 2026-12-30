"""The predictor (predictor.py): `off screen`, the whole rule (A11-1048, A11-1058; docs/rules.md `off-screen`).

*When* NVDA reads it: a Tab stop's words are NVDA+Tab's, so the state is the one the browser has when NVDA+Tab is pressed, after it has scrolled to the element and the page's handlers have run. No other reason
says it (NVDA `source/controlTypes/processAndLabelStates.py:62`; `source/IAccessibleHandler/__init__.py:227` takes it from MSAA's STATE_SYSTEM_OFFSCREEN). The page takes a **reading** of that moment
(page_script.py `LISTENER`): the boxes and scroll offsets, once neither the scroll nor the element's box has changed for 100 ms, or as the test presses its next key. The page reports; this module decides.

*What* Chromium calls off screen: `ax_platform_node_win.cc:8134` sets that state from `BrowserAccessibility::IsOffscreen` (`browser_accessibility.cc:936`), which is `AXTree::RelativeToTreeBounds` with clipping
(`ax_tree.cc:995-1143`, the same in 159 and 160). `box_off_screen` is that function, over the boxes of a reading or of one DOMSnapshot (`page_dom.Dom`).

With no reading (an old recording, a stop whose focus moved on) the walk's answer in one tree stands (`off_in_tree`).
"""
from .trees import node_of, trees_around


# ------------------------------------------------------------------------------------------------ what: the walk

UNCLIPPING_DISPLAYS = ('inline', 'contents', 'table-row', 'table-row-group', 'table-header-group', 'table-footer-group')      # `overflow` does not apply to such a box
PSEUDO_ELEMENTS = ('::before', '::after')
SVG_SHAPES = ('circle', 'defs', 'ellipse', 'g', 'line', 'path', 'polygon', 'polyline', 'rect', 'symbol', 'use')      # an <svg> draws with these, and Chromium's tree does not hold them: not children of it


def is_offscreen(bounds, viewport, pinned=False):
    """Whether a box (DOMSnapshot's, in page coordinates) lies wholly outside the viewport the page is scrolled to: what is asked of a node the focus cannot reach (`page_dom.Dom.is_offscreen`).
    Above and left of the viewport is judged by the page's start: a box there is off the screen. A `pinned` box, which no scroll moves (`Dom.is_pinned`), is judged by the window the page is scrolled to on all four sides (A11-902)."""
    if not (bounds and viewport): return False
    page_x, page_y = viewport.get('pageX', 0), viewport.get('pageY', 0)
    left, top = (page_x, page_y) if pinned else (0, 0)
    return bounds[1] + bounds[3] < top or bounds[1] > page_y + viewport.get('clientHeight', 1e9) or bounds[0] + bounds[2] < left or bounds[0] > page_x + viewport.get('clientWidth', 1e9)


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


def clips(element):
    """Whether an element's box cuts off what it holds: its `overflow` is not visible, and `overflow` applies to it (it does to an <svg>, which is replaced, though its box be an inline one)."""
    style = element.get('style', {})
    applies = element.get('tag') == 'svg' or style.get('display') not in UNCLIPPING_DISPLAYS
    return applies and any(overflows(style))


def overflows(style):
    """For `overflow-x` and `overflow-y`, whether the value cuts off what overflows that way."""
    return [style.get(axis) not in (None, 'visible') for axis in ('overflow-x', 'overflow-y')]


# What Chromium's accessibility tree holds (`AXNodeObject::ShouldIncludeBasedOnSemantics` and `ComputeIsIgnored`, ax_node_object.cc, 160): a box is measured from the nearest box above it that the tree does not
# ignore (`AXObject::GetRelativeBounds`, `ParentObjectUnignored`), so an ignored box neither places nor clips what it holds.
INCLUDED_TAGS = frozenset((      # the elements whose own role, or tag, keeps them in the tree
    'abbr', 'acronym', 'article', 'aside', 'audio', 'blockquote', 'button', 'caption', 'code', 'dd', 'del', 'details', 'dfn', 'dialog', 'dir', 'dl', 'dt', 'em', 'embed', 'fieldset', 'figcaption', 'figure',
    'footer', 'form', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'header', 'hgroup', 'hr', 'iframe', 'input', 'ins', 'label', 'legend', 'li', 'main', 'mark', 'math', 'menu', 'meter', 'nav', 'object', 'ol', 'optgroup',
    'option', 'output', 'progress', 'ruby', 's', 'search', 'section', 'select', 'strong', 'sub', 'sup', 'table', 'tbody', 'td', 'textarea', 'tfoot', 'th', 'thead', 'time', 'tr', 'ul', 'video'))
INCLUDED_ATTRIBUTES = ('tabindex', 'onclick', 'onmousedown', 'onmouseup')
BLOCK_FLOWS = ('block', 'inline-block', 'list-item', 'flow-root', 'table-cell', 'table-caption')      # the values of `display` that make a LayoutBlockFlow
ATOMIC_INLINES = ('inline-block', 'inline-flex', 'inline-grid', 'inline-table')
SCROLLS = ('hidden', 'auto', 'scroll', 'overlay')      # `clip` cuts off and does not make a scroll container


def is_ignored(element, holds_only_inline, held_beside):
    """Whether Chromium's accessibility tree ignores an element with a box (of `page_dom.Dom`). `holds_only_inline`: a function that says whether what it holds is laid out inline, asked only where nothing else
    decides. `held_beside`: a function that says how many elements its parent holds, itself among them, asked only of an inline-block."""
    tag, attrs, style = element.get('tag'), element.get('attrs', {}), element.get('style', {})
    role = (attrs.get('role') or '').strip().lower()
    aria = any(name.startswith('aria-') for name in attrs)
    if role in ('none', 'presentation') and not (aria or 'tabindex' in attrs): return True
    # an attribute with an empty value is None in a snapshot's elements: whether it is there is asked of the name
    if role or aria or tag in INCLUDED_TAGS or attrs.get('title') or any(name in attrs for name in INCLUDED_ATTRIBUTES): return False
    if tag == 'a' and ('href' in attrs or attrs.get('name')): return False
    if tag == 'img': return 'alt' in attrs and not (attrs['alt'] or '').strip()
    if 'contenteditable' in attrs and (attrs['contenteditable'] or '').lower() in ('', 'true', 'plaintext-only'): return False
    if 'id' in attrs: return False      # a target a link may go to, `id=""` too (`IsPotentialInPageLinkTarget`)
    display = style.get('display')
    if display in ATOMIC_INLINES and held_beside() > 1: return False
    if tag == 'span': return True      # whatever its style
    if style.get('position') not in (None, 'static') or any(style.get(axis) in SCROLLS for axis in ('overflow-x', 'overflow-y')): return False
    return not (display in BLOCK_FLOWS and holds_only_inline())


def box_off_screen(dom, backend, viewport, scrolled=False):
    """Whether Chromium calls the element `backend` of `dom` off screen, with the page scrolled as `viewport` says.

    * A box with an empty side is where its children are (`ax_tree.cc:1006-1022`): where they give it both sides, it is on the screen.
    * Each box it is measured from (`Dom.offset_container`) that clips what it holds cuts the box down to what they share; where they share nothing, the box is put as a strip of 1 pixel at the edge it is past,
      and is off screen if that leaves it any size (`ax_tree.cc:1058-1100`). The window is the last of those boxes.
    * A box that still has neither width nor height is off screen (`ax_tree.cc:1110-1138`).
    * A frame's document is one such window, and the box is then put where the frame element is and clipped by what that is in (`browser_accessibility.cc:869-903`, 160: `871-905`).

    `scrolled`: the boxes are of the moment NVDA asks (a reading), so the window is the one the page is scrolled to, on all four sides. A tree may have been read before the browser scrolled to the element
    (Blink `Element::UpdateSelectionOnFocus`, element.cc), so there what is above or left of the window, and is not pinned to it, counts as inside."""
    if not viewport: return False
    box = dom.screen_box(backend, True)      # Blink's box of an inline element holds those of what is in it (`Dom.screen_box`)
    if not box: return False
    window, frame = window_of(dom, backend, viewport, scrolled)
    assume_a_bar = 'windowWidth' not in viewport      # a tree's viewport is without its scroll bar, and Chromium's root box holds it (`strip`)
    # A side is empty as Chromium's tree has it, before the transforms: what a transform scales to nothing is not looked for among the children.
    empty = not sized(box) and any(side <= 0 and not flat for side, flat in zip(box[2:], flat_at(dom, backend)))
    if clipped_unscaled(dom, backend): return True
    if empty and frame is None and writes_its_value(dom.get(backend)): return False      # the text is a child with both sides
    held = clipped_children(dom, backend, window, frame is None and assume_a_bar) if empty else []
    both_sides = [each for each in held if sized(each)]
    if both_sides:
        if frame is None: return False      # where the children give it both sides it is returned before anything is asked of it (`ax_tree.cc:1018-1021`)
        box = united(both_sides)      # in a frame, the box its children give is still composed out of it
    elif held:
        box = placed_twice(dom, backend, held[-1], viewport, frame)
    offscreen = False
    at = backend
    while True:
        ends, off = clipped_up(dom, at, box, window, frame is None and assume_a_bar, document_scroll(viewport, frame))
        offscreen = offscreen or off
        if ends[2] <= 0 and ends[3] <= 0: return True
        if frame is None: return offscreen
        # out of the frame's document: the box is where the frame element is, and is clipped by what that is in
        owner, scroll_x, scroll_y = frame
        holder = dom.get(owner).get('bounds')
        if not holder: return offscreen
        ends, at = (holder[0] + ends[0] - scroll_x, holder[1] + ends[1] - scroll_y, ends[2], ends[3]), owner
        box, (window, frame) = ends, window_of(dom, owner, viewport, scrolled)


def clipped_unscaled(dom, backend):
    """Whether, inside a box scaled to nothing, a box it is measured from clips it off screen as they are laid out. Chromium clips a box before it maps it by a matrix (`ax_tree.cc:1027-1103`), so what stands outside a
    box inside one scaled to nothing is off screen though every box drawn is a point. The page's reading says the laid-out boxes (`unscaled`, page_script.py `readUnscaled`); a tree has none."""
    box = dom.get(backend).get('unscaled')
    if box is None or not sized(box): return False      # with an empty side the box of what it holds is asked first (`ax_tree.cc:1006-1022`)
    number, offscreen = dom.offset_container(backend), False
    while number is not None and 'unscaled' in dom.get(number):
        element, outer = dom.get(number), dom.offset_container(number)
        if dom.clips_contents(number):
            origin = dom.get(outer).get('unscaled', (0, 0)) if outer is not None else (0, 0)
            box, off = clipped_once(box, element['unscaled'], origin, (False, False), False)
            offscreen = offscreen or off
        number = outer
    return offscreen


def writes_its_value(element):
    """Whether the element is an `input` button with words on it: Chromium writes them as a text inside it, which its tree holds as a child and the page's reading cannot measure. `submit` and `reset` have words of
    their own where the page gives none."""
    attrs = element.get('attrs', {})
    kind = (attrs.get('type') or '').lower()
    if element.get('tag') != 'input' or kind not in ('button', 'submit', 'reset') or element.get('style', {}).get('font-size') == '0px': return False      # words of no size give the box none
    return bool(attrs['value']) if 'value' in attrs else kind != 'button'


def clipped_children(dom, backend, window, assume_a_bar):
    """The box each of the element's children leaves after clipping, in their order (`ax_tree.cc:1006-1022`)."""
    return [clipped_up(dom, child, dom.get(child)['bounds'], window, assume_a_bar)[0] for child in held_children(dom, backend)]


def placed_twice(dom, backend, child_box, viewport, frame):
    """Where the walk starts from when the element's box has an empty side and so has every child's. `gfx::RectF::Union` (rect_f.cc:135-139) gives an empty box the other one, empty or not: the last child's box is left
    in the element's place, as the window shows it, and is then taken for a box as the element's own is, measured from what that one is measured from (`ax_tree.cc:1006-1045`). So the offsets count twice."""
    scroll_x, scroll_y = document_scroll(viewport, frame)
    number = dom.offset_container(backend)
    origin = (0, 0) if number is None else dom.get(number)['bounds']
    return (origin[0] + child_box[0] - scroll_x, origin[1] + child_box[1] - scroll_y, child_box[2], child_box[3])


def document_scroll(viewport, frame):
    """How far the document the element is in is scrolled: the page's (`viewport`), or the frame's (`page_dom.Dom`'s `frame`)."""
    return (viewport.get('pageX', 0), viewport.get('pageY', 0)) if frame is None else (frame[1], frame[2])


def held_children(dom, backend):
    """The elements and texts with a box that Chromium's tree holds as the element's children: a wrapper with no box, or an inline one of no size (`display: contents`, `<picture>`), is passed
    through, and what the tree leaves out (hidden, `aria-hidden`, an <svg>'s shapes) is not counted. A pseudo-element is held though it is hidden (`AXObject::ComputeIsIgnoredButIncludedInTree`)."""
    for child in dom.get(backend).get('children', ()):
        element = dom.get(child)
        style, box = element.get('style', {}), element.get('bounds')
        hidden = style.get('visibility') in ('hidden', 'collapse') and element.get('tag') not in PSEUDO_ELEMENTS
        if element.get('tag') in SVG_SHAPES or hidden or element.get('attrs', {}).get('aria-hidden') == 'true': continue
        if not box or (style.get('display') == 'inline' and box[2] <= 0 and box[3] <= 0): yield from held_children(dom, child)
        if box: yield child


def window_of(dom, backend, viewport, scrolled):
    """(the box (left, top, width, height) of the document the element is in, as far as `box_off_screen` counts it, and the frame it is in (`page_dom.Dom`'s `frame`) or None)."""
    frame = dom.get(backend).get('frame')
    if frame is None:
        page_x, page_y = viewport.get('pageX', 0), viewport.get('pageY', 0)
        left, top = (page_x, page_y) if scrolled or dom.is_pinned(backend) else (0, 0)
        width, height = viewport.get('windowWidth', viewport.get('clientWidth', 1e9)), viewport.get('windowHeight', viewport.get('clientHeight', 1e9))
        return (left, top, page_x + width - left, page_y + height - top), None
    owner, scroll_x, scroll_y = frame
    holder = dom.get(owner).get('bounds') or (0, 0, 0, 0)
    left, top = (scroll_x, scroll_y) if scrolled else (0, 0)
    return (left, top, scroll_x + holder[2] - left, scroll_y + holder[3] - top), frame


def united(boxes):
    left, top = min(box[0] for box in boxes), min(box[1] for box in boxes)
    return (left, top, max(box[0] + box[2] for box in boxes) - left, max(box[1] + box[3] for box in boxes) - top)


def sized(box): return box[2] > 0 and box[3] > 0


def clipped_up(dom, backend, box, window, assume_a_bar, scroll=(0, 0)):
    """The box (left, top, width, height) after each box it is measured from has clipped it, and whether that made it off screen (`ax_tree.cc:1029-1103`). `assume_a_bar`: `window` is the browser's window as a tree has it, without the scroll bar. `scroll`: how far the document is scrolled (`mapped_scroll`)."""
    offscreen = False
    number = dom.offset_container(backend)
    at = backend
    while True:
        if number is None:
            box = mapped_scroll(dom, at, box, scroll)
            holder, outer, clipping = window, None, True
        else:
            element, outer = dom.get(number), dom.offset_container(number)
            holder, clipping = element['bounds'], dom.clips_contents(number)
        if clipping:
            # Chromium compares the place as measured from what the clipping box is measured from, against that box's size. Where that is the document, the place is the page's, which no scroll moves.
            origin = dom.get(outer)['bounds'] if outer is not None else window if number is None else (0, 0)
            flat = (False, False) if number is None else flat_at(dom, number)
            box, off = clipped_once(box, holder, origin, flat, number is None and assume_a_bar)
            offscreen = offscreen or off
        if number is None: return box, offscreen
        at, number = number, outer


def clipped_once(box, holder, origin, flat, assume_a_bar):
    """The box after `holder` has clipped it, and whether that made it off screen. Each box a box is measured from maps it by its transform after it has clipped it (`ax_tree.cc:1027-1028`): on an axis that a
    transform scales to nothing (`flat`), the clip is of the unscaled boxes and cuts nothing there."""
    given, against = on_the_line(box, box, flat), on_the_line(holder, box, flat)
    clipped, off = shared_area(given, against), False
    if not clipped:
        clipped = stripped(given, origin, against, assume_a_bar)
        off = sized(clipped)
    return tuple(box[axis] if flat[axis % 2] else clipped[axis] for axis in range(4)), off


def mapped_scroll(dom, backend, box, scroll):
    """`box` of an element measured from the document, as Chromium has it where the element is turned, scaled or skewed: the document's scroll offset is added to its local box before the matrix maps it, and taken off again
    after (`AXObject::GetRelativeBounds`, ax_object.cc:8103-8120; `ax_tree.cc:1027-1045`). So it lands the mapped offset less the offset away from where it is drawn."""
    mapped_x, mapped_y = scroll
    while backend is not None:
        element = dom.get(backend)
        a, b, c, d = linear_part(element.get('style', {})) if takes_transforms(element) else (1, 0, 0, 1)
        mapped_x, mapped_y = a * mapped_x + c * mapped_y, b * mapped_x + d * mapped_y
        backend = element.get('up')
    return (box[0] + mapped_x - scroll[0], box[1] + mapped_y - scroll[1], box[2], box[3])


def takes_transforms(element):
    """Whether `transform` applies to the element's box: it does not to an inline box that is not replaced, nor where there is no box, though the computed style still says the matrix."""
    from page_dom import is_inline_box      # which imports this module
    return not is_inline_box(element) and element.get('style', {}).get('display') != 'contents'


def linear_part(style):
    """(a, b, c, d) of `transform`'s matrix: all of it but the translation."""
    name, _, inside = (style.get('transform') or 'none').partition('(')
    if not inside: return 1, 0, 0, 1
    matrix = [float(each) for each in inside.rstrip(')').split(',')]
    return tuple(matrix[:4]) if name == 'matrix' else (matrix[0], matrix[1], matrix[4], matrix[5])


def flat_at(dom, backend):
    """Whether the element, or one above it, is scaled to no width, and to no height."""
    flat = (False, False)
    while backend is not None:
        element = dom.get(backend)
        flat = tuple(was or is_flat for was, is_flat in zip(flat, flat_axes(element.get('style', {}))))
        backend = element.get('up')
    return flat


def on_the_line(box, at, flat):
    """`box` given a side of 1 pixel at `at`'s place on each flat axis, so that a clip by `at` cuts nothing there."""
    x, y, width, height = box
    if flat[0]: x, width = at[0], 1
    if flat[1]: y, height = at[1], 1
    return x, y, width, height


def flat_axes(style):
    """Whether `scale` or `transform` leaves an element no width, and no height."""
    flat = [False, False]
    scale = (style.get('scale') or 'none').split()
    if scale and scale[0] != 'none':
        factors = [float(each.rstrip('%')) for each in scale[:2]]
        flat = [factors[0] == 0, factors[-1] == 0]
    name, _, inside = (style.get('transform') or 'none').partition('(')
    if inside:
        matrix = [float(each) for each in inside.rstrip(')').split(',')]
        columns = (matrix[:2], matrix[2:4]) if name == 'matrix' else (matrix[:3], matrix[4:7])
        flat = [was or not any(column) for was, column in zip(flat, columns)]
    return flat


def stripped(box, origin, holder, assume_a_bar):
    x, width = strip(box[0], box[2], origin[0], holder[0], holder[2], assume_a_bar)
    y, height = strip(box[1], box[3], origin[1], holder[1], holder[3], assume_a_bar)
    return x, y, width, height


def strip(at, size, origin, holder_at, holder_size, assume_a_bar):
    """One axis of a box that shares nothing with a box that clips it: a strip of 1 pixel at the edge it is past, else as it was. Chromium's root box holds the window's scroll bar, so a side of no size at the edge of
    what the page is laid out in is short of the root box's edge, and is given none. A reading says the window's size with the bar (`windowWidth`); a snapshot does not, and there the bar is assumed (18608)."""
    if at - origin >= holder_size and not (assume_a_bar and size <= 0 and at - origin == holder_size): return holder_at + holder_size - 1, 1
    if at - origin + size <= 0: return holder_at, 1
    return at, size


def shared_area(box, other):
    """The box two boxes share, or None where either is empty or they only touch (`gfx::RectF::Intersect`)."""
    left, top = max(box[0], other[0]), max(box[1], other[1])
    width, height = min(box[0] + box[2], other[0] + other[2]) - left, min(box[1] + box[3], other[1] + other[3]) - top
    return (left, top, width, height) if sized(box) and sized(other) and width > 0 and height > 0 else None


# ------------------------------------------------------------------------------------------------ when: NVDA+Tab

SCROLL_SETTLED_MS = 100      # a tree read within this time of a move shows the page before the browser has scrolled to the element: round 3's healthcare.gov trees began 11 to 17 ms after a focus and still had the node off the screen that the next, 76 ms after, has on it


def off_screen_at_stop(trees, node, event, window=None):
    """Whether NVDA says `off screen` of the stop `node`, moved to by `event`: the one question the predictor asks of this rule about a stop. The reading the page took for NVDA+Tab answers
    (`event['reading']`), and where there is none, one tree (`off_in_tree`). A node NVDA's Tab focused and the browser did not is read by the page only where no scroll can bring it in (`tabs.seen_as_next`: it, or the outermost
    box that scrolls it, stands outside the window). Any other (`unreached`) is on the screen: NVDA's focus of it (`browseMode.py:2121`) scrolls to it and draws its focus style, and no tree of the test's browser shows either.
    `window`: the reading of the page's stop before, which a frame's document is judged by (`frame_document_off`)."""
    return answer_at_stop(trees, node, event, window)[0]


def answer_at_stop(trees, node, event, window=None):
    """(`off_screen_at_stop`, what answered it: `reading`, `tree`, or `none` where neither was asked or there was no tree)."""
    if event.get('unreached'): return False, 'none'
    answer = off_in_reading(trees, node, event)
    if answer is not None: return answer, 'reading'
    return off_in_tree(trees, node, event, window), 'tree' if tree_after(trees, event['t']) else 'none'


def off_in_reading(trees, node, event):
    """The walk's answer over the reading, or None where it cannot give one.

    A frame of another site cannot read out of itself (`frame` `other`): the walk goes from the element's box in the frame's document on to the frame element's box in a tree
    (`browser_accessibility.cc:869-903/871-905`). The tree is the one that shows the page after the move (`tree_after`). The boxes above the frame element are not in the reading, so a frame element that tree has off the screen stays off."""
    reading = event.get('reading')
    if not reading or not reading.get('elements'): return None
    from page_dom import Dom      # which imports this module
    viewport = reading['viewport']
    if reading.get('cut') and reading['elements'][0].get('style', {}).get('display') == 'inline': return None      # its box holds all that is in it, and not all was read: a tree has it
    if reading.get('frame') != 'other': return box_off_screen(Dom.of_reading(reading['elements']), 0, viewport, True)
    snap = tree_after(trees, event['t'])
    frame = None if snap is None else frame_holding(snap, node['uid'])
    if frame is None or not frame.get('location') or not snap.get('viewport'): return None
    place, owner = frame['location'], len(reading['elements'])
    inside = (owner, viewport['pageX'], viewport['pageY'])
    elements = [{**element, 'frame': inside} for element in reading['elements']] + [{'tag': 'iframe', 'box': [place['left'], place['top'], place['width'], place['height']]}]
    return is_off(frame) or box_off_screen(Dom.of_reading(elements), 0, snap['viewport'])


def off_in_tree(trees, node, event, window=None):
    """The walk's answer in one tree (`tree_after`), which is all there is to say of a move with no reading. A tree's `offscreen` is `box_off_screen` of its boxes (axtree.py). A frame's document is judged apart (`frame_document_off`)."""
    snap = tree_after(trees, event['t'])
    if snap is None: return False
    now = node_of(snap, node['uid']) or node
    if now.get('role') == 'rootWebArea' and frame_holding(snap, node['uid']) is not None: return frame_document_off(trees, node, event, window)
    return is_off(now)


def frame_document_off(trees, node, event, window=None):
    """Whether a frame's document that takes the focus is off the screen. The browser scrolls to nothing as it gives a frame the focus (`FocusController::AdvanceFocusInDocumentOrder`, focus_controller.cc:2269-2299, 160: it
    clears the focused element and focuses the frame, with no `Element::Focus`), so the tree in force at the key shows the window NVDA asks in, and a later one can show what the next key scrolled to.
    So the document is off where a frame element above it is off (`browser_accessibility.cc:869-903/871-905`), and where the outermost one, whose box is the page's, is outside the window on any side: nothing is about to scroll to it.
    The document's own state is not asked: its walk takes the frame's scroll off the document's own box, which Chromium does not.
    That tree can be older than the scroll to the stop before. The reading of that stop (`window`) says where the page came to rest, so where it is the newer of the two the frame is judged by its window. What the tree
    calls off for standing outside its own window is then asked again, and what it calls off inside it (cut off by a box) stays off. No scroll moves a `pinned` frame, so the tree answers for it."""
    snap = trees_around(trees, event['t'], SCROLL_SETTLED_MS)[0]
    if snap is None or node_of(snap, node['uid']) is None: snap = tree_after(trees, event['t'])
    uid, offscreen, outermost = node['uid'], False, None
    while (frame := frame_holding(snap, uid)) is not None:
        offscreen, uid, outermost = offscreen or is_off(frame), frame['uid'], frame
    if window is None or window['t'] <= snap['t'] or outermost.get('pinned') or not outermost.get('location'): return offscreen or outside_window(outermost, snap.get('viewport'))
    return offscreen and not outside_window(outermost, snap.get('viewport')) or outside_window(outermost, window['viewport'])


def window_read(event):
    """The reading of the stop `event`, where it says where the page's own window stands: one made in a frame of another site says the frame's."""
    reading = (event or {}).get('reading')
    return reading if reading and reading.get('viewport') and reading.get('frame') != 'other' else None


def outside_window(node, viewport):
    """Whether a node of a tree stands wholly outside the window the page is scrolled to."""
    place = (node or {}).get('location')
    return bool(place) and is_offscreen([place['left'], place['top'], place['width'], place['height']], viewport, pinned=True)


def tree_after(trees, t):
    """The tree that shows the page after the browser scrolled to the element focused at `t` (`trees_around`: read `SCROLL_SETTLED_MS` after, the page at one place), else the newest; None where there is no tree."""
    return trees_around(trees, t, SCROLL_SETTLED_MS)[1] or (trees[-1] if trees else None)


def frame_holding(snap, uid):
    """The nearest frame element of the tree above the node `uid`, or None."""
    holder = {child: n for n in snap['nodes'] for child in n.get('childrenIx', ())}
    node = node_of(snap, uid)
    while node is not None:
        node = holder.get(node['ix'])
        if node is not None and node['role'] == 'iframe': return node
    return None


def is_off(node): return node is not None and bool(node.get('state', {}).get('offscreen'))


def waits_for_scroll(trees, node, event):
    """Whether a focus move with no reading waits for a tree that shows the page after the browser has scrolled to the element (`SCROLL_SETTLED_MS`): the element was off the screen in the tree in force when it took the focus, and no tree has been read
    since that long after. An element on the screen has nothing to wait for, and neither has one whose DOM node the event does not name (a recording of the extension): a later tree that no longer has it could not be asked
    for it by name, so it is told from the trees there are. An element that arrives with the focus is in no tree before the move: it waits where the page's `focusin` says it was not shown as it took the focus (`shown` False, and no
    other value).

    Stands for the order of `element.cc:9048/9232` and NVDA+Tab (`source/globalCommands.py:2966`): NVDA is told the state after the scroll on focus."""
    if event.get('backendNodeId') is None: return False
    before, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    if before is None or after is not None: return False
    was = node_of(before, node['uid'])
    return event.get('shown') is False if was is None else out_of_view(was)


def out_of_view(node):
    """Whether a node is off the screen, or clipped away by a box it is in: one the browser scrolls to when it takes the focus.

    The two halves of `ax_tree.cc:995-1143` a tree holds: `offscreen`, and the box that cut the element off (`ax_tree.cc:1058-1100`)."""
    return bool(node.get('state', {}).get('offscreen') or node.get('clippedBy') is not None)


def focus_geometry(trees, node, event, stays):
    """Where the answer `stays` came from, and what the two trees round the move hold of where `node` is: a diagnostic of agreement mode, for the table of units (A11-645). NVDA is told nothing of it. `after` is None
    where no tree had been read `SCROLL_SETTLED_MS` after the move when it was told. `reading` is how the page's reading ended, how long after the focus, and what it cost, or None;
    `answeredBy` is what `off_screen_at_stop` answered from (`answer_at_stop`), which is not the reading where the reading could not say (`off_in_reading`)."""
    before, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    reading = event.get('reading')
    answered = answer_at_stop(trees, node, event)[1]
    ended = None if not reading else {key: reading[key] for key in ('ended', 'waitedMs', 'costMs', 'waitedFor') if key in reading}
    return {'before': geometry_in(before, node['uid']), 'after': geometry_in(after, node['uid']), 'staysOffScreen': stays, 'reading': ended, 'answeredBy': answered}


def geometry_in(snap, uid):
    """The box of node `uid` in one tree, with the viewport the tree was converted with; None where there is no tree, or the node is not in it."""
    node = None if snap is None else node_of(snap, uid)
    if node is None: return None
    viewport = snap.get('viewport')      # a tree recorded before A11-645 has none
    return {'location': node.get('location'), 'offscreen': bool(node.get('state', {}).get('offscreen')), 'clippedBy': node.get('clippedBy'), 'clippedShut': node.get('clippedShut'),
            'viewport': {key: viewport.get(key) for key in ('pageX', 'pageY', 'clientWidth', 'clientHeight')} if viewport else None, 'treeAt': snap['t']}
