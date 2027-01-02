"""A11-1139: what `box_tree` does with no NVDA: it reads a box's record, makes the stand-in's buffer of NVDA's markup, finds the inputs in which two buffers differ and sorts a missed unit. Every page here is made for
the test (ADR 0047). The swap with NVDA is tested in runtime/test_a11_1139_box_tree.py."""
import base64, contextlib, io, json, os, pathlib, sys, tempfile, unittest, zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import box_tree
from box_tree import __main__ as command, inputs, markup, nodes, record, sort
import standin
from paths import DOWNLOADS

HAVE = (DOWNLOADS / 'nvda-src' / 'source').is_dir()      # what `measure` takes NVDA's role and state names from

SORTED = HERE.parent / 'results' / 'box-tree-a11-1139' / 'sorted.json'
# The missed units of the plan, each missed on both builds: the trial's five pages, and 18679's Tab stop 38.
UNITS = [(port, channel, i) for port, channel, numbers in (
    (18170, 'stops', (13,)), (18170, 'landmarks', (2,)), (18170, 'formFields', (0, 11)), (18170, 'graphics', (0, 1, 2, 3, 4)), (18170, 'links', (0, 13, 14)), (18170, 'lists', (2,)),
    (18604, 'graphics', (6, 7, 8)), (18604, 'links', (19, 29, 57, 58)), (18685, 'stops', (74, 75, 88)), (18710, 'stops', (1, 32)), (18710, 'field', (0,)),
    (18712, 'stops', (14,)), (18712, 'landmarks', (1,)), (18712, 'frames', (1,)), (18679, 'stops', (38,))) for i in numbers]

LINK = ('<control controlIdentifier_docHandle="77" controlIdentifier_ID="-{id}" _startOfNode="1" _endOfNode="1" isBlock="0" isHidden="0" IAccessible::role="30" IAccessible::state_4194304="1" '
        'IAccessible2::attribute_tag="a" IAccessible2::attribute_name-from="contents" IAccessible::value="{url}" IAccessibleAction_jump="0" ia2TextUniqueID="-1" ia2TextWindowHandle="77">'
        '<text isBlock="0" isHidden="0" language="{language}" color="red">{text}</text></control>')


def link(number=2, url='http://box:1/a#x', language='en', text='Go there'): return LINK.format(id=number, url=url, language=language, text=text)


def document(*parts):
    return ('<control controlIdentifier_docHandle="77" controlIdentifier_ID="-1" isBlock="1" isHidden="0" IAccessible::role="15" IAccessible2::attribute_tag="#document" name="Page">'
            + ''.join(parts) + '</control>')


def packed(number, text):
    return {'number': number, 'packed': base64.b64encode(zlib.compress(text.encode())).decode(), 'bytes': len(text), 'readMs': 2.0, 'packMs': 1.0}


def said(phrase, script=True, cause=None, **source):
    return {'phrase': phrase, 'inScript': script, 'cause': cause or {'kind': 'key'}, 'from': source}


def capture(steps, late=()):
    return {'capture': {'url': 'http://x/', 'capturedAt': 'T', 'diagnostics': [{'event': 'ownNvdaRecord', 'steps': list(steps), 'late': list(late)}]}}


class TheRecord(unittest.TestCase):
    def setUp(self):
        tree = lambda **more: {'before': {'buffer': 1, 'offset': 0, 'ms': 0.5}, 'now': {'buffer': 2, 'offset': 3, 'ms': 0.25}, 'buffers': [], **more}
        focus = {'objects': [{'uniqueID': -2}], 'ms': 4.0}
        gained = {'kind': 'event', 'name': 'gainFocus'}
        self.record = record.read(capture(
            [{'key': 'DownArrow', 'utterances': [said('one', tree=tree(buffers=[packed(1, document(link()))]))]},
             {'key': 'h', 'utterances': []},
             {'key': 'tab', 'utterances': [said('Go there,  link', False, gained, tree=tree(buffers=[packed(2, document())], cut={'documentFull': 1}), focus=focus)]},
             {'key': 'k', 'utterances': [said('a region said', False, {'kind': 'event', 'name': 'liveRegionChange'})]}],
            late=[{**said('late words'), 'afterStep': 0}]))

    def test_only_words_a_key_said_of_its_own_are_its_words_and_a_silent_key_is_kept(self):
        self.assertEqual([(k.index, k.key, k.words) for k in self.record.keys], [(0, 'downarrow', 'one, late words'), (1, 'h', ''), (2, 'tab', 'Go there, link'), (3, 'k', '')])

    def test_a_focus_events_words_are_of_the_focus_and_bring_its_chain(self):
        self.assertEqual([(k.focus_moved, k.focus) for k in self.record.keys if k.phrases], [(False, None), (True, [{'uniqueID': -2}])])
        self.assertEqual(self.record.keys[2].now, {'buffer': 2, 'offset': 3, 'ms': 0.25})

    def test_each_buffer_is_unpacked_and_the_costs_are_summed(self):
        self.assertEqual(self.record.buffers, {1: document(link()), 2: document()})
        self.assertEqual((self.record.costs['buffers'], self.record.costs['readMs'], self.record.costs['packMs'], self.record.costs['stateMs'], self.record.costs['focusMs'], self.record.costs['cut']),
                         (2, 4.0, 2.0, 1.5, 4.0, {'documentFull': 1}))
        self.assertEqual(self.record.costs['bytes'], len(document(link())) + len(document()))

    def test_a_part_that_says_nothing_is_left_out_of_the_words(self):
        self.assertEqual(record.joined(['button, ', ' ', 'graphic']), 'button, graphic')

    def test_a_capture_with_no_tree_is_refused(self):
        with self.assertRaisesRegex(record.NotRecorded, 'ownNvdaRecord'): record.read({'capture': {'diagnostics': []}})
        with self.assertRaisesRegex(record.NotRecorded, 'without `ownTreeRecording`'): record.read(capture([{'key': 'h', 'utterances': [said('x')]}]))


