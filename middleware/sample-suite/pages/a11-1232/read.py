"""One DevTools read of a page of this folder, for the fixtures of the test_a11_1232_*.py: `python3 read.py <chrome> <page> <out.json.gz>`, with Chromium 159.0.8154.6 or 160.0.8195.19.
The browser and the reading are a11-1083's (read.py there)."""
import functools, gzip, http.server, importlib.util, json, pathlib, sys, threading

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('read_a11_1083', HERE.parent / 'a11-1083' / 'read.py')
reading = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reading)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass


if __name__ == '__main__':
    chrome, page, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(HERE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with reading.browser(chrome) as port, gzip.GzipFile(out, 'wb', mtime=0) as f:
        f.write(json.dumps(reading.read(port, f'http://127.0.0.1:{server.server_address[1]}/{page}'), separators=(',', ':')).encode())
    server.shutdown()
