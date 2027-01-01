"""A11-1169: a formula is said as NVDA says it, by NVDA's own MathCAT provider, from the MathML Chromium gives it (the element's inner HTML).

The words expected are the fleet's: `results/dev-loop/a11-1169/boxes-words.json`, what NVDA 2026.3.2 with Edge said of the 21 pages of our own beside it. `fixtures/a11-1169/pages.json.gz` is what a browser told of
each of those pages (`results/dev-loop/a11-1169/snapshot_pages.py`), converted and read here as a run's sweep reads a page. That part needs the emulator's virtualenv and NVDA's source (`setup.sh`, or the bundle)."""
import gzip, json, pathlib, re, subprocess, sys, tempfile, types, unittest
from unittest import mock

import axtree, focus_tree, node_facts, page_dom
from test_replay import DOWNLOADS, HAVE, HERE, PYTHON, ROOT, replay_file

sys.path.insert(0, str(ROOT / 'emu'))
import mathcat_standin      # noqa: E402

PAGES = HERE / 'fixtures' / 'a11-1169' / 'pages.json.gz'
BOXES = HERE.parent / 'results' / 'dev-loop' / 'a11-1169' / 'boxes-words.json'
RAWS = json.loads(gzip.decompress(PAGES.read_bytes()))

READ = r"""
import gzip, json, os, sys
os.environ['EMU_FLEET_VOICES'] = '1'
sys.path[:0] = [%(here)r, %(emu)r]
import axtree, sweeper
from predictor.nvda import boot_nvda
modules = boot_nvda()
spy = modules.driver.SPY
out = {}
for name, raw in json.loads(gzip.open(%(pages)r).read()).items():
    snap = axtree.Converter().convert(raw); snap['t'] = 0
    start = len(spy.sequences)
    sweeper.start_from()
    sweeper.read_through_of(snap, modules, 60)
    said = spy.text_since(start).split('\n')
    found = sweeper.sweep_snapshot(snap, modules)
    stops = []
    for node in snap['nodes']:
        if not node['state'].get('focusable') or node['role'] == 'rootWebArea': continue
        node['state']['focused'] = True
        sweeper.start_from()
        doc = modules.livepage.LivePage(session=sweeper.SweepSession(snap))
        doc.focus_ix = node['ix']; doc.gain_focus(); modules.driver._flush()
        stops.append(modules.driver.press(doc.b, 'nvda+tab'))
    out[name] = {'read-through': said, **found['lists'], 'Tab': stops, 'errors': found['errors']}
import libmathcat_py
out['preferences'] = {key: libmathcat_py.GetPreference(key) for key in ('SpeechStyle', 'Language', 'BrailleCode')}
print(json.dumps(out))
"""


def phrases(lines):
    """Each line as its words: the fleet's record joins the parts of an utterance with ", " and the spy with spaces, so neither tells where a part ends. A line said again at once is the walk at the end of the page."""
    said = [re.findall(r'[^\s,]+', line) for line in lines]
    return [line for i, line in enumerate(said) if line and (not i or line != said[i - 1])]


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AsTheBoxesSaidThem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script = READ % {'here': str(HERE), 'emu': str(ROOT / 'emu'), 'pages': str(PAGES)}
        out = subprocess.run([str(PYTHON), '-I', '-c', script], capture_output=True, text=True, env={'EMU_DOWNLOADS': str(DOWNLOADS), 'PATH': '/usr/bin:/bin'}, timeout=300)
        if out.returncode: raise RuntimeError(out.stderr[-3000:])
        cls.said = json.loads(out.stdout.splitlines()[-1])
        cls.boxes = json.loads(BOXES.read_text())

    def test_every_page_of_the_boxes_is_one_that_is_read(self):
        self.assertEqual(sorted(RAWS), sorted(self.boxes))

    def test_every_made_page_is_said_as_the_boxes_said_it(self):
        for name, heard in self.boxes.items():
            for channel, lines in heard.items():
                with self.subTest(page=name, channel=channel):
                    self.assertEqual(phrases(self.said[name].get(channel, [])), phrases(lines))
            with self.subTest(page=name):
                self.assertEqual(self.said[name]['errors'], [])

    def test_the_style_nvda_picks_is_the_one_it_picks_on_windows(self):
        self.assertEqual(self.said['preferences'], {'SpeechStyle': 'ClearSpeak', 'Language': 'en', 'BrailleCode': 'UEB'})

    def test_a_formula_mathcat_refuses_is_said_so_and_the_next_line_is_read(self):
        said = [' '.join(line) for line in phrases(self.said['refused']['read-through'])]
        self.assertEqual(said[1:], ['Then', 'Invalid math formatting found', 'follows', 'The next line.'])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheRecordedSession(unittest.TestCase):
    """`fixtures/a11-1169/session.jsonl.gz` (`results/dev-loop/a11-1169/record_session.cjs`): a run of the runtime over a page with formulas, which the keep lists are traced on."""

    def test_the_formulas_of_a_run_are_said_where_it_reads_and_where_it_sweeps(self):
        records = replay_file(HERE / 'fixtures' / 'a11-1169' / 'session.jsonl.gz')['records']
        self.assertEqual([r['text'] for r in records if r.get('cause') == 'focus'], ['The, , 1 half, , , , math, rule, same page, link'])
        self.assertEqual(next(r['lists']['links'] for r in records if r['kind'] == 'sweep'), ['The, , 1 half, , , , math, rule, same page, link'])


