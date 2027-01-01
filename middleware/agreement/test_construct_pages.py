"""construct_pages.py (A11-1093). Every page here is made up and HOME is temporary: the recordings are written by the test and read as a pass's are."""
import contextlib, gzip, io, json, os, shutil, tempfile, unittest
from unittest import mock

import quiet_monitoring  # noqa: F401
import construct_pages as cp
import next_batch as nb

NEW, OLD = '160.0.8195.19', '159.0.8154.6'
IMAGE, FIRST = 'image-in-link', 'first-stop-not-first-focusable'


def tree(*nodes, loaded=None):
    """The nodes of a made-up document: each of `nodes` is (role, extra, children)."""
    out = [{'ix': 0, 'role': 'rootWebArea', 'state': {'focusable': True}, 'childrenIx': []}]
    if loaded is not None: out[0]['docLoaded'] = loaded

    def add(spec, parent):
        role, extra, kids = spec
        node = {'ix': len(out), 'role': role, **extra}
        out.append(node); parent.setdefault('childrenIx', []).append(node['ix'])
        for kid in kids: add(kid, node)
    for spec in nodes: add(spec, out[0])
    return out


def node(role, *kids, **extra): return role, extra, kids


def link(*kids, url='http://made.up/', **extra): return node('link', *kids, url=url, **extra)


def focusable(role, name='', **state): return node(role, name=name, state={'focusable': True, **state})


class ImageInLink(unittest.TestCase):
    def holds(self, *nodes): return cp.image_in_link(tree(*nodes))

    def test_a_nameless_image_below_a_link_with_an_address(self):
        self.assertTrue(self.holds(link(node('genericContainer', node('image')))))
        self.assertTrue(self.holds(link(node('svgRoot'))))

    def test_not_one_with_a_name_one_outside_a_link_or_in_a_link_with_no_address(self):
        self.assertFalse(self.holds(link(node('image', name='a logo'))))
        self.assertFalse(self.holds(node('genericContainer', node('image')), link(node('staticText'))))
        self.assertFalse(self.holds(link(node('image'), url='')))
        self.assertFalse(self.holds(link(node('canvas'))))


class Busy(unittest.TestCase):
    def test_an_element_marked_busy_and_not_a_document(self):
        self.assertTrue(cp.busy(tree(node('genericContainer', node('image', liveBusy=True)))))
        self.assertFalse(cp.busy(tree(node('image'), node('rootWebArea', liveBusy=True))))

    def test_guards_lists_a_page_that_holds_it(self):
        self.assertEqual(cp.judged('busy', [{'busy': True}], []), (True, None))
        self.assertEqual(cp.judged('busy', [{'busy': False}], []), (False, None))


class FirstStop(unittest.TestCase):
    def test_the_first_node_that_takes_the_focus_is_not_the_document_nor_an_invisible_one(self):
        nodes = tree(focusable('rootWebArea', 'a frame'), focusable('link', 'hidden', invisible=True), node('staticText', name='words'), focusable('button', 'Close'), focusable('link', 'later'))
        self.assertEqual(cp.first_focusable(nodes), {'name': 'Close', 'role': 'button'})
        self.assertIsNone(cp.first_focusable(tree(node('staticText'))))

    def another(self, name, *stops, role='link'): return cp.first_stop_is_another({'name': name, 'role': role}, list(stops))[0]

    def test_the_boxes_words_name_it_or_another_control(self):
        self.assertFalse(self.another('Skip to main content', 'Skip to Main Content, link, focused, linked'))
        self.assertTrue(self.another('crates.io', 'Search, edit, focused, required, parser', role='link'))
        self.assertTrue(self.another('Explore', 'link, focused, linked, same page'))
        self.assertTrue(self.another('Home', 'Homepage, link, focused'))      # a whole word, not a part of one

    def test_one_capture_that_names_another_control_is_enough(self):
        self.assertTrue(self.another('News', 'News, link, focused', 'Sport, link, focused'))

    def test_a_node_with_no_name_is_told_by_its_role(self):
        self.assertFalse(self.another('', 'link, focused, linked, same page'))
        self.assertTrue(self.another('', 'Search, edit, focused'))
        self.assertFalse(self.another('→', 'edit, focused, blank', role='textField'))      # a name of signs alone is no words

    def test_what_cannot_be_told_says_why(self):
        for fact, stops, why in (({'name': 'x', 'role': 'link'}, [], 'no first stop'), (None, ['x'], 'no node that takes the focus'), ({'name': '', 'role': 'paragraph'}, ['x'], 'paragraph')):
            holds, said = cp.first_stop_is_another(fact, stops)
            self.assertIsNone(holds); self.assertIn(why, said)

    def test_a_page_read_twice_holds_it_where_one_reading_does(self):
        judge = lambda *facts: cp.judged(IMAGE, [{IMAGE: fact} for fact in facts], [])
        self.assertEqual(judge(False, True), (True, None))
        self.assertEqual(judge(False, False), (False, None))
        self.assertEqual(judge(), (None, 'the recordings hold no loaded tree of it'))


def row(kind, **body): return json.dumps({'k': kind, 'body': body}, separators=(',', ':')).encode()


def snap(page, port, t, nodes, ms=10): return row('snap', seq=t, t=t, page=page, ms=ms, url=f'http://192.0.2.1:{port}/', nodes=nodes)


def key(page, t, name='Tab'): return row('page', e='keydown', page=page, t=t, key=name)


