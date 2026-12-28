"""The generated pages of A11-1084: a banner that takes the focus at load and keeps it (`trap`), one that takes it and lets it go (`let-go`), one that takes none (`none`), and a page with a skip link first (`skip-link`).

Run `python3 make.py` in this folder to write them again. Each has two links before the banner and two after it, so where a Tab walk began can be read off its first stop.
"""
from pathlib import Path

TAKE = "document.getElementById('accept').focus();"
TRAP = TAKE + """
const banner = document.getElementById('banner');
banner.addEventListener('keydown', (e) => {
  if (e.key !== 'Tab') return;
  const all = [...banner.querySelectorAll('button')];
  const at = all.indexOf(document.activeElement);
  e.preventDefault();
  all[(at + (e.shiftKey ? -1 : 1) + all.length) % all.length].focus();
});"""

PAGES = {'trap': TRAP, 'let-go': TAKE, 'none': '', 'skip-link': ''}
SKIP = '<p><a href="#main">Skip to content</a></p>\n'

# NVDA's first element is in a frame of another origin than the page's: sandboxed, or of another port and so in the page's own process. `https://pages.test:81/` is served by the test, as is the page, on the same scheme: across schemes the frame would be of another site, and in a process of its own.
FRAMES = {'sandboxed-frame': ' sandbox="allow-scripts"', 'other-origin-frame': ''}
FRAMED = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Walk start: {name}</title></head>
<body>
<p>An offer.</p>
<iframe title="Offer"{sandbox} src="https://pages.test:81/"></iframe>
<p><button type="button" id="accept">Accept all</button> <button type="button">Reject all</button></p>
<script>
document.getElementById('accept').focus();
</script>
</body>
</html>
"""

# More links than the worker's walk presses (150): a walk that leaves a short page loses the keyboard, and the worker then fails the capture.
TAIL = '\n'.join(f'<li><a href="#t{i}">Further {i}</a></li>' for i in range(1, 161))

PAGE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Walk start: {name}</title></head>
<body>
{skip}<p><a href="#one">Before one</a> <a href="#two">Before two</a></p>
<div id="banner" role="dialog" aria-label="Cookie notice">
<p>This page uses cookies.</p>
<button type="button" id="accept">Accept all</button>
<button type="button">Reject all</button>
<button type="button">Settings</button>
</div>
<h1>Walk start: {name}</h1>
<p><a href="#three">After one</a> <a href="#four">After two</a></p>
<ul>
{tail}
</ul>
<script>
{script}
</script>
</body>
</html>
"""

if __name__ == '__main__':
    for name, script in PAGES.items():
        Path(__file__).with_name(f'{name}.html').write_text(PAGE.format(name=name, script=script, tail=TAIL, skip=SKIP if name == 'skip-link' else ''), encoding='utf-8')
    for name, sandbox in FRAMES.items():
        Path(__file__).with_name(f'{name}.html').write_text(FRAMED.format(name=name, sandbox=sandbox), encoding='utf-8')
