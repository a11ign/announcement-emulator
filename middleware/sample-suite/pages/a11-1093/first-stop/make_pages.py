"""The A11-1093 pages for the stop NVDA's own Tab reaches. `python3 make_pages.py` writes the pages beside itself.

The document's first focusable node is a link at its very top, so NVDA's caret after Control+Home is inside it, and its Tab (`_tabOverride`, browseMode.py:2121-2170) focuses the node after it with `setFocus()`,
where the browser's own Tab would focus the link. Next is, one to a page: what a Tab and a `setFocus()` can leave different."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

DESCRIBE = """<span id="tip" hidden>opens the handbook</span>
<script>document.getElementById('next').addEventListener('focus', function () {{ {when}this.setAttribute('aria-describedby', 'tip'); }});</script>"""

PAGES = {
    # a text field with a value: the browser's Tab selects it
    'field': '<p><input id="next" type="text" aria-label="Crate" value="parser"></p>',
    # a link that is described once it has the focus, however it got it
    'described': '<p><a id="next" href="#handbook">Handbook</a></p>\n' + DESCRIBE.format(when=''),
    # a link that is described only where its focus shows (`:focus-visible`)
    'visible': '<p><a id="next" href="#handbook">Handbook</a></p>\n' + DESCRIBE.format(when="if (this.matches(':focus-visible')) "),
    # a link that is described only where the page heard the Tab key that brought the focus: NVDA's Tab never reaches the page
    'keyed': '<p><a id="next" href="#handbook">Handbook</a></p>\n<script>let tabbed = false; addEventListener(\'keydown\', event => { tabbed = event.key === \'Tab\'; }, true);</script>\n' + DESCRIBE.format(when='if (tabbed) '),
}


def page(name, body):
    return f'''<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>First stop: {name}</title></head>
<body>
<a href="#top">Top of the page</a>
<h1>First stop: {name}</h1>
{body}
<p><a href="#after">After</a></p>
</body>
</html>
'''


if __name__ == '__main__':
    for name, body in PAGES.items(): (HERE / f'{name}.html').write_text(page(name, body), encoding='utf-8')
