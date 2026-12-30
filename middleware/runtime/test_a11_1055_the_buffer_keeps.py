"""A11-1055: a list says a node's words as NVDA's buffer last read them, a focus as they are now. Chromium on Windows sends no event NVDA hears when some properties change (`browser_accessibility_manager_win.cc`
`FireGeneratedEvent`), so the buffer keeps the old words until something else has it render the node again (`gecko_ia2.cpp`). The trees are the tests' own; that the predictor's lists and speech follow is run through
NVDA's source where it is installed."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from predictor import read_again
from test_a11_883_clickable import box, node, text, tree
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
SILENT = {'placeholder': 'p', 'invalidState': 'true', 'hierarchicalLevel': 2, 'roleDescription': 'r', 'autoComplete': 'list'}
CHANGED = {'placeholder': 'P', 'invalidState': 'false', 'hierarchicalLevel': 3, 'roleDescription': 'R', 'autoComplete': 'inline'}


def keep(*trees):
    """The trees, read one after another."""
    for before, after in zip(trees, trees[1:]): read_again.keep_read_words(before, after)
    return trees[-1]


def field(**props): return tree(box(**props))


def said(snap, key, at=1):
    """(what a list says of `key` for the node at `at`, what a focus says)."""
    own = snap['nodes'][at]
    return read_again.as_buffered(own).get(key), own.get(key)


class WordsNoEventTellsOf(unittest.TestCase):
    def test_a_list_keeps_the_old_and_a_focus_has_the_new(self):
        for key, old in SILENT.items():
            self.assertEqual(said(keep(field(**{key: old}), field(**{key: CHANGED[key]})), key), (old, CHANGED[key]), key)

    def test_one_added_where_there_was_none_is_in_no_list_and_one_taken_away_stays_in_it(self):
        for key, value in SILENT.items():
            self.assertEqual(said(keep(field(), field(**{key: value})), key), (None, value), key)
            self.assertEqual(said(keep(field(**{key: value}), field()), key), (value, None), key)

    def test_what_the_buffer_lacks_is_no_field_of_its_node_and_the_mark_is_not_one_either(self):
        held = read_again.as_buffered(keep(field(), field(placeholder='P'))['nodes'][1])
        self.assertNotIn('placeholder', held)
        self.assertNotIn(read_again.BUFFERED, held)

    def test_changed_with_what_raises_an_event_both_have_the_new(self):
        for change in ({'name': 'n'}, {'value': 'v'}, {'restriction': 'disabled'}, {'state': {'invalid': True}}):
            self.assertEqual(said(keep(field(placeholder='p'), field(placeholder='P', **change)), 'placeholder'), ('P', 'P'), change)

    def test_changed_with_a_child_added_both_have_the_new(self):
        self.assertEqual(said(keep(tree(box(placeholder='p')), tree(box(node(2), placeholder='P'))), 'placeholder'), ('P', 'P'))

    def test_a_placeholder_that_is_the_name_is_heard_with_the_name(self):
        by = lambda words: field(name=words, placeholder=words, nameFrom='placeholder')
        snap = keep(by('a'), by('b'))
        self.assertEqual(said(snap, 'placeholder'), ('b', 'b'))

    def test_changed_before_the_document_loaded_both_have_the_new(self):
        before = field(placeholder='p'); before['nodes'][0]['docLoaded'] = False
        self.assertEqual(said(keep(before, field(placeholder='P')), 'placeholder'), ('P', 'P'))

    def test_another_element_in_its_place_has_its_own_words(self):
        self.assertEqual(said(keep(field(placeholder='p', backendId=7), field(placeholder='P', backendId=8)), 'placeholder'), ('P', 'P'))

    def test_one_the_page_stops_hiding_with_aria_hidden_is_new_to_the_buffer(self):
        self.assertEqual(said(keep(field(placeholder='p', ariaHidden=True), field(placeholder='P')), 'placeholder'), ('P', 'P'))

    def test_one_that_stays_aria_hidden_is_not_rendered(self):
        self.assertEqual(said(keep(field(placeholder='p', ariaHidden=True), field(placeholder='P', ariaHidden=True)), 'placeholder'), ('p', 'P'))

    def test_a_second_change_does_not_move_what_the_buffer_read(self):
        self.assertEqual(said(keep(field(placeholder='a'), field(placeholder='b'), field(placeholder='c')), 'placeholder'), ('a', 'c'))

    def test_rendered_again_a_list_says_the_last(self):
        changed = [field(placeholder='a'), field(placeholder='b'), field(placeholder='c', name='n')]
        self.assertEqual(said(keep(*changed), 'placeholder'), ('c', 'c'))

    def test_changed_back_it_is_as_the_browser_has_it(self):
        snap = keep(field(placeholder='a'), field(placeholder='b'), field(placeholder='a'))
        self.assertNotIn(read_again.BUFFERED, snap['nodes'][1])

    def test_the_list_of_nodes_it_was_given_is_left_as_it_was(self):
        after = field(placeholder='P')
        given = after['nodes']
        keep(field(placeholder='p'), after)
        self.assertNotIn(read_again.BUFFERED, given[1])
        self.assertIn(read_again.BUFFERED, after['nodes'][1])

    def test_a_silent_change_does_not_have_the_node_rendered_again_so_clickable_stays_as_read(self):
        for key in (*SILENT, 'liveStatus', 'liveAtomic', 'liveRelevant'):
            before, after = field(), tree(box(verb='click', **{key: CHANGED.get(key, 'x')}))
            read_again.keep_read_actions(before, after)
            self.assertEqual(after['nodes'][1]['defaultActionVerb'], 'clickAncestor', key)

    def test_aria_busy_raises_a_state_change(self):
        self.assertEqual(said(keep(field(placeholder='p'), field(placeholder='P', liveBusy=True)), 'placeholder'), ('P', 'P'))

    def test_a_text_beside_it_is_not_disturbed(self):
        snap = keep(tree(box(text(2, 'a'), placeholder='p')), tree(box(text(2, 'a'), placeholder='P')))
        self.assertNotIn(read_again.BUFFERED, snap['nodes'][2])


class ADescription(unittest.TestCase):
    """It is no silent word: an event tells the buffer of it."""

    def test_a_description_raises_an_event_so_both_have_the_new(self):
        """Windows tells NVDA of a changed description (Chromium's `content/test/data/accessibility/event/description-change-no-relation-expected-win.txt`, 159 and 160), so it renders the node again (A11-1158)."""
        for before, after in ((field(description='d'), field(description='D')), (field(), field(description='D'))):
            self.assertEqual(said(keep(before, after), 'description'), ('D', 'D'))


SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor.predictor import Predictor

def read(description, t, scrolled=False):
    snap = json.load(open(sys.argv[1]))
    target = next(n for n in snap['nodes'] if n.get('name') == 'Street')
    target.update(description=description, descriptionFrom='ariaDescription')
    if scrolled: snap['focusIx'] = target['ix']
    return dict(snap, sel=None, t=t, page=1, why=['mutation'])

records = []
predictor = Predictor(records.append, sweeps=True)
predictor.on_snapshot(read('Oldwords', 1000))
predictor.on_snapshot(read('Newwords', 1100))
swept = len(records)
predictor.on_snapshot(read('Newwords', 1200, scrolled=True))
predictor.finish()
heard = lambda kind, found: [word for word in ('Oldwords', 'Newwords') if any(word in json.dumps(r.get('lists' if kind == 'sweep' else 'text')) for r in found if r['kind'] == kind)]
print(json.dumps({'lists': heard('sweep', records), 'focus': heard('speech', records[swept:])}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ThePredictor(unittest.TestCase):
    def test_a_list_and_a_focus_both_say_a_new_description(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'collapsed-form-fields', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1]), {'lists': ['Newwords'], 'focus': ['Newwords']})


if __name__ == '__main__': unittest.main()
