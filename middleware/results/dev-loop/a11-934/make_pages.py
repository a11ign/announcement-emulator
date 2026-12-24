"""A11-934, step 2: the pages of our own that the fleet read, and the server they were read from.

    python3 make_pages.py write          writes pages/
    python3 make_pages.py serve <port>   serves pages/; /refused is sent with `X-Frame-Options: DENY`, so a frame of it is refused

Each page has a heading: the worker fails a page that has a link and no heading ("the structure is empty").
"""
import functools, http.server, pathlib, sys

PAGES = pathlib.Path(__file__).parent / 'pages'
CANDIDATES = {
    'nothing': '',
    'empty-div': '<div style="width:1px;height:1px"></div>',
    'live-div': '<div aria-live="polite" style="width:1px;height:1px"></div>',
    'hidden-live-div': '<div aria-live="polite" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)"></div>',
    'empty-iframe': '<iframe width="1" height="1" title="" style="border:0"></iframe>',
    'refused-iframe': '<iframe src="/refused" width="300" height="100"></iframe>',
    'pixel-image': '<img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" width="1" height="1" alt="">',
    'empty-divs': '<div id="a-container"><div></div></div>\n\n\n<div></div>\n  \n<div></div>',
}
LANDMARKS = {'footer': '<main><h1>Page</h1><p>Text of the page.</p></main><footer><a href="#">Privacy</a></footer>', 'main': '<main><h1>Page</h1><a href="#">Privacy</a></main>'}
TOLD = '''<p id="told">not yet</p><script>
var start = performance.now(), seen = [], loaded = 'not yet';
function show() { document.getElementById('told').textContent = 'agent ' + navigator.userAgent + ' | webdriver ' + navigator.webdriver + ' | load ' + loaded + ' | resize ' + (seen.join(' ') || 'none') + ' | window ' + innerWidth + ' by ' + innerHeight; }
addEventListener('load', function () { loaded = Math.round(performance.now() - start); show(); });
addEventListener('resize', function () { seen.push(Math.round(performance.now() - start) + ':' + innerWidth + 'x' + innerHeight); show(); });
setTimeout(show, 3000);
</script>'''
FRAMES = ((728, 90), (817, 383), (1440, 810))


def page(title, body): return f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>{title}</title></head>\n<body>{body}\n</body></html>\n'


def pages():
    for landmark, inside in LANDMARKS.items():
        for name, after in CANDIDATES.items(): yield f'end-{landmark}-{name}.html', page(f'End {landmark} {name}', inside + after)
    yield 'told.html', page('What the page is told', '<h1>Told</h1>' + TOLD)
    for wide, high in FRAMES: yield f'frame-{wide}x{high}.html', page(f'Frame {wide} by {high}', f'<h1>Page</h1><p>Before.</p><iframe src="/refused" width="{wide}" height="{high}"></iframe><p><a href="#">After</a></p>')
    yield 'refused', page('Refused', '<p>Never shown in a frame.</p>')


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '': 'text/html'}

    def end_headers(self):
        if self.path == '/refused': self.send_header('X-Frame-Options', 'DENY')
        super().end_headers()


if __name__ == '__main__':
    if sys.argv[1] == 'write':
        PAGES.mkdir(exist_ok=True)
        for name, html in pages(): (PAGES / name).write_text(html)
    else:
        http.server.ThreadingHTTPServer(('0.0.0.0', int(sys.argv[2])), functools.partial(Handler, directory=str(PAGES))).serve_forever()
