"""A11-809: what Foresay reads from the page that exam 5 showed it did not. The fixtures are trees and DOMSnapshots of small pages made for these tests (no third party's text), read with Playwright's Chromium."""
import gzip, json, os, unittest

import axtree

HERE = os.path.dirname(os.path.abspath(__file__))


def raw_of(name):
    with gzip.open(os.path.join(HERE, 'fixtures', 'a11-809', f'{name}.json.gz'), 'rt') as f: return json.load(f)


class OwnAddress(unittest.TestCase):
    """P04: NVDA says `visited` of a link to the page it is on, which the browser has just visited. The page is at http://a11-809.test/."""
    def links(self, raw=None):
        tree = axtree.Converter().convert(raw or raw_of('own-address-and-number'))
        return {n.get('htmlId'): n['state'].get('visited', False) for n in tree['nodes'] if n['role'] == 'link'}

    def test_a_link_to_the_pages_own_address_is_visited_and_no_other_is(self):
        self.assertEqual(self.links(), {'own': True, 'root': True, 'part': False, 'hash': False, 'other': False, 'query': False})

    def test_a_page_that_moved_within_itself_keeps_the_same_links_visited(self):
        raw = raw_of('own-address-and-number'); raw['page']['url'] += '#part'
        self.assertEqual({k for k, v in self.links(raw).items() if v}, {'own', 'root'})

    def test_no_link_is_visited_on_a_page_at_another_address(self):
        raw = raw_of('own-address-and-number'); raw['page']['url'] = 'http://a11-809.test/elsewhere'
        self.assertEqual(set(self.links(raw).values()), {False})


class NumberField(unittest.TestCase):
    """P07: Tab selects a number field's value, and the caret of that type cannot be asked."""
    def test_the_selected_value_of_a_number_field_is_known(self):
        tree = axtree.Converter().convert(raw_of('own-address-and-number'))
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


if __name__ == '__main__': unittest.main()
