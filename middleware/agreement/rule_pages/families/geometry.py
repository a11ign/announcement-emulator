"""Geometry: an element of each size, in a box of each `overflow`, inside it, across its right edge or wholly outside it, that can take the focus or not (A11-1298).

Across the edge means its middle is on the box's right edge. An element 0 or 1 px wide cannot lie across it, so it starts on the box's last inner pixel. What can take the focus is a `button`, what cannot is an image
with an `alt`: NVDA lists both, so a case that is left out shows in a list too. Each is named by an attribute, so that no text of its own spills over a box of 0 px. The boxes draw no scrollbar, so that the
clipping edge is at `BOX` px for every `overflow` in every browser."""

PROPERTIES = {'width': (0, 1, 100), 'height': (0, 1, 100), 'overflow': ('hidden', 'visible', 'scroll'), 'position': ('inside', 'edge', 'outside'), 'focusable': (True, False)}
BOX, TOP, INSIDE_LEFT, OUTSIDE_LEFT = 200, 50, 50, 250
PIXEL = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAF0lEQVR4nGNQSKwgCTGMahjVMHw1AAAZ0YQBbuQ3bwAAAABJRU5ErkJggg=='
CSS = f"""[data-box] {{ position: relative; width: {BOX}px; height: {BOX}px; scrollbar-width: none; }}
[data-subject] {{ position: absolute; top: {TOP}px; box-sizing: border-box; min-width: 0; min-height: 0; margin: 0; padding: 0; border: 0; appearance: none; }}"""


def page_of(case): return f"w{case['width']}-h{case['height']}"


def words(case):
    return [f"w{case['width']}", f"h{case['height']}", case['overflow'], case['position'], 'focus' if case['focusable'] else 'nofocus']


def left_of(case):
    if case['position'] == 'inside': return INSIDE_LEFT
    if case['position'] == 'outside': return OUTSIDE_LEFT
    return BOX - case['width'] // 2 if case['width'] > 1 else BOX - 1


def markup(case, name):
    style = f"left: {left_of(case)}px; width: {case['width']}px; height: {case['height']}px"
    element = (f'<button data-subject type="button" aria-label="{name}" style="{style}"></button>' if case['focusable']
               else f'<img data-subject src="{PIXEL}" alt="{name}" style="{style}">')
    return f'<div data-box style="overflow: {case["overflow"]}">{element}</div>'


def keys(case): return ['list:links', 'list:graphics', 'list:formFields', 'walk:tab']


MEASURE = """element => {
  const box = element.closest('[data-box]'), own = element.getBoundingClientRect(), of = box.getBoundingClientRect();
  element.focus({ preventScroll: true });
  const focused = document.activeElement === element;
  element.blur();
  return { tag: element.localName, name: element.getAttribute('aria-label') ?? element.getAttribute('alt'), tabStop: element.tabIndex >= 0, visibility: getComputedStyle(element).visibility,
           rects: element.getClientRects().length, width: own.width, height: own.height, left: own.left - of.left, top: own.top - of.top,
           placedInItsBox: element.offsetParent === box, boxWidth: box.clientWidth, boxHeight: box.clientHeight, overflow: getComputedStyle(box).overflow,
           focused, inWindow: Math.max(own.right, of.right) <= innerWidth && Math.max(own.bottom, of.bottom) <= innerHeight };
}"""


def laid_out(case, measured):
    """None where the browser shows the case as meant, else what differs."""
    meant = {'tag': 'button' if case['focusable'] else 'img', 'name': measured['name'] if (measured['name'] or '').endswith(' '.join(words(case))) else f"one ending in {' '.join(words(case))}",
             'tabStop': case['focusable'], 'visibility': 'visible', 'rects': 1, 'width': case['width'], 'height': case['height'], 'left': left_of(case), 'top': TOP, 'placedInItsBox': True, 'boxWidth': BOX, 'boxHeight': BOX,
             'overflow': case['overflow'], 'focused': case['focusable'], 'inWindow': True}
    wrong = [f'{what} is {measured[what]}, meant {value}' for what, value in meant.items() if measured[what] != value]
    return '; '.join(wrong) or None