class TreesAtRest(unittest.TestCase):
    def kept(self, *lines): return {page: json.loads(line)['body']['t'] for page, line in cp.trees_at_rest(lines).items()}

    def test_the_last_loaded_tree_read_by_the_first_key(self):
        nodes = tree()
        self.assertEqual(self.kept(snap(0, 1, 10, nodes), snap(0, 1, 20, nodes), snap(0, 1, 95, nodes, ms=20), key(0, 100), snap(0, 1, 200, nodes), key(0, 300)), {0: 20})

    def test_a_modifier_is_no_key_and_each_page_has_its_own(self):
        nodes = tree()
        self.assertEqual(self.kept(snap(0, 1, 10, nodes), snap(1, 2, 11, nodes), key(1, 30), key(0, 40, 'Control'), snap(0, 1, 50, nodes), snap(1, 2, 51, nodes)), {0: 50, 1: 11})

    def test_a_tree_of_a_document_still_loading_is_not_taken(self):
        self.assertEqual(self.kept(snap(0, 1, 10, tree(loaded=True)), snap(0, 1, 20, tree(loaded=False))), {0: 10})

    def test_a_page_whose_every_tree_ended_after_the_key_has_none(self):
        self.assertEqual(self.kept(snap(0, 1, 95, tree(), ms=20), key(0, 100)), {})


class Guards(unittest.TestCase):
    """A last full pass in a HOME of its own: its recordings of two builds, its units table and a set of three pages."""

    def setUp(self):
        self.d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.d)
        out, self.readings = os.path.join(self.d, 'out'), os.path.join(self.d, 'readings')
        patches = (mock.patch.dict(os.environ, {'HOME': self.d, 'ATOMAUT_BUDGET_JOBS': '', 'ATOMAUT_BUDGET_RUN': ''}),
                   mock.patch.object(cp.only_pages, 'primary_pages', lambda: {'sample': [{'address': f'http://capture-host:{port}/'} for port in (18001, 18002, 18003)]}))
        for patch in patches: patch.start(); self.addCleanup(patch.stop)
        image = tree(link(node('image'), name='a link', state={'focusable': True}))
        plain = tree(focusable('button', 'Close'))
        self.recording(NEW, 'pages-000', snap(0, 18001, 10, image), key(0, 100), row('page', e='closed', page=0, t=200))
        self.recording(NEW, 'pages-001', snap(0, 18002, 10, plain), key(0, 100), row('page', e='closed', page=0, t=200))
        self.recording(OLD, 'pages-000', snap(0, 18002, 10, image), row('page', e='closed', page=0, t=200))      # an older build's is not read
        for build in (NEW, OLD): self.write(os.path.join(self.readings, build, 'report.json'), '{}')
        units = [{'build': build, 'channel': 'stops', 'i': i, 'port': port, 'fleet_text_1': words, 'fleet_text_2': words}
                 for build, i, port, words in ((NEW, 0, 18001, 'a link, link, focused'), (NEW, 0, 18002, 'Search, edit, focused'), (NEW, 1, 18001, 'Other, button'), (OLD, 0, 18001, 'Other, button'))]
        self.write(os.path.join(out, 'units', 'units.jsonl'), ''.join(json.dumps(unit) + '\n' for unit in units))
        self.write(os.path.join(out, 'pass.json'), json.dumps({'pass': 'made-up', 'readings': self.readings}))
        self.write(cp.only_pages.last_full_file(), json.dumps({'out': out}))

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f: f.write(text)

    def recording(self, build, batch, *rows):
        folder = os.path.join(self.readings, build, 'batches', batch)
        os.makedirs(folder)
        with gzip.open(os.path.join(folder, 'recording-1.jsonl.gz'), 'wb') as f: f.write(b''.join(line + b'\n' for line in (row('meta'), *rows, cp.page_rows.DRAIN)))

    def test_each_construct_lists_its_pages_and_names_the_ones_it_cannot_judge(self):
        ports, line = cp.run(IMAGE)
        self.assertEqual(ports, '18001')
        self.assertIn('1 pages hold image-in-link', line)
        self.assertIn(f'of pass made-up, build {NEW}', line)
        self.assertIn('not judged: 1 (the recordings hold no loaded tree of it: 18003)', line)
        self.assertEqual(cp.run(FIRST)[0], '18002')

    def test_a_second_question_reads_no_recording_again(self):
        cp.run(IMAGE)
        with mock.patch.object(cp, 'scan_apart', side_effect=AssertionError('read again')): self.assertEqual(cp.run(FIRST)[0], '18002')

    def said_by_the_command(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): status = nb.main(list(argv))
        return status, out.getvalue(), err.getvalue()

    def test_next_batch_prints_the_ports_first(self):
        status, out, _ = self.said_by_the_command('guards', IMAGE)
        self.assertEqual((status, out.splitlines()[0]), (0, '18001'))

    def test_a_wait_for_a_full_pass_is_said_beside_the_answer(self):
        holds = iter(['a full pass'])
        with mock.patch.object(cp.reading_turn, 'alone_words', lambda: next(holds, None)), mock.patch.object(cp.elastic_pool, 'HELD_LOOK', 0):
            status, out, err = self.said_by_the_command('guards', IMAGE)
        self.assertEqual((status, out.splitlines()[0]), (0, '18001'))
        self.assertIn('a full pass', err)

    def test_an_unknown_construct_is_refused_with_the_known_ones(self):
        status, _, err = self.said_by_the_command('guards', 'nope')
        self.assertEqual(status, nb.FAILED)
        self.assertIn(IMAGE, err); self.assertIn(FIRST, err)

    def test_a_host_with_no_full_pass_is_told(self):
        os.remove(cp.only_pages.last_full_file())
        status, _, err = self.said_by_the_command('guards', IMAGE)
        self.assertEqual(status, nb.FAILED)
        self.assertIn('no full pass is named', err)


if __name__ == '__main__': unittest.main()
