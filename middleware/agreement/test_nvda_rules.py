"""nvda_rules.py and the text of a rule (A11-1051). Every unit here is made up; the table of rules is the repository's own."""
import json, os, pathlib, re, sys, unittest

import next_batch as nb
import nvda_rules as rules
from test_next_batch import Host, both, missed, read

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'middleware' / 'results' / 'dev-loop' / 'a11-1048'))
import check_rules  # noqa: E402


class Table(unittest.TestCase):
    def test_the_table_has_no_fault(self):
        self.assertEqual(check_rules.faults((ROOT / 'middleware' / 'docs' / 'rules.md').read_text(encoding='utf-8')), [])

    def test_every_rule_a_miss_or_the_history_can_name_has_a_row(self):
        given = {*rules.LISTED.values(), *(rule for rule, _ in rules.WORDS), *rules.HISTORY, 'off-screen', 'stop-states', 'name'}
        self.assertEqual(given - set(rules.read_rules()), set())

    def test_a_short_file_name_is_written_in_full(self):
        row = rules.read_rules()['link-listed']
        self.assertIn('`source/virtualBuffers/gecko_ia2.py:404`', row.nvda)
        self.assertIn('`ui/accessibility/platform/ax_platform_node_win.cc:8248/8248`', row.chromium)
        self.assertIn('`third_party/blink/renderer/modules/accessibility/ax_object.cc:4076/4168`', row.where)

    def test_every_source_a_row_names_is_given_in_full(self):
        cells = ' '.join(f'{row.nvda} {row.chromium}' for row in rules.read_rules().values())
        self.assertEqual([name for name in re.findall(r'`([^`]+\.\w+):', cells) if '/' not in name], [])

    def test_a_table_that_is_not_there_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'no table'): rules.read_rules(__file__.replace('test_nvda_rules.py', 'guard-pages.txt'))

    def test_claude_md_says_where_the_rules_are_and_the_line_of_a_fix(self):
        text = (ROOT / 'CLAUDE.md').read_text(encoding='utf-8')
        self.assertIn('middleware/docs/rules.md', text); self.assertIn('`Rule: <id>`', text); self.assertIn('No branch for one page', text)


class SeemsAbout(unittest.TestCase):
    def test_an_id_of_one_word_points_only_in_backticks_and_one_of_two_as_it_is_written(self):
        self.assertEqual([nb.says_rule(text, rule) for text, rule in (('the name is wrong', 'name'), ('the `name` rule', 'name'), ('Off screen again', 'off-screen'))], [False, True, True])


class Placed(unittest.TestCase):
    def of(self, boxes, foresay, channel='stops', same=True):
        return rules.rule_of({'fleet_text_1': boxes, 'foresay_text': foresay, 'channel': channel, 'same_control': same, 'fleet_says_off_screen': 'off screen' in (boxes or ''), 'foresay_says_off_screen': 'off screen' in (foresay or '')})

    def test_a_miss_is_placed_by_what_differs(self):
        self.assertEqual([self.of('a, link', 'clickable, a, link'), self.of('a, off screen', 'a'), self.of(None, 'a', channel='links'), self.of('a', 'b', channel='lists', same=False), self.of('a', 'b'), self.of('a, link', 'link, a')],
                         ['clickable', 'off-screen', 'link-listed', 'list-listed', 'name', 'stop-states'])

    def test_no_rule_is_known_for_a_channel_no_row_lists_or_texts_that_do_not_differ(self):
        self.assertEqual([self.of(None, 'a', channel='field'), self.of('a', 'a')], [None, None])


