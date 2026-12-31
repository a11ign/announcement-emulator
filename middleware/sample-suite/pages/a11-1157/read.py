"""The trees of named-while-empty.html as the runtime reads them, the loaded page and one after each of its steps, for test_a11_1157_named_while_empty.py. `python3 read.py <chrome> <out dir>`, with Chromium 160.0.8195.19."""
import functools, http.server, importlib.util, pathlib, sys, threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'runtime'))
import page_raw

spec = importlib.util.spec_from_file_location('a11_1158_read', HERE.parent / 'a11-1158' / 'read.py'); read = importlib.util.module_from_spec(spec); spec.loader.exec_module(read)

if __name__ == '__main__':
    chrome, out = sys.argv[1], pathlib.Path(sys.argv[2])
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with read.browser.browser(chrome) as port:
        call_many, step = read.visit(port, f'http://127.0.0.1:{server.server_address[1]}/named-while-empty.html#hold')
        reads = [page_raw.fetch(call_many)]
        for n in (0, 1): step(n); reads.append(page_raw.fetch(call_many))
    read.write(out / 'named-while-empty.json.gz', reads)
    server.shutdown()
