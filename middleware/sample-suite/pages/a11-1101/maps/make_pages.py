"""The A11-1101 pages: an image map by what its image's `alt` is and how many areas it has, and the limits of the rule. `python3 make_pages.py` writes one page for each case beside itself, and probe.html.

Each case has a plain link after the map, so that an empty links list cannot pass as a result, and its own names (`north <case>`), so a word NVDA says tells which case it is from."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
PIXEL = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAF0lEQVR4nGNQSKwgCTGMahjVMHw1AAAZ0YQBbuQ3bwAAAABJRU5ErkJggg=='


def area(case, side, index, extra=''): return f'<area shape="rect" coords="{index * 100},0,{index * 100 + 90},90" href="/to/{case}-{side}" alt="{side} {case}"{extra}>'


def mapped(case, alt, areas, extra=''):
    alt = '' if alt is None else f' alt="{alt.format(c=case)}"'
    return f'<img src="pics/{case}.png" width="200" height="100" usemap="#{case}"{alt}{extra}>\n<map name="{case}">{"".join(areas)}</map>'


def one(case, alt, extra=''): return mapped(case, alt, [area(case, 'north', 0)], extra)
def two(case, alt): return mapped(case, alt, [area(case, 'north', 0), area(case, 'south', 1)])


CASES = {
    # the ticket's six
    'empty-one': one('empty-one', ''),
    'empty-two': two('empty-two', ''),
    'none-one': one('none-one', None),
    'none-two': two('none-two', None),
    'named-one': one('named-one', 'map {c}'),
    'named-two': two('named-two', 'map {c}'),
    # the limits of the rule
    'role-img': one('role-img', 'map {c}', ' role="img"'),
    'no-href': mapped('no-href', None, ['<area shape="rect" coords="0,0,90,90" alt="north no-href">']),
    'labelled-area': mapped('labelled-area', '', [area('labelled-area', 'north', 0, ' aria-label="label of the area"')]),
    'hidden-image': one('hidden-image', '', ' style="display:none"'),
    'in-text': f'<p>words before the map {one("in-text", "")} words after the map</p>',
}


def page(case, inner):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Map {case}</title></head>\n<body><main>\n<h1>case {case}</h1>\n'
            f'<div>{inner}</div>\n<p><a href="/to/plain-{case}">plain {case}</a></p>\n</main></body></html>\n')


# what the measured browser's own style sheet and box make of an area: said by the page, as a capture brings back speech alone
PROBE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Map probe</title></head>
<body><main>
<img src="pics/probe.png" width="200" height="100" usemap="#probe" alt="map probe">
<map name="probe"><area shape="rect" coords="0,0,90,90" href="/to/probe" alt="north probe"></map>
<p id="says">no answer</p>
<script>
const area = document.querySelector('area');
document.getElementById('says').textContent = 'area display ' + getComputedStyle(area).display + ', boxes ' + area.getClientRects().length + ', flag ' + CSS.supports('blink-feature(HTMLAreaElementDisplayNone)');
</script>
</main></body></html>
"""


if __name__ == '__main__':
    for case, inner in CASES.items(): (HERE / f'{case}.html').write_text(page(case, inner))
    (HERE / 'probe.html').write_text(PROBE)
