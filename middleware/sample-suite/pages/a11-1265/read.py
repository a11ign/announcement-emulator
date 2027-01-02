"""The trees of these pages as the runtime reads them, for the fixtures of test_a11_1265_blank_last_line.py: the loaded page, then one after each of its steps. `python3 read.py <chrome> <out dir>`, with Chromium 160.0.8195.19."""
import functools, http.server, importlib.util, pathlib, sys, threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'runtime'))
import page_raw

spec = importlib.util.spec_from_file_location('a11_1158_read', HERE.parent / 'a11-1158' / 'read.py'); read = importlib.util.module_from_spec(spec); spec.loader.exec_module(read)
PAGES = ('boxes', 'clicked', 'left', 'nav', 'still', 'after', 'before', 'wrapped')      # `icon` is for the walk back, which reads no tree here

if __name__ == '__main__':
    chrome, out = sys.argv[1], pathlib.Path(sys.argv[2])
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with read.browser.browser(chrome) as port:
        for name in PAGES:
            call_many, step = read.visit(port, f'http://127.0.0.1:{server.server_address[1]}/{name}.html#hold')
            steps = call_many([('Runtime.evaluate', {'expression': 'typeof STEPS === "object" ? STEPS.length : 0', 'returnByValue': True})])[0]['result']['value']
            reads = [page_raw.fetch(call_many)]
            for n in range(steps): step(n); reads.append(page_raw.fetch(call_many))
            read.write(out / f'{name}.json.gz', reads)
    server.shutdown()
