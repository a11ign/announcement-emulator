"""A11-1297: the rules of `first_difference` on markup made for the test (ADR 0047). The put-back and the command itself are tested in runtime/test_a11_1297_first_difference.py, with NVDA."""
import argparse, contextlib, io, json, pathlib, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import box_tree      # noqa: F401  (sets the path)
from paths import DOWNLOADS
HAVE = (DOWNLOADS / 'nvda-src' / 'source').is_dir()      # what the stand-in takes NVDA's role and state numbers from

if HAVE:
    from box_tree import markup, record as records
    from first_difference import __main__ as command, match, places, sides, walk

CONTROL = '<control controlIdentifier_docHandle="77" controlIdentifier_ID="-{id}" isBlock="{block}" isHidden="0" IAccessible::role="{role}" IAccessible2::attribute_tag="{tag}"{more}>{inside}</control>'
TEXT = '<text isBlock="0" isHidden="0">{}</text>'


def control(number, role, tag, *inside, block=0, **more):
    return CONTROL.format(id=number, role=role, tag=tag, block=block, more=''.join(f' {name.replace("__", "::")}="{value}"' for name, value in more.items()), inside=''.join(inside))


def link(number, words, *inside, **more): return control(number, 30, 'a', TEXT.format(words), *inside, **more)


def page(*inside): return control(1, 15, '#document', *inside, block=1)


def read(text): return match.nodes(markup.parse(text))


def by_id(nodes, number): return next(node for node in nodes if node.element.id[1] == number)


def sides_of(box_page, our_page, target, words='Go, link', ours_says='Go, link', **box):
    """The two sides of one unit, the box's words and Foresay's given."""
    nodes = read(box_page)
    unit = {'channel': 'links', 'i': 0, 'key': 'k', 'foresay_text': ours_says, 'fleet_text_1': words, 'verdict': 'agree' if words == ours_says else 'miss'}
    theirs = walk.Box('capture.json', address='http://box:9/a', words=words, earlier=[], key=records.Key(index=4, key='k', phrases=[words], before={'buffer': 1}, now=None),
                      nodes=nodes, target=by_id(nodes, target))
    for name, value in box.items(): setattr(theirs, name, value)
    return theirs, walk.Ours('units.jsonl', tree_source='recording', unit=unit, earlier=list(theirs.earlier or []), address='http://host:9/a', nodes=read(our_page))


def statuses(found): return {place.name: place.status for place in found}


def differences(found): return [(place.name, f.name, f.box, f.ours) for place in found for f in place.findings]


FOCUS = [{'uniqueID': -2, 'ia2Role': 30, 'msaaStates': 4, 'ia2States': 0, 'attributes': 'tag:a;', 'name': 'Go', 'location': [0, 0, 20, 10], 'value': '', 'description': None, 'text': {'text': 'Go'}}]


