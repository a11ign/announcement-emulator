"""A11-1158: NVDA renders the node an event names alone, so what a named link told it, to leave out the unlabelled graphics (gecko_ia2.cpp:1043-1046), is not told: an image with no name under it has a space
(1310-1326), until something above it is rendered again (rules.md `rendered-alone`). Chromium makes the image of a `::before` or `::after` anew when the pseudo-element is restyled.

The pages of `sample-suite/pages/a11-1158/` cross what drew the image, the pseudo-element's `display`, what holds it and what happens after the load. `fixtures/a11-1158/nvda.json` is what the fleet's NVDA 2026.3.2 said
of them (fj-20261230T085401Z-19cc29 for `still`, fj-20261230T091651Z-32f89e for `late`, `again` and `told`; two passes alike), and `<page>.json.gz` and `<page>-first.json.gz` are DevTools reads of each in Chromium 160 (`read.py`)."""
import collections, copy, functools, glob, gzip, importlib.util, json, os, shutil, subprocess, tempfile, threading, types, unittest
from unittest import mock

import axtree
import incremental
import page_raw
from node_facts import REMADE, RENDERED_ALONE
from page_dom import Dom
from predictor import read_again
from predictor.predictor import Predictor
from test_a11_1083_graphics import LISTS, SAY
from test_empty_load_sweep import root, snapshot
from test_node_loss import StandInNvda, node as flat_node
from test_a11_883_clickable import node, tree
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, 'fixtures', 'a11-1158')
PAGES_DIR = os.path.join(HERE, '..', 'sample-suite', 'pages', 'a11-1158')
PAGES = ('still', 'soon', 'late', 'again', 'told')
FIRST = ('soon', 'late')      # the pages whose end is also read by a visit's first read, after its steps (not `again` nor `told`: by then NVDA has been told of what the page cannot say, a link or an element with no pseudo-element)


def reads(name):
    with gzip.open(os.path.join(FIXTURES, f'{name}.json.gz'), 'rt') as f: return json.load(f)


def last_tree(raws):
    """The tree of the last of a visit's reads, marked as the predictor marks each after the one before."""
    converter, before = axtree.Converter(), None
    for raw in raws:
        snap = dict(converter.convert(raw), t=0, sel=None, page=1)
        read_again.keep_rendered_alone(before, snap)
        before = snap
    return before


