"""A11-1082: `off screen` is Chromium's walk, and the walk measures a box from the nearest box above it that Chromium's accessibility tree does not ignore (`AXObject::GetRelativeBounds`, `ParentObjectUnignored`).
A static box with `overflow: clip` that holds only blocks is ignored, so it clips nothing that Chromium asks of; `predictor/off_screen.py` `is_ignored` says which are.

Small generated pages, each case on and off the screen. What a page's control `target` should say is what Chromium's own dump says of it, never a value typed here (`test_a11_1030_off_screen.py` `ask_chromium`).
Skips where node, playwright (`pnpm --dir middleware install`) or a Chromium is missing.
"""
import json, subprocess, unittest
from concurrent.futures import ThreadPoolExecutor

import incremental
import page_script
from page_dom import Dom
from predictor import off_screen
from test_a11_1030_off_screen import MIDDLEWARE, NODE, ask_chromium

SIZE = 'width:100px;height:50px;'
AT_ONCE = 40      # the pages one browser is asked of, within `ask_chromium`'s limit
BROWSERS = 5      # the browsers asked side by side

# where the target is put, from the start of the box that holds it: one step past each edge of a box of SIZE, and inside it
RIGHT, BELOW, LEFT, ABOVE, IN = 'margin-left:200px', 'margin-top:200px', 'margin-left:-60px', 'margin-top:-40px', 'margin-left:10px'


LAID_OUT = 'what is outside its box inside a box scaled to nothing'


def page(body, css='', body_style=''): return f'<body style="margin:0;{body_style}"><style>{css}</style>{body}'
def div(style, inner, attrs=''): return f'<div {attrs} style="{style}">{inner}</div>'
def target(style='', inner='x'): return f'<a href="#t" id="target" aria-label="target" style="display:block;width:40px;height:20px;{style}">{inner}</a>'


def held(style, where, attrs='', tag='div', inner='{}'):
    """The target in a box of SIZE and `style` that holds only blocks, unless `inner` says more."""
    return page(f'<{tag} {attrs} style="display:block;margin:0;padding:0;{SIZE}{style}">{inner.format(target(where))}</{tag}>')


def both(name, make, out=RIGHT): return {f'{name} in': make(IN), f'{name} out': make(out)}


