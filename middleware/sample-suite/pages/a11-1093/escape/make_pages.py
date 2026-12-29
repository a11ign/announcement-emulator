"""The A11-1093 pages for the `Escape` the box presses before its Tab walk. `python3 make_pages.py` writes the pages beside itself.

NVDA keeps an `Escape` pressed in the focus mode that a focused field turned on (browseMode.py `script_disablePassThrough`) and sends on one pressed in browse mode, which the page may act on."""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

NOTICE = '<div id="notice" role="dialog" aria-label="Notice"><p><a href="#terms">Terms</a></p></div>'
CLOSE = """<script>addEventListener('keydown', event => { if (event.key === 'Escape') document.getElementById('notice').hidden = true; });</script>"""

PAGES = {
    # an editor the page focuses on load: NVDA is in focus mode until Escape
    'loaded': """<p><a href="#tides">Tides</a></p>
<p><textarea id="editor" aria-label="Editor"></textarea></p>
<script>document.getElementById('editor').focus();</script>""",
    # a notice that closes on an Escape the page hears
    'closes': NOTICE + '\n<p><a href="#tides">Tides</a></p>\n' + CLOSE,
    # the same notice with no listener
    'ignores': NOTICE + '\n<p><a href="#tides">Tides</a></p>',
}


def page(name, body):
    return f'''<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Escape: {name}</title></head>
<body>
<h1>Escape: {name}</h1>
{body}
<p><a href="#after">After</a></p>
</body>
</html>
'''


if __name__ == '__main__':
    for name, body in PAGES.items(): (HERE / f'{name}.html').write_text(page(name, body), encoding='utf-8')
