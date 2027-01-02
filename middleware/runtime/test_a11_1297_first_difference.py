"""A11-1297: `first_difference` end to end on a page made for the test (ADR 0047), with NVDA and skipped without it: the box's buffer is the stand-in's of the page with a difference put in, as markup, and the
box's words are what Foresay's NVDA side says of it."""
import json, os, pathlib, subprocess, sys, tempfile, unittest

from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
AGREEMENT = HERE.parent / 'agreement'

PROBE = r'''
import gzip, json, os, sys, zlib, base64
sys.path[:0] = [%(agreement)r, %(runtime)r]
import box_tree
from predictor.nvda import SweepSession, boot_nvda
modules = boot_nvda()
from box_tree import markup, record as records, run
from first_difference import swap
L = modules.driver.L

def node(role, *kids, **raw):
    return (dict({'role': role, 'state': {}, 'nameFrom': 'attribute' if raw.get('name') else 'none'}, **raw), kids)

def words(text): return node('staticText', name=text, nameFrom='contents')
def link(text, url, *more, visited=False):
    return node('link', words(text), *more, name=text, nameFrom='contents', url=url, htmlTag='a', state=dict({'focusable': True, 'linked': True}, **({'visited': True} if visited else {})), display='inline')

def snapshot(visited=False):
    after = [node('genericContainer', node('image', htmlTag='', display='inline'), htmlTag='::after', display='inline')]
    page = node('rootWebArea', node('main', node('paragraph', words('Intro words'), htmlTag='p', display='block'), node('paragraph', link('Opening hours', 'http://x/hours', visited=visited), htmlTag='p', display='block'),
                                   node('paragraph', link('Terms', 'http://x/terms', *after), htmlTag='p', display='block'), htmlTag='main', display='block'),
                url='http://x:7/', htmlTag='#document', name='Made page')
    flat = []
    def add(part, depth):
        raw, kids = part
        flat.append(dict(raw, ix=len(flat) + 1, uid=len(flat) + 1, depth=depth))
        for kid in kids: add(kid, depth + 1)
    add(page, 0)
    return {'nodes': flat, 'focusIx': -1, 'sel': None, 'url': 'http://x:7/', 'title': 'Made page', 't': 1}

# The image in the link's `::after`, as the box's buffer holds it: one space (18604). The stand-in writes no control that is empty, and builds none of a space from a tree.
CONTROL = '<control controlIdentifier_docHandle="4096" controlIdentifier_ID="{id}" isBlock="0" isHidden="0" IAccessible2::attribute_tag="{tag}" IAccessible::role="{role}">{inside}</control>'
IMAGE = CONTROL.format(id=901, tag='::after', role=1060, inside=CONTROL.format(id=902, tag='', role=40, inside='<text isBlock="0" isHidden="0"> </text>'))

def markup_of(visited=False, image=False):
    page = modules.livepage.LivePage(session=SweepSession(snapshot(visited)))
    buffer = L.buffers[page.b._h]
    text = buffer.text(0, buffer.root.length, True)
    if image: text = text.replace('>Terms</text>', '>Terms</text>' + IMAGE)
    return text, markup.parse(text).all_text()

def said(text, offset, key):
    record = records.Record(keys=[records.Key(index=0, key=key, phrases=['x'], before={'buffer': 1, 'offset': offset}, now=None)], buffers={1: text}, costs={}, address='http://x:7/', captured_at='')
    return run.said_with(record, record.keys[0])

def write(folder, name, body):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), 'w', encoding='utf-8') as f: json.dump(body, f)

def fixtures(root, channel='links', key='k', **differ):
    """A job folder and a pass: the box pressed `key` from the page's start to each element of `channel`; its tree differs from Foresay's by `differ`."""
    text, all_text = markup_of(**differ)
    ours_text, _ = markup_of()
    if channel == 'links':
        at = [0, all_text.index('Opening'), all_text.index('Terms')]
        box = [said(text, offset, key) for offset in at[:2]]
        ours = [said(ours_text, offset, key) for offset in at[:2]]
    else:      # the one graphic, which Foresay's tree does not give: its text is nothing there
        image = all_text.index('Terms') + len('Terms')
        at, box, ours = [0, image, image], [said(text, 0, key)], [None]
    packed = {'number': 1, 'packed': base64.b64encode(zlib.compress(text.encode())).decode(), 'bytes': len(text), 'readMs': 1.0, 'packMs': 1.0}
    steps = []
    for number, offset in enumerate(at):
        phrase = box[number] if number < len(box) else 'no next one'
        tree = {'before': {'buffer': 1, 'offset': offset}, 'now': {'buffer': 1, 'offset': offset}, 'buffers': [packed] if number == 0 else []}
        steps.append({'key': key, 'utterances': [{'phrase': phrase, 'inScript': True, 'cause': {'kind': 'key'}, 'from': {'tree': tree}}]})
    capture = {'status': 200, 'capture': {'url': 'http://x:7/', 'structure': {channel: box}, 'environment': {'browserVersion': '159.0'}, 'diagnostics': [{'event': 'ownNvdaRecord', 'steps': steps}]}}
    write(os.path.join(root, 'job'), 'page.json', capture)
    write(os.path.join(root, 'job'), 'manifest.json', {'captures': [{'page': 'http://x:7/', 'file': 'page.json'}]})
    without = json.loads(json.dumps(capture))
    without['capture']['diagnostics'] = []
    write(root, 'without.json', without)
    write(os.path.join(root, 'pass'), 'pass.json', {'recordings': os.path.join(root, 'readings')})
    rows = [{'port': 7, 'reading': 'devtools-linux', 'build': '159.0', 'channel': channel, 'i': i, 'key': key, 'fleet_text_1': b, 'foresay_text': o, 'foresay_index': None if o is None else i,
             'verdict': 'agree' if o is not None and records.joined([b]) == records.joined([o]) else 'miss', 'in_figure': True}
            for i, (b, o) in enumerate(zip(box, ours))]
    os.makedirs(os.path.join(root, 'pass', 'units'), exist_ok=True)
    with open(os.path.join(root, 'pass', 'units', 'units.jsonl'), 'w', encoding='utf-8') as f: f.write(''.join(json.dumps(row) + '\n' for row in rows))
    batch = os.path.join(root, 'readings', '159.0', 'batches', 'pages-000')
    os.makedirs(batch, exist_ok=True)
    with gzip.open(os.path.join(batch, 'recording-1.jsonl.gz'), 'wb') as f: f.write((json.dumps({'k': 'snap', 'body': snapshot()}, separators=(',', ':')) + '\n').encode())
    return {'box': box, 'ours': ours}

def put_backs():
    """Which differences the edit reaches, and what one key's words can tell."""
    from first_difference import places
    chain = [{'uniqueID': -2}]
    key = records.Key(index=0, key='tab', phrases=['x'], before=None, now=None, focus=chain)
    reach = [swap.can_put_back(places.Finding(name, '1', None, '', '', target=(4096, at)), key)
             for name, at in (('size', 3), ('name', 2), ('IAccessible::state_8388608', 2), ('name', 3))]
    return {'reach': reach, 'words': [swap.words_become_ours('a', None, 'b'), swap.words_become_ours('a', 'a, visited', None),
                                      swap.words_become_ours('a', 'a', 'b'), swap.words_become_ours('a', 'b', 'b')]}

def a_box_buffer_settles():
    """A key that reads the tree again, on a box buffer: a Tab's walk does (18604's, before the fix, ended in `AttributeError`)."""
    from box_tree.doc import BoxDoc
    doc = BoxDoc('http://x:7/')
    doc.load(markup_of()[0])
    doc.settle()
    return True

def element_lost():
    """The walk's test of an element our value takes away, where the next one is said in the same words."""
    return [swap.gone_from_the_walk(['a', 'a', 'a', 'b', 'c'], ['a', 'a', 'b', 'c', 'd']), swap.gone_from_the_walk(['a', 'a', 'a'], ['a', 'a', 'a']), swap.gone_from_the_walk(['a', 'b'], ['a', 'b'])]

print(json.dumps({'visited': fixtures(os.path.join(sys.argv[1], 'visited'), visited=True), 'image': fixtures(os.path.join(sys.argv[1], 'image'), 'graphics', 'g', image=True),
                  'equal': fixtures(os.path.join(sys.argv[1], 'equal')), 'lost': element_lost(), 'putBacks': put_backs(), 'settles': a_box_buffer_settles()}))
'''


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheCommand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.root = pathlib.Path(cls.folder.name)
        cls.env = {**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)}
        ran = subprocess.run([str(PYTHON), '-I', '-c', PROBE % {'agreement': str(AGREEMENT), 'runtime': str(HERE)}, str(cls.root)], capture_output=True, text=True, env=cls.env, timeout=300)
        assert ran.returncode == 0, ran.stderr
        cls.made = json.loads(ran.stdout.splitlines()[-1])

    @classmethod
    def tearDownClass(cls):
        import shutil
        if os.environ.get('KEEP'): shutil.copytree(cls.root, os.environ['KEEP'], dirs_exist_ok=True)
        cls.folder.cleanup()

    def run_it(self, page, capture='job', *more):
        """(the exit status, `--json`'s records) of the command on the made page."""
        out = self.root / f'{page}.json'
        out.unlink(missing_ok=True)      # another test's answer is not this run's
        code = f'import sys, runpy; sys.path.insert(0, {str(AGREEMENT)!r}); runpy.run_module("first_difference", run_name="__main__")'
        ran = subprocess.run([str(PYTHON), '-I', '-c', code, str(self.root / page / capture), str(self.root / page / 'pass'), '--json', str(out), *more], capture_output=True, text=True, env=self.env, timeout=300)
        self.assertTrue(out.exists(), ran.stdout + ran.stderr)
        return ran.returncode, json.loads(out.read_text(encoding='utf-8'))

    def test_a_visited_link_is_confirmed_by_putting_the_state_back(self):
        status, [miss] = self.run_it('visited')
        self.assertEqual((status, miss['answer'], miss['difference']['name'], miss['difference']['box'], miss['difference']['ours']), (1, 'confirmed', 'IAccessible::state_8388608', '1', None))
        self.assertEqual(miss['difference']['says'], self.made['visited']['ours'][miss['i']])

    def test_an_images_one_space_is_confirmed(self):
        status, misses = self.run_it('image')
        self.assertTrue(misses, self.made['image'])
        self.assertEqual({(miss['answer'], miss['earliest'], miss['difference']['name'], miss['difference']['box']) for miss in misses}, {('confirmed', 'buffer', 'text', ' ')})
        self.assertEqual(status, 1)

    def test_a_capture_with_no_recording_is_too_little_and_ends_with_3(self):
        status, [miss] = self.run_it('equal', 'without.json', '--unit', 'links', '0')
        self.assertEqual((status, miss['answer']), (3, 'too little evidence'))
        self.assertEqual({p['name'] for p in miss['places'] if p['status'] == 'equal'}, {'words', 'scorer'})

    def test_a_unit_that_agrees_but_has_no_focus_answers_is_not_called_equal_everywhere(self):
        status, [one] = self.run_it('equal', 'job', '--unit', 'links', '0')
        self.assertEqual((status, one['answer'], {p['status'] for p in one['places'] if p['name'] in ('key', 'buffer', 'words', 'scorer')}), (3, 'too little evidence', {'equal'}))

    def test_a_value_the_edit_cannot_reach_or_words_that_cannot_tell_rule_nothing_out(self):
        self.assertEqual(self.made['putBacks'], {'reach': [False, False, True, True], 'words': [None, None, False, True]})

    def test_a_box_buffer_can_be_read_again_after_a_key(self):
        self.assertTrue(self.made['settles'])

    def test_a_walk_that_no_longer_finds_the_element_is_told_from_one_that_does(self):
        self.assertEqual(self.made['lost'], [True, False, False])


if __name__ == '__main__': unittest.main()
