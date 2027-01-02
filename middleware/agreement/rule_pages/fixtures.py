"""One DevTools read of each page of a set, as the runtime reads a page: the fixtures that let Foresay be run on the pages with no browser and no Windows (A11-1298).

The browser and its tab are the layout check's, at the size the boxes lay a page out at; the read is the runtime's own (`page_raw.fetch`). The pages are served, so that a fixture holds no path of the host that read it."""
import gzip, json, pathlib, threading

from rule_pages import check, make, serve


def make_fixtures(pages, chrome, out):
    """Writes `<out>/<page>.json.gz` for each page of the set in `pages`, and gives the browser's version."""
    pages, out, reader = pathlib.Path(pages), pathlib.Path(out), check.devtools()
    import page_raw      # the runtime's, on the path once `devtools` has put it there
    manifest = json.loads((pages / make.MANIFEST).read_text())
    out.mkdir(parents=True, exist_ok=True)
    server = serve.server(pages, '127.0.0.1', 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with reader.browser(chrome) as port:
            tab = check.Tab(reader, port)
            version = tab.call('Browser.getVersion', {})['product']
            for domain in ('Accessibility', 'DOM'): tab.call(f'{domain}.enable', {})
            for page in manifest['pages']:
                tab.open(f"http://127.0.0.1:{server.server_address[1]}/{page['page']}.html")
                read = page_raw.fetch(tab.commands)
                with gzip.GzipFile(out / f"{page['page']}.json.gz", 'wb', mtime=0) as f: f.write(json.dumps(read, separators=(',', ':')).encode())
            tab.close()
    finally:
        server.shutdown()
        server.server_close()
    return version
