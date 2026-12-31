"""A11-1178: the keys without a reader, on a made-up page whose one-time `keydown` listener moves the focus into a dialog."""
import shutil, subprocess, unittest
from unittest import mock

from two_readers import captures, compare, explain, keys, reasons
from two_readers.design import GUIDEPUP, OWN
from two_readers.test_explain import EPOCH, a_record, home
from two_readers.test_late_and_moving import START, Sets, mark

PAGE = '''<html><body><a href="#a" id="first_link">Elsewhere</a>
<div id="box" role="dialog" tabindex="-1"><button id="close_it">Close</button></div><a href="#b">Next</a>
<script>%s</script></body></html>'''
ONCE = "document.addEventListener('keydown', function (e) { e.preventDefault(); document.getElementById('box').focus(); }, {once: true});"
IGNORES_CONTROL = "document.addEventListener('keydown', function f(e) { if (e.key === 'Tab') { e.preventDefault(); document.getElementById('box').focus(); document.removeEventListener('keydown', f); } });"


def can_press():
    """Whether this host has Node, Playwright and a Chromium that starts."""
    if not shutil.which('node'): return False
    probe = "const { chromium } = await import('@playwright/test'); await (await chromium.launch()).close();"
    return subprocess.run(['node', '--input-type=module', '-e', probe], cwd=keys.HERE, capture_output=True, check=False, timeout=120).returncode == 0


def steps(*made):
    """[(ms after the start, key, kind, mode)] as our record holds them."""
    return [{'sentAtEpochMs': EPOCH + START + at, 'key': key, 'kind': kind, 'mode': mode, 'utterances': []} for at, key, kind, mode in made]


def walked(first):
    return a_record(start=1, stops=[first, 'Next, link, focused'], presses=(100, 400))


class Walked(Sets):
    def both(self):
        self.set_of([walked('Close, button, focused')] * 3, [walked('Box, dialog, focused')] * 3)
        return self.loaded()[18900]

    def compared_with(self, pressed): return compare.compare(self.loaded(), [18900], draws=10, pressed=pressed)[0]


class TheKeysOfEachReader(Walked):
    def test_the_walk_is_tabs_and_guidepup_sends_a_control_before_each(self):
        by_side = self.both()
        found = {side: keys.side_keys('stops', side, by_side, captures.Sides()) for side in (GUIDEPUP, OWN)}
        self.assertEqual([(a['atMs'], a['control'], a['key']) for a in found[GUIDEPUP]['actions']], [(0, True, 'Tab'), (300, True, 'Tab')])
        self.assertEqual([(a['atMs'], a['control'], a['key']) for a in found[OWN]['actions']], [(0, False, 'Tab'), (300, False, 'Tab')])
        self.assertEqual(found[OWN]['start age s'], 3.1)

    def test_a_parts_keys_are_our_records_and_nvdas_commands_do_not_reach_the_page(self):
        made = steps((9200, 'enter', 'activation', 'browse'), (9400, 'nvda+t', 'script', 'browse'), (9500, 'h', 'script', 'browse'), (9600, 'downarrow', 'script', 'focus'),
                     (9700, 'typed', 'field', 'focus'), (9800, 'typed', 'field', 'focus'), (9900, 'tab', 'tab', 'browse'), (9950, 'downarrow', 'script', 'browse'))
        def part(with_record):
            record = a_record()
            record['capture']['diagnostics'] += [mark('routeChange', 9100, activating=True), mark('routeChange', 12000), mark('walkPresses', 12500, walkEndedAtMs=EPOCH + START + 12500, pressTimes=[])]
            if with_record: record['capture']['diagnostics'].append(mark('ownNvdaRecord', 13000, steps=made))
            return record
        self.set_of([part(False)] * 3, [part(True)] * 3)
        by_side = self.loaded()[18900]
        own = keys.side_keys('routeChange', OWN, by_side, captures.Sides())['actions']
        theirs = keys.side_keys('routeChange', GUIDEPUP, by_side, captures.Sides())['actions']
        self.assertEqual([a['key'] for a in own], ['Enter', None, None, 'ArrowDown', '1', '2', 'Tab', None])
        self.assertEqual([a['control'] for a in own], [True] + [False] * 7)      # before the Enter that activates, and nowhere else
        self.assertEqual(([a['key'] for a in theirs], [a['control'] for a in theirs]), ([a['key'] for a in own], [True] * 8))


