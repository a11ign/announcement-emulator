"""The A11-1083 pages: every kind of graphic with no name, in every place it can sit. `python3 make_pages.py` writes img.html, svg.html, pseudo.html, canvas.html, role.html and focus.html beside itself.

Each case is named by a paragraph before it ("case i3x2") and by its own addresses (`/to/i3x2`, `pics/i3x2.png`), so a word NVDA says tells which case it is from."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
PIXEL = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAF0lEQVR4nGNQSKwgCTGMahjVMHw1AAAZ0YQBbuQ3bwAAAABJRU5ErkJggg=='
SHAPE = '<rect width="16" height="16" fill="#336"/>'


def img(src='pics/{c}.png', extra=''): return lambda c: f'<img src="{src.format(c=c)}" width="16" height="16"{extra.format(c=c)}>'
def svg(extra='', inside=''): return lambda c: f'<svg width="16" height="16"{extra}>{inside.format(c=c)}{SHAPE}</svg>'
def canvas(extra=''): return lambda c: f'<canvas width="16" height="16"{extra.format(c=c)}></canvas>'
def pseudo(kind): return lambda c: f'<span class="{kind}"></span>'


IMG = [img(), img('pics/{c}q.png?v=2'), img(PIXEL), img(extra=' alt=""'), img(extra=' alt=" "'), img(extra=' title="title {c}"'), img(extra=' aria-label="label {c}"')]
SVG = [svg(), svg(inside='<title>drawing {c}</title>'), svg(' aria-label="label {c}"'), svg(' role="img"'), lambda c: svg()(c) + svg()(c)]
CANVAS = [canvas(), canvas(' aria-label="label {c}"')]
BOX = ' role="img" style="display:inline-block;width:16px;height:16px;background:#336"'
ROLE = [lambda c: f'<span{BOX}></span>', lambda c: f'<canvas width="16" height="16"{BOX}></canvas>', lambda c: '<span role="link"><span class="after"></span></span>']
PSEUDO = [pseudo(k) for k in ('before', 'after', 'block', 'absolute', 'named')]

PLACES = [
    lambda c, g: f'<a href="/to/{c}">{g} words {c}</a>',
    lambda c, g: f'<a href="/to/{c}">{g}</a>',
    lambda c, g: f'<a href="/to/{c}" aria-label="name {c}">{g}</a>',
    lambda c, g: f'<a href="/to/{c}" title="title {c}">{g}</a>',
    lambda c, g: f'<a>{g}</a>',
    lambda c, g: f'<button type="button">{g}</button>',
    lambda c, g: f'<div onclick="void 0">{g}</div>',
    lambda c, g: f'<span tabindex="0">{g}</span>',
    lambda c, g: f'<a href="/to/{c}"><h2>{g}</h2></a>',
    lambda c, g: f'<div>{g}</div>',
]

STYLE = f""".before::before {{ content: url("{PIXEL}"); }}
.after::after {{ content: url("pics/after.png"); }}
.block::before {{ content: url("{PIXEL}"); display: inline-block; }}
.absolute {{ position: relative; display: inline-block; width: 16px; height: 16px; }}
.absolute::after {{ content: url("pics/absolute.png"); position: absolute; left: 0; top: 0; }}
.named::before {{ content: url("{PIXEL}") / "spoken"; }}"""


# graphics that take the focus themselves, in a link with other text, in a link with none, and outside one
FOCUSABLE = [img(extra=' tabindex="0"'), img(extra=' alt="" tabindex="0"'), img(extra=' title="title {c}" tabindex="0"'), svg(' tabindex="0"'), lambda c: f'<span{BOX} tabindex="0"></span>']
FOCUS_PLACES = [PLACES[0], PLACES[1], PLACES[-1]]


def page(kind, graphics, places=PLACES):
    cases = [f'<p>case {kind}{i}x{j}</p>\n{place(f"{kind}{i}x{j}", g(f"{kind}{i}x{j}"))}' for i, g in enumerate(graphics) for j, place in enumerate(places)]
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Graphics {kind}</title>\n<style>\n{STYLE}\n</style></head>\n<body><main>\n'
            + '\n'.join(cases) + '\n</main></body></html>\n')


for name, *what in (('img', 'i', IMG), ('svg', 's', SVG), ('pseudo', 'p', PSEUDO), ('canvas', 'c', CANVAS), ('role', 'r', ROLE), ('focus', 'f', FOCUSABLE, FOCUS_PLACES)):
    (HERE / f'{name}.html').write_text(page(*what))