def snapshot(*children, name='MATH'):
    """A DOMSnapshot of a `<div>` (backend 1) that holds `children`, each `(nodeType, nodeName, value, attributes, *children)`."""
    strings, rows = [], []

    def s(word):
        if word not in strings: strings.append(word)
        return strings.index(word)

    def add(node, parent):
        kind, tag, value, attrs, *inside = node
        ix = len(rows); rows.append((parent, kind, s(tag), s(value), [s(x) for pair in attrs.items() for x in pair]))
        for child in inside: add(child, ix)

    add((1, name, '', {}, *children), -1)
    nodes = {'parentIndex': [r[0] for r in rows], 'nodeType': [r[1] for r in rows], 'nodeName': [r[2] for r in rows], 'nodeValue': [r[3] for r in rows],
             'attributes': [r[4] for r in rows], 'backendNodeId': list(range(1, len(rows) + 1))}
    return page_dom.Dom.of({'dom': {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': {'nodeIndex': [], 'styles': [], 'bounds': [], 'text': []}}]}, 'page': {}, 'listeners': ()})


def text(words): return (3, '#text', words, {})


class TheInnerHtml(unittest.TestCase):
    def test_a_comment_an_escape_a_void_element_and_a_no_break_space(self):
        dom = snapshot((1, 'mi', '', {'data-a': '"&<>\xa0', 'hidden': ''}, text('x')), (8, '#comment', ' c ', {}), (1, 'mtext', '', {}, text('a\xa0&<>"'), (1, 'BR', '', {}), (1, 'IMG', '', {'alt': 'y'})),
                       (1, 'annotation-xml', '', {}, (1, 'foreignObject', '', {})), name='math')
        self.assertEqual(dom.inner_html(1), '<mi data-a="&quot;&amp;&lt;&gt;&nbsp;" hidden="">x</mi><!-- c --><mtext>a&nbsp;&amp;&lt;&gt;"<br><img alt="y"></mtext><annotation-xml><foreignObject></foreignObject></annotation-xml>')

    def test_the_text_of_an_html_style_is_not_escaped_and_that_of_a_mathml_one_is(self):
        self.assertEqual(snapshot((1, 'STYLE', '', {}, text('a>b')), (1, 'style', '', {}, text('a>b'))).inner_html(1), '<style>a>b</style><style>a&gt;b</style>')

    def test_a_pseudo_element_and_a_shadow_tree_are_no_part_of_it(self):
        dom = snapshot((1, '::before', '', {}, text('before')), (1, 'mrow', '', {}, text('shadowed')), text('kept'), name='math')
        before, shadowed = dom.get(1)['children'][:2]
        dom.get(before)['pseudo'] = 'before'; dom.get(shadowed)['shadow'] = True
        self.assertEqual(dom.inner_html(1), 'kept')


class AFormulaThePageChanges(unittest.TestCase):
    """The incremental reading brings the tree it holds up to date (`Converter.patch`): a formula's MathML is of the elements as they are now, not as they were first read."""

    def patched(self, change):
        raw = json.loads(json.dumps(RAWS['inline-fraction']))
        raw['_dom'] = dom = page_dom.Dom.of(raw)
        converter = axtree.Converter()
        before = converter.convert(raw, retain=True)
        number = next(backend for backend in dom.elements if dom.get(backend)['tag'] == 'mn')
        change(dom, number)
        after = converter.patch({n['nodeId']: n for n in raw['ax']}, set(), [number], dom, raw['page'], raw['viewport'])
        return [next(n['mathContent'] for n in tree['nodes'] if n['role'] == 'mathMLMath') for tree in (before, after)]

    def test_an_attribute_alone(self):
        before, after = self.patched(lambda dom, number: dom.get(number)['attrs'].update({'data-unit': 'half'}))
        self.assertNotIn('data-unit', before)
        self.assertEqual(after, before.replace('<mn>', '<mn data-unit="half">', 1))

    def test_its_text(self):
        def change(dom, number): dom.get(dom.get(number)['children'][0])['text'] = '7'
        before, after = self.patched(change)
        self.assertEqual(after, before.replace('<mn>1</mn>', '<mn>7</mn>'))


class AFormulaInTheListThatHoldsTheFocus(unittest.TestCase):
    """The part of the tree taken as the focus reaches a link (`focus_tree.capture`, A11-663) is made from `DOM.describeNode` and not from a snapshot: a formula beside the link has its MathML there too."""

    def test_its_mathml_is_made_of_what_the_browser_described(self):
        def element(backend, name, *children, kind=1, value=''):
            return {'backendNodeId': backend, 'nodeName': name, 'nodeType': kind, 'nodeValue': value, 'attributes': [], 'children': list(children)}

        def node(backend, role, *children, parent=None):
            number = next(n for n, name in node_facts.ROLES.items() if name == role)
            return {'nodeId': str(backend), 'ignored': False, 'chromeRole': {'value': number}, 'backendDOMNodeId': backend, 'name': {'value': ''}, 'childIds': [str(c) for c in children], **({'parentId': str(parent)} if parent else {})}

        formula = element(15, 'math', element(18, '#comment', kind=8, value=' c '), element(16, 'mn', element(17, '#text', kind=3, value='7')))
        described = {'node': element(10, 'UL', element(11, 'LI', element(12, 'A')), element(14, 'LI', formula))}
        above = {'nodes': [node(1, 'rootWebArea', 10), node(10, 'list', 11, 14, parent=1)]}
        subtree = {'nodes': [node(10, 'list', 11, 14, parent=1), node(11, 'listItem', 12, parent=10), node(12, 'link', parent=11), node(14, 'listItem', 15, parent=10), node(15, 'mathMLMath', parent=14)]}
        taken = focus_tree.capture(12, above, subtree, described)
        self.assertEqual([n['mathContent'] for n in taken['nodes'] if 'mathContent' in n], ['<!-- c --><mn>7</mn>'])


class AStartWithNoLibrary(unittest.TestCase):
    def test_it_fails_and_names_setup(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(sys.modules, {'NVDAState': types.SimpleNamespace(ReadPaths=types.SimpleNamespace(mathCATDir=empty))}):
            with self.assertRaisesRegex(RuntimeError, r'libmathcat_py\.so, Rules missing.*setup\.sh'):
                mathcat_standin.start()


class ACLibraryOlderThanTheMathProviderNeeds(unittest.TestCase):
    """The upstream library needs glibc 2.34, which Debian 11 has not: the runtime starts all the same, and says that formulas are not said."""

    def start(self, error):
        class Refuses:
            def find_spec(self, name, path=None, target=None):
                if name == 'mathPres' or name.startswith('mathPres.'): raise ImportError(error)

        with tempfile.TemporaryDirectory() as assets:
            (pathlib.Path(assets) / 'libmathcat_py.so').touch(); (pathlib.Path(assets) / 'Rules').mkdir()
            modules = {'NVDAState': types.SimpleNamespace(ReadPaths=types.SimpleNamespace(mathCATDir=assets)), 'gui': types.SimpleNamespace(blockAction=types.SimpleNamespace())}
            with mock.patch.dict(sys.modules, modules), mock.patch.object(sys, 'meta_path', [Refuses(), *sys.meta_path]), mock.patch.object(sys, 'path', list(sys.path)), mock.patch.object(sys, 'stderr') as stderr:
                mathcat_standin.start()
        return ''.join(call.args[0] for call in stderr.write.call_args_list)

    def test_the_start_goes_on_and_says_what_is_lost(self):
        self.assertIn('formulas are not said', self.start("/lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.34' not found"))

    def test_any_other_library_that_does_not_load_ends_the_start(self):
        with self.assertRaisesRegex(ImportError, 'undefined symbol'): self.start('undefined symbol: PyInit')