def said(trees):
    out = subprocess.run([str(PYTHON), '-I', '-c', SAY, HERE], input=json.dumps(trees), cwd=HERE, capture_output=True, text=True, timeout=900, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    if out.returncode: raise RuntimeError(out.stderr[-2000:])
    return json.loads(out.stdout.splitlines()[-1])


def marked(*trees):
    """The uids marked rendered alone in the last of `trees`, read one after another."""
    kept = [copy.deepcopy(made) for made in trees]
    for before, after in zip([None, *kept], kept): read_again.keep_rendered_alone(before, after)
    return {n['uid'] for n in kept[-1]['nodes'] if n.get(RENDERED_ALONE)}


def icon(ax_id, uid=4): return node(uid, 'image', axId=ax_id)


def linked(*kids, name='a'): return tree(node(1, 'link', *kids, name=name))


def boxed(ax_id, name='a'): return linked(node(3, 'genericContainer', icon(ax_id)), name=name)      # uid 3: the `::after` that is in the tree


class TheMark(unittest.TestCase):
    def test_a_pseudo_element_whose_image_was_made_anew_is_marked_and_not_the_link(self):
        self.assertEqual(marked(boxed('-1'), boxed('-2')), {3})

    def test_an_image_that_is_the_same_marks_nothing(self):
        self.assertEqual(marked(boxed('-1'), boxed('-1')), set())

    def test_the_mark_lasts_from_tree_to_tree(self):
        self.assertEqual(marked(boxed('-1'), boxed('-2'), boxed('-2')), {3})

    def test_the_link_rendered_again_drops_it(self):
        self.assertEqual(marked(boxed('-1'), boxed('-2'), boxed('-2', name='b')), {1})

    def test_where_the_link_holds_the_image_the_link_is_marked_which_tells_its_own_children(self):
        self.assertEqual(marked(linked(icon('-1')), linked(icon('-2'))), {1})

    def test_a_box_with_no_element_that_was_made_anew_has_the_link_rendered(self):
        anew = lambda box, image: linked(node(3, 'genericContainer', icon(image), axId=box))      # `display: flex`: the `::after` is left out, and its anonymous box is made anew with the image
        self.assertEqual(marked(anew('-1', '-2'), anew('-3', '-4')), {1})

    def test_an_element_that_is_told_something_is_marked_itself(self):
        self.assertEqual(marked(linked(node(4, 'image')), linked(node(4, 'image', liveBusy=True))), {4})

    def test_a_node_with_no_graphic_in_it_is_not_marked(self):
        self.assertEqual(marked(linked(node(4, 'staticText', name='a')), linked(node(4, 'staticText', name='b'))), set())
        self.assertEqual(marked(linked(node(4, 'image', name='n')), linked(node(4, 'image', name='n', liveBusy=True))), set())

    def test_what_is_named_under_a_node_that_is_rendered_again_is_not_marked(self):
        self.assertEqual(marked(boxed('-1'), boxed('-2', name='b')), {1})

    def test_the_first_tree_of_a_loaded_page_takes_the_pages_note(self):
        noted = linked(node(3, 'genericContainer', icon('-1'), **{REMADE: True}))
        self.assertEqual(marked(noted), {3})
        self.assertEqual(marked(linked(node(3, 'genericContainer', icon('-1')))), set())

    def test_the_note_is_taken_after_a_tree_that_was_loading(self):
        loading = tree(); loading['nodes'][0]['docLoaded'] = False
        noted = linked(node(3, 'genericContainer', icon('-1'), **{REMADE: True}))
        self.assertEqual(marked(loading, noted), {3})

    def test_the_note_says_nothing_of_a_later_tree(self):
        noted = linked(node(3, 'genericContainer', icon('-1'), **{REMADE: True}))
        self.assertEqual(marked(boxed('-1'), noted), set())
        self.assertEqual(marked(boxed('-1'), noted, boxed('-1')), set())

    def test_a_list_read_after_a_silent_change_still_has_it(self):
        trees = [copy.deepcopy(made) for made in (boxed('-1'), boxed('-2'))]
        read_again.keep_read_words(*trees)
        self.assertEqual({n['uid'] for n in trees[1]['nodes'] if n.get(RENDERED_ALONE)}, {3})


class ThePredictor(StandInNvda):
    """Each tree the predictor is given is marked, the first of a page and of another document among them."""

    def marked_after(self, *trees):
        predictor = Predictor(lambda record: None)
        for t, made in enumerate(trees): predictor.on_snapshot(made(1000 * (t + 1)))
        return {n['uid'] for n in predictor.pages[1].last['nodes'] if n.get(RENDERED_ALONE)}

    @staticmethod
    def shown(document=0, **noted):
        def made(t):
            top = root([1]); top['uid'] = document
            return snapshot([top, flat_node(1, 'link', 'words', childrenIx=[2]), flat_node(2, 'image', **noted)], t)
        return made

    def test_the_first_tree_of_a_page_takes_the_pages_note(self):
        self.assertEqual(self.marked_after(self.shown(**{REMADE: True})), {2})

    def test_so_does_the_first_tree_of_another_document(self):
        self.assertEqual(self.marked_after(self.shown(), self.shown(document=9, **{REMADE: True})), {2})

    def test_a_tree_after_it_carries_the_mark(self):
        self.assertEqual(self.marked_after(self.shown(**{REMADE: True}), self.shown()), {2})


class AnIncrementalRead(unittest.TestCase):
    """A restyled pseudo-element that holds an image is read again, so that the id of an image made anew is not kept (`incremental.Reader.drawn_anew`)."""

    def test_a_read_asks_for_the_restyled_pseudo_element_that_holds_an_image(self):
        ax = {'p1': {'childIds': ['-1']}, '-1': {'role': {'value': 'image'}}}
        held = types.SimpleNamespace(ax=ax, node_of={1: 'p1'}, dom=types.SimpleNamespace(get={1: {'pseudo': 'after'}}.get), probe={'forms': [], 'active': -1}, controls=[])
        reader, asked = incremental.Reader(), []
        reader.page = held
        stubs = {'restyle': lambda page, probe: {1}, 'rewrite': lambda page, probe: [], 'nodes_to_read': lambda probe, changed, softened: [7],
                 'read_nodes': lambda call_many, targets, below: asked.extend(targets), 'convert_again': lambda reshaped, restyled, state: None}
        with mock.patch.multiple(reader, **stubs): reader.update(None, {'forms': [], 'active': -1}, None)
        self.assertEqual(asked, [1, 7])

    def test_the_pages_note_is_no_difference_from_a_read_from_scratch(self):
        held = {'nodes': [{'ix': 0, 'role': 'image', REMADE: True}]}
        self.assertEqual(incremental.differences({'nodes': [{'ix': 0, 'role': 'image'}]}, held), [])

    def test_only_a_pseudo_element_that_holds_an_image_of_no_element_is_read_again(self):
        ax = {'p1': {'childIds': ['box']}, 'box': {'childIds': ['-1']}, '-1': {'role': {'value': 'image'}}, 'p2': {'childIds': ['-2']}, '-2': {'role': {'value': 'StaticText'}},
              'p3': {'childIds': ['img']}, 'img': {'role': {'value': 'image'}, 'backendDOMNodeId': 9}, 'e': {'childIds': ['-1']}}
        elements = {1: {'pseudo': 'after'}, 2: {'pseudo': 'after'}, 3: {'pseudo': 'before'}, 4: {}, 5: {'pseudo': 'after'}}
        page = types.SimpleNamespace(ax=ax, node_of={1: 'p1', 2: 'p2', 3: 'p3', 4: 'e'}, dom=types.SimpleNamespace(get=elements.get))
        self.assertEqual(incremental.Reader.drawn_anew(page, {1, 2, 3, 4, 5}), {1})


class TheStandIn(unittest.TestCase):
    """`emu/standin.py` renders from a marked node with no word from above to leave out an unlabelled graphic."""

    @unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
    def test_a_marked_node_in_a_named_link_has_a_space_for_its_image(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', RENDER, os.path.join(HERE, '..', '..', 'emu')], capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1]), [['words '], ['words ', ' ']])


RENDER = """import json, sys
sys.path.insert(0, sys.argv[1])
import standin

def texts(node): return [node.text] if hasattr(node, 'text') else [each for kid in node.kids for each in texts(kid)]

said = []
for mark in (False, True):
    flat = [{'ix': 0, 'depth': 0, 'role': 'rootWebArea', 'state': {}, 'childrenIx': [1]},
            {'ix': 1, 'depth': 1, 'role': 'link', 'state': {'linked': True, 'focusable': True}, 'url': '/a', 'name': 'words', 'childrenIx': [2, 3]},
            {'ix': 2, 'depth': 2, 'role': 'staticText', 'state': {}, 'name': 'words '},
            {'ix': 3, 'depth': 2, 'role': 'genericContainer', 'state': {}, 'display': 'block', 'childrenIx': [4], **({'renderedAlone': True} if mark else {})},
            {'ix': 4, 'depth': 3, 'role': 'image', 'state': {}}]
    said.append(texts(standin.Builder(standin.build_platform_tree(flat)).build().root))
print(json.dumps(said))"""


# `soon` restyles before the boxes' NVDA+F5 rebuilds their buffer (make_pages.py), so their words for it are of another state; after that key it is as `late` is
BOXES = {'soon': 'late'}
CUT = {'still': 1, 'late': 1}      # links the boxes' sweep stopped short of at its budget (both passes say `links` is incomplete)
# The one case Foresay misses, as it says it. An `<img>` given an `aria-description` is rendered again on the boxes, and so named from its `src`; Chromium's source sends a UI Automation event alone for a description
# (A11-1055, `read_again.RAISES_AN_EVENT`), and no line was found that says what else the boxes' browser sends (rules.md `rendered-alone`).
MISSED = {'words e 2x 0, c, link': 'words e 2x 0, , link', 'c, Unlabelled graphic, told e 2x 0, link': 'Unlabelled graphic, told e 2x 0, link'}


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class NvdaSaysWhatTheBoxesSaid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = [*PAGES, *(f'{name}-first' for name in FIRST)]
        trees = [last_tree(reads(name)) for name in PAGES] + [last_tree([reads(f'{name}-first')]) for name in FIRST]
        cls.said = dict(zip(names, said(trees)))
        with open(os.path.join(FIXTURES, 'nvda.json'), encoding='utf-8') as f: cls.nvda = json.load(f)

    def assert_the_boxes_words(self, name, page):
        """Every list of `name` holds what the boxes said of `page`. The links are compared as a count of each: the boxes' list is entered from where their sweep began."""
        for kind in LISTS:
            with self.subTest(page=name, kind=kind):
                box = [MISSED.get(words, words) for words in self.nvda[page].get(kind, [])]
                said = self.said[name].get(kind, [])
                if kind != 'links': self.assertEqual(said, box); continue
                self.assertEqual(collections.Counter(box) - collections.Counter(said), collections.Counter())
                self.assertEqual(len(said) - len(box), CUT.get(page, 0))

    def test_each_list_of_a_page_read_as_it_changed_is_nvdas(self):
        for name in PAGES: self.assert_the_boxes_words(name, BOXES.get(name, name))

    def test_each_list_of_a_page_first_read_after_it_changed_is_nvdas(self):
        for name in FIRST: self.assert_the_boxes_words(f'{name}-first', BOXES.get(name, name))


def pictures(raw):
    """{the backend id of each `::before` and `::after` with an image of no element in it: the ids Chromium gives what is below it in its tree}."""
    ax, dom = {node['nodeId']: node for node in raw['ax']}, Dom.of(raw)

    def below(node_id):
        node = ax.get(node_id)
        return [] if node is None else [node] + [each for child in node.get('childIds', []) for each in below(child)]
    found = {}
    for node in raw['ax']:
        backend = node.get('backendDOMNodeId')
        if not dom.get(backend).get('pseudo'): continue
        inside = below(node['nodeId'])[1:]
        if any(kid['role']['value'] == 'image' and 'backendDOMNodeId' not in kid for kid in inside): found[backend] = [kid['nodeId'] for kid in inside if 'backendDOMNodeId' not in kid and kid['role']['value'] == 'image']
    return found


def tree_and_dom(call_many):
    ax, dom = call_many([('Accessibility.getFullAXTree', {}), ('DOMSnapshot.captureSnapshot', {'computedStyles': page_raw.STYLES})])
    return {'ax': ax['nodes'], 'dom': dom, 'page': {}}


CHROME = os.environ.get('AE_CHROME') or next(iter(sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')), key=lambda path: int(path.split('chromium-')[1].split('/')[0]), reverse=True)), None)
# what the generated pages have none of: a pseudo-element in an open shadow tree and in a frame of the same origin, one restyled by a custom property alone, one given its image after the load, and one nothing touches
HELD = """<!DOCTYPE html><style>.a::after, .b::after { content: url(pics/a.png); display: inline-block } .late::after { content: ""; display: inline-block } .now .late::after { content: url(pics/a.png) }
.now .a::after { --tone: 1 }</style><a href="/a" class="a">a</a><a href="/b" class="b">b</a><a href="/late" class="late">late</a><div id="host"></div>
<iframe srcdoc="<style>a::after { content: url(pics/a.png); display: inline-block } .now a::after { color: red }</style><a href='/f'>f</a>"></iframe>
<script>
const root = document.getElementById('host').attachShadow({mode: 'open'});
root.innerHTML = '<style>a::after { content: url(pics/a.png); display: inline-block } a.now::after { color: red }</style><a href="/s">s</a>';
const STEPS = [[0, () => { document.body.classList.add('now'); root.querySelector('a').classList.add('now'); document.querySelector('iframe').contentDocument.body.classList.add('now'); }]];
</script>"""


@unittest.skipUnless(CHROME, 'needs a Chromium (AE_CHROME)')
class ThePagesNote(unittest.TestCase):
    """The page's note (LISTENER `__aeTakeRemadeCount`) and the change of Chromium's own id agree."""

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('a11_1158_read', os.path.join(PAGES_DIR, 'read.py')); cls.read = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.read)
        folder = tempfile.mkdtemp(); cls.addClassCleanup(shutil.rmtree, folder, True)
        for name in os.listdir(PAGES_DIR):
            if name.endswith('.html'): shutil.copy(os.path.join(PAGES_DIR, name), folder)
        with open(os.path.join(folder, 'held.html'), 'w', encoding='utf-8') as f: f.write(HELD)
        cls.server = cls.read.serve.server('127.0.0.1', 0); cls.server.RequestHandlerClass = functools.partial(cls.read.serve.Handler, directory=folder)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start(); cls.addClassCleanup(cls.server.shutdown)

    def restyled(self, port, name):
        """The first whole read of the page, its step taken before it."""
        call_many, step = self.open(port, name); step(0)
        return page_raw.fetch(call_many)

    def open(self, port, name): return self.read.visit(port, f'http://127.0.0.1:{self.server.server_address[1]}/{name}.html#hold')

    def test_it_names_each_pseudo_element_whose_image_has_another_id_and_no_other(self):
        with self.read.browser.browser(CHROME) as port:
            call_many, step = self.open(port, 'soon')
            was = pictures(tree_and_dom(call_many))      # not a whole read, which would take the page's note
            step(0)
            after = page_raw.fetch(call_many)
            now = pictures(after)
            anew = {backend for backend in now if now[backend] != was.get(backend)}
            self.assertGreater(len(anew), 30)
            self.assertEqual({backend for backend in now if backend in set(after['remade'])}, anew)

    def test_it_reaches_a_shadow_tree_a_frame_and_an_image_that_came_after_the_load(self):
        with self.read.browser.browser(CHROME) as port:
            after = self.restyled(port, 'held')
            self.assertEqual(len(after['remade']), 4)      # `.a` (a custom property), `.late` (its image), the shadow tree's and the frame's; not `.b`
            tree = axtree.Converter().convert(after)
            self.assertEqual(sum(1 for node in tree['nodes'] if node.get(REMADE)), 4)

    def test_the_first_whole_read_after_the_load_takes_the_note(self):
        with self.read.browser.browser(CHROME) as port:
            call_many, step = self.open(port, 'held')
            page_raw.fetch(call_many); step(0)
            self.assertEqual(page_raw.fetch(call_many)['remade'], [])

    def test_a_frame_that_has_gone_leaves_the_page_readable(self):
        with self.read.browser.browser(CHROME) as port:
            call_many, step = self.open(port, 'held'); step(0)
            call_many([('Runtime.evaluate', {'expression': "document.querySelector('iframe').remove()"})])
            self.assertEqual(len(page_raw.fetch(call_many)['remade']), 3)


if __name__ == '__main__': unittest.main()