class Rules(Host):
    def reported(self, rows, tickets=()):
        self.before = self.a_pass('before', self.base, rows)
        if self.head == self.base: self.a_batch()
        now = self.a_pass('now', self.head, rows)
        self.tickets(list(tickets))
        status, _, why = self.run_command('report', now, '--before', self.before, '--tickets', os.path.join(self.d, 'tickets.json'), '--to', os.path.join(self.d, 'to'))
        self.assertEqual(status, 0, why)
        return json.loads(read(os.path.join(self.d, 'to', 'next-batch.json')))

    def test_a_text_names_one_rule_its_place_what_foresay_does_and_every_unit(self):
        rows = [*both(0, 'a, link', 'a, visited, link'), *both(1, 'b, link', 'b, visited, link', port=18002)]
        text = self.reported(rows)['tickets'][0]['description']
        self.assertEqual([line for line in text.splitlines() if line.startswith('Rule:')], ['Rule: link-words'])
        for said in ('`source/virtualBuffers/gecko_ia2.py:175`', '`ui/accessibility/platform/ax_platform_node_win.cc:8156/8156`', 'Foresay (approximates): NVDA', '`middleware/runtime/axtree.py:355`',
                     '- 18001 stops 0\n', '- 18002 stops 1\n', f'now, 160.0.8195.19: 2 on 2; now, 159.0.8154.6: 2 on 2', 'placed by its symptom'):
            self.assertIn(said, text)

    def test_a_rule_of_the_history_comes_before_a_larger_one_never_fixed_and_its_text_says_replace(self):
        rows = [r for i in range(3) for r in both(i, 'thing, link', 'thing, link, region', port=18002)] + [r for i in range(3) for r in both(i, 'thing, link', 'thing, link, heading', port=18003)] + missed(0)
        os.makedirs(os.path.join(self.repository, 'middleware', 'results', 'dev-loop', 'a11-883'))
        rows = [r for r in rows if 'region' not in r['foresay_text']]
        found = self.reported(rows)
        first = found['tickets'][0]
        self.assertEqual([t['description'].split('\n')[0] for t in found['tickets']], ['Rule: clickable', 'Rule: heading-level'])
        self.assertIn('**replace** what Foresay does for it, and add no branch', first['description'])
        self.assertIn('- A11-883: middleware/results/dev-loop/a11-883/\n- A11-909\n', first['description'])
        self.assertEqual((first['priority'], found['tickets'][1]['priority']), ('high', 'medium'))
        self.assertNotIn('**replace**', found['tickets'][1]['description'])

    def test_a_fix_commit_with_the_rules_line_makes_a_rule_one_fixed_before(self):
        self.commit('fix(middleware): headings (A11-2000)\n\nRule: heading-level', {'emu/a.py': 'x\n'})
        self.commit('docs: says it (A11-2001)\n\nRule: heading-level', {'emu/b.py': 'x\n'})
        self.head = self.git('rev-parse', 'HEAD')
        rows = [r for i in range(2) for r in both(i, 'thing, link', 'thing, link, region', port=18002)] + both(0, 'thing, link', 'thing, link, heading')
        found = self.reported(rows)
        self.assertEqual([(r['id'], r['earlier']) for r in found['rules']], [('landmark-words', ['A11-770', 'A11-1043']), ('heading-level', ['A11-2000'])])
        never = self.reported(both(0, 'thing, link', 'thing, link, document', port=18002) + both(0, 'thing, link', 'thing, link, heading'))
        self.assertEqual([r['id'] for r in never['rules']], ['heading-level', 'stop-told'])

    def test_no_rule_known_is_one_text_however_many_pages_and_keeps_its_place_among_four(self):
        unknown = [r for port in (18020, 18021, 18022) for r in both(0, None, 'x', channel='field', port=port)]
        rows = [r for n, said in enumerate(('region', 'heading', 'document', 'link, visited')) for i in range(5) for r in both(i, 'thing', f'thing, {said}', port=18030 + n)]
        found = self.reported(rows + unknown)
        self.assertEqual(len(found['tickets']), 4)
        last = found['tickets'][-1]['description']
        self.assertEqual(last.split('\n')[0], 'Rule: no rule known')
        self.assertIn('No row of `middleware/docs/rules.md` decides these units', last)
        self.assertIn('- 18020 field 0\n- 18021 field 0\n- 18022 field 0\n', last)
        self.assertEqual(sum(t['description'].startswith('Rule: no rule known') for t in found['tickets']), 1)
        self.assertEqual(found['rules'][-1]['id'], 'no rule known')
        covered = self.reported(unknown, [{'key': 'A11-1', 'title': 't', 'text': 'Rule: no rule known'}])
        self.assertEqual(covered['tickets'], [])


if __name__ == '__main__': unittest.main()
