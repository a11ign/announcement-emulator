"""A11-781 step 4 (18135 part a): a native `<article>` has no `xml-roles`, so NVDA speaks it as a document, as the fleet's record does (`<name>, document, focused, read only, 2 of 20, ￼`).

The stand-in made `xml-roles: article` from the automation role alone. Chromium writes `xml-roles` from the role attribute, so only `role="article"` gives it."""
import os, sys, unittest

from test_replay import ROOT

sys.path.insert(0, str(ROOT / 'emu'))
import standin


def article(**fields):
    flat = [{'depth': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}}, {'depth': 1, 'ix': 1, 'role': 'article', 'state': {}, **fields}]
    return standin.build_platform_tree(flat).kids[0]


class ANativeArticle(unittest.TestCase):
    def test_has_no_xml_roles(self):
        self.assertNotIn('xml-roles', article().ia2_attrs())

    def test_with_a_role_attribute_keeps_it(self):
        self.assertEqual(article(authorRole='article').ia2_attrs()['xml-roles'], 'article')

    def test_other_roles_keep_the_roles_they_were_given_before(self):
        flat = [{'depth': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}}, {'depth': 1, 'ix': 1, 'role': 'navigation', 'state': {}}]
        self.assertEqual(standin.build_platform_tree(flat).kids[0].ia2_attrs()['xml-roles'], 'navigation')

    def test_stays_read_only(self):
        self.assertTrue(article().msaa_state() & standin.CONST['STATE_SYSTEM_READONLY'])


if __name__ == '__main__': unittest.main()
