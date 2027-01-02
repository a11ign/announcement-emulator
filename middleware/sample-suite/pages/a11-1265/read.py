"""The trees of these pages as the runtime reads them, for the fixtures of test_a11_1265_blank_last_line.py (`PAGES`: the loaded page, then one after each of its steps) and of test_a11_1265_end_of_the_walk.py (`SCROLLED`). `python3 read.py <chrome> <out dir>`, with Chromium 160.0.8195.19."""
import functools, http.server, importlib.util, pathlib, sys, threading, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'runtime'))
import page_raw

spec = importlib.util.spec_from_file_location('a11_1158_read', HERE.parent / 'a11-1158' / 'read.py'); read = importlib.util.module_from_spec(spec); spec.loader.exec_module(read)
PAGES = ('boxes', 'clicked', 'left', 'nav', 'still', 'after', 'before', 'wrapped')
# those of the walk back (test_a11_1265_end_of_the_walk.py): they have no steps of their own, and change as they are scrolled, so they are read loaded, halfway down, at the bottom and back at the top
SCROLLED = ('icon', 'many', 'end-ignored', 'end-visibility', 'end-before', 'end-wrapped', 'end-never')
PLACES = ('document.documentElement.scrollHeight / 2', 'document.documentElement.scrollHeight', '0')
AFTER_A_SCROLL = 0.8      # seconds: past the longest fade of these pages (0.2 s), and the frames the tree is brought up to date in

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
        for name in SCROLLED:
            call_many, _ = read.visit(port, f'http://127.0.0.1:{server.server_address[1]}/{name}.html')
            reads = [page_raw.fetch(call_many)]
            for place in PLACES:
                call_many([('Runtime.evaluate', {'expression': f'scrollTo(0, {place})'})]); time.sleep(AFTER_A_SCROLL)
                reads.append(page_raw.fetch(call_many))
            read.write(out / f'{name}.json.gz', reads)
    server.shutdown()
