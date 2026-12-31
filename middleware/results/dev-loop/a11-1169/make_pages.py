"""A11-1169, step 1: the pages of our own with formulas that the fleet read, and the server they were read from.

    python3 make_pages.py write          writes pages/
    python3 make_pages.py serve <port>   serves pages/

Each page has a heading: the worker fails a page that has a link and no heading ("the structure is empty").
"""
import functools, http.server, pathlib, sys

PAGES = pathlib.Path(__file__).parent / 'pages'
M = 'xmlns="http://www.w3.org/1998/Math/MathML"'


def math(inside, attrs=''): return f'<math {M}{attrs}>{inside}</math>'


HALF = math('<mfrac><mn>1</mn><mn>2</mn></mfrac>')
THIRD = math('<mfrac><mn>1</mn><mn>3</mn></mfrac>')
QUADRATIC = math('<mi>x</mi><mo>=</mo><mfrac><mrow><mo>-</mo><mi>b</mi><mo>&#xB1;</mo><msqrt><msup><mi>b</mi><mn>2</mn></msup><mo>-</mo><mn>4</mn><mi>a</mi><mi>c</mi></msqrt></mrow><mrow><mn>2</mn><mi>a</mi></mrow></mfrac>', ' display="block"')
PIXEL = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'

# the file's name, and what stands under the heading
BODIES = {
    'inline-fraction': f'<p>Area is {HALF} units</p>',
    'block-formula': f'<p>Before.</p>{QUADRATIC}<p>After.</p>',
    'square': f'<p>Then {math("<msup><mi>x</mi><mn>2</mn></msup>")} follows</p>',
    'root': f'<p>Then {math("<msqrt><mn>2</mn></msqrt>")} follows</p>',
    'letters': f'<p>Small {math("<mi>a</mi>")} and capital {math("<mi>B</mi>")} and {math("<mrow><mi>a</mi><mo>+</mo><mi>B</mi></mrow>")} end</p>',
    'water': f'<p>Water is {math("<msub><mi mathvariant=\"normal\">H</mi><mn>2</mn></msub><mi mathvariant=\"normal\">O</mi>")} here</p>',
    'semantics': f'<p>Then {math("<semantics><mrow><mi>y</mi><mo>+</mo><mn>1</mn></mrow><annotation encoding=\"application/x-tex\">y+1</annotation></semantics>")} follows</p>',
    'escapes': f'<p>Then {math("<mi>x</mi><mtext>&nbsp;</mtext><!-- a comment --><mo>&lt;</mo><mn>5</mn>")} follows</p>',
    'refused': f'<p>Then {math("<mfoo><mn>7</mn></mfoo>")} follows</p><p>The next line.</p>',
    'in-link': f'<p>See <a href="#x">the {HALF} rule</a> now</p>',
    'in-heading': f'<h2>Half is {HALF} here</h2><p>Text.</p>',
    'in-table': f'<table><tr><th>Name</th><th>Value</th></tr><tr><td>Half</td><td>{HALF}</td></tr></table>',
    'german-part': f'<p>English before.</p><p lang="de">Die Fläche ist {HALF} Einheiten</p>',
    'role-text': '<p>Then <span role="math">a squared</span> follows</p>',
    'role-text-label': '<p>Then <span role="math" aria-label="a squared plus one">a2+1</span> follows</p>',
    'role-text-tab': '<p>Then <span role="math" tabindex="0">a squared</span> follows</p>',
    'role-text-label-tab': '<p>Then <span role="math" tabindex="0" aria-label="a squared plus one">a2+1</span> follows</p>',
    'role-one-math': f'<p>Area is <span role="math">{HALF}</span> units</p>',
    'role-two-math': f'<p>Sum is <span role="math">{HALF}{THIRD}</span> units</p>',
    'role-data-mathml': '<p>Then <span role="math" data-mathml="&lt;math&gt;&lt;mi&gt;z&lt;/mi&gt;&lt;/math&gt;">zed</span> follows</p>',
    'role-img': f'<p>Then <img role="math" alt="e equals m c squared" src="{PIXEL}" width="40" height="20"> follows</p>',
}


def page(name, body): return f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>Math {name}</title></head>\n<body><h1>Math {name}</h1>{body}\n</body></html>\n'


if __name__ == '__main__':
    if sys.argv[1] == 'write':
        PAGES.mkdir(exist_ok=True)
        for name, body in BODIES.items(): (PAGES / f'{name}.html').write_text(page(name, body))
    else:
        http.server.ThreadingHTTPServer(('0.0.0.0', int(sys.argv[2])), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(PAGES))).serve_forever()