class TheMarkup(unittest.TestCase):
    def test_the_fields_are_the_boxes_with_ids_the_standin_takes(self):
        buffer = markup.parse(document(link()))
        control = buffer.by_id[(markup.HANDLE, 2)]
        self.assertIs(control.parent, buffer.root)
        self.assertEqual(control.attrs['ia2TextUniqueID'], '1')
        self.assertEqual(control.attrs['ia2TextWindowHandle'], str(markup.HANDLE))
        self.assertEqual((control.attrs['IAccessible::role'], control.is_block, buffer.root.is_block), ('30', False, True))
        self.assertNotIn('_startOfNode', control.attrs)
        self.assertEqual(buffer.all_text(), 'Go there')

    def test_header_cells_name_the_fields_by_the_same_ids(self):
        cell = '<control controlIdentifier_docHandle="77" controlIdentifier_ID="-9" isBlock="0" isHidden="0" table-id="-7" table-columnheadercells="77,-3;77,-4;"></control>'
        attrs = markup.parse(document(cell)).by_id[(markup.HANDLE, 9)].attrs
        self.assertEqual((attrs['table-id'], attrs['table-columnheadercells']), ('7', f'{markup.HANDLE},3;{markup.HANDLE},4;'))

    def test_a_surrogate_pair_is_one_character_and_offsets_are_counted_as_nvda_counts_them(self):
        text = 'a<unich value="55357" /><unich value="56832" />b'
        buffer = markup.parse(document(link(text=text)))
        self.assertEqual(buffer.all_text(), 'a\U0001F600b')
        self.assertEqual([markup.code_point_offset(buffer.all_text(), at) for at in (0, 1, 3, 4, 9)], [0, 1, 2, 3, 3])

    def test_an_empty_markup_is_an_empty_buffer(self):
        self.assertIsNone(markup.parse('').root)


class TheNodes(unittest.TestCase):
    def test_a_node_answers_what_the_box_recorded_and_the_focus_what_the_browser_said(self):
        chain = [{'uniqueID': -2, 'msaaStates': 4, 'name': 'Said by the browser', 'location': [1, 2, 3, 4], 'attributes': 'tag:a;x:a\\;b;',
                  'relations': [{'type': 'describedBy', 'targets': [{'uniqueID': -1}]}]}]
        root = nodes.build(markup.parse(document(link())), chain, 'http://x/')
        node = root.kids[0]
        self.assertEqual((node.role, node.name(), node.value(), node.msaa_state(), node.state.get('focused')), ('link', 'Said by the browser', 'http://box:1/a#x', 4, True))
        self.assertEqual(node.ia2_attrs(), {'tag': 'a', 'x': 'a;b'})
        self.assertEqual(node.raw['location'], {'left': 1, 'top': 2, 'width': 3, 'height': 4})
        self.assertEqual(node.raw['describedByIx'], [1])
        self.assertEqual((root.role, root.name(), root.value()), ('rootWebArea', 'Page', 'http://x/'))

    def test_without_the_focus_a_name_that_is_the_content_is_the_text(self):
        node = nodes.build(markup.parse(document(link()))).kids[0]
        self.assertEqual((node.name(), node.msaa_state(), node.raw['defaultActionVerb']), ('Go there', 4194304, 'jump'))

    def test_an_object_the_buffer_leaves_out_stands_under_its_nearest_ancestor(self):
        root = nodes.build(markup.parse(document(link())), [{'uniqueID': -5, 'ia2Role': 43}, {'uniqueID': -2}])
        self.assertEqual([k.ix for k in root.kids[0].kids], [5])


