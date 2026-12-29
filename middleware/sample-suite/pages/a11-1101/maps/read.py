"""One DevTools read of each of these pages in one browser build, for the fixtures of test_a11_1101_areas.py. `python3 read.py <chrome> <out dir>`, with Chromium 159.0.8154.6 and 160.0.8195.19.

The browser and the read are a11-1083's (`../../a11-1083/read.py`); the server is this folder's."""
import gzip, importlib.util, json, pathlib, sys, threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_pages, serve

spec = importlib.util.spec_from_file_location('a11_1083_read', HERE.parents[1] / 'a11-1083' / 'read.py')
reader = importlib.util.module_from_spec(spec)
sys.path.append(str(HERE.parents[1] / 'a11-1083'))
spec.loader.exec_module(reader)


if __name__ == '__main__':
    chrome, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    server = serve.server('127.0.0.1', 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with reader.browser(chrome) as port:
        for case in make_pages.CASES:
            with gzip.GzipFile(out / f'{case}.json.gz', 'wb', mtime=0) as f:
                f.write(json.dumps(reader.read(port, f'http://127.0.0.1:{server.server_address[1]}/{case}.html'), separators=(',', ':')).encode())
    server.shutdown()
