"""miss_groups.py (A11-1000). Every text here is made up: no captured page is committed."""
import contextlib, io, json, os, subprocess, tempfile, unittest
from unittest import mock

import quiet_monitoring  # noqa: F401
import miss_groups as mg

A, B = '160.0.8195.19', '159.0.8154.6'
ADDRESS = 'http://capture-host:18001/'


def row(i, boxes, foresay, verdict='miss', build=A, channel='stops', port=18001, same=True, class_='unexplained, stops', reading='devtools-linux'):
    return {'round': 'made-up', 'build': build, 'reading': reading, 'address': f'http://capture-host:{port}/', 'port': port, 'channel': channel, 'i': i,
            'fleet_text_1': boxes, 'foresay_text': foresay, 'same_control': same, 'verdict': verdict, 'class': class_}


def both(i, boxes, foresay, **kw): return [row(i, boxes, foresay, build=build, **kw) for build in (A, B)]


def pass_at(d, rows, name='now', told=None):
    out = os.path.join(d, name)
    os.makedirs(os.path.join(out, 'units'))
    with open(os.path.join(out, 'units', 'units.jsonl'), 'w') as f: f.writelines(json.dumps(r) + '\n' for r in rows)
    with open(os.path.join(out, 'pass.json'), 'w') as f: json.dump(told or {'pass': name, 'commit': 'abc123'}, f)
    return out


def read(*path):
    with open(os.path.join(*path), encoding='utf-8') as f: return f.read()


def one(rows, **kw):
    """The one group of a table that holds these rows."""
    with tempfile.TemporaryDirectory() as d:
        group, = mg.found_in(pass_at(d, rows), repository=d, **kw)['groups']
    return group


class TheHistorysCommand(unittest.TestCase):
    """A11-1137."""

    def built(self, rows, name='now'):
        with tempfile.TemporaryDirectory() as d:
            out = pass_at(d, rows, name)
            mg.build(out, repository=d)
            return out, read(out, 'miss-groups.md')

    def test_it_stands_under_each_unit_of_a_group_and_of_the_one_build_list(self):
        out, text = self.built([*both(0, 'clickable, Made up, link', 'Made up, link'), *both(1, 'clickable, Other, link', 'Other, link'), row(7, 'Made up, link, visited', 'Made up, link', channel='links')])
        for channel, i in (('stops', 0), ('stops', 1), ('links', 7)):
            self.assertIn(f'  - in the pass before: not known\n  - history: `python3 middleware/agreement/why.py {out} 18001 {channel} {i}`', text)
        self.assertEqual(text.count('  - history: '), 3)

    def test_it_runs_as_written_from_a_folder_with_a_space(self):
        out, text = self.built(both(0, 'clickable, Made up, link', 'Made up, link'), name='a pass')
        self.assertIn(f"why.py '{out}' 18001 stops 0`", text)

    def test_a_page_with_no_port_of_the_saved_set_has_none(self):
        _, text = self.built([{**r, 'port': None} for r in both(0, 'clickable, Made up, link', 'Made up, link')])
        self.assertNotIn('why.py', text)

    def test_the_summary_at_the_head_holds_no_command(self):
        _, text = self.built(both(0, 'clickable, Made up, link', 'Made up, link'))
        self.assertNotIn('why.py', text.split('# fix(middleware)')[0])


class Direction(unittest.TestCase):
    """The two columns: swapping them turns these red."""

    def test_clickable_only_the_boxes_say(self):
        group = one(both(0, 'clickable, Made up, link', 'Made up, link'))
        self.assertEqual((group['id'], group['sentence']), ('boxes-only/clickable', 'the boxes say "clickable" and Foresay does not'))

    def test_clickable_only_foresay_says(self):
        group = one(both(0, 'Made up, link', 'clickable, Made up, link'))
        self.assertEqual((group['id'], group['sentence']), ('foresay-only/clickable', 'Foresay says "clickable" and the boxes do not'))

    def test_document_only_the_boxes_say(self):
        group = one(both(0, 'A title, document, focused', 'Skip, link, focused', same=False))
        self.assertEqual((group['id'], group['sentence']), ('boxes-only/document', 'the boxes say "document" and Foresay does not'))

    def test_document_only_foresay_says(self):
        group = one(both(0, 'Skip, link, focused', 'A title, document, focused', same=False))
        self.assertEqual((group['id'], group['sentence']), ('foresay-only/document', 'Foresay says "document" and the boxes do not'))

    def test_the_body_puts_each_text_beside_its_side(self):
        body = one(both(0, 'what the machines said, link', 'what was predicted, link', same=False))['body']
        self.assertIn('  - boxes: "what the machines said, link"\n  - Foresay: "what was predicted, link"', body)


