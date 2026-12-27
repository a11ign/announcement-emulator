"""A11-1044: NVDA hides a node that takes the focus and whose role attribute has the word `presentation` (gecko_ia2.cpp:709-712): quick navigation passes over it, and it is not said as a control. Chromium keeps
the element's own role (a link is still a link) and gives the attribute's words as `xml-roles`. `role="none"` is not the word, and an element that does not take the focus is not hidden by this rule.

The trees are the tests' own."""
import gzip, json, os, subprocess, sys, unittest

import axtree
from test_replay import DOWNLOADS, HAVE, PYTHON, ROOT

sys.path.insert(0, str(ROOT / 'emu'))
import standin

HERE = os.path.dirname(os.path.abspath(__file__))


def signup_with_role_on(tag, role):
    """The recorded `signup` page, its first `<tag>` given a `role` attribute."""
    with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
    strings = raw['dom']['strings']; strings.extend(['role', role])
    nodes = raw['dom']['documents'][0]['nodes']
    found = next(i for i, name in enumerate(nodes['nodeName']) if strings[name].lower() == tag)
    nodes['attributes'][found] = [*nodes['attributes'][found], len(strings) - 2, len(strings) - 1]
    return axtree.Converter().convert(raw)


def built(role, focusable=True, **fields):
    state = {'focusable': True} if focusable else {}
    flat = [{'depth': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}}, {'depth': 1, 'ix': 1, 'role': role, 'state': state, **fields}]
    return standin.build_platform_tree(flat).kids[0]


class TreeSource(unittest.TestCase):
    def test_an_element_that_takes_the_focus_carries_the_role_attribute_as_the_page_wrote_it(self):
        for tag, role in (('button', 'button'), ('input', 'textField'), ('h1', 'heading')):
            tree = signup_with_role_on(tag, 'presentation')
            self.assertIn('presentation', [n.get('authorRole') for n in tree['nodes'] if n['role'] == role], tag)


class StandIn(unittest.TestCase):
    def hidden(self, role, focusable=True, **fields):
        flat = [{'depth': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}}, {'depth': 1, 'ix': 1, 'role': role, 'state': {'focusable': True} if focusable else {}, **fields}]
        builder = standin.Builder(standin.build_platform_tree(flat))
        return builder.build().root.kids[0].is_hidden

    def test_a_focusable_element_the_page_called_presentation_is_hidden(self):
        for role in ('link', 'button', 'textField', 'genericContainer'):
            self.assertTrue(self.hidden(role, authorRole='presentation'), role)
        self.assertTrue(self.hidden('link', authorRole='presentation link'))

    def test_none_is_not_the_word(self):
        self.assertFalse(self.hidden('link', authorRole='none'))
        self.assertFalse(self.hidden('link', authorRole='presentational'))
        self.assertFalse(self.hidden('link'))

    def test_an_element_that_does_not_take_the_focus_is_not_hidden_by_it(self):
        self.assertFalse(self.hidden('genericContainer', focusable=False, authorRole='presentation'))

    def test_only_the_word_reaches_the_stand_in_for_a_role_that_has_no_xml_roles_of_its_own(self):
        self.assertEqual(built('link', authorRole='presentation').ia2_attrs()['xml-roles'], 'presentation')
        self.assertNotIn('xml-roles', built('link', authorRole='doc-noteref').ia2_attrs())


SWEEP = '''import json, sys
sys.path.insert(0, sys.argv[1])
import sweeper
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
trees = json.load(sys.stdin)
print(json.dumps([sweeper.sweep_snapshot(tree, nvda)['lists'] for tree in trees]))'''


def image_link(role_attribute):
    """A page with a link, a link that holds only a picture and has the role `role_attribute`, then another link."""
    def node(ix, role, name='', depth=1, kids=(), **fields):
        return {'ix': ix, 'uid': ix + 1, 'role': role, 'name': name, 'depth': depth, 'childrenIx': list(kids), 'indexInParent': 0, 'state': {}, **fields}
    nodes = [node(0, 'rootWebArea', 'Shop', 0, (1, 3, 5), htmlTag='#document', docLoaded=True, docUrl='http://shop.test/'),
             node(1, 'link', 'Seal', 1, (2,), htmlTag='a', url='http://shop.test/a', authorRole=role_attribute),
             node(2, 'image', 'Seal', 2, htmlTag='img'),
             node(3, 'link', 'Cart', 1, (4,), htmlTag='a', url='http://shop.test/b'),
             node(4, 'staticText', 'Cart', 2),
             node(5, 'link', 'Help', 1, (6,), htmlTag='a', url='http://shop.test/c'),
             node(6, 'staticText', 'Help', 2)]
    for linked in (nodes[1], nodes[3], nodes[5]): linked['state'] = {'focusable': True, 'linked': True}
    return {'nodes': nodes, 'focusIx': 0, 'sel': None, 'url': 'http://shop.test/', 't': 0}


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class NvdasLists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, HERE], input=json.dumps([image_link('presentation'), image_link('none')]), capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        cls.hidden, cls.kept = json.loads(out.stdout)

    def test_the_hidden_link_is_in_no_links_list_and_its_graphic_is_said_without_link(self):
        self.assertEqual(self.hidden['links'], ['Cart, link', 'Help, link'])
        self.assertEqual(self.hidden['graphics'], ['Seal, graphic'])

    def test_with_none_it_stays_a_link(self):
        self.assertCountEqual(self.kept['links'], ['Seal, graphic, link', 'Cart, link', 'Help, link'])
        self.assertEqual(self.kept['graphics'], ['Seal, graphic, link'])


if __name__ == '__main__': unittest.main()
