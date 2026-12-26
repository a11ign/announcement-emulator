"""A11-781: a field inside an empty <label> is named by its title.

The protocol (CDP) names `<label><input title="Search for:" placeholder="Search..."></label>` with an empty string: the empty wrapping label marks the title `superseded`. chrome.automation, the tree the
browser hands a screen reader, names it `Search for:`, `nameFrom: title` (read live on Chrome 155 for the same markup), and the fleet's NVDA speaks that. A label with words wins as before, an `aria-label` or
`aria-labelledby` name is never touched, and a placeholder alone names nothing in chrome.automation, so it names nothing here."""
import gzip, json, os, unittest

import axtree, node_facts

HERE = os.path.dirname(os.path.abspath(__file__))

TITLE = lambda value: {'type': 'attribute', 'value': {'type': 'computedString', 'value': value}, 'attribute': 'title', 'attributeValue': {'type': 'string', 'value': value}, 'superseded': True} if value else {'type': 'attribute', 'attribute': 'title', 'superseded': True}
PLACEHOLDER = lambda value: {'type': 'placeholder', 'value': {'type': 'computedString', 'value': value}, 'attribute': 'placeholder', 'superseded': True} if value else {'type': 'placeholder', 'attribute': 'placeholder', 'superseded': True}
EMPTY_LABEL = {'type': 'relatedElement', 'value': {'type': 'computedString', 'value': ''}, 'nativeSource': 'labelwrapped'}
WORDS_LABEL = {'type': 'relatedElement', 'value': {'type': 'computedString', 'value': 'Words'}, 'nativeSource': 'labelwrapped'}
ARIA_LABEL = lambda value: {'type': 'attribute', 'value': {'type': 'computedString', 'value': value}, 'attribute': 'aria-label'}
PREFIX = [{'type': 'relatedElement', 'attribute': 'aria-labelledby'}, {'type': 'attribute', 'attribute': 'aria-label'}]


def field(name, sources, description=None):
    """The recorded `signup` page, its first text field given the name and sources the protocol listed for it."""
    with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
    box = next(n for n in raw['ax'] if n.get('role', {}).get('value') == 'textbox')
    box['name'] = {'type': 'computedString', 'value': name, 'sources': sources}
    box.pop('description', None)
    if description: box['description'] = {'type': 'computedString', 'value': description}
    return next(n for n in axtree.Converter().convert(raw)['nodes'] if n['role'] == 'textField')


class EmptyLabel(unittest.TestCase):
    def test_an_empty_label_gives_the_field_its_title(self):
        node = field('', [*PREFIX, EMPTY_LABEL, TITLE('Search for:'), PLACEHOLDER('Search...'), TITLE('Search for:')])
        self.assertEqual((node['name'], node['nameFrom']), ('Search for:', 'title'))

    def test_the_title_is_not_said_again_as_the_description(self):
        """Build 160 gives the title as the description as well; 159 gives none."""
        self.assertNotIn('description', field('', [*PREFIX, EMPTY_LABEL, TITLE('Search for:')], description='Search for:'))
        self.assertNotIn('description', field('', [*PREFIX, EMPTY_LABEL, TITLE('Search for:')]))

    def test_a_description_that_is_not_the_title_is_kept(self):
        self.assertEqual(field('', [*PREFIX, EMPTY_LABEL, TITLE('Search for:')], description='Type a word')['description'], 'Type a word')

    def test_a_label_with_words_still_names_the_field(self):
        node = field('Words', [*PREFIX, WORDS_LABEL, TITLE('T2')], description='T2')
        self.assertEqual((node['name'], node['nameFrom'], node['description']), ('Words', 'relatedElement', 'T2'))

    def test_an_empty_label_and_only_a_placeholder_names_nothing(self):
        """18118: the fleet says `edit, focused, Search, blank` (no name, the placeholder after the role), as chrome.automation gives it. Taking the placeholder as the name cost that page 4 misses a build (the Owner's Decision that replaced the 06:30 one)."""
        node = field('', [*PREFIX, EMPTY_LABEL, TITLE(''), PLACEHOLDER('Only ph')])
        self.assertNotIn('name', node); self.assertEqual(node['nameFrom'], 'none')

    def test_an_empty_label_and_an_empty_title_names_nothing(self):
        self.assertNotIn('name', field('', [*PREFIX, EMPTY_LABEL, TITLE('')]))

    def test_an_aria_label_name_is_never_touched(self):
        node = field('Mine', [PREFIX[0], ARIA_LABEL('Mine'), EMPTY_LABEL, TITLE('Search for:')])
        self.assertEqual((node['name'], node['nameFrom']), ('Mine', 'attribute'))

    def test_an_aria_label_before_an_empty_label_with_no_name_is_left_alone(self):
        """A source with words ahead of the empty label means the name was not emptied by it: nothing is taken from the title."""
        self.assertIsNone(node_facts.title_under_empty_label([PREFIX[0], ARIA_LABEL('Mine'), EMPTY_LABEL, TITLE('Search for:')]))

    def test_a_source_with_no_type_is_skipped_not_fatal(self):
        """The page is still converted: such a source was never read before."""
        self.assertIsNone(node_facts.title_under_empty_label([{'nativeSource': 'label', 'value': {'value': ''}}]))
        self.assertEqual(node_facts.title_under_empty_label([EMPTY_LABEL, {'superseded': True}, TITLE('Search for:')]), 'Search for:')


if __name__ == '__main__': unittest.main()