class Rules(unittest.TestCase):
    def slug(self, boxes, foresay, same=True, class_='unexplained, stops'):
        return one(both(0, boxes, foresay, same=same, class_=class_))['id']

    def test_each_rule(self):
        cases = (
            ('boxes-only/no-counterpart', 'Made up, link', None, None),
            ('foresay-only/no-counterpart', None, 'Made up, link', None),
            ('both/other-order', 'list, current, 1', 'list, 1, current', True),
            ('both/same-words', 'Play, button', 'Play, button', True),
            ('boxes-only/off-screen', 'Made up, link, off screen', 'Made up, link', True),
            ('boxes-only/unavailable', 'Next, button, unavailable', 'Next, button', True),
            ('boxes-only/visited', 'Made up, link, visited', 'Made up, link', True),
            ('foresay-only/same-page', 'Made up, link', 'Made up, link, same page', True),
            ('boxes-only/landmark', 'content info landmark, Go, button', 'Go, button', True),
            ('foresay-only/landmark', 'list, Stories, link', 'Global Navigation, navigation landmark, list, Stories, link', True),
            ('both/state', 'Menu, button, expanded', 'Menu, button, collapsed', True),
            ('both/state', 'Page 1, radio button, checked', 'Page 1, radio button, not checked', True),
            ('both/position', 'A course, 1 of 10', 'A course, 1 of 20', True),
            ('both/position', 'list, with 3 items, link', 'list, with 4 items, link', True),
            ('both/other-control', 'Visit, button', 'An island, link', False),
            ('both/not-grouped', 'What, edit, blank', 'Search, edit, blank', True),
            ('foresay-only/not-grouped', 'Made up, link', 'Made up, link, more words', True),
            ('foresay-only/not-grouped', 'Made up, link', 'clickable, Made up, link, more words', True),      # the phrase is not the whole difference
            ('both/not-grouped', 'One, document, blank', 'Two, document, blank', True),      # the document is on both sides
        )
        for expected, boxes, foresay, same in cases:
            with self.subTest(expected, boxes=boxes, foresay=foresay): self.assertEqual(self.slug(boxes, foresay, same), expected)

    def test_a_language_is_told_by_the_class(self):
        self.assertEqual(self.slug('English, Made up, link', 'Made up, link', class_='language, links'), 'boxes-only/language')
        self.assertEqual(self.slug('English, Made up, link', 'Made up, link'), 'boxes-only/not-grouped')

    def test_a_name_that_is_not_before_a_landmark_is_not_part_of_it(self):
        self.assertEqual(self.slug('main landmark, Go, button, more', 'Go, button'), 'boxes-only/not-grouped')

    def test_the_document_stands_before_another_state_and_another_control(self):
        self.assertEqual(self.slug('Skip, link, focused', 'A title, document, focused', same=False), 'foresay-only/document')

    def test_a_phrase_that_is_the_whole_difference_stands_before_the_document(self):
        self.assertEqual(self.slug('document, focused, off screen', 'document, focused'), 'boxes-only/off-screen')

    def test_a_group_is_a_rule_and_a_direction(self):
        rows = both(0, 'A, link, off screen', 'A, link') + both(1, 'B, link', 'B, link, off screen')
        with tempfile.TemporaryDirectory() as d: found = mg.found_in(pass_at(d, rows), repository=d)
        self.assertEqual([g['id'] for g in found['groups']], ['boxes-only/off-screen', 'foresay-only/off-screen'])

    def test_groups_are_ordered_by_units_and_not_grouped_is_last(self):
        rows = [r for i in range(3) for r in both(i, f'x{i}, edit', f'y{i}, edit')] + both(10, 'A, link, visited', 'A, link') + both(11, 'B, link', 'B, link, same page') + both(12, 'C, link', 'C, link, same page')
        with tempfile.TemporaryDirectory() as d: found = mg.found_in(pass_at(d, rows), repository=d)
        self.assertEqual([g['id'] for g in found['groups']], ['foresay-only/same-page', 'boxes-only/visited', 'both/not-grouped'])


