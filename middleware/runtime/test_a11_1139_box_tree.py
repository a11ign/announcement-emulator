"""A11-1139: Foresay run on the buffer a box's NVDA had (agreement/box_tree). Two proofs that the swap itself adds no miss, both with NVDA and skipped without it:

* a round trip: the buffer the stand-in builds of a page made for the test, written out as NVDA's markup and read back by `box_tree`, gives the same words for every line and every quick-navigation key;
* a real record: the add-on's record of a real NVDA over a real Edge (fixtures/a11-1139), where Foresay on the recorded buffers says what that NVDA said."""
import json, os, pathlib, subprocess, sys, unittest

from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
RECORD = HERE / 'fixtures' / 'a11-1139' / 'tree-record.stream.gz'
QUICK_KEYS = ('h', 'k', 'g', 'f', 'b', 'l', 'i', 'd', 't', 'x')

PROBE = r'''
import gzip, json, sys
sys.path[:0] = [%(agreement)r, %(runtime)r]
import box_tree
from predictor.nvda import SweepSession, boot_nvda
modules = boot_nvda()
from predictor.speech_state import start_from
from box_tree import markup, record as records, run
from box_tree.doc import BoxDoc
driver, sweep, L = modules.driver, modules.sweep, modules.driver.L

def node(role, *kids, **raw):
    return (dict({'role': role, 'state': {}, 'nameFrom': 'attribute' if raw.get('name') else 'none'}, **raw), kids)

def words(text): return node('staticText', name=text, nameFrom='contents')
def link(text, url, **raw): return node('link', words(text), name=text, nameFrom='contents', url=url, htmlTag='a', state={'focusable': True, 'linked': True}, display='inline', **raw)

def page():
    return node('rootWebArea',
        node('banner', link('Home page', 'http://x/'), htmlTag='header', display='block'),
        node('heading', words('Generated heading'), name='Generated heading', nameFrom='contents', hierarchicalLevel=2, htmlTag='h2', display='block'),
        node('navigation', node('list', node('listItem', link('First', 'http://x/#one'), htmlTag='li', display='list-item', posInSet=1, setSize=2),
                                        node('listItem', link('Second', 'http://x/two'), htmlTag='li', display='list-item', posInSet=2, setSize=2), htmlTag='ul', display='block', setSize=2), htmlTag='nav', display='block'),
        node('main',
            link('Read \U0001F600 more', 'http://x/more', description='Opens a new tab'),
            node('link', node('image', name='Logo', htmlTag='img', display='inline', url='http://x/logo.png'), url='http://x/l', htmlTag='a', state={'focusable': True, 'linked': True}, display='inline'),
            node('button', htmlTag='button', state={'focusable': True}, display='inline-block'),
            node('checkBox', name='Agree', checked='false', htmlTag='input', state={'focusable': True}, display='inline-block'),
            node('table', node('row', node('columnHeader', words('Town'), htmlTag='th', tableCellRowIndex=0, tableCellColumnIndex=0), htmlTag='tr'),
                          node('row', node('cell', words('Lyon'), htmlTag='td', tableCellRowIndex=1, tableCellColumnIndex=0), htmlTag='tr'), htmlTag='table', display='table', tableRowCount=2, tableColumnCount=1),
            node('iframe', node('rootWebArea', node('paragraph', words('Framed words'), htmlTag='p', display='block'), url='http://x/frame', htmlTag='#document'), name='Advert', htmlTag='iframe', display='inline'),
            htmlTag='main', display='block'),
        url='http://x/', htmlTag='#document', name='Generated page')

def snapshot():
    flat = []
    def add(part, depth):
        raw, kids = part
        flat.append(dict(raw, ix=len(flat) + 1, uid=len(flat) + 1, depth=depth))
        for kid in kids: add(kid, depth + 1)
    add(page(), 0)
    return {'nodes': flat, 'focusIx': -1, 'sel': None, 'url': 'http://x/'}

def walked(doc):
    start_from()
    walker = sweep.Walker(doc, driver)
    said = {'lines': [text for _, _, text in driver.lines(doc.b)]}
    for key in ['downArrow'] + %(keys)r:
        L.VBuf_setSelectionOffsets(doc.b.VBufHandle, 0, 0)
        said[key] = [walker.perform(key) for _ in range(12)]
    return said

def round_trip():
    original = modules.livepage.LivePage(session=SweepSession(snapshot()))
    buffer = L.buffers[original.b._h]
    text = buffer.text(0, buffer.root.length, True)
    ours = walked(original)
    swapped = BoxDoc('http://x/')
    swapped.load(text, None, 0)
    return {'ours': ours, 'swapped': walked(swapped), 'lists': run.whole_lists(records.Record(
        keys=[records.Key(index=0, key=keys[0], phrases=['x'], before={'buffer': 1, 'offset': 0}, now=None) for keys in run.WALK_KEYS.values()],
        buffers={1: text}, costs={}, address='http://x/', captured_at=''))[0]}

def real_record():
    with gzip.open(%(record)r, 'rt', encoding='utf-8') as f: events = [json.loads(line) for line in f]
    record = records.from_events(events)
    return [{'key': p.key.key, 'focusMoved': p.key.focus_moved, 'box': p.key.words, 'swap': p.swap, 'skipped': p.skipped} for p in run.key_by_key(record)]

def putting_back():
    from box_tree import inputs
    original = modules.livepage.LivePage(session=SweepSession(snapshot()))
    buffer = L.buffers[original.b._h]
    text = buffer.text(0, buffer.root.length, True)
    differences = inputs.compare(markup.parse(text.replace('Second', 'Other')), markup.parse(text))
    record = records.Record(keys=[records.Key(index=0, key='k', phrases=['x'], before={'buffer': 1, 'offset': text and buffer.all_text().index('Second') - 1}, now=None)],
                            buffers={1: text}, costs={}, address='http://x/', captured_at='')
    return [run.said_with(record, record.keys[0]), run.said_with(record, record.keys[0], inputs.put_back(differences))]

print('RESULT ' + json.dumps({'round': round_trip(), 'real': real_record(), 'putBack': putting_back()}))
'''


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source")
class TheSwapWithNvda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        probe = PROBE % {'agreement': str(HERE.parent / 'agreement'), 'runtime': str(HERE), 'keys': list(QUICK_KEYS), 'record': str(RECORD)}
        out = subprocess.run([str(PYTHON), '-I', '-c', probe], capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)}, timeout=600)
        line = next((line for line in out.stdout.splitlines() if line.startswith('RESULT ')), None)
        if line is None: raise AssertionError(out.stderr[-4000:])
        cls.result = json.loads(line[len('RESULT '):])

    def test_the_round_trip_says_the_same_on_every_line_and_quick_navigation_key(self):
        ours, swapped = self.result['round']['ours'], self.result['round']['swapped']
        for key in ('lines', 'downArrow', *QUICK_KEYS):
            with self.subTest(key=key): self.assertEqual(swapped[key], ours[key])
        self.assertIn('Generated heading', ' '.join(ours['lines']))
        for key in ('h', 'k', 'g', 'f', 'l', 'd'):
            self.assertNotIn(ours[key][0], ('', None), key)

    def test_the_lists_are_walked_over_the_recorded_buffer(self):
        lists = self.result['round']['lists']
        self.assertEqual(sorted(lists), ['formFields', 'frames', 'graphics', 'headings', 'landmarks', 'links', 'lists'])
        self.assertTrue(any('Generated heading' in row for row in lists['headings']), lists['headings'])
        self.assertTrue(any('Second' in row for row in lists['links']), lists['links'])

    def test_our_value_put_back_into_the_boxs_buffer_changes_the_words_it_decides(self):
        box, ours = self.result['putBack']
        self.assertIn('Second', box)
        self.assertIn('Other', ours)

    def test_on_a_real_record_the_swap_says_what_the_boxs_nvda_said(self):
        rows = self.result['real']
        compared = [r for r in rows if r['box'] and r['key'] != 'nvda+f12']      # a key with no words, and the time of day, asked before the page was open
        self.assertEqual([(r['key'], r['swap']) for r in compared], [(r['key'], r['box']) for r in compared])
        self.assertEqual([r['key'] for r in compared if r['focusMoved']], ['tab'])
        self.assertIn('nvda+tab', [r['key'] for r in compared])
        self.assertGreater(len(compared), 10)


if __name__ == '__main__': unittest.main()
