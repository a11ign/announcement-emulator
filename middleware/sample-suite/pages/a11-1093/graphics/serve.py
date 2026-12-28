"""Serves these pages, and one square for every `pics/*.svg` they name. `python3 serve.py <host> <port>`."""
import functools, http.server, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
SQUARE = b'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect width="16" height="16" fill="#336"/></svg>'


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

    def do_GET(self):
        if not self.path.split('?')[0].endswith('.svg'): return super().do_GET()
        self.send_response(200); self.send_header('content-type', 'image/svg+xml'); self.send_header('content-length', str(len(SQUARE))); self.end_headers()
        self.wfile.write(SQUARE)


def server(host, port): return http.server.ThreadingHTTPServer((host, port), functools.partial(Handler, directory=str(HERE)))


if __name__ == '__main__': server(sys.argv[1], int(sys.argv[2])).serve_forever()