class Units(unittest.TestCase):
    def found(self, d, rows, **kw): return mg.found_in(pass_at(d, rows), repository=d, **kw)

    def test_every_unit_missed_on_both_is_counted_once_and_one_build_misses_are_apart(self):
        rows = (both(0, 'a, link', 'b, link') + both(1, 'a, link', 'a, link', verdict='agree') + [row(2, 'c, link', 'd, link'), row(2, 'c, link', 'c, link', verdict='agree', build=B)]
                + [row(3, 'e, link', 'f, link', build=B)] + [row(4, 'g, link', 'h, link', reading='devtools-macos', build=build) for build in (A, B)])
        with tempfile.TemporaryDirectory() as d: found = self.found(d, rows)
        self.assertEqual(found['counts'], {'both': 1, 'one': 2})
        self.assertEqual([(u['i'], u['missed_on'], u['others']) for u in found['one_build']], [(2, [A], {B: 'agree'}), (3, [B], {A: 'no row'})])
        self.assertEqual([u['i'] for g in found['groups'] for u in g['units']], [0])

    def test_the_text_of_a_one_build_miss_is_of_the_build_that_missed(self):
        rows = [row(0, 'a, link', 'a, link', verdict='agree'), row(0, 'a, link', 'wrong, link', build=B)]
        with tempfile.TemporaryDirectory() as d: unit, = self.found(d, rows)['one_build']
        self.assertEqual(unit['foresay'], 'wrong, link')

    def test_a_table_of_one_build_has_no_both_and_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            out = pass_at(d, [row(0, 'a, link', 'b, link')])
            found = mg.build(out, repository=d)
            said = read(out, 'miss-groups.md')
        self.assertEqual((found['counts'], found['groups']), ({'both': 0, 'one': 1}, []))
        self.assertIn('This table holds one build', said)

    def test_the_newest_builds_text_decides_the_group_and_both_are_shown(self):
        rows = [row(0, 'A, link', 'clickable, A, link'), row(0, 'A, link', 'A, link, visited', build=B)]
        group = one(rows)
        self.assertEqual(group['id'], 'foresay-only/clickable')
        self.assertIn(f'  - Foresay on {A}: "clickable, A, link"\n  - Foresay on {B}: "A, link, visited"', group['body'])

    def test_groups_that_do_not_hold_each_unit_once_write_neither_file(self):
        kept = mg.groups_of
        def twice(*args):
            groups = kept(*args)
            for g in groups.values(): g['units'] += g['units']
            return groups
        with tempfile.TemporaryDirectory() as d, mock.patch.object(mg, 'groups_of', twice), contextlib.redirect_stderr(io.StringIO()) as said:
            out = pass_at(d, both(0, 'a, link', 'b, link'))
            for name in mg.FILES: open(os.path.join(out, name), 'w').close()      # an earlier run's
            self.assertEqual(mg.main(['build', out]), 1)
            self.assertEqual([n for n in mg.FILES if os.path.exists(os.path.join(out, n))], [])
        self.assertIn('nothing is written', said.getvalue())


