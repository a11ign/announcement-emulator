"""A11-809: what Foresay reads from the page that exam 5 showed it did not. The fixtures are trees and DOMSnapshots of small pages made for these tests (no third party's text), read with Playwright's Chromium."""
import gzip, json, os, unittest

import axtree

HERE = os.path.dirname(os.path.abspath(__file__))


def raw_of(name):
    with gzip.open(os.path.join(HERE, 'fixtures', 'a11-809', f'{name}.json.gz'), 'rt') as f: return json.load(f)


class NumberField(unittest.TestCase):
    """P07: Tab selects a number field's value, and the caret of that type cannot be asked."""
    def test_the_selected_value_of_a_number_field_is_known(self):
        tree = axtree.Converter().convert(raw_of('number-field'))
        field = tree['nodes'][tree['focusIx']]
        self.assertEqual((field['role'], field['textSelStart'], field['textSelEnd']), ('spinButton', 0, 1))


class AlternativeText(unittest.TestCase):
    """P02: a `::after` icon with CSS alternative text. NVDA says the alternative in the link's name on focus and not in the text of the page (quebec.ca's external links). The page has one such link and one with plain generated text."""
    def texts(self, name):
        nodes = axtree.Converter().convert(raw_of('alternative-text'))['nodes']
        link = next(n for n in nodes if n['role'] == 'link' and n['name'].startswith(name))
        return link['name'], [nodes[i].get('name', '') for i in link['childrenIx']]

    def test_the_text_of_the_page_holds_what_is_drawn_and_the_name_keeps_the_alternative(self):
        name, texts = self.texts('Report it')
        self.assertEqual((name, texts), ('Report it Opens elsewhere.', ['Report it', '\ue89e']))

    def test_generated_text_with_no_alternative_is_as_it_was(self):
        self.assertEqual(self.texts('Plain'), ('Plain words', ['Plain ', 'words']))


class Patched(unittest.TestCase):
    """A later read of a page that has not changed in shape is a patch of the last one (incremental.py): it says what a full conversion says."""
    def test_a_patched_tree_holds_the_drawn_text_and_the_number_fields_selection(self):
        for name in ('number-field', 'alternative-text'):
            raw = raw_of(name); converter = axtree.Converter(); first = converter.convert(raw, retain=True)
            patched = converter.patch({n['nodeId']: n for n in raw['ax']}, [n['nodeId'] for n in raw['ax']], [], converter.context.dom, raw['page'], raw['viewport'])
            self.assertEqual(patched, first, name)
            self.assertEqual(patched, axtree.Converter().convert(raw_of(name)), name)


if __name__ == '__main__': unittest.main()
