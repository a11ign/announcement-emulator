"""A11-1084: an unnamed focusable list is named from what it holds while it has the focus (`ax_object.cc` `SupportsNameFromContents`), and `aria-keyshortcuts` is said (`ax_platform_node_win.cc` accKeyboardShortcut).

Real NVDA runs here, on trees of the test's own (ADR 0021)."""
import gzip, json, os, unittest

import axtree

from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import focusin, node, page, run, stops, tab

HERE = os.path.dirname(os.path.abspath(__file__))


def held_list(role='list', **extra):
    items = [node(2, 'listItem', kids=[3]), node(3, 'staticText', 'High water')]
    return (node(1, role, kids=[2], focusable=True, **extra), *items)


def said(role='list', **extra):
    body = held_list(role, **extra)
    return stops(run(('snap', page(*body)), ('page', tab(200)), ('page', {**focusin(1, 201), 'axName': ''}), ('snap', page(*body, focus=1, t=300))))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AFocusedList(unittest.TestCase):
    def test_it_is_named_from_what_it_holds(self):
        self.assertEqual(said(), ['High water, list'])

    def test_an_article_in_it_gives_the_name_its_author_gave_and_not_what_it_holds(self):
        for name_from, heard in (('relatedElement', 'Board meeting January 5, list'), (None, 'list')):
            with self.subTest(name_from=name_from):
                article = node(3, 'article', 'Board meeting January 5' if name_from else '', kids=[4], nameFrom=name_from or 'none')
                body = (node(1, 'list', kids=[2], focusable=True), node(2, 'listItem', kids=[3]), article, node(4, 'staticText', 'Held words'))
                records = run(('snap', page(*body)), ('page', tab(200)), ('page', {**focusin(1, 201), 'axName': ''}), ('snap', page(*body, focus=1, t=300)))
                self.assertEqual(stops(records), [heard])

    def test_a_role_blink_does_not_repair_stays_unnamed(self):
        self.assertNotIn('High water, toolbar', said('toolbar')[0])

    def test_its_keyboard_shortcuts_are_said(self):
        self.assertIn('Arrow Left Home', said(keyShortcuts='ArrowLeft Home')[0])


class TheTreeOfAPage(unittest.TestCase):
    def test_aria_keyshortcuts_is_carried_from_the_element(self):
        with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
        strings, nodes = raw['dom']['strings'], raw['dom']['documents'][0]['nodes']
        link = next(i for i, name in enumerate(nodes['nodeName']) if strings[name] == 'A')
        nodes['attributes'][link] += [len(strings), len(strings) + 1]
        strings += ['aria-keyshortcuts', 'ArrowLeft Home']
        found = [n['keyShortcuts'] for n in axtree.Converter().convert(raw)['nodes'] if 'keyShortcuts' in n]
        self.assertEqual(found, ['ArrowLeft Home'])


if __name__ == '__main__': unittest.main()