class TheInputs(unittest.TestCase):
    def compared(self, ours, box): return inputs.compare(markup.parse(document(ours)), markup.parse(document(box)))

    def test_the_same_page_on_another_host_differs_in_nothing(self):
        self.assertEqual(self.compared(link(url='http://capture-host:9/a#x'), link()), [])

    def test_a_property_that_differs_is_named_with_both_values(self):
        found = self.compared(link(url='http://box:1/b', language='fr'), link())
        self.assertEqual([(d.name, d.ours, d.box, d.derived) for d in found], [('IAccessible::value', '/b', '/a#x', False), ('text language', 'fr', 'en', False)])

    def test_an_absent_element_is_said(self):
        other = link(3, text='Stay')
        found = self.compared(other, other + link())
        self.assertEqual([(d.name, d.ours, d.box) for d in found], [('element', 'absent', 'present')])
        self.assertEqual([(d.name, d.ours) for d in self.compared(other + link(), other)], [('element', 'present')])

    def test_a_control_with_no_text_is_in_neither_list_as_the_markup_leaves_it_out(self):
        empty = '<control controlIdentifier_docHandle="77" controlIdentifier_ID="-9" isBlock="0" isHidden="0" IAccessible::role="43"></control>'
        self.assertEqual(self.compared(link() + empty, link()), [])

    def test_a_block_flag_is_derived(self):
        found = self.compared(link().replace('isBlock="0"', 'isBlock="1"', 1), link())
        self.assertEqual([(d.name, d.derived) for d in found], [('isBlock', True)])

    def test_the_differences_about_words_are_those_of_the_elements_they_name(self):
        found = self.compared(link(language='fr'), link())
        self.assertEqual(inputs.about(found, 'main landmark, Go there, link'), found)
        self.assertEqual(inputs.about(found, 'Elsewhere, link', None), [])
        self.assertEqual(inputs.counts(found), {'text language': 1})


class TheSorting(unittest.TestCase):
    """One case for each row of the table, the box's words being 'B'."""
    def test_a_changed_state_that_the_swap_answers_for_is_wrong_information(self):
        self.assertEqual(sort.sort_unit('B', 'list, B', 'B', 'ours', ['IAccessible::state_1']), (sort.WRONG_INFORMATION, None))

    def test_an_absent_element_that_the_swap_answers_for_is_wrong_information(self):
        self.assertEqual(sort.sort_unit('B', 'B', 'B', '', ['element']), (sort.WRONG_INFORMATION, None))

    def test_equal_inputs_and_the_boxes_words_are_a_wrong_rule_outside_nvda(self):
        self.assertEqual(sort.sort_unit('B', 'B', 'B', 'ours', []), (sort.WRONG_RULE, sort.OUTSIDE))

    def test_other_words_on_the_boxes_tree_are_a_wrong_rule(self):
        self.assertEqual(sort.sort_unit('B', 'B', 'ours', 'ours', ['role']), (sort.WRONG_RULE, sort.INSIDE))
        self.assertEqual(sort.sort_unit('B', 'B', 'a third', 'ours', ['role']), (sort.WRONG_RULE, sort.ANOTHER_WAY))

    def test_a_page_whose_box_says_other_words_has_moved_on(self):
        self.assertEqual(sort.sort_unit('B', 'C', 'C', 'ours', ['text']), (sort.MOVED_ON, None))

    def test_a_unit_that_cannot_be_paired_or_was_not_run_is_not_sorted(self):
        self.assertEqual(sort.sort_unit('B', None, None, 'ours', [])[0], sort.UNSORTED)
        self.assertEqual(sort.sort_unit('B', 'B', None, 'ours', [])[0], sort.UNSORTED)

    def test_a_page_of_which_our_own_recording_gives_the_boxes_words_has_moved_on(self):
        self.assertEqual(sort.sort_unit('B', 'B', 'B', 'ours', [], another_tree=True), (sort.MOVED_ON, None))

    def test_a_part_that_says_nothing_inside_a_sequence_is_kept(self):
        self.assertEqual(record.joined(['go, , link, ', 'more']), 'go, , link, more')

    def test_a_row_must_have_a_class_a_name_and_no_words(self):
        row = {'port': 1, 'channel': 'links', 'i': 0, 'class': sort.WRONG_RULE, 'named': 'fill'}
        self.assertEqual(sort.check([row], [(1, 'links', 0)]), [])
        self.assertEqual(len(sort.check([], [(1, 'links', 0)])), 1)
        self.assertEqual(len(sort.check([{**row, 'class': 'unknown', 'named': '', 'words': 'x'}], [])), 3)