class Before(unittest.TestCase):
    def test_each_state_of_the_pass_before(self):
        now = [r for i in range(7) for r in both(i, f'n{i}, link', f'm{i}, link')]
        earlier = (both(0, 'n0, link', 'm0, link') + [row(1, 'n1, link', 'm1, link'), row(1, 'n1, link', 'n1, link', verdict='agree', build=B)] + both(2, 'n2, link', 'n2, link', verdict='agree')
                   + both(3, 'n3, link', 'n3, link', verdict='fleet-differs') + both(4, 'recaptured, link', 'm4, link') + both(6, 'n6, link', 'n6, link', verdict='agree')[:1] + both(6, 'n6, link', 'n6, link', verdict='unfinished-sweep')[1:])
        with tempfile.TemporaryDirectory() as d:
            found = mg.found_in(pass_at(d, now), pass_at(d, earlier, 'earlier'), repository=d)
        states = {u['i']: u['before'] for g in found['groups'] for u in g['units']}
        self.assertEqual(states, {0: 'missed on both', 1: 'missed on one build', 2: 'agreed', 3: 'left out of the figure', 4: "the boxes' words changed", 5: 'not in that pass', 6: 'left out of the figure'})

    def test_with_no_table_it_is_not_known(self):
        with tempfile.TemporaryDirectory() as d:
            out = pass_at(d, both(0, 'a, link', 'b, link'))
            for before in (None, os.path.join(d, 'gone'), out):      # none named, its table gone, and this pass's own folder
                with self.subTest(before=before):
                    found = mg.found_in(out, before, repository=d)
                    self.assertEqual((found['groups'][0]['units'][0]['before'], found['before']), ('not known', None))
            self.assertIn('| not known |', mg.summary(found, False))

    def test_previous_is_the_last_full_pass_of_the_host_or_nothing(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {'HOME': d}):
            with contextlib.redirect_stdout(io.StringIO()) as said: mg.main(['previous'])
            self.assertEqual(said.getvalue(), '')
            os.makedirs(os.path.join(d, '.local', 'share', 'a11ign'))
            with open(os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-last-full.json'), 'w') as f: json.dump({'out': '/a/pass'}, f)
            with contextlib.redirect_stdout(io.StringIO()) as said: mg.main(['previous'])
        self.assertEqual(said.getvalue(), '/a/pass\n')


class EarlierFixes(unittest.TestCase):
    def repository(self, d):
        def git(*args, check=True): return subprocess.run(['git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', *args], check=check, capture_output=True, text=True).stdout
        def commit(subject, *paths):
            for path in paths:
                os.makedirs(os.path.join(d, os.path.dirname(path)), exist_ok=True)
                with open(os.path.join(d, path), 'a') as f: f.write(subject + '\n')
            git('add', '-A'); git('commit', '-m', subject)
        git('init', '-b', 'main')
        commit('fix(a11-1): say clickable on a heading', 'middleware/runtime/predict.py', 'middleware/runtime/test_predict.py', 'emu/clickable.test.ts', 'emu/NOTES.md', 'emu/rule.ts')
        commit('fix(middleware): Clickable again (A11-2)', 'middleware/runtime/predict.py')
        commit('feat(a11-3): clickable things', 'emu/feature.ts')
        commit('fix(a11-4): clickable in the docs', 'docs/note.md')
        commit('fix(a11-5): something else', 'emu/other.ts')
        git('checkout', '-b', 'side'); commit('chore: side', 'emu/side.ts'); git('checkout', 'main'); commit('chore: here', 'emu/side.ts')
        git('merge', 'side', check=False)      # stops at the conflict, so that the merge commit has a file of its own
        commit('fix(a11-6): merge of clickable', 'emu/side.ts')
        self.assertEqual(git('log', '--merges', '--format=%s').splitlines(), ['fix(a11-6): merge of clickable'])

    def test_the_fix_commits_of_the_predictor_and_their_product_files(self):
        with tempfile.TemporaryDirectory() as d:
            self.repository(d)
            found = mg.earlier_fixes('clickable', d)
        self.assertEqual([c['ticket'] for c in found['commits']], ['A11-2', 'A11-1'])
        self.assertEqual(found['files'], ['middleware/runtime/predict.py', 'emu/rule.ts'])

    def test_a_group_carries_them_and_says_where_git_names_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.repository(d)
            out = pass_at(d, both(0, 'A, link', 'clickable, A, link') + both(1, 'B, link', 'B, link, visited'), 'pass')
            groups = {g['rule']: g for g in mg.found_in(out, repository=d)['groups']}
        self.assertIn('A11-1: fix(a11-1): say clickable on a heading', groups['clickable']['body'])
        self.assertIn('- emu/rule.ts', groups['clickable']['body'])
        self.assertIn('git names no earlier fix', groups['visited']['body'])

    def test_no_repository_is_no_fix(self):
        with tempfile.TemporaryDirectory() as d: self.assertIsNone(mg.earlier_fixes('clickable', d))


class Tickets(unittest.TestCase):
    ROWS = (both(17, 'A, heading', 'clickable, A, heading', channel='headings') + both(31, 'B, heading', 'clickable, B, heading', channel='headings')
            + both(30, 'C, link', 'clickable, C, link', channel='links') + both(102, 'Go, button', 'T, document', same=False))

    def covered(self, *tickets):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'tickets.json')
            with open(path, 'w') as f: json.dump([{'key': key, 'title': 'a title', 'text': text} for key, text in tickets], f)
            out = pass_at(d, self.ROWS)
            found = mg.build(out, tickets_file=path, repository=d)
            return found, {g['id']: [mg.mark(c) for c in g['covered']] for g in found['groups']}, read(out, 'miss-groups.md')

    def test_by_the_line_every_body_carries(self):
        _, marks, _ = self.covered(('A11-1', 'x\nMiss group: foresay-only/clickable\ny'), ('A11-2', 'Miss group: foresay-only/clickable-not'))
        self.assertEqual(marks, {'foresay-only/clickable': ['A11-1 holds its `Miss group:` line'], 'foresay-only/document': []})

    def test_by_the_units_it_names_as_the_tickets_do(self):
        text = '* 18001 headings 17 (`clickable, 3 (of a kind), x`), headings 31, links 30\n* 18001 stop 102 (Foresay: `T, document`)'
        _, marks, said = self.covered(('A11-998', text))
        self.assertEqual(marks, {'foresay-only/clickable': ['A11-998 names 3 of 3 units'], 'foresay-only/document': ['A11-998 names 1 of 1 units']})
        self.assertIn('| A11-998 (3 of 3) |', said)

    def test_part_of_a_group(self):
        found, marks, _ = self.covered(('A11-9', '18001 headings 17 and 31; 18002 links 30'))
        self.assertEqual(marks['foresay-only/clickable'], ['A11-9 names 2 of 3 units'])
        self.assertIn('Open tickets: A11-9 names 2 of 3 units', found['groups'][0]['body'])

    def test_the_forms_a_unit_is_named_in(self):
        for text, named in (('18001 Stops 30-33', [30, 31, 32, 33]), ('18001 stops 5, 2 builds', [5]), ('Units (18001 stop 3) fail', [3]), ('18001 stops 7 (1, 2) and 9', [7, 9])):
            with self.subTest(text): self.assertEqual(mg.named_units(text), {(18001, 'stops', i) for i in named})
        self.assertEqual(mg.named_units('18001 headings 17 and 2 links, 18002 formFields 4'), {(18001, 'headings', 17), (18002, 'formFields', 4)})

    def test_no_list_is_said_and_marks_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out = pass_at(d, self.ROWS)
            mg.build(out, repository=d)
            self.assertIn('No list of open tickets was given', read(out, 'miss-groups.md'))

    def test_a_list_that_cannot_be_read_ends_the_command(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()) as said:
            out = pass_at(d, self.ROWS)
            bad = os.path.join(d, 'bad.json')
            with open(bad, 'w') as f: f.write('{"key": 1}')
            for path in (bad, os.path.join(d, 'none.json')): self.assertEqual(mg.main(['build', out, '--tickets', path]), 1)
            self.assertFalse(os.path.exists(os.path.join(out, 'miss-groups.md')))
        self.assertIn('the list of open tickets cannot be read', said.getvalue())