class WhatWasNotCompared(Walked):
    """Nothing is ruled out of a key that was not pressed on both sides, and the report is written whatever a home holds."""
    def reasons_with(self, unit_key, compared, parts_at=None, of_the_keys=False):
        side = {'actions': [{'control': False, 'age s': 1}] * 3, 'start age s': 1, 'capture': 'x'}
        tried = {'browser': '1', 'keys compared': compared, 'sides': {GUIDEPUP: side, OWN: side}, 'parts at': parts_at, 'of the keys': of_the_keys, 'unit key': unit_key}
        self.both()
        with mock.patch.object(keys, 'of_unit', return_value=tried):
            return self.reasons_of(self.compared_with(mock.Mock()), 'stops')

    def test_a_unit_past_the_keys_compared_could_not_be_tried(self):
        for reason in self.reasons_with(unit_key=2, compared=2): self.assertEqual(reason['checked'][-1], reasons.NOT_PRESSED)

    def test_a_unit_inside_them_was_tried_and_did_not_part(self):
        for reason in self.reasons_with(unit_key=1, compared=2): self.assertEqual(reason['checked'][-1], reasons.NOT_PARTED)

    def test_one_run_is_asked_for_once(self):
        by_side = self.both()
        pressed = keys.Keys([home(self.folder)])
        with mock.patch.object(keys, 'press', side_effect=RuntimeError('x')) as press:
            for _ in range(2): pressed.tried('stops', by_side, captures.Sides())
        self.assertEqual(press.call_count, 1)

    def test_a_parting_of_the_keys_is_a_reason_only_at_or_before_the_units_key(self):
        for reason in self.reasons_with(unit_key=1, compared=3, parts_at=1, of_the_keys=True): self.assertTrue(reason['why'].startswith(reasons.KEYS), reason)

    def test_a_parting_after_the_units_key_is_no_reason(self):
        for reason in self.reasons_with(unit_key=0, compared=3, parts_at=1, of_the_keys=True): self.assertEqual((reason['why'], reason['checked'][-1]), (reasons.NOT_KNOWN, reasons.NOT_PARTED))

    def test_a_parting_of_the_time_is_no_reason(self):
        for reason in self.reasons_with(unit_key=1, compared=3, parts_at=0): self.assertEqual((reason['why'], reason['checked'][-1]), (reasons.NOT_KNOWN, reasons.NOT_PARTED))

    def test_two_versions_of_one_reader_press_the_same_keys_and_none_are_asked_for(self):
        unit = {'channel': 'stops', 'phrase': 'x'}
        self.assertTrue(reasons.keys_apply(unit, captures.Sides()))
        self.assertFalse(reasons.keys_apply(unit, captures.Sides(('a', 'b'), OWN)))

    def test_the_terminal_names_an_element_by_number_alone(self):
        focus = {'tag': 'button', 'id': 'close_it', 'role': None, 'name': 'Close', 'href': None}
        side = {'startMs': 1000, 'start age s': 1, 'key capture': 'x', 'steps': [{'action': 0, 'key': 'Tab', 'focus': focus}]}
        unit = {'keys': {'browser': '1', 'sides': {GUIDEPUP: side, OWN: side}, 'parts at': None, 'keys compared': 1, 'unit key': 0}}
        said = '\n'.join(explain.keys_text(unit, words=False))
        self.assertIn('key 1 Tab: element 1', said)
        for word in ('button', 'close_it', 'Close'): self.assertNotIn(word, said)
        self.assertIn("<button> id='close_it' name='Close'", '\n'.join(explain.keys_text(unit, words=True)))

    def test_keys_that_take_longer_than_the_bound_are_all_pressed_closer_together(self):
        self.set_of([a_record(start=1, presses=(100, 60_100, 120_100))] * 3, [a_record(start=1, presses=(100, 400))] * 3)
        run = keys.run_of(GUIDEPUP, keys.side_keys('stops', GUIDEPUP, self.loaded()[18900], captures.Sides()))
        self.assertEqual(([a['atMs'] for a in run['actions']], run['startMs']), ([0, 30_000, 60_000], 0))

    def test_the_wait_for_the_pages_age_is_cut_to_leave_the_keys_their_spacing(self):
        run = keys.run_of(OWN, {'start age s': 127, 'actions': [{'atMs': 0, 'control': False, 'key': 'Tab'}, {'atMs': 20_000, 'control': False, 'key': 'Tab'}]})
        self.assertEqual((run['startMs'], [a['atMs'] for a in run['actions']]), (40_000, [0, 20_000]))

    def test_a_home_that_cannot_be_read_is_missing_and_not_an_error(self):
        by_side = self.both()
        with mock.patch.object(keys.page_code, 'find_snapshot', side_effect=ValueError('broken')):
            tried = keys.Keys(['x']).tried('stops', by_side, captures.Sides())
        self.assertEqual((tried['missing'], tried['why']), (keys.NO_SAVED_PAGE, 'ValueError: broken'))


