"""The A11-1158 pages: a graphic with no name, by what drew it, where it sits, and whether NVDA was last told of it alone or with its link. `python3 make_pages.py` writes still.html, soon.html, late.html,
again.html and told.html beside itself.

Each case is named by a paragraph before it ("case m1x0") and by its link's address (`/to/m1x0`), so a word NVDA says tells which case it is from. Chromium makes the image of `content: url()` anew when the
pseudo-element is restyled, and raises an event where that is in the tree; a page has no way to hear that NVDA has built its buffer, so what a page does after the load is timed, and the boxes say what arrived.
A worker that navigates a window already open rebuilds the whole buffer (NVDA+F5, `browseBufferRefreshed`) 5 to 20 s after the load, which undoes every render before it. So what is to be heard happens 25 s after
the load: after that key, and before the lists are read (from some 40 s)."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
URL = 'url("pics/a.png")'
BACKGROUND = 'background-image: url("pics/b.png"); background-size: contain;'
KINDS = ('before', 'after')
DISPLAYS = {'inline': '', 'inlineblock': 'display: inline-block;', 'block': 'display: block;', 'flex': 'display: flex;', 'absolute': 'position: absolute;'}
CONTENTS = {'image': f'content: {URL};', 'beside': f'content: "beside " {URL};', 'backed': f'content: {URL}; width: 16px; height: 16px; {BACKGROUND}',
            'background': f'content: ""; min-width: 16px; min-height: 16px; {BACKGROUND}', 'empty': f'content: {URL} / "";', 'worded': f'content: {URL} / "spoken";'}
CONTAINERS = ('words', 'label', 'title', 'none', 'button', 'outside')
SPAN = '<span class="{}"></span>'


def rule(kind, display, content): return f'{kind}-{display}-{content}'


def holding(container, case, inner, classes=''):
    """`inner` in the container: a link named by its words, by `aria-label`, by `title` alone or not at all, a button, or a plain block. `classes` puts the pseudo-element on the container itself."""
    own = f' class="{classes}"' if classes else ''
    if container == 'words': return f'<a href="/to/{case}"{own}>words {case} {inner}</a>'
    if container == 'label': return f'<a href="/to/{case}"{own} aria-label="name {case}">{inner}</a>'
    if container == 'title': return f'<a href="/to/{case}"{own} title="title {case}">{inner}</a>'
    if container == 'none': return f'<a href="/to/{case}"{own}>{inner}</a>'
    if container == 'button': return f'<button type="button"{own}>words {case} {inner}</button>'
    return f'<div{own}>words {case} {inner}</div>'


def cases():
    """[(case, container's HTML)]: every kind and display of an image in every container; every content, inline and block, in a named link and outside one; and the pseudo-element on the link itself, as page 18604 has it."""
    out = []
    for i, (kind, display) in enumerate((kind, display) for kind in KINDS for display in DISPLAYS):
        out += [(f'm{i}x{j}', holding(container, f'm{i}x{j}', SPAN.format(rule(kind, display, 'image')))) for j, container in enumerate(CONTAINERS)]
    others = [content for content in CONTENTS if content != 'image']
    for i, (content, display) in enumerate((content, display) for content in others for display in ('inline', 'block')):
        out += [(f'c{i}x{j}', holding(container, f'c{i}x{j}', SPAN.format(rule('after', display, content)))) for j, container in enumerate(('words', 'outside'))]
    for i, display in enumerate(DISPLAYS):
        out += [(f'o{i}x{j}', holding(container, f'o{i}x{j}', '', rule('after', display, 'image'))) for j, container in enumerate(('words', 'title', 'none'))]
    return out


def element_cases():
    """An `<img>` with no `alt`, one with an empty one and an `<svg>`, in a named link and outside one, each told something of itself on told.html."""
    shapes = {'img': '<img src="pics/c.png" width="16" height="16"{}>', 'blank': '<img src="pics/c.png" alt="" width="16" height="16"{}>',
              'svg': '<svg width="16" height="16"{}><rect width="16" height="16" fill="#336"/></svg>'}
    told = ('aria-busy', 'aria-haspopup', 'aria-description')
    out = []
    for i, (shape, attribute) in enumerate((shape, attribute) for shape in shapes for attribute in told):
        for j, container in enumerate(('words', 'outside')):
            case = f'e{i}x{j}'
            value = f'told {case}' if attribute == 'aria-description' else 'true'
            out.append((case, holding(container, case, shapes[shape].format(f' data-tell="{attribute}" data-value="{value}"'))))
    return out


def style():
    out = []
    for kind in KINDS:
        for display, shown in DISPLAYS.items():
            for content, drawn in CONTENTS.items():
                out.append(f'.{rule(kind, display, content)}::{kind} {{ {drawn} {shown} }}')
    every = ', '.join(f'body.restyled [class$="-{content}"]::{kind}' for content in CONTENTS for kind in KINDS)
    out.append(f'{every} {{ color: #c00; }}')
    out.append('a, button, div { position: relative; }')
    return '\n'.join(out)


RESTYLE = "document.body.classList.add('restyled');"
CHANGE = "for (const box of document.querySelectorAll('main > div > *')) box.append(' more');"
TELL = "for (const node of document.querySelectorAll('[data-tell]')) node.setAttribute(node.dataset.tell, node.dataset.value);"
# (what the page does, and how long after the load): never anything; a restyle 100 ms after, as page 18604's script does; one 25 s after; that and then, 5 s later, a change of everything that holds a case; and each element told something
PAGES = {'still': [], 'soon': [(100, RESTYLE)], 'late': [(25000, RESTYLE)], 'again': [(25000, RESTYLE), (30000, CHANGE)], 'told': [(25000, TELL)]}


def page(name, steps):
    body = '\n'.join(f'<p>case {case}</p>\n<div>{held}</div>' for case, held in (element_cases() if name == 'told' else cases()))
    listed = ',\n'.join(f'  [{after}, () => {{ {step} }}]' for after, step in steps)
    # with `#hold` in the address nothing is timed: read.py takes each step itself, between its reads
    script = (f'<script>\nconst STEPS = [\n{listed}\n];\naddEventListener("load", () => {{ if (location.hash !== "#hold") for (const [after, step] of STEPS) setTimeout(step, after); }});\n</script>\n') if steps else ''
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Alone {name}</title>\n<style>\n{style()}\n</style></head>\n<body><main>\n{body}\n</main>\n{script}</body></html>\n')


if __name__ == '__main__':
    for name, steps in PAGES.items(): (HERE / f'{name}.html').write_text(page(name, steps))
