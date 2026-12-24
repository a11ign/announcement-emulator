"""A11-923: when does the fleet's NVDA first build its buffer of a page? Two made-up pages of plain `div`s, each given a click listener at a set time after the HTML is parsed: NVDA says `clickable` of a `div` whose
listener was there when it rendered it, so the last said and the first not said bracket the build. Page `a.html` loads at once; `b.html` holds its `load` about 4 s with a slow image. Each page reports its own times with
`navigator.sendBeacon`, never by changing the document.

    python3 probe.py <address the fleet reaches> <port> <file the beacons are appended to>"""
import http.server, json, sys, time

DELAYS = (0, 250, 500, 1000, 1500, 2000, 3000, 4000, 6000, 8000)
WORDS = ('amber', 'basil', 'cedar', 'dune', 'ember', 'fjord', 'grove', 'heron', 'iris', 'juniper')
IMAGE_HELD_S = 4.0
GIF = bytes.fromhex('47494638396101000100800000ffffff00000021f90401000000002c00000000010001000002024401003b')

SCRIPT = """
const load = Math.random().toString(36).slice(2, 8), started = performance.now();
const tell = (what, more) => navigator.sendBeacon('/beacon', JSON.stringify({page: location.pathname, load, what, t: Math.round(performance.now()), ...more}));
const listen = (id) => { document.getElementById(id).addEventListener('click', () => {}); tell('listener', {id}); };
tell('start', {hasFocus: document.hasFocus(), visibility: document.visibilityState, origin: Math.round(performance.timeOrigin)});
addEventListener('focus', () => tell('focus'), {once: true});
document.addEventListener('visibilitychange', () => tell('visibility', {visibility: document.visibilityState}));
addEventListener('load', () => tell('loaded'));
listen('control-first');
document.addEventListener('DOMContentLoaded', () => {
  tell('parsed');
  for (const delay of DELAYS) setTimeout(listen, delay, 'd' + delay);
  setTimeout(() => {
    listen('control-again');
    const added = document.createElement('span'); added.textContent = ' and more'; document.getElementById('control-again').append(added);
  }, 8000);
});
"""


def page(slow):
    rows = [f'<div id="d{delay}">The {word} line.</div>' for delay, word in zip(DELAYS, WORDS)]
    rows += ['<div id="control-first">The kestrel line.</div>', '<div id="control-never">The lichen line.</div>', '<div id="control-again">The maple line.</div>']
    image = '<img src="/slow.gif" alt="" width="1" height="1">' if slow else ''
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Listener times {"B" if slow else "A"}</title></head><body>'
            f'{"".join(rows)}{image}<script>const DELAYS = {list(DELAYS)};{SCRIPT}</script></body></html>').encode()


class Handler(http.server.BaseHTTPRequestHandler):
    log_file = None

    def answer(self, status, kind, body):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def note(self, record):
        with open(self.log_file, 'a', encoding='utf-8') as f: f.write(json.dumps({'at': round(time.time(), 3), 'from': self.client_address[0], **record}) + '\n')

    def do_GET(self):
        path = self.path.split('?')[0]
        if path in ('/a.html', '/b.html'):
            self.note({'page': path, 'what': 'requested'})
            self.answer(200, 'text/html; charset=utf-8', page(path == '/b.html'))
        elif path == '/slow.gif':
            time.sleep(IMAGE_HELD_S)
            self.answer(200, 'image/gif', GIF)
        else: self.answer(404, 'text/plain', b'no')

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        if self.path == '/beacon': self.note(json.loads(body))
        self.answer(200, 'text/plain', b'')


def main(address, port, log_file):
    Handler.log_file = log_file
    http.server.ThreadingHTTPServer((address, int(port)), Handler).serve_forever()


if __name__ == '__main__': main(*sys.argv[1:4])