class Output(unittest.TestCase):
    def test_a_page_with_no_port_is_not_left_out_of_the_rules_silently(self):
        live = [{**r, 'port': None, 'address': 'https://a.example/'} for r in both(1, 'B, link, visited', 'B, link')]
        self.assertIn('--only 18001`', one(both(0, 'A, link, visited', 'A, link') + live)['body'])
        self.assertIn('1 of the units are on pages with no port', one(both(0, 'A, link, visited', 'A, link') + live)['body'])
        self.assertNotIn('dev_loop.sh <out> --only', one(live)['body'])

    def test_the_summary_quotes_no_page_and_the_bodies_and_the_json_do(self):
        rows = both(0, 'SECRETWORD, link', 'OTHERSECRET, link', same=False) + [row(1, 'THIRDSECRET, link', 'x, link')]
        with tempfile.TemporaryDirectory() as d:
            out = pass_at(d, rows)
            mg.build(out, repository=d)
            said, saved = read(out, 'miss-groups.md'), json.loads(read(out, 'miss-groups.json'))
        head = said[:said.index('\n# fix(middleware)')]
        for word in ('SECRET', 'capture-host'): self.assertNotIn(word, head)
        for word in ('SECRETWORD', 'OTHERSECRET', 'THIRDSECRET'): self.assertIn(word, said)
        group, = saved['groups']
        self.assertEqual(saved['version'], 1)
        self.assertIn(group['body'], said)
        for part in ('Miss group: both/other-control', 'no cause is established', 'units/units.jsonl', '--only 18001', 'No full pass', '## Done when',
                     '`middleware/agreement/compare_replays.py <base> --recordings <pass>:18001`, and the ports where the change fires; never on a whole pass'):
            self.assertIn(part, group['body'])


if __name__ == '__main__': unittest.main()
