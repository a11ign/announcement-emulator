"""The A11-1093 pages: a graphic with no name in a link, by where it sits, what the link is named by and when it arrived. `python3 make_pages.py` writes first.html, late-image.html, late-box.html, late-element.html and
focus.html, rule.html and told.html beside itself.

Each case is named by a paragraph before it ("case f0x1x2") and by its own addresses (`/to/f0x1x2`, `pics/f0x1x2.svg`), so a word NVDA says tells which case it is from. What arrives late is put in 1.5 s after
the load: the page has no way to hear that NVDA has built its buffer, so the pages are captured and the table says what arrived in time."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SHAPE = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><rect width='16' height='16' fill='%23336'/></svg>"
DATA = f'data:image/svg+xml,{SHAPE.replace("<", "%3c").replace(">", "%3e")}'
LATE_MS = 1500


def link(case, inner, text, title, classes=''):
    words = f'words {case} ' if text else ''
    said = f' title="title {case}"' if title else ''
    named = f' class="{classes}"' if classes else ''
    return f'<a href="/to/{case}"{named}{said}>{words}{inner}</a>'


# what the link is named by: (its text, its title). With neither, the link has no name.
NAMES = [(True, True), (True, False), (False, True), (False, False)]


def cases(prefix, places):
    """One paragraph and one link for each (place, naming): `places` are functions of (case, text, title)."""
    out = []
    for i, place in enumerate(places):
        for j, (text, title) in enumerate(NAMES):
            case = f'{prefix}{i}x{j}'
            out.append(f'<p>case {case}</p>\n<div>{place(case, text, title)}</div>')
    return out


# at the first render: the pseudo-element on the link itself (as a block, inline, or out of flow), or on a span in the link; its image from the style sheet or from a file
def own(kind): return lambda case, text, title: link(case, '', text, title, kind)
def spanned(kind): return lambda case, text, title: link(case, f'<span class="{kind}"></span>', text, title)


FIRST = [own('block'), own('inline'), own('absolute'), own('file'), spanned('block'), spanned('inline'), spanned('absolute'), spanned('file')]

# the image arrives in a box that was there: the pseudo-element's `content` is empty text at the load
LATE_IMAGE = [own('waiting'), spanned('waiting'), own('waiting-file'), spanned('waiting-file')]

# the box itself arrives: no pseudo-element at the load
LATE_BOX = [own('boxless'), spanned('boxless'), own('boxless-inline'), spanned('boxless-inline')]


def element(kind):
    """An `<img>` or `<svg>` put after the load into the link itself, or into a span that was in it."""
    where, what = kind
    def place(case, text, title):
        inner = f'<span data-put="{what}" data-case="{case}"></span>' if where == 'span' else ''
        put = '' if where == 'span' else f' data-put="{what}" data-case="{case}"'
        return link(case, inner, text, title).replace(f'<a href="/to/{case}"', f'<a href="/to/{case}"{put}')
    return place


LATE_ELEMENT = [element(kind) for kind in (('link', 'img'), ('span', 'img'), ('link', 'svg'), ('span', 'svg'))]

# the image is swapped for another as the link takes the focus, which the Tab walk does before the lists are asked for, or after
FOCUS = [own('swaps'), spanned('swaps')]

STYLE = f""".block::after {{ content: url("{DATA}"); display: inline-block; width: 16px; height: 16px; }}
.inline::after {{ content: url("{DATA}"); }}
.absolute {{ position: relative; padding-right: 20px; }}
.absolute::after {{ content: url("{DATA}"); position: absolute; right: 0; top: 0; width: 16px; }}
.file::after {{ content: url("pics/file.svg"); display: inline-block; width: 16px; }}
.waiting::after, .waiting-file::after {{ content: ""; display: inline-block; min-width: 16px; min-height: 16px; }}
.now .waiting::after, .waiting.now::after {{ content: url("{DATA}"); }}
.now .waiting-file::after, .waiting-file.now::after {{ content: url("pics/late.svg"); }}
.now .boxless::after, .boxless.now::after {{ content: url("{DATA}"); display: inline-block; width: 16px; }}
.now .boxless-inline::after, .boxless-inline.now::after {{ content: url("{DATA}"); }}
.swaps::after {{ content: url("{DATA}"); display: inline-block; width: 16px; }}
a.swaps:focus::after, a.swaps:hover::after, a:focus .swaps::after {{ content: url("pics/focus.svg"); }}"""

SCRIPT = f"""<script>
const PICTURE = {DATA!r};
const picture = put => {{
  if (put === 'img') {{ const image = document.createElement('img'); image.src = PICTURE; image.width = image.height = 16; return image; }}
  const drawing = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); drawing.setAttribute('width', 16); drawing.setAttribute('height', 16);
  drawing.innerHTML = '<rect width="16" height="16" fill="#336"/>'; return drawing;
}};
addEventListener('load', () => setTimeout(() => {{
  for (const box of document.querySelectorAll('.waiting, .waiting-file, .boxless, .boxless-inline')) box.classList.add('now');
  for (const holder of document.querySelectorAll('[data-put]')) holder.append(picture(holder.dataset.put));
  for (const node of document.querySelectorAll('[data-tell]')) node.setAttribute(node.dataset.tell, node.dataset.value);
}}, {LATE_MS}));
</script>"""

# the rule of a real page that draws an icon after each link that opens a new tab, and it again with one part taken out each time: the link in a sentence, named by its words and titled
ICON = {'content': f'url("{DATA}")', 'display': 'inline-block', 'flex-shrink': '0', 'height': '0.6em', 'left': '0.5em', 'margin-right': '-1em', 'position': 'relative', 'width': '0.6em'}
PARTS = [(), ('margin-right', 'left'), ('position', 'left'), ('flex-shrink',), ('height', 'width'), ('display',)]
SWAP = f'url("{DATA.replace("%23336", "%23c00")}")'


def icon_rules():
    out = []
    for i, without in enumerate(PARTS):
        body = ' '.join(f'{key}: {value};' for key, value in ICON.items() if key not in without)
        out.append(f'a.r{i} {{ padding-right: 1.5em; }}\na.r{i}::after {{ {body} }}\na.r{i}:hover::after, a.r{i}:focus::after {{ content: {SWAP}; }}')
    out.append('\n'.join(out[0].replace('r0', f'r{len(PARTS)}').splitlines()[:2]))      # the whole rule with no other image on hover or focus
    return '\n'.join(out)


def sentences():
    out = []
    for i in range(len(PARTS) + 1):
        case = f'r{i}'
        out.append(f'<p>case {case}</p>\n<p>before {case} (<a class="{case}" href="/to/{case}a" target="_blank" title="title {case}">first {case}</a> and <a class="{case}" href="/to/{case}b" target="_blank" title="title {case}">second {case}</a>) after {case}.</p>')
    return out


def rule_page():
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Graphics rule</title>\n<style>\n{icon_rules()}\n</style></head>\n<body><main>\n'
            + '\n'.join(sentences()) + '\n</main></body></html>\n')


# an image that was there is told something of itself after the load, which has Chromium raise an event on it alone; the last two tell the link, or a group round the image, instead
TOLD = [('image', 'img', 'aria-description'), ('image', 'svg', 'aria-description'), ('image', 'img', 'aria-busy'), ('image', 'img', 'aria-haspopup'), ('image', 'img', 'aria-current'), ('image', 'img', 'tabindex'),
        ('link', 'img', 'aria-description'), ('group', 'img', 'aria-description')]


def told(whom, what, attribute):
    def place(case, text, title):
        value = {'aria-description': f'told {case}', 'tabindex': '0'}.get(attribute, 'true')
        mark = f' data-tell="{attribute}" data-value="{value}"'
        image = (f'<img src="{DATA}" width="16" height="16"{mark if whom == "image" else ""}>' if what == 'img'
                 else f'<svg width="16" height="16"{mark if whom == "image" else ""}><rect width="16" height="16" fill="#336"/></svg>')
        inner = f'<span role="group"{mark}>{image}</span>' if whom == 'group' else image
        opened = f'<a href="/to/{case}"'
        return link(case, inner, text, title).replace(opened, opened + (mark if whom == 'link' else ''))
    return place


def told_page():
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Graphics told</title></head>\n<body><main>\n'
            + '\n'.join(cases('t', [told(*each) for each in TOLD])) + f'\n</main>\n{SCRIPT}\n</body></html>\n')


PAGES = {'first': ('f', FIRST), 'late-image': ('i', LATE_IMAGE), 'late-box': ('b', LATE_BOX), 'late-element': ('e', LATE_ELEMENT), 'focus': ('s', FOCUS)}


def page(name, prefix, places):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Graphics {name}</title>\n<style>\n{STYLE}\n</style></head>\n<body><main>\n'
            + '\n'.join(cases(prefix, places)) + f'\n</main>\n{SCRIPT}\n</body></html>\n')


if __name__ == '__main__':
    for name, what in PAGES.items(): (HERE / f'{name}.html').write_text(page(name, *what))
    (HERE / 'rule.html').write_text(rule_page())
    (HERE / 'told.html').write_text(told_page())