def families():
    """{family: {case: page}}: in each family Chromium says `off screen` of one page and not of another."""
    found = {}
    edges = {}
    for side, out in (('right', RIGHT), ('below', BELOW), ('left', LEFT), ('above', ABOVE)):
        for overflow in ('hidden', 'clip', 'scroll', 'visible'):
            edges.update(both(f'{overflow} {side}', lambda where: held(f'overflow:{overflow};position:relative', where), out))
    found['each edge of a clipping box'] = edges

    ignored = {}
    for name, style in (('plain', ''), ('transform', 'transform:translateX(0)'), ('flex', 'display:flex')):
        ignored.update(both(f'a clip box of blocks, {name}', lambda where: held(f'overflow:clip;{style}', where)))
        ignored.update(both(f'a hidden box of blocks, {name}', lambda where: held(f'overflow:hidden;{style}', where)))
    ignored.update(both('a margin it may draw in', lambda where: held('overflow:clip;overflow-clip-margin:500px', where)))
    for axis in ('x', 'y'):
        ignored.update(both(f'clip one way, {axis}', lambda where: held(f'overflow-{axis}:clip', where), RIGHT if axis == 'x' else BELOW))
    ignored.update(both('the same box kept by an id', lambda where: held('overflow:clip', where, 'id="c"')))      # what `off screen` of this family is: the box clips where it is in the tree
    found['a box the tree ignores'] = ignored

    kept = {}
    for tag in ('div', 'span', 'p', 'b', 'address', 'summary', 'custom-el', 'form', 'blockquote', 'aside', 'label', 'em', 'output', 'legend', 's', 'dfn', 'details'):
        kept.update(both(f'tag {tag}', lambda where: held('overflow:clip', where, 'open' if tag == 'details' else '', tag)))      # a tag of its own role stays; one of none goes
    for name, attrs in (('id', 'id="c"'), ('empty id', 'id=""'), ('name', 'name="n"'), ('title', 'title="t"'), ('empty title', 'title=""'), ('aria', 'aria-label="l"'), ('role', 'role="group"'),
                        ('role none', 'role="none"'), ('tabindex', 'tabindex="-1"'), ('click', 'onclick="x()"'), ('editable false', 'contenteditable="false"'), ('class', 'class="c"'), ('data', 'data-x="1"')):
        kept.update(both(f'attribute {name}', lambda where: held('overflow:clip', where, attrs)))
    for name, inner in (('words before', 'words {}'), ('words after', '{} words'), ('a comment', '<!-- c -->{}'), ('an inline beside it', '<b>x</b>{}'), ('a float beside it', '<i style="float:left;width:5px;height:5px"></i>{}')):
        kept.update(both(f'holds {name}', lambda where: held('overflow:clip', where, inner=inner)))
    kept.update(both('holds floats alone', lambda where: held('overflow:clip', where, inner='<div style="float:left">{}</div>')))
    kept.update(both('holds what is out of the flow alone', lambda where: held('overflow:clip', where, inner='<div style="position:absolute;left:200px">{}</div>')))
    for name, css, inner in (('a clearfix table', '.c::after{content:"";display:table;clear:both}', '<div style="float:left">{}</div>'), ('a block after words', '.c::after{content:"";display:block}', 'w {}'),
                             ('an inline before', '.c::before{content:"b"}', '{}'), ('an inline after words', '.c::after{content:"z"}', 'w {}')):
        kept.update(both(name, lambda where: page(div(SIZE + 'overflow:clip', inner.format(target(where)), 'class="c"'), css=css)))
    for display in ('inline-block', 'inline-flex'):
        for sibling in ('', '<i>s</i>'):
            kept.update(both(f'{display}{" beside another" if sibling else " alone"}', lambda where: page(f'<div>{div(f"{SIZE}overflow:clip;display:{display};vertical-align:top", target(where))}{sibling}</div>')))
    for name, inner in (('a contents wrapper of words', '<div style="display:contents">words</div>{}'), ('an empty contents wrapper and words', '<span style="display:contents"><!----></span>words {}'),
                        ('a contents wrapper of a block', '<div style="display:contents"><p>p</p></div>{}'), ('a hidden block and words', '<div style="display:none">d</div>words {}')):
        kept.update(both(f'holds {name}', lambda where: held('overflow:clip', where, inner=inner)))
    kept.update(both('inline-block beside a pseudo-element', lambda where: page(div('', div(SIZE + 'overflow:clip;display:inline-block;vertical-align:top', target(where)), 'class="w"'), css='.w::after{content:"";display:block}')))
    kept.update(both('inline-block beside another in a shadow root', lambda where: page(
        f'<div><template shadowrootmode="open">{div(SIZE + "overflow:clip;display:inline-block;vertical-align:top", target(where))}<i>s</i></template></div>')))
    kept.update(both('a form whose control is named attributes', lambda where: held('overflow:clip', where, tag='form', inner='{}<input type="hidden" name="attributes"><input type="hidden" name="getAttribute">')))
    found['what keeps a box in the tree'] = kept
    flat = {}
    for name, scaled in (('scale 0', 'scale:0'), ('scale 0 across', 'scale:0 1'), ('scale 0 down', 'scale:1 0'), ('a transform to nothing', 'transform:scale(0)'), ('a transform to no width', 'transform:scaleX(0)'),
                         ('half', 'scale:0.5'), ('a quarter turn', 'rotate:90deg')):
        for edge, left in (('in', 10), ('past the window', 948)):
            flat[f'{name}, {edge}'] = page(div(f'position:fixed;left:{left}px;top:0;width:300px;height:200px;overflow:hidden;{scaled}', div('position:relative;width:100px;height:50px;overflow:hidden', target(''))))
    found['a box scaled to nothing'] = flat
    laid = {}
    def panel(scaled, inner, left=948): return page(div(f'position:fixed;left:{left}px;top:0;width:300px;height:200px;overflow:hidden;{scaled}', inner))
    wrap = lambda moved, inner, style='': div(f'position:relative;width:300px;height:200px;overflow:hidden;{style}', div(f'position:relative;{moved}', inner))
    rows = ''.join('<div style="height:40px">row</div>' for _ in range(8))
    for scaled in ('scale:0', 'transform:scale(0)'):
        for name, inner in (('held where it is', wrap('', target(''))), ('moved out by a translate', wrap('transform:translateX(-100%)', target(''))),
                            ('moved out by translate in pixels', wrap('transform:translate(400px, 0)', target(''))), ('moved out by the translate property', wrap('translate:-100% 0', target(''))),
                            ('moved within it', wrap('transform:translateX(20px)', target(''))), ('placed far out', wrap('', target('position:absolute;left:-9999px'))),
                            ('below the end of a list that scrolls', wrap('', rows + target(''), 'overflow:auto')), ('at the start of a list that scrolls', wrap('', target('') + rows, 'overflow:auto')),
                            ('below the end of a box that hides', wrap('', rows + target(''))), ('two boxes down', wrap('', wrap('transform:translateX(-100%)', target(''))))):
            laid[f'{scaled}, {name}'] = panel(scaled, inner)
        tall = 'height:400px'
        for name, inner in (('past an empty box that scrolls, placed by the scaled box', div('overflow:auto;height:100px', target('position:absolute;top:10px') + div(tall, ''), 'class="s"') + '<script>document.querySelector(".s").scrollTop = 300</script>'),
                            ('scrolled by the scaled box itself', rows + target('') + rows + '<script>document.currentScript.parentNode.scrollTop = 320</script>'),
                            ('moved by a sum', wrap('translate:calc(50% - 150px) 0', target(''))), ('moved by an inline box that takes no transform', wrap('', '<span style="transform:translateX(-500px)">' + target('') + '</span>')),
                            ('of no size round a picture of one', target('position:absolute;left:0;top:0;width:0;height:0', '<img style="position:absolute;width:40px;height:40px">'))):
            laid[f'{scaled}, {name}'] = panel(scaled, inner)
        link = '<a href="#t" id="target" aria-label="target">target</a>'
        block = lambda style: f'<div style="{style}">{target("")}</div>'
        doubled = lambda left: f'<div style="scale:2;transform-origin:0 0"><div style="margin-left:{left}px;width:40px">{target("")}</div></div>'
        for name, inner in (('a link', wrap('', link)), ('a link far down', wrap('', '<div style="height:300px"></div>words ' + link)),
                            ('in an inline box that is placed', wrap('', '<span style="position:relative">' + target('') + '</span>')),
                            ('far down in an inline box that is placed', wrap('', '<div style="height:300px"></div><span style="position:relative">' + target('') + '</span>')),
                            ('moved out by a sum', wrap('', block('translate:calc(-100% - 10px) 0'))), ('halved, below', wrap('', block('position:relative;top:300px;scale:0.5;transform-origin:0 0'))),
                            ('halved back in', wrap('', block('position:relative;top:300px;transform:scale(0.5);transform-origin:0 -300px'))),
                            ('turned out', wrap('', block('width:100px;rotate:180deg;transform-origin:0 0'))), ('turned about its middle', wrap('', block('width:100px;rotate:180deg'))),
                            ('a quarter turn out', wrap('', block('width:100px;height:50px;transform:rotate(90deg);transform-origin:0 0'))),
                            ('under a box turned over that clips', wrap('', '<div style="width:100px;height:50px;overflow:hidden;rotate:180deg"><div style="margin-top:80px">' + target('') + '</div></div>')),
                            ('doubled out of a box that cannot scroll', wrap('', doubled(200), 'overflow:clip')), ('doubled within a box that cannot scroll', wrap('', doubled(20), 'overflow:clip'))):
            laid[f'{scaled}, {name}'] = panel(scaled, inner)
    found[LAID_OUT] = laid

    spans = {}
    for tag in ('div', 'span'):
        for overflow in ('hidden', 'clip'):      # the focus scrolls a hidden box to what it holds, and not a clip one
            for name, attrs in (('', ''), (' with an id', 'id="q"')):
                spans.update(both(f'a 1 px absolute {tag}{name}, {overflow}', lambda where: page(f'<{tag} {attrs} style="position:absolute;width:1px;height:1px;overflow:{overflow};display:block">{target(where)}</{tag}>')))
    found['a visually hidden holder'] = spans

    scrolled = {}
    for overflow in ('auto', 'hidden'):
        for name, style in (('start', 'margin-left:0'), ('end', 'margin-left:250px')):
            scrolled[f'{overflow} scrolled, {name}'] = page(div(f'{SIZE}overflow:{overflow};position:relative', div('width:600px', target(style))) + '<script>document.querySelector("div").scrollLeft = 250</script>')
            scrolled[f'{overflow} not scrolled, {name}'] = page(div(f'{SIZE}overflow:{overflow};position:relative', div('width:600px', target(style))))
    scrolled['page scrolled to it'] = page(target('position:absolute;left:10px;top:2000px'), body_style='height:3000px')
    scrolled['fixed below the window of a scrolled page'] = page(target('position:fixed;left:10px;top:2000px'), body_style='height:3000px')
    scrolled['scrolls smoothly to it'] = page(target('margin-top:2000px'), css='html{scroll-behavior:smooth}')
    scrolled['a clip box does not scroll to it'] = held('overflow:clip;position:relative', 'margin-top:500px')
    found['scrolled and not'] = scrolled

    placed = {}
    placed.update(both('nested, the inner one out', lambda where: page(div('position:relative;overflow:hidden;width:200px;height:100px', div(f'position:absolute;left:{0 if where == IN else 300}px;top:0;{SIZE}overflow:hidden', target())))))
    placed.update(both('nested, past the outer one', lambda where: page(div('position:relative;overflow:hidden;width:200px;height:100px', div('position:absolute;left:100px;top:0;width:300px;height:50px',
                                                                                                                                             target(f'position:absolute;left:{0 if where == IN else 150}px;top:0'))))))
    placed.update(both('an absolute one leaves a clip box', lambda where: held('overflow:hidden', where + ';position:absolute'), 'margin-left:900px'))
    placed.update(both('a fixed one leaves a clip box', lambda where: page(div(SIZE + 'overflow:hidden;position:relative', target(f'position:fixed;top:0;left:{0 if where == IN else 900}px')))))
    placed.update(both('a transformed holder', lambda where: page(div(f'{SIZE}overflow:hidden;position:relative;transform:translateX({0 if where == IN else 900}px)', target()))))
    placed.update(both('sticky', lambda where: page(div('position:sticky;top:0;' + where, target()), body_style='height:3000px'), 'margin-left:900px'))
    placed.update(both('display contents', lambda where: held('overflow:hidden', where, inner='<div style="display:contents">{}</div>')))
    placed.update(both('visually hidden', lambda where: page(div(where, target('position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip:rect(0,0,0,0)'))), 'margin-left:900px'))
    placed.update(both('clip-path', lambda where: page(div(where, target('clip-path:inset(50%)'))), 'margin-left:900px'))
    placed.update(both('an inline link round blocks', lambda where: page(f'<div style="{where}"><a href="#t" id="target" aria-label="target"><div style="width:30px;height:30px">b</div></a></div>'), 'margin-left:900px'))
    placed.update(both('a box of no size', lambda where: page(div('width:0;height:0;overflow:hidden', target()) if where != IN else div('width:0;height:0', target()))))
    frame = '<iframe style="border:0;width:300px;height:100px" srcdoc="<body style=margin:0><a href=#a>a</a>"></iframe>'
    placed.update(both('beside a frame', lambda where: page(frame + target(where)), 'margin-left:900px'))
    found['placed'] = placed

    sizes = {}
    for name, width, height in (('no width', 0, 20), ('no height', 40, 0), ('neither', 0, 0)):
        for where, left in (('in', 10), ('out', 900)):
            style = f'position:absolute;left:{left}px;top:10px;width:{width}px;height:{height}px'
            block = '<span style="display:block;width:30px;height:30px">c</span>'
            sizes[f'{name}, empty, {where}'] = page(target(style, ''))
            sizes[f'{name}, a child, {where}'] = page(target(style, block))
            sizes[f'{name}, a clipped child, {where}'] = page(target(style + ';overflow:hidden', block))
            sizes[f'{name}, words, {where}'] = page(target(style, 'some text'))
    found['a box with an empty side'] = sizes

    inline = {}
    tall = '<img style="width:100px;height:300px">'
    # the link's line is under what it holds, past the bottom of the window of 800 by 600 in both cases: only what is held reaches into it. In a fixed box no focus scrolls to it
    for name, inner, near, far in (('a picture taller than its line', tall, 450, 900), ('a picture two inlines down', f'<picture><i>{tall}</i></picture>', 450, 900),
                                   ('an inline block', '<span style="display:inline-block;height:300px;width:9px"></span>', 450, 900), ('a block', tall.replace('style="', 'style="display:block;'), 450, 900),
                                   ('a block moved off its line', '<span style="position:relative;top:-300px;display:inline-block;width:20px;height:20px"></span>', 700, 1000),
                                   ('a picture out of the flow', '<img style="position:absolute;left:0;top:-300px;width:100px;height:100px">', 700, -200),
                                   ('what a block holds past itself', '<div style="height:10px"><div style="height:300px"></div></div>', -200, -500),
                                   ('what a clipping block holds past itself', '<div style="height:10px;overflow:hidden"><div style="height:300px"></div></div>', -200, -500),
                                   ('what a block with its paint contained holds', '<div style="height:10px;contain:paint"><div style="height:300px"></div></div>', -200, -500),
                                   ('what a block of hidden content holds', '<div style="height:10px;content-visibility:auto"><div style="height:300px"></div></div>', -200, -500),
                                   ('an inline moved off its line', '<span style="position:relative;top:-300px">u</span>', 700, 1000)):
        for where, top in (('near', near), ('far', far)):
            inline[f'{name}, {where}'] = page(div(f'position:fixed;left:10px;top:{top}px;width:400px;font-size:16px;line-height:20px', f'<a href="#t" id="target" aria-label="target">{inner}t</a>'))
    found['an inline link and what it holds'] = inline

    nothing = 'width:0;height:0;padding:0;border:0;margin:0;'
    past = {}
    for name, top in (('its place in the page past the box height', 2000), ('its place in the page inside the box height', 0)):      # a box of no size, in the window of a page scrolled to it
        past[name] = page(div(f'position:absolute;left:0;top:{top}px;width:300px;height:200px;overflow:hidden', f'<button id="target" aria-label="target" style="{nothing}position:absolute;left:10px;top:50px"></button>'),
                          body_style='height:3000px') + f'<script>scrollTo(0, {max(top - 100, 0)})</script>'
    found['a box of no size in a clipping box down the page'] = past

    twice = {}
    for name, left in (('in', 0), ('out', 500)):      # an empty link whose child is empty too: its offsets count twice, past the box that cuts off
        twice[name] = page(div('width:800px;height:100px;overflow:hidden;position:relative', div(f'position:relative;margin-left:{left}px;width:300px', 'word <a href="#t" id="target" aria-label="target"><strong></strong></a>')))
        twice[f'{name}, no child'] = page(div('width:800px;height:100px;overflow:hidden;position:relative', div(f'position:relative;margin-left:{left}px;width:300px', 'word <a href="#t" id="target" aria-label="target"></a>')))
    found['an empty box that holds only empty boxes'] = twice

    turned = {}
    for name, style in (('turned', 'transform:rotate(-90deg)'), ('turned about', 'transform:rotate(180deg)'), ('moved', 'transform:translateX(-5px)'), ('plain', '')):
        for where, scroll in (('not scrolled', 0), ('scrolled', 1500)):
            turned[f'{name}, {where}'] = page(f'<button id="target" aria-label="target" style="position:fixed;right:5px;top:300px;width:40px;height:110px;{style}">x</button>', body_style='height:4000px') + f'<script>scrollTo(0, {scroll})</script>'
    found['a turned box on a scrolled page'] = turned

    worded = {}
    for name, attrs in (('words', 'type="submit" value="Search"'), ('no words', 'type="submit" value=""'), ('its own words', 'type="reset"'), ('a plain button of none', 'type="button"')):
        worded[name] = page(f'<input {attrs} id="target" aria-label="target" style="{nothing}margin:50px;display:inline-block">')
    found['an input button of no size'] = worded
    return found