def with_focus(box_page=None, our_page=None, answers=None, **box):
    box_page = box_page or page(link(2, 'Go'))
    theirs, ours = sides_of(box_page, our_page or box_page, 2, focus=FOCUS, **box)
    ours.answers = {(markup.HANDLE, 2): {'ia2Role': 30, 'msaaStates': 4, 'ia2States': 0, 'attributes': {'tag': 'a'}, 'name': 'Go', 'location': [5, 5, 21, 10], 'value': '', 'description': None, 'text': {'text': 'Go'}, **(answers or {})}}
    return theirs, ours


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh, or the bundle)")
class ThePlaces(unittest.TestCase):
    def test_two_sides_that_give_every_value_alike_are_equal_and_end_with_0(self):
        found = walk.places_of(*with_focus())
        self.assertEqual(set(statuses(found).values()), {places.EQUAL}, statuses(found))
        judged = places.judge(found, 9)
        self.assertEqual((judged.answer, judged.status), (None, 0))

    def test_a_place_where_nothing_was_compared_is_not_equal(self):
        self.assertEqual(places.Place(places.BUFFER).status, places.UNRECORDED)

    def test_a_side_with_no_value_is_never_equal_and_ends_with_3(self):
        theirs, ours = sides_of(page(link(2, 'Go')), page(link(2, 'Go')), 2)
        theirs.key, theirs.nodes, theirs.target, theirs.lacks = None, None, None, 'it was made without `ownTreeRecording`'
        found = walk.places_of(theirs, ours)
        self.assertEqual([statuses(found)[name] for name in places.ORDER], ['not recorded'] * 4 + ['not recorded', 'equal', 'equal'])
        judged = places.judge(found, 9)
        self.assertEqual((judged.answer, judged.status), (places.TOO_LITTLE, 3))
        self.assertEqual(judged.observation, 'a capture of page 9 with `ownTreeRecording` on')

    def test_a_visited_link_is_named_at_the_browsers_tree_with_both_values(self):
        theirs, ours = with_focus()
        theirs.focus = [{**FOCUS[0], 'msaaStates': 4 | 8388608}]
        found = walk.places_of(theirs, ours)
        self.assertIn(("browser's tree", 'IAccessible::state_8388608', '1', None), differences(found))
        self.assertEqual(places.judge(found, 9).earliest.name, "browser's tree")

    def test_a_size_within_two_pixels_is_the_same_and_one_beyond_is_not(self):
        self.assertEqual(differences(walk.places_of(*with_focus(answers={'location': [0, 0, 22, 12]}))), [])
        self.assertEqual(differences(walk.places_of(*with_focus(answers={'location': [0, 0, 20, 13]}))), [("browser's tree", 'size', (20, 10), (20, 13))])

    def test_an_images_one_space_is_not_nothing(self):
        image = lambda text: page(link(2, 'Go', control(3, 1060, '::after', control(4, 40, '', TEXT.format(text) if text else ''))))
        found = walk.places_of(*sides_of(image(' '), image(''), 4))
        self.assertEqual(differences(found), [('buffer', 'text', ' ', '')])
        self.assertEqual(statuses(found)['what NVDA was given'], places.EQUAL)

    def test_what_no_speech_reads_is_not_a_difference(self):
        box = page(link(2, 'Go', IAccessibleAction_clickAncestor=0, IAccessible2__attribute_class='x', IAccessible__state_4=1))
        self.assertEqual(differences(walk.places_of(*sides_of(box, page(link(2, 'Go')), 2))), [])
        clickable = page(link(2, 'Go', IAccessibleAction_click=0))
        self.assertEqual(differences(walk.places_of(*sides_of(clickable, page(link(2, 'Go')), 2))), [('what NVDA was given', 'IAccessibleAction_click', '0', None)])

    def test_one_lost_entry_of_ten_is_one_difference(self):
        said = [f'link {n}' for n in range(10)]
        theirs, ours = sides_of(page(link(2, 'Go')), page(link(2, 'Go')), 2)
        theirs.earlier, ours.earlier = said, said[:3] + said[4:]
        found = walk.places_of(theirs, ours)
        self.assertEqual(differences(found), [('focus and what was said before', 'said before', ['link 3'], [])])

    def test_a_walk_back_is_the_same_list_and_nvda_tab_is_a_tabs_report(self):
        self.assertEqual([walk.walk_of(k) for k in ('shift+g', 'nvda+tab', 'Tab', 'shift+tab', 'g')], ['g', 'tab', 'tab', 'shift+tab', 'g'])


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh, or the bundle)")
class TheElements(unittest.TestCase):
    def test_an_element_is_found_by_its_place_whatever_its_id(self):
        box = read(page(link(2, 'one'), link(3, 'same'), link(4, 'two')))
        ours = read(page(link(12, 'one'), link(13, 'same'), link(14, 'two')))
        self.assertEqual(match.match(by_id(box, 3), box, ours)[0].element.id[1], 13)

    def test_one_element_lost_does_not_move_the_others(self):
        words = [f'item {n}' for n in range(10)]
        box = read(page(*(link(20 + n, word) for n, word in enumerate(words))))
        ours = read(page(*(link(40 + n, word) for n, word in enumerate(words) if n != 3)))
        self.assertEqual([getattr(match.match(by_id(box, 20 + n), box, ours)[0], 'element', None) and match.match(by_id(box, 20 + n), box, ours)[0].element.own for n in range(10)],
                         [None if n == 3 else word for n, word in enumerate(words)])

    def test_two_that_cannot_be_told_apart_are_not_guessed_at(self):
        alike = lambda *numbers: read(page(*(link(n, 'x' * 50) for n in numbers)))
        box, ours = alike(2, 3, 4, 5, 6), alike(12, 13, 14, 15)
        self.assertEqual(match.match(by_id(box, 4), box, ours), (None, match.AMBIGUOUS))

    def test_the_nth_of_like_elements_is_the_nth_where_both_sides_have_as_many(self):
        box = read(page(*(link(n, 'x' * 50) for n in (2, 3, 4, 5, 6))))
        ours = read(page(*(link(n, 'x' * 50) for n in (12, 13, 14, 15, 16))))
        self.assertEqual(match.match(by_id(box, 4), box, ours)[0].element.id[1], 14)

    def test_an_element_of_a_kind_only_elsewhere_is_not_in_the_buffer(self):
        box = read(page(control(2, 33, 'ul', link(3, 'in a list')), TEXT.format('')))
        ours = read(page(control(5, 34, 'div', link(6, 'elsewhere, and other words round it'))))
        self.assertEqual(match.match(by_id(box, 3), box, ours), (None, match.ABSENT))


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh, or the bundle)")
class WhatIsThereOnOneSideOnly(unittest.TestCase):
    def test_two_of_the_boxs_do_not_both_stand_for_one_of_ours(self):
        x = lambda number: control(number, 1060, 'span', TEXT.format('x'))
        found = walk.places_of(*sides_of(page(link(2, 'Go', x(3), x(4))), page(link(2, 'Go', x(3))), 2))
        self.assertEqual(differences(found), [('buffer', 'element', 'present', 'absent')])

    def test_what_only_ours_holds_in_the_link_is_named_though_the_box_has_its_like(self):
        span = lambda number, word: control(number, 1060, 'span', TEXT.format(word))
        found = walk.places_of(*sides_of(page(link(2, 'Go', span(3, 'One'))), page(link(2, 'Go', span(3, 'One'), span(4, 'Two'))), 2))
        self.assertEqual(differences(found), [('buffer', 'element', 'absent', 'present')])

    def test_a_missing_link_is_not_its_neighbour(self):
        box = read(page(link(2, 'Home'), link(3, 'About'), link(4, 'Contact')))
        ours = read(page(link(12, 'Home'), link(14, 'Contact')))
        self.assertEqual(match.match(by_id(box, 3), box, ours), (None, match.ABSENT))

    def test_a_title_or_a_field_has_no_key_to_compare(self):
        theirs, ours = sides_of(page(link(2, 'Go')), page(link(2, 'Go')), 2)
        ours.unit['key'] = 'click'
        found = walk.places_of(theirs, ours)
        self.assertEqual((statuses(found)['key'], differences(found)), (places.UNRECORDED, []))

    def test_every_answer_of_the_focus_that_both_hold_is_compared(self):
        theirs, ours = with_focus()
        theirs.focus = [{**FOCUS[0], 'value': 'http://box:9/a?b#c', 'description': 'More', 'text': {'text': 'Go on'}}]
        ours.answers[(markup.HANDLE, 2)].update(value='http://host:9/a?b#c', description=None, text={'text': 'Go'})
        self.assertEqual(differences(walk.places_of(theirs, ours)), [("browser's tree", 'description', 'More', ''), ("browser's tree", 'text', 'Go on', 'Go')])


