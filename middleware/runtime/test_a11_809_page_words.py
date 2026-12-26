"""A11-809: what Foresay reads from the page that exam 5 showed it did not. The fixtures are trees and DOMSnapshots of small pages made for these tests (no third party's text), read with Playwright's Chromium."""
import gzip, json, os, shutil, subprocess, unittest

import axtree, page_raw

HERE = os.path.dirname(os.path.abspath(__file__))


def raw_of(name):
    with gzip.open(os.path.join(HERE, 'fixtures', 'a11-809', f'{name}.json.gz'), 'rt') as f: return json.load(f)


class NumberField(unittest.TestCase):
    """P07: Tab selects a number field's value, and the caret of that type cannot be asked."""
    def test_the_selected_value_of_a_number_field_is_known(self):
        tree = axtree.Converter().convert(raw_of('number-field'))
        field = tree['nodes'][tree['focusIx']]
        self.assertEqual((field['role'], field['textSelStart'], field['textSelEnd']), ('spinButton', 0, 1))


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class NumberFieldAsked(unittest.TestCase):
    """What the page is asked (PAGE_JS), run here on a stand-in for a page whose focused field has no caret to ask."""
    def caret(self, value, selected):
        page = f"""const document = {{ activeElement: {{ tagName: 'INPUT', value: {json.dumps(value)}, selectionStart: null, selectionEnd: null }}, title: '', readyState: 'complete', documentElement: {{ lang: '' }} }};
const location = {{ href: 'http://a11-809.test/' }}; Object.defineProperty(globalThis, 'navigator', {{ value: {{ languages: ['en-US'] }} }}); const getSelection = () => {json.dumps(selected)};
console.log({page_raw.PAGE_JS});"""
        out = subprocess.run(['node', '-e', page], capture_output=True, text=True, check=True, timeout=60)
        return json.loads(out.stdout)['caret']

    def test_a_value_that_is_all_selected_is_the_caret(self):
        self.assertEqual(self.caret('12', '12'), [0, 2])

    def test_a_part_of_a_value_and_an_unselected_value_are_left_unknown(self):
        self.assertEqual(self.caret('12', '1'), [None, None]); self.assertEqual(self.caret('12', ''), [None, None])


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


class OtherGeneratedText(unittest.TestCase):
    """Generated text with alternative text that is not one icon glyph beside words is left as the browser's tree has it: what NVDA says of it is not measured, and the snapshot holds one box of it, not all."""
    def nodes(self): return axtree.Converter().convert(raw_of('generated-text'))['nodes']

    def texts(self): return [n.get('name') for n in self.nodes() if n['role'] == 'staticText']

    def test_a_page_whose_generated_text_draws_nothing_is_read(self):
        self.assertIn('Decor', self.texts())

    def test_text_of_several_parts_is_not_cut_to_its_last(self):
        self.assertIn('step', self.texts())

    def test_an_icon_with_no_words_beside_it_keeps_its_alternative(self):
        self.assertIn('Close', self.texts())

    def test_words_drawn_for_other_words_keep_the_alternative(self):
        self.assertIn('Recently added', self.texts())

    def test_a_number_field_that_says_its_value_in_words_has_no_selection_of_its_digits(self):
        tree = axtree.Converter().convert(raw_of('generated-text')); field = tree['nodes'][tree['focusIx']]
        self.assertEqual((field['value'], field['textSelStart'], field['textSelEnd']), ('five items', 0, 0))


class Patched(unittest.TestCase):
    """A later read of a page that has not changed in shape is a patch of the last one (incremental.py): it says what a full conversion says."""
    def test_a_patched_tree_holds_the_drawn_text_and_the_number_fields_selection(self):
        for name in ('number-field', 'alternative-text'):
            raw = raw_of(name); converter = axtree.Converter(); first = converter.convert(raw, retain=True)
            patched = converter.patch({n['nodeId']: n for n in raw['ax']}, [n['nodeId'] for n in raw['ax']], [], converter.context.dom, raw['page'], raw['viewport'])
            self.assertEqual(patched, first, name)
            self.assertEqual(patched, axtree.Converter().convert(raw_of(name)), name)


if __name__ == '__main__': unittest.main()