class PartKeys(Sets):
    def test_the_presses_start_with_the_part_and_a_keys_age_is_the_captures(self):
        def part(steps_):
            record = a_record()
            record['capture']['diagnostics'] += [mark('routeChange', 9100, activating=True), mark('routeChange', 20000), mark('walkPresses', 20500, walkEndedAtMs=EPOCH + START + 20500, pressTimes=[])]
            if steps_: record['capture']['diagnostics'].append(mark('ownNvdaRecord', 21000, steps=steps((14100, 'enter', 'activation', 'browse'), (15100, 'tab', 'tab', 'browse'))))
            return record
        self.set_of([part(False)] * 3, [part(True)] * 3)
        by_side = self.loaded()[18900]
        own, theirs = (keys.side_keys('routeChange', side, by_side, captures.Sides()) for side in (OWN, GUIDEPUP))
        self.assertEqual([a['atMs'] for a in own['actions']], [0, 1000])
        self.assertEqual([round(a['age s'] - own['start age s'], 1) for a in own['actions']], [5.0, 6.0])
        self.assertEqual([a['age s'] for a in theirs['actions']], [None, None])


class NoBrowser(Walked):
    def test_a_browser_that_cannot_start_is_missing_with_its_reason_and_the_rest_is_printed(self):
        self.both()
        with mock.patch.object(keys, 'press', side_effect=RuntimeError('no browser here')):
            result, full, summary = self.run_explain('stops', '0', '--keys', '--jobs', self.jobs)
        unit = result['units'][0]
        self.assertEqual((unit['keys']['missing'], unit['keys']['why']), (keys.NOT_RUN, 'RuntimeError: no browser here'))
        for said in (full, summary): self.assertIn(f'missing: {keys.NOT_RUN}', said)
        self.assertNotIn('no browser here', summary)
        self.assertIn("5. The page's code", full)

    def test_without_the_flag_no_browser_is_asked_and_the_reason_says_the_keys_were_not_tried(self):
        self.both()
        with mock.patch.object(keys, 'press') as press:
            result, _, _ = self.run_explain('stops', '0', '--jobs', self.jobs)
            report = self.compared()
        press.assert_not_called()
        self.assertNotIn('keys', result['units'][0])
        for reason in self.reasons_of(report, 'stops'): self.assertIn(reasons.NOT_TRIED, reason['checked'])