class TheCommand(unittest.TestCase):
    def test_an_out_folder_inside_a_checkout_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(SystemExit, 'ADR 0047'):
            command.main(['jobs', '--port', '1', '--out', str(HERE / 'out'), '--units', 'u', '--recordings', 'r'])

    def test_a_folder_outside_one_is_not_inside_a_checkout(self):
        with tempfile.TemporaryDirectory() as folder: self.assertFalse(command.inside_checkout(os.path.join(folder, 'out')))

    def test_a_link_to_a_folder_inside_a_checkout_is_inside_it(self):
        with tempfile.TemporaryDirectory() as folder:
            os.symlink(HERE, os.path.join(folder, 'link'))
            self.assertTrue(command.inside_checkout(os.path.join(folder, 'link', 'out')))

    @unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
    def test_the_units_a_list_does_not_hold_are_named_by_number(self):
        self.assertEqual(command.list_holds('links', ['a, link', 'b, link'], ['a, link']), [1])
        self.assertIsNone(command.list_holds('links', ['a, link'], None))

    def test_only_elements_whose_text_is_round_or_just_after_a_place_are_near_it(self):
        at = lambda *span: inputs.Difference(inputs.Element('30', 'a', '', '', (), span=span), 'x', '1', '2')
        found = [at(0, 4), at(8, 12), at(300, 310), at()]
        self.assertEqual(inputs.near(found, 6), [found[1]])

    def test_only_the_missed_units_that_are_in_the_figure_are_sorted(self):
        units = [{'verdict': 'miss', 'in_figure': True}, {'verdict': 'agree', 'in_figure': True}, {'verdict': 'fleet-differs', 'in_figure': False}]
        self.assertEqual(command.missed(units), units[:1])

    @unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
    def test_a_unit_is_held_where_the_measure_matches_it(self):
        self.assertTrue(command.held_at('links', 1, ['a', 'b'], ['a', 'b']))
        self.assertFalse(command.held_at('links', 1, ['a', 'b'], ['a', 'c']))
        self.assertIsNone(command.held_at('links', 1, ['a', 'b'], None))


class ThePairing(unittest.TestCase):
    def test_a_unit_is_found_in_the_boxes_list_by_its_order(self):
        oracle = ['a, link', 'more, link', 'b, link', 'more, link']
        self.assertEqual(command.place_of(oracle, ['more, link', 'b, link', 'more, link'], 3), 2)
        self.assertIsNone(command.place_of(oracle, ['more, link', 'b, link', 'more, link'], 0))
        self.assertEqual(command.place_of(oracle, ['a, link', 'more, link', 'c, link', 'more, link'], 2), 2)

    def test_of_the_keys_that_said_the_same_words_the_one_of_that_turn_is_taken(self):
        keys = [record.Key(i, 'tab', ['more, link'], None, None) for i in range(3)]
        self.assertIs(command.step_of(keys, 'stops', 'more, link', ['x', 'more, link']), keys[1])
        self.assertIsNone(command.step_of(keys, 'links', 'more, link', []))

    def test_a_stops_words_may_be_those_of_the_report_after_the_tab(self):
        keys = [record.Key(0, 'tab', ['list, more, link'], None, None), record.Key(1, 'nvda+tab', ['more, link, focused'], None, None)]
        self.assertIs(command.step_of(keys, 'stops', 'more, link, focused', []), keys[1])
        both = [record.Key(0, 'tab', ['more, link'], None, None), record.Key(1, 'nvda+tab', ['more, link'], None, None)]
        self.assertIs(command.step_of(both, 'stops', 'more, link', []), both[1])

    def test_with_the_cursors_place_only_the_elements_round_it_are_of_the_unit(self):
        two = lambda language: markup.parse(document(link(2, language=language), link(3, language=language)))
        found = inputs.compare(two('fr'), two('en'))
        self.assertEqual([d.element.span for d in inputs.about(found, 'Go there', at=len('Go there'))], [(8, 16)])


class TheCommittedResult(unittest.TestCase):
    def test_every_unit_of_the_plan_is_sorted_and_no_page_text_is_held(self):
        with open(SORTED, encoding='utf-8') as f: result = json.load(f)
        self.assertEqual(sort.check(result['units'], UNITS), [])
        self.assertEqual(len(result['units']), len(UNITS))


if __name__ == '__main__': unittest.main()