def found_with(*findings, unrecorded=()):
    """The seven places, equal but for `findings` [(place, changes)] and the `unrecorded`."""
    found = {name: places.Place(name, compared=1) for name in places.ORDER}
    for name, changes in findings: found[name].findings.append(places.Finding(name, 'a', 'b', 'x', 'y', changes=changes))
    for name in unrecorded: found[name].lacks('it')
    return [found[name] for name in places.ORDER]


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh, or the bundle)")
class TheAnswer(unittest.TestCase):
    def answer(self, *findings, **more): return places.judge(found_with(*findings, **more), 9).answer

    def test_the_four_answers(self):
        self.assertEqual(self.answer(('buffer', True), unrecorded=["browser's tree"]), places.CONFIRMED)
        self.assertEqual(self.answer(('buffer', None)), places.PROBABLE)
        self.assertEqual(self.answer(('buffer', None), unrecorded=["browser's tree"]), places.UNRESOLVED)
        self.assertEqual(self.answer(('buffer', None), ('focus and what was said before', None)), places.UNRESOLVED)
        self.assertEqual(self.answer(unrecorded=['buffer']), places.TOO_LITTLE)

    def test_a_value_that_put_back_changes_nothing_is_not_the_one_named(self):
        judged = places.judge(found_with(('what NVDA was given', False), ('buffer', True)), 9)
        self.assertEqual((judged.earliest.name, judged.answer, judged.ruled_out), ('buffer', places.CONFIRMED, 1))
        self.assertEqual(self.answer(('buffer', False), ('words', None)), places.UNRESOLVED)

    def test_the_exit_statuses(self):
        self.assertEqual([places.STATUS[a] for a in (None, places.CONFIRMED, places.PROBABLE, places.UNRESOLVED, places.TOO_LITTLE)], [0, 1, 1, 3, 3])


@unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh, or the bundle)")
class TheCommand(unittest.TestCase):
    def run_it(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try: return command.main(list(argv)), out.getvalue() + err.getvalue()
            except SystemExit as e: return e.code, err.getvalue()

    def test_wrong_arguments_and_unreadable_files_end_with_2(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.run_it(folder)[0], 2)
            self.assertEqual(self.run_it(folder, folder, '--unit', 'links', 'first')[0], 2)
            status, said = self.run_it(folder, folder)
            self.assertEqual(status, 2)
            self.assertIn('pass.json', said)

    def made(self, folder, rows, manifest=None):
        """A job of one capture of page 7, and a pass whose table holds `rows`."""
        root = pathlib.Path(folder)
        (root / 'units').mkdir()
        (root / 'units' / 'units.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
        (root / 'pass.json').write_text('{"recordings": "r"}', encoding='utf-8')
        (root / 'page.json').write_text('{"capture": {"url": "http://x:7/"}}', encoding='utf-8')
        (root / 'manifest.json').write_text(json.dumps(manifest if manifest is not None else {'captures': [{'file': 'page.json'}]}), encoding='utf-8')
        return str(root)

    def test_a_pass_with_no_unit_of_the_captured_page_ends_with_2_not_0(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.made(folder, [])
            status, said = self.run_it(root, root)
            self.assertEqual((status, 'holds no unit' in said), (2, True))

    def test_a_file_of_another_shape_ends_with_2_not_1(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.made(folder, [], manifest={})
            self.assertEqual(self.run_it(root, root)[0], 2)

    def test_a_unit_is_looked_for_on_every_page(self):
        row = lambda port, i: {'port': port, 'reading': 'devtools-linux', 'build': '159.0', 'channel': 'links', 'i': i, 'verdict': 'agree', 'in_figure': True}
        with tempfile.TemporaryDirectory() as folder:
            root = self.made(folder, [row(7, 0), row(8, 1)])
            args = argparse.Namespace(port=None, unit=('links', '1'), build=None)
            found = {port: ('file', {}) for port in (7, 8)}
            self.assertEqual([port for port, *_ in command.chosen(args, found, str(pathlib.Path(root) / 'units' / 'units.jsonl'))], [8])

    def test_a_replays_report_is_read_from_the_replay_and_its_recordings_from_the_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            (pathlib.Path(folder) / 'pass.json').write_text('{"recordings": "live", "readings": "replayed"}', encoding='utf-8')
            self.assertEqual(sides.readings_of(folder), ('live', 'replayed'))

    def test_a_stop_whose_tree_cannot_be_told_has_no_tree_of_ours(self):
        unit = {'channel': 'stops', 'build': '159.0', 'port': 7, 'i': 0, 'foresay_index': 0}
        with tempfile.TemporaryDirectory() as folder:
            ours = sides.ours_of([unit], unit, 'units.jsonl', (folder, folder), {})
        self.assertEqual((ours.nodes, 'which tree' in ours.lacks), (None, True))

    def test_the_json_is_refused_inside_a_checkout(self):
        status, said = self.run_it('nothing', 'nothing', '--json', str(HERE / 'out.json'))
        self.assertEqual(status, 2)
        self.assertIn('ADR 0047', said)
        self.assertFalse((HERE / 'out.json').exists())

    def test_the_build_nearest_the_captures_browser_is_read(self):
        rows = [{'build': '160.0.8195.19'}, {'build': '159.0.8154.6'}]
        body = {'capture': {'environment': {'browserVersion': '156.0.4314.42'}}}
        self.assertEqual((sides.build_of(rows, body), sides.build_of(rows, body, '160.0.8195.19')), ('159.0.8154.6', '160.0.8195.19'))
        with self.assertRaises(sides.Refused): sides.build_of(rows, body, '1.0')


if __name__ == '__main__': unittest.main()
