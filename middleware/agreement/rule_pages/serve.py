"""Serves the pages of a folder to the boxes and to this host's browser. `python3 serve.py <folder> <host> <port>`.

A link of a rule page goes to `/to/...`, which answers with an empty page of its own: a capture that follows one must not end on an error page."""
import functools, http.server, sys

ELSEWHERE = b'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>elsewhere</title><h1>elsewhere</h1></html>'


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

    def do_GET(self):
        if not self.path.startswith('/to/'): return super().do_GET()
        self.send_response(200)
        self.send_header('content-type', 'text/html; charset=utf-8')
        self.send_header('content-length', str(len(ELSEWHERE)))
        self.end_headers()
        self.wfile.write(ELSEWHERE)


def server(folder, host, port): return http.server.ThreadingHTTPServer((host, port), functools.partial(Handler, directory=str(folder)))


def main(folder, host, port):
    """Serves until it is killed, and says the port first: with port 0 the host picks one."""
    serving = server(folder, host, int(port))
    print(serving.server_address[1], flush=True)
    serving.serve_forever()


if __name__ == '__main__': main(*sys.argv[1:])
