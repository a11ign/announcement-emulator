"""Serves these pages, and one pixel for every `pics/*.png` they name. `python3 serve.py <host> <port>`."""
import base64, functools, http.server, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
PIXEL = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAF0lEQVR4nGNQSKwgCTGMahjVMHw1AAAZ0YQBbuQ3bwAAAABJRU5ErkJggg==')


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

    def do_GET(self):
        if not self.path.split('?')[0].endswith('.png'): return super().do_GET()
        self.send_response(200); self.send_header('content-type', 'image/png'); self.send_header('content-length', str(len(PIXEL))); self.end_headers()
        self.wfile.write(PIXEL)


def server(host, port): return http.server.ThreadingHTTPServer((host, port), functools.partial(Handler, directory=str(HERE)))


if __name__ == '__main__': server(sys.argv[1], int(sys.argv[2])).serve_forever()
