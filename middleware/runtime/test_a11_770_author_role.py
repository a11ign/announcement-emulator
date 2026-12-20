"""A11-770: the role attribute as the page wrote it is Chromium's `xml-roles`, and NVDA reads the words of it for a landmark's kind (gecko_ia2.py:180-186).

18174's footer and secondary navigations are `<nav role="secondary-navigation">` and `<nav role="footer">`: the browser's tree says `navigation` for the element, the fleet's NVDA says `landmark` (no word of the string is one of NVDA's landmark roles) where the stand-in, which made `xml-roles` from the automation role alone, said `navigation landmark`. The tree source now carries the attribute (`authorRole`) and the stand-in uses it where it has it."""
import gzip, json, os, sys, unittest

import axtree
from test_replay import ROOT

sys.path.insert(0, str(ROOT / 'emu'))
import standin

HERE = os.path.dirname(os.path.abspath(__file__))


def signup_with_role_on_the_navigation(role):
    """The recorded `signup` page, its `<nav>` given a `role` attribute as a page may write one."""
    with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
    strings = raw['dom']['strings']; strings.extend(['role', role])
    nodes = raw['dom']['documents'][0]['nodes']
    nav = next(i for i, name in enumerate(nodes['nodeName']) if strings[name].lower() == 'nav')
    nodes['attributes'][nav] = [*nodes['attributes'][nav], len(strings) - 2, len(strings) - 1]
    return axtree.Converter().convert(raw)


def navigation(**fields):
    flat = [{'depth': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}}, {'depth': 1, 'ix': 1, 'role': 'navigation', 'state': {}, **fields}]
    return standin.build_platform_tree(flat).kids[0]


class TreeSource(unittest.TestCase):
    def test_a_node_carries_the_role_attribute_as_the_page_wrote_it(self):
        tree = signup_with_role_on_the_navigation('secondary-navigation')
        self.assertEqual(next(n for n in tree['nodes'] if n['role'] == 'navigation')['authorRole'], 'secondary-navigation')

    def test_a_node_whose_element_has_no_role_attribute_has_none(self):
        with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: tree = axtree.Converter().convert(json.load(f))
        self.assertNotIn('authorRole', next(n for n in tree['nodes'] if n['role'] == 'navigation'))


class StandIn(unittest.TestCase):
    def test_the_xml_roles_of_a_navigation_are_the_words_the_page_wrote(self):
        self.assertEqual(navigation(authorRole='secondary-navigation').ia2_attrs()['xml-roles'], 'secondary-navigation')
        self.assertEqual(navigation(authorRole='social navigation').ia2_attrs()['xml-roles'], 'social navigation')

    def test_a_navigation_the_page_gave_no_role_keeps_the_roles_it_was_given_before(self):
        self.assertEqual(navigation().ia2_attrs()['xml-roles'], 'navigation')


if __name__ == '__main__': unittest.main()