@unittest.skipUnless(can_press(), 'no Node, Playwright and Chromium on this host')
class InChromium(Walked):
    def pressed(self, script):
        by_side = self.both()
        return by_side, keys.Keys([home(self.folder, html=PAGE % script)])

    def test_a_page_that_adds_an_element_above_between_loads_does_not_part_the_sides(self):
        by_side, pressed = self.pressed(IGNORES_CONTROL + "window.addEventListener('keydown', function (e) { if (e.key === 'Control') document.body.prepend(document.createElement('p')); });")
        self.assertIsNone(pressed.tried('stops', by_side, captures.Sides())['parts at'])

    def test_control_first_and_tab_alone_part_at_the_first_key(self):
        by_side, pressed = self.pressed(ONCE)
        tried = pressed.tried('stops', by_side, captures.Sides())
        self.assertNotIn('missing', tried, tried.get('why'))
        first = {side: [(s['key'], s['focus']['id']) for s in one['steps'] if s['action'] == 0] for side, one in tried['sides'].items()}
        self.assertEqual(first, {GUIDEPUP: [('Control', 'box'), ('Tab', 'close_it')], OWN: [('Tab', 'box')]})
        self.assertEqual((tried['parts at'], tried['of the keys']), (0, True))
        _, full, summary = self.run_explain('stops', '0', '--keys', '--jobs', self.jobs, html=PAGE % ONCE)
        self.assertIn('the sides part first after key 1', summary)
        self.assertIn("<button> id='close_it'", full)
        for word in ('close_it', 'button', 'Close', 'Elsewhere', '127.0.0.1'): self.assertNotIn(word, summary.replace(self.folder, ''))

    def test_the_comparison_gives_the_keys_as_the_reason(self):
        _, pressed = self.pressed(ONCE)
        report = self.compared_with(pressed)
        found = [reason for reason in self.reasons_of(report, 'stops') if reason['why'].startswith(reasons.KEYS)]
        self.assertTrue(found)
        self.assertIn('after key 1 of the part', found[0]['why'])
        self.assertEqual([(e['step'], e['capture'].split()[2]) for e in found[0]['evidence']], [('key 1', GUIDEPUP), ('key 1', OWN)])
        self.assertNotIn('close_it', str(report))
        self.assertEqual(len(pressed.made), 1)      # one run for every unit of the part

    def test_a_page_that_ignores_control_gives_no_parting_and_no_reason(self):
        by_side, pressed = self.pressed(IGNORES_CONTROL)
        self.assertIsNone(pressed.tried('stops', by_side, captures.Sides())['parts at'])
        for reason in self.reasons_of(self.compared_with(pressed), 'stops'):
            self.assertEqual(reason['why'], reasons.NOT_KNOWN)
            self.assertIn(reasons.NOT_PARTED, reason['checked'])


class OfTheTimeAndNotTheKeys(unittest.TestCase):
    """What parts when the same keys go at the other side's times is the page's clock, not the keys."""
    def side(self, control): return {'start age s': 1, 'actions': [{'atMs': 0, 'control': control, 'key': 'Tab'}]}

    def answered(self, one, other, control):
        step = lambda name, at: {'name': name, 'steps': [{'action': 0, 'key': 'Tab', 'focus': {'tag': 'a', 'id': at}}]}
        return [step(GUIDEPUP, one), step(OWN, other), step(None, control)]

    def test_an_element_is_known_by_its_id_else_by_what_it_says_and_where_it_leads(self):
        link = {'tag': 'a', 'id': None, 'role': None, 'name': 'Read more', 'href': '/a'}
        self.assertEqual(keys.element({**link, 'id': 'x'}), keys.element({**link, 'id': 'x', 'name': 'Now other words'}))
        self.assertEqual(keys.element(link), keys.element(dict(link)))
        self.assertNotEqual(keys.element(link), keys.element({**link, 'href': '/b'}))

    def test_the_third_run_decides(self):
        found = {GUIDEPUP: self.side(True), OWN: self.side(False)}
        self.assertEqual([(run['name'], run['actions'][0]['control']) for run in keys.runs_of(found)], [(GUIDEPUP, True), (OWN, False), (None, True)])
        self.assertEqual(keys.parting(found, self.answered('x', 'y', 'x')), (0, True))
        self.assertEqual(keys.parting(found, self.answered('x', 'y', 'y')), (0, False))
        self.assertEqual(keys.parting(found, self.answered('x', 'x', 'x')), (None, False))
