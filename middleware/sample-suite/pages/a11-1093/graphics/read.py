"""One DevTools read of each of these pages once what arrives late has arrived, for the fixtures of test_a11_1093_graphics.py. `python3 read.py <chrome> <out dir>`, with Chromium 160.0.8195.19.
The browser and the read are A11-1083's (`../../a11-1083/read.py`)."""
import gzip, importlib.util, json, pathlib, sys, threading

HERE = pathlib.Path(__file__).resolve().parent
OLDER = HERE.parents[1] / 'a11-1083'
sys.path[:0] = [str(OLDER), str(HERE.parents[3] / 'runtime')]


def load(name, path):
    """The module at `path` under `name`: both folders have a `read.py`, a `serve.py` and a `make_pages.py`."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


older = load('a11_1083_read', OLDER / 'read.py')
ARRIVED = """[...document.querySelectorAll('.waiting, .waiting-file, .boxless, .boxless-inline')].every(box => box.classList.contains('now'))
  && [...document.querySelectorAll('[data-put]')].every(holder => holder.querySelector('img, svg'))
  && [...document.querySelectorAll('[data-tell]')].every(node => node.hasAttribute(node.dataset.tell))"""
older.LOADED = f'{older.LOADED} && {ARRIVED}'
PAGES = ('first', 'late-image', 'late-box', 'late-element', 'focus', 'rule', 'told')

if __name__ == '__main__':
    chrome, out = sys.argv[1], pathlib.Path(sys.argv[2])
    server = load('a11_1093_serve', HERE / 'serve.py').server('127.0.0.1', 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with older.browser(chrome) as port:
        for name in PAGES:
            with gzip.GzipFile(out / f'{name}.json.gz', 'wb', mtime=0) as f:
                f.write(json.dumps(older.read(port, f'http://127.0.0.1:{server.server_address[1]}/{name}.html'), separators=(',', ':')).encode())
    server.shutdown()