FAMILIES = families()


def of_the_listener(start, end, setup, expression):
    """What `expression` is in node after the listener's own lines from `start` to `end`, run on stand-in elements that `setup` makes: needs no browser."""
    source = page_script.LISTENER
    lines = source[source.index(start):source.index(end)]
    script = f"""const computed = new Map();
const getComputedStyle = (n, pseudo) => computed.get(n);
const el = (more = {{}}, style = {{}}) => {{ const n = {{offsetLeft: 0, offsetTop: 0, offsetWidth: 100, offsetHeight: 50, clientLeft: 0, clientTop: 0, scrollLeft: 0, scrollTop: 0, localName: 'div', offsetParent: null, parentElement: null,
  getClientRects: () => [1], ...more}}; computed.set(n, {{display: 'block', position: 'static', overflow: 'visible', transform: 'none', translate: 'none', rotate: 'none', scale: 'none', transformOrigin: '0px 0px', ...style}}); return n; }};
const under = (parent, more = {{}}, style = {{}}) => el({{offsetParent: parent, parentElement: parent, ...more}}, style);
{setup}
const flatParent = n => n.parentElement;
{lines}
console.log(JSON.stringify({expression}));"""
    out = subprocess.run([NODE, '-e', script], capture_output=True, text=True, timeout=60)
    if out.returncode: raise AssertionError(out.stderr)
    return json.loads(out.stdout)


@unittest.skipUnless(NODE, 'node is not installed')
class WhatTheListenerReads(unittest.TestCase):
    """Needs node and no browser."""
    def read_of_an_input(self, kind, given):
        setup = f"""const given = {json.dumps(given)};
const proto = {{getAttribute: function (name) {{ return given[name]; }}, getAttributeNames: function () {{ return Object.keys(given); }}, hasAttribute: function (name) {{ return name in given; }}}};
const node = {{nodeType: 1, localName: 'input', type: {json.dumps(kind)}, parentNode: null, ownerDocument: {{defaultView: {{Element: {{prototype: proto}}, getComputedStyle: () => ({{getPropertyValue: () => 'none'}})}}}}}};
const READ_STYLES = ['overflow-x', 'overflow-y'], boxOf = () => null, holdsOnlyInline = () => false;"""
        return of_the_listener('  const readOf = n => {', '  // For each thing laid out in the element', setup, 'readOf(node).attrs')

    def test_an_input_button_says_its_kind_and_whether_it_is_given_words(self):
        self.assertEqual(self.read_of_an_input('submit', {}), {'type': 'submit'})
        self.assertEqual(self.read_of_an_input('button', {'value': 'Go'}), {'type': 'button', 'value': 'set'})
        self.assertEqual(self.read_of_an_input('reset', {'value': ''}), {'type': 'reset', 'value': ''})
        self.assertEqual(self.read_of_an_input('text', {'value': 'typed'}), {})

    def box(self, setup, own=True):
        return of_the_listener('  // Inside a box scaled to nothing', '  // Every box from the target out', f'const root = el({{offsetWidth: 300, offsetHeight: 200}});\n{setup}', f'unscaled(node, root, {json.dumps(own)})')

    def test_a_box_is_mapped_by_every_transform_between_it_and_the_box_scaled_to_nothing(self):
        at = 'const node = under(root, {offsetLeft: 10, offsetTop: 20}, %s);'
        for style, box in (({}, [10, 20, 100, 50]), ({'translate': '-50% 5px'}, [-40, 25, 100, 50]), ({'translate': 'calc(-100% - 10px)'}, [-100, 20, 100, 50]), ({'translate': 'calc(50% + 1px)'}, [61, 20, 100, 50]),
                           ({'scale': '0.5'}, [10, 20, 50, 25]), ({'scale': '2 1'}, [10, 20, 200, 50]), ({'rotate': '180deg'}, [-90, -30, 100, 50]), ({'rotate': '180deg', 'transformOrigin': '50px 25px'}, [10, 20, 100, 50]),
                           ({'transform': 'matrix(1, 0, 0, 1, 400, 0)'}, [410, 20, 100, 50]), ({'translate': 'min(5px, 1%)'}, None), ({'display': 'inline', 'translate': '400px'}, [10, 20, 100, 50])):
            with self.subTest(style):
                said = self.box(at % json.dumps(style))
                self.assertEqual(said and [round(v, 3) for v in said], box)

    def test_a_scroll_moves_only_what_is_placed_from_the_scrolled_box(self):
        held = 'const list = under(root, {scrollTop: 30}, %s); const node = under(list, {offsetTop: 40}, %s);'
        self.assertEqual(self.box(held % ('{}', '{}')), [0, 10, 100, 50])
        self.assertEqual(self.box(held % ('{}', '{position: "absolute"}')), [0, 40, 100, 50])
        self.assertEqual(self.box(held % ('{position: "relative"}', '{position: "absolute"}')), [0, 10, 100, 50])

    def test_what_clips_turned_off_the_square_and_an_inline_stop_over_two_lines_are_not_said(self):
        turned = 'const holder = under(root, {}, {rotate: "45deg", overflow: %s}); const node = under(holder);'
        self.assertIsNone(self.box(turned % '"hidden"'))
        self.assertIsNotNone(self.box(turned % '"visible"'))
        two_lines = 'const node = under(root, {getClientRects: () => [1, 2]}, {display: "inline"});'
        self.assertIsNone(self.box(two_lines))
        self.assertEqual(self.box(two_lines, own=False), [0, 0, 100, 50])


class TheRuleBesideWhatChromiumSays(unittest.TestCase):
    """The same pages through both of the walk's inputs: the page's reading (`page_script.py`) and a DOMSnapshot's tree."""

    @classmethod
    def setUpClass(cls):
        if not NODE: raise unittest.SkipTest('node is not installed')
        if not (MIDDLEWARE / 'node_modules' / '@playwright' / 'test').exists(): raise unittest.SkipTest('playwright is not installed: pnpm --dir middleware install')
        cases = [(f'{family}: {case}', html) for family, pages in FAMILIES.items() for case, html in pages.items()]
        cls.answers = {}
        batches = [{name: (html, 'target') for name, html in cases[start:start + AT_ONCE]} for start in range(0, len(cases), AT_ONCE)]
        with ThreadPoolExecutor(BROWSERS) as pool:      # a batch's time is waiting and not work (A11-1184)
            for answers in pool.map(lambda batch: ask_chromium(batch, page_script.LISTENER, trees=True), batches):
                if answers is None: raise unittest.SkipTest('no Chromium')
                cls.answers.update(answers)

    def test_each_family_has_a_page_chromium_calls_off_screen_and_one_it_does_not(self):
        for family, pages in FAMILIES.items():
            with self.subTest(family): self.assertEqual({self.answers[f'{family}: {case}'][0]['target'] for case in pages}, {True, False})

    def test_the_walk_over_the_pages_reading_says_what_chromium_says(self):
        differ = [name for name, (chromiums, readings, _) in self.answers.items()
                  if off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': readings[-1]}) != chromiums['target']]
        self.assertEqual(differ, [])

    def test_the_walk_over_a_tree_says_what_chromium_says(self):
        differ = [name for name, (chromiums, _, foresays) in self.answers.items() if foresays.get('target') != chromiums['target'] and not name.startswith(LAID_OUT)]      # a tree has no boxes as laid out
        self.assertEqual(differ, [])


def made(by_backend):
    """A `Dom` of these elements, as a snapshot would hold them: no `siblings` and no `inlineOnly` said."""
    dom = Dom.__new__(Dom)
    dom.by_backend = {number: {'attrs': {}, 'style': {}, 'children': [], 'up': None, **element} for number, element in by_backend.items()}
    return dom


AT = {'pageX': 0, 'pageY': 0, 'clientWidth': 800, 'clientHeight': 600, 'windowWidth': 800, 'windowHeight': 600}


class WhatADomAnswers(unittest.TestCase):
    """Needs no browser."""
    CLIP = {'position': 'static', 'overflow-x': 'clip', 'overflow-y': 'clip', 'display': 'block'}

    def test_a_reading_taken_before_it_said_holds_no_box_to_be_ignored(self):
        box = {'tag': 'div', 'attrs': {}, 'style': dict(self.CLIP), 'box': [0, 0, 100, 50], 'children': []}
        self.assertFalse(Dom.of_reading([box]).is_ignored(0))
        self.assertTrue(Dom.of_reading([{**box, 'siblings': 1, 'inlineOnly': False}]).is_ignored(0))

    def test_each_box_is_judged_once_and_its_parents_elements_are_counted_once(self):
        dom = made({1: {'tag': 'div', 'children': list(range(2, 402))}, **{n: {'tag': 'div', 'up': 1, 'style': {'display': 'inline-block'}, 'bounds': [0, 0, 1, 1]} for n in range(2, 402)}})
        asked, get = [], dom.get
        dom.get = lambda backend: asked.append(backend) or get(backend)
        for number in range(2, 402): self.assertFalse(dom.is_ignored(number))
        self.assertLess(len(asked), 2000)

    def test_attributes_that_changed_are_asked_again(self):
        dom = made({1: {'tag': 'div', 'style': dict(self.CLIP), 'bounds': [0, 0, 100, 50]}})
        self.assertTrue(dom.is_ignored(1))
        page = type('Page', (), {'dom': dom})()
        dom.elements = [1]
        incremental.Reader.rewrite(page, {'soft': [(0, 'div', {'id': 'c'}, [])]})
        self.assertFalse(dom.is_ignored(1))


    def test_an_inline_links_box_holds_what_is_in_it_and_in_the_flow(self):
        on, past = [10, 500, 100, 400], [10, 900, 100, 19]      # a box that reaches into the window of 800 by 600, and the link's own line under it
        def off(child, tag='img', inner=None, **style):
            elements = {1: {'tag': 'a', 'style': {'display': 'inline'}, 'bounds': past, 'children': [2]},
                        2: {'tag': tag, 'up': 1, 'style': style, 'bounds': child, 'children': [3] if inner else []},
                        3: {'tag': 'div', 'up': 2, 'style': {'display': 'block'}, 'bounds': inner}}
            return off_screen.box_off_screen(made(elements), 1, AT)
        self.assertFalse(off(on, display='inline'))      # a picture: a box of its own, whatever its `display`
        self.assertFalse(off(on, tag='div', display='block'))
        self.assertTrue(off(on, display='block', position='absolute'))
        self.assertTrue(off(on, display='block', position='fixed'))
        self.assertTrue(off(on, tag='span', display='inline'))      # an inline element's own lines are the link's
        self.assertFalse(off(past, tag='span', inner=on, display='inline'))
        self.assertFalse(off(past, tag='div', inner=on, display='block'))
        self.assertTrue(off(past, tag='div', inner=on, display='block', **{'overflow-y': 'hidden'}))
        self.assertTrue(off(past, inner=on, display='block'))      # nothing of an <img> is looked into
        self.assertFalse(off(None, tag='div', inner=on, display='contents'))
        self.assertFalse(off(on, tag='span', display='inline', position='relative'))      # moved, it is outside the lines it was in
        for cut in ({'contain': 'paint'}, {'contain': 'strict'}, {'content-visibility': 'auto'}, {'content-visibility': 'hidden'}):
            self.assertTrue(off(past, tag='div', inner=on, display='block', **cut), cut)

    def test_a_reading_cut_short_says_nothing_of_an_inline_elements_box(self):
        def answered(display):
            link = {'tag': 'a', 'attrs': {}, 'style': {'display': display}, 'box': [10, 900, 100, 19], 'up': None}
            return off_screen.off_in_reading([], {'uid': 1}, {'t': 0, 'reading': {'elements': [link], 'viewport': AT, 'frame': None, 'cut': True}})
        self.assertIsNone(answered('inline'))
        self.assertTrue(answered('block'))

    def test_the_place_a_clipping_box_is_compared_with_is_the_pages_where_the_box_is_measured_from_the_document(self):
        def off(holder_top, scrolled):
            dom = made({1: {'tag': 'div', 'attrs': {'id': 'set'}, 'style': self.CLIP, 'bounds': [0, holder_top, 300, 200], 'children': [2]},
                        2: {'tag': 'button', 'up': 1, 'style': {'display': 'block'}, 'bounds': [10, holder_top + 50, 0, 0]}})
            return off_screen.box_off_screen(dom, 2, {**AT, 'pageY': scrolled}, True)
        self.assertFalse(off(2000, 1900))      # 2050 is past a height of 200: a strip of 1 pixel down, so not of no size
        self.assertTrue(off(0, 0))

    def test_an_empty_box_that_holds_only_empty_boxes_counts_its_offsets_twice(self):
        def off(holder_left, child):
            elements = {1: {'tag': 'div', 'attrs': {'id': 'set'}, 'style': self.CLIP, 'bounds': [0, 0, 800, 100], 'children': [2]},
                        2: {'tag': 'div', 'up': 1, 'style': {'display': 'block', 'position': 'relative'}, 'bounds': [holder_left, 0, 300, 20], 'children': [3]},
                        3: {'tag': 'a', 'up': 2, 'attrs': {'href': 'set'}, 'style': {'display': 'inline'}, 'bounds': [holder_left + 40, 0, 0, 20], 'children': [4] if child else []}}
            if child: elements[4] = {'tag': 'strong', 'up': 3, 'style': {'display': 'inline'}, 'bounds': [holder_left + 40, 0, 0, 20]}
            return off_screen.box_off_screen(made(elements), 3, AT, True)
        self.assertTrue(off(500, child=True))
        self.assertFalse(off(500, child=False))
        self.assertFalse(off(0, child=True))

    def test_the_box_counted_twice_is_the_last_childs_as_the_window_shows_it(self):
        def off(first, last, top=0, scrolled=0):
            elements = {1: {'tag': 'div', 'attrs': {'id': 'set'}, 'style': self.CLIP, 'bounds': [0, top, 800, 100], 'children': [2]},
                        2: {'tag': 'div', 'up': 1, 'style': {'display': 'block', 'position': 'relative'}, 'bounds': [500, top, 300, 20], 'children': [3]},
                        3: {'tag': 'a', 'up': 2, 'attrs': {'href': 'set'}, 'style': {'display': 'inline'}, 'bounds': [540, top, 0, 20], 'children': [4, 5]},
                        4: {'tag': 'b', 'up': 3, 'style': {'display': 'inline'}, 'bounds': [first, top, 0, 20]},
                        5: {'tag': 'i', 'up': 3, 'style': {'display': 'inline'}, 'bounds': [last, top, 0, 20]}}
            return off_screen.box_off_screen(made(elements), 3, {**AT, 'pageY': scrolled}, True)
        self.assertTrue(off(first=10, last=540))      # 500 + 540 is past the 800 that cuts off
        self.assertFalse(off(first=540, last=10))
        self.assertTrue(off(first=10, last=540, top=2000, scrolled=2000))

    def test_the_box_counted_twice_has_the_scroll_taken_off_it_both_ways(self):
        def off(scroll_x, scroll_y):      # an empty child in the window: the box lands where the window shows the child, which is before the scrolled window's start
            flat = [10 + scroll_x, 10 + scroll_y, *((20, 0) if scroll_y else (0, 20))]
            elements = {1: {'tag': 'div', 'attrs': {'id': 'set'}, 'style': self.CLIP, 'bounds': [0, 0, 100 + scroll_x, 100 + scroll_y], 'children': [2]},
                        2: {'tag': 'a', 'up': 1, 'attrs': {'href': 'set'}, 'style': {'display': 'block'}, 'bounds': flat, 'children': [3]},
                        3: {'tag': 'b', 'up': 2, 'style': {'display': 'inline'}, 'bounds': flat}}
            return off_screen.box_off_screen(made(elements), 2, {**AT, 'pageX': scroll_x, 'pageY': scroll_y}, True)
        self.assertTrue(off(0, 2000))
        self.assertTrue(off(2000, 0))
        self.assertFalse(off(0, 0))

    def test_an_input_button_of_no_size_is_on_the_screen_by_its_words(self):
        def off(**attrs):
            return off_screen.box_off_screen(made({1: {'tag': 'input', 'attrs': attrs, 'style': {'display': 'inline-block'}, 'bounds': [10, 10, 0, 0]}}), 1, AT, True)
        self.assertFalse(off(type='submit', value='set'))
        self.assertTrue(off(type='submit', value=''))
        unsized = {'tag': 'input', 'attrs': {'type': 'submit', 'value': 'set'}, 'style': {'display': 'inline-block', 'font-size': '0px'}, 'bounds': [10, 10, 0, 0]}
        self.assertTrue(off_screen.box_off_screen(made({1: unsized}), 1, AT, True))

    def test_a_turned_box_is_as_far_off_as_its_matrix_maps_the_scroll(self):
        def off(transform, scrolled):
            dom = made({1: {'tag': 'button', 'style': {'position': 'fixed', 'transform': transform}, 'bounds': [750, 300 + scrolled, 40, 110]}})
            return off_screen.box_off_screen(dom, 1, {**AT, 'pageY': scrolled}, True)
        self.assertTrue(off('matrix(0, -1, 1, 0, 0, 0)', 1500))
        self.assertFalse(off('matrix(0, -1, 1, 0, 0, 0)', 0))
        self.assertFalse(off('matrix(1, 0, 0, 1, -5, 0)', 1500))
        self.assertTrue(off('matrix3d(0, -1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)', 1500))

    def test_an_input_button_with_words_holds_them(self):
        def written(tag='input', **attrs): return off_screen.writes_its_value({'tag': tag, 'attrs': attrs})
        self.assertTrue(written(type='submit', value='Search'))
        self.assertTrue(written(type='Submit'))
        self.assertTrue(written(type='reset'))
        self.assertTrue(written(type='button', value='Go'))
        self.assertFalse(written(type='button'))
        self.assertFalse(written(type='submit', value=None))
        self.assertFalse(written(type='text', value='Search'))
        self.assertFalse(written(tag='button', type='submit', value='Search'))

    def test_a_frames_document_is_off_where_a_frame_above_it_is_in_the_tree_at_the_key(self):
        def tree(t, document=False, inner=False, outer=False, top=None, scrolled=0):
            def part(uid, role, off, *held): return {'uid': uid, 'ix': uid, 'role': role, 'state': {'offscreen': True} if off else {}, 'childrenIx': list(held)}
            nodes = [part(0, 'rootWebArea', False, 1), part(1, 'iframe', outer, 2), part(2, 'rootWebArea', False, 3), part(3, 'iframe', inner, 4), part(4, 'rootWebArea', document)]
            if top is not None: nodes[1]['location'], nodes[3]['location'] = {'left': 10, 'top': top, 'width': 300, 'height': 150}, {'left': 0, 'top': 0, 'width': 300, 'height': 150}
            return {'t': t, 'nodes': nodes, 'viewport': {**AT, 'pageY': scrolled}}
        def off(*trees): return off_screen.off_in_tree(list(trees), {'uid': 4}, {'t': 1000})
        self.assertTrue(off(tree(0, outer=True)))      # the nearest frame element is on its outer frame's screen, and that frame is not on the page's
        self.assertTrue(off(tree(0, inner=True)))
        self.assertFalse(off(tree(0, document=True)))      # the document's own walk takes its scroll off it
        self.assertFalse(off(tree(0)))
        self.assertTrue(off(tree(0, outer=True), tree(2000)))      # a later tree shows what a later key scrolled to
        self.assertFalse(off(tree(0), tree(2000, outer=True)))
        self.assertTrue(off(tree(2000, outer=True)))      # no tree at the key
        self.assertTrue(off(tree(0, top=100, scrolled=1500)))      # above the window: nothing scrolls to it
        self.assertFalse(off(tree(0, top=1550, scrolled=1500)))

    def test_a_matrix_said_of_a_box_that_takes_none_maps_no_scroll(self):
        def off(display, tag='a'):
            dom = made({1: {'tag': tag, 'style': {'display': display, 'transform': 'matrix(-1, 0, 0, -1, 0, 0)'}, 'bounds': [100, 1800, 60, 18]}})
            return off_screen.box_off_screen(dom, 1, {**AT, 'pageY': 1500}, True)
        self.assertFalse(off('inline'))
        self.assertTrue(off('block'))
        self.assertTrue(off('inline', tag='img'))

    def test_what_keeps_a_box_in_the_tree(self):
        plain = {'position': 'static', 'overflow-x': 'clip', 'overflow-y': 'clip', 'display': 'block'}
        def ignored(tag='div', attrs=(), inline=False, beside=1, **style):
            return off_screen.is_ignored({'tag': tag, 'attrs': dict(attrs), 'style': {**plain, **{name.replace('_', '-'): value for name, value in style.items()}}}, lambda: inline, lambda: beside)
        self.assertTrue(ignored())
        for kept in (dict(tag='li'), dict(attrs={'id': None}), dict(attrs={'role': 'group'}), dict(attrs={'aria-label': 'set'}), dict(attrs={'title': 'set'}), dict(attrs={'tabindex': None}),
                     dict(attrs={'onclick': None}), dict(tag='a', attrs={'href': None}), dict(tag='a', attrs={'name': 'set'}), dict(attrs={'contenteditable': ''}), dict(position='relative'),
                     dict(overflow_x='hidden'), dict(overflow_y='scroll'), dict(inline=True), dict(display='inline-block', beside=2)):
            self.assertFalse(ignored(**kept), kept)
        for gone in (dict(tag='span', inline=True, position='absolute'), dict(display='inline-block', beside=1), dict(display='flex', inline=True), dict(attrs={'title': None}),
                     dict(attrs={'role': 'none'}), dict(tag='p', attrs={'role': 'presentation'}), dict(attrs={'contenteditable': 'false'})):
            self.assertTrue(ignored(**gone), gone)
        self.assertFalse(ignored(tag='p', attrs={'role': 'none', 'tabindex': None}))
        self.assertTrue(ignored(tag='img', attrs={'alt': None}))      # `alt=""`, as a snapshot holds it
        self.assertFalse(ignored(tag='img'))
        self.assertFalse(ignored(tag='img', attrs={'alt': 'set'}))

    def test_what_is_laid_out_in_a_box_is_read_through_what_has_no_box(self):
        def inline_only(*children):
            elements = {1: {'tag': 'div', 'children': [number for number, _ in children]}, **{number: element for number, element in children}}
            for number, element in list(elements.items()):
                for grandchild, inner in element.pop('held', ()):
                    elements[grandchild] = inner; element.setdefault('children', []).append(grandchild)
            return made(elements).holds_only_inline(1)
        words = {'tag': '#text', 'text': 'w', 'bounds': [0, 0, 9, 9]}
        block = {'tag': 'p', 'style': {'display': 'block'}, 'bounds': [0, 0, 9, 9]}
        self.assertTrue(inline_only((2, dict(words))))
        self.assertFalse(inline_only())
        self.assertFalse(inline_only((2, dict(words)), (3, dict(block))))
        self.assertTrue(inline_only((2, dict(words)), (3, {**block, 'style': {'display': 'block', 'float': 'left'}})))
        self.assertTrue(inline_only((2, dict(words)), (3, {**block, 'style': {'display': 'block', 'position': 'absolute'}})))
        self.assertTrue(inline_only((2, {'tag': 'span', 'held': [(4, dict(words))]})))
        self.assertFalse(inline_only((2, {'tag': 'div', 'held': [(4, dict(block))]})))
        self.assertTrue(inline_only((2, {'tag': 'span', 'held': []}), (3, dict(words))))
        self.assertTrue(inline_only((2, {'tag': '#text', 'text': ' ', 'bounds': [0, 0, 1, 1]}), (3, dict(words))))

    def test_a_pseudo_element_is_no_element_beside_a_box(self):
        dom = made({1: {'tag': 'div', 'children': [2, 3, 4]}, 2: {'tag': 'div', 'up': 1, 'style': {**self.CLIP, 'display': 'inline-block'}, 'bounds': [0, 0, 1, 1]},
                    3: {'tag': 'div', 'up': 1, 'pseudo': 'after'}, 4: {'tag': '#text', 'up': 1}})
        self.assertTrue(dom.is_ignored(2))

    def test_an_ignored_box_is_no_box_to_measure_from(self):
        style = dict(self.CLIP)
        def off(attrs):
            return off_screen.box_off_screen(made({1: {'tag': 'div', 'attrs': attrs, 'style': style, 'bounds': [0, 0, 100, 50], 'children': [2]},
                                                   2: {'tag': 'a', 'up': 1, 'attrs': {'href': 'set'}, 'style': {'display': 'block'}, 'bounds': [200, 0, 40, 20]}}), 2, AT)
        self.assertFalse(off({}))
        self.assertTrue(off({'id': 'set'}))

    def test_inside_a_box_scaled_to_nothing_the_boxes_as_laid_out_clip(self):
        def off(left, top=0, clips='hidden', said=True):
            def point(**rest): return {'style': {'display': 'block'}, 'bounds': [500, 0, 0, 0], **rest}
            elements = {1: point(tag='a', up=2, attrs={'href': 'set'}), 2: point(tag='div', up=3, style={'display': 'block', 'position': 'relative', 'overflow-x': clips, 'overflow-y': clips}),
                        3: point(tag='div', style={'display': 'block', 'position': 'fixed', 'overflow-x': 'hidden', 'overflow-y': 'hidden', 'scale': '0'})}
            if said:
                for number, box in ((1, [left, top, 40, 20]), (2, [0, 0, 300, 200]), (3, [0, 0, 300, 200])): elements[number]['unscaled'] = box
            return off_screen.box_off_screen(made(elements), 1, AT, True)
        self.assertTrue(off(-300))
        self.assertTrue(off(0, top=320))
        self.assertFalse(off(0))
        self.assertFalse(off(-20))      # half inside
        self.assertFalse(off(-300, said=False))      # a tree says no box as laid out
        def inner(clips):
            def point(box, **rest): return {'style': {'display': 'block'}, 'bounds': [500, 0, 0, 0], 'unscaled': box, **rest}
            held = {'display': 'block', 'position': 'relative', 'overflow-x': clips, 'overflow-y': clips}
            panel = {'display': 'block', 'position': 'fixed', 'overflow-x': 'hidden', 'overflow-y': 'hidden'}
            return off_screen.clipped_unscaled(made({1: point([150, 0, 40, 20], tag='a', up=2, attrs={'href': 'set'}), 2: point([0, 0, 100, 100], tag='div', up=3, style=held), 3: point([0, 0, 300, 200], tag='div', style=panel)}), 1)
        self.assertTrue(inner('hidden'))
        self.assertFalse(inner('visible'))
        read = Dom.of_reading([{'tag': 'a', 'attrs': {}, 'style': {}, 'up': None, 'children': [], 'unscaled': [1, 2, 3, 4]}])
        self.assertEqual(read.get(0)['unscaled'], [1, 2, 3, 4])

    def test_a_box_scaled_to_nothing_is_flat_on_the_axis(self):
        for style, flat in (({}, [False, False]), ({'scale': 'none', 'transform': 'none'}, [False, False]), ({'scale': '0'}, [True, True]), ({'scale': '0 1'}, [True, False]),
                            ({'scale': '1 0'}, [False, True]), ({'scale': '0.5'}, [False, False]), ({'transform': 'matrix(0, 0, 0, 1, 5, 5)'}, [True, False]),
                            ({'transform': 'matrix(1, 0, 0, 0, 5, 5)'}, [False, True]), ({'transform': 'matrix(0, 1, -1, 0, 0, 0)'}, [False, False]),
                            ({'transform': 'matrix3d(1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)'}, [False, True])):
            self.assertEqual(list(off_screen.flat_axes(style)), flat, style)

    def test_a_clip_inside_a_box_scaled_to_nothing_leaves_no_strip(self):
        def off(scale, left):
            across, down = scale.split()[0], scale.split()[-1]
            box = [left, 100, 0 if across == '0' else 40, 0 if down == '0' else 20]
            return off_screen.box_off_screen(made({1: {'tag': 'div', 'attrs': {'id': 'set'}, 'style': {**self.CLIP, 'scale': scale}, 'bounds': box, 'children': [2]},
                                                   2: {'tag': 'a', 'up': 1, 'attrs': {'href': 'set'}, 'style': {'display': 'block'}, 'bounds': list(box)}}), 2, AT)
        self.assertTrue(off('0', 10))       # no size left, in the window
        self.assertFalse(off('0', 948))      # past the right edge: a strip across, and none down
        self.assertFalse(off('1 0', 10))      # no height and a width: not both gone
        self.assertTrue(off('0 1', 948))       # past the right edge with a height: the strip has both sides

    def test_a_box_scaled_to_nothing_is_not_looked_for_among_what_it_holds(self):
        dom = made({1: {'tag': 'a', 'attrs': {'href': 'set'}, 'style': {'display': 'block', 'scale': '0'}, 'bounds': [10, 100, 0, 0], 'children': [2]},
                    2: {'tag': 'span', 'up': 1, 'style': {'display': 'block'}, 'bounds': [10, 100, 40, 20]}})
        self.assertTrue(off_screen.box_off_screen(dom, 1, AT))


if __name__ == '__main__': unittest.main()
