"""next_batch.py (A11-1015). Every text here is made up, the repository and HOME are temporary, and dev_loop.sh is a stand-in: nothing is read."""
import contextlib, fcntl, io, json, os, shutil, signal, subprocess, tempfile, time, unittest
from unittest import mock

import next_batch as nb
import reading_turn

A, B = '160.0.8195.19', '159.0.8154.6'
ROUND = 'made-up'


def row(i, boxes, foresay, verdict='miss', build=A, port=18001, channel='stops', address=None):
    return {'round': ROUND, 'build': build, 'reading': 'devtools-linux', 'address': address or f'http://capture-host:{port}/', 'port': port, 'channel': channel, 'i': i,
            'fleet_text_1': boxes, 'foresay_text': foresay, 'same_control': True, 'verdict': verdict, 'class': 'unexplained, stops'}


def both(i, boxes, foresay, verdict='miss', **kw): return [row(i, boxes, foresay, verdict, build=build, **kw) for build in (A, B)]


def agreed(i, **kw): return both(i, f'thing {i}, link', f'thing {i}, link', 'agree', **kw)


def missed(i, **kw): return both(i, f'thing {i}, link', f'clickable, thing {i}, link', **kw)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


def read(path):
    with open(path, encoding='utf-8') as f: return f.read()


def ticket(key, title='made up', text=''): return {'key': key, 'title': title, 'text': text}


class Host(unittest.TestCase):
    """A HOME, a repository whose `origin/main` is its HEAD, a last full pass read at its first commit, and a stand-in dev_loop.sh."""

    def setUp(self):
        self.d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.d)
        self.repository, self.home = os.path.join(self.d, 'repository'), os.path.join(self.d, 'home')
        os.makedirs(self.repository); os.makedirs(self.home)
        self.stand_in, self.asked = os.path.join(self.d, 'dev_loop.sh'), os.path.join(self.d, 'asked')
        self.stands_in(f'cp -R "{self.d}/next/." "$1"')
        for patch in (mock.patch.dict(os.environ, {'HOME': self.home, 'DEV_LOOP_HOME': os.path.join(self.d, 'loop')}),
                      mock.patch.object(nb, 'REPOSITORY', self.repository), mock.patch.object(nb, 'DEV_LOOP', self.stand_in)):
            patch.start(); self.addCleanup(patch.stop)
        self.git('init', '-q', '-b', 'main')
        self.base = self.commit('chore: start', {'emu/objlayer.py': 'a\n'})
        self.head = self.base
        self.before = self.a_pass('before', self.base, agreed(0))
        self.named(self.before, self.base)
        self.tickets([])

    def stands_in(self, then): write(self.stand_in, f'printf "%s\\n" "$@" > "{self.asked}"\nmkdir -p "$1"\n{then}\n')

    def git(self, *args):
        return subprocess.run(['git', '-C', self.repository, '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, subject, files):
        for name, text in files.items(): write(os.path.join(self.repository, name), text)
        self.git('add', '-A'); self.git('commit', '-q', '-m', subject)
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        return self.git('rev-parse', 'HEAD')

    def merge(self, number, subject, files):
        """A pull request merged as GitHub merges one."""
        self.git('checkout', '-q', '-b', f'b{number}'); self.commit(subject, files); self.git('checkout', '-q', 'main')
        self.git('merge', '-q', '--no-ff', f'b{number}', '-m', f'Merge pull request #{number} from a11ign/b{number}', '-m', subject)
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.head = self.git('rev-parse', 'HEAD')

    def a_batch(self): self.merge(7, 'fix(middleware): say clickable as the boxes do', {'emu/objlayer.py': 'b\n'})

    def a_pass(self, name, commit, rows, builds=(A, B)):
        out = os.path.join(self.d, name)
        write(os.path.join(out, 'units', 'units.jsonl'), ''.join(json.dumps(r) + '\n' for r in rows))
        write(os.path.join(out, 'pass.json'), json.dumps({'pass': name, 'commit': commit, 'readings': f'/readings/{name}'}))
        write(os.path.join(out, 'dev-figure.json'), json.dumps({'readings': [{'reading': 'devtools-linux', 'build': build, 'agreed': 99, 'units': 100, 'allUnits': 125, 'rate': 99.0} for build in builds]}))
        return out

    def named(self, out, commit): write(os.path.join(self.home, '.local', 'share', 'a11ign', 'dev-loop-last-full.json'), json.dumps({'out': out, 'pass': 'before', 'commit': commit}))

    def tickets(self, found): write(os.path.join(self.d, 'tickets.json'), json.dumps(found))

    def run_command(self, *args):
        said, why = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(why): status = nb.main(list(args))
        return status, said.getvalue(), why.getvalue()

    def start(self, out='out'): return self.run_command('start', os.path.join(self.d, out), '--tickets', os.path.join(self.d, 'tickets.json'))

    def lock(self): return os.path.join(self.home, '.local', 'share', 'a11ign', 'dev-loop-reading.lock')

    def holding(self, path, args, mode='-x'):
        """A process that holds the lock at `path` and whose command line is `sh dev_loop.sh <args>`."""
        script, ready = os.path.join(self.d, 'held', 'dev_loop.sh'), os.path.join(self.d, 'ready')
        write(script, f'exec 9>> "{path}"\nflock {mode} 9\ntouch "{ready}"\nsleep 60 9>&-\n')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        holder = subprocess.Popen(['sh', script, *args], start_new_session=True)
        self.addCleanup(holder.wait); self.addCleanup(os.killpg, holder.pid, signal.SIGKILL)
        for _ in range(500):
            if os.path.exists(ready): return holder
            time.sleep(0.01)
        self.fail('the lock was not taken')


class EmptyBatch(Host):
    def refused_as_empty(self):
        for status, _, why in (self.start(), self.run_command('batch')):
            self.assertEqual(status, 3, why)
            self.assertIn('is empty', why)
        self.assertFalse(os.path.exists(self.asked))

    def test_nothing_merged_since_the_last_pass(self): self.refused_as_empty()

    def test_only_tests_documents_and_records_merged(self):
        self.merge(8, 'test: more', {'middleware/agreement/test_x.py': 'x', 'src/x.test.ts': 'x', 'README.md': 'x', '.acceptance/a.txt': 'x', '.changeset/a.txt': 'x',
                                     '.github/workflows/ci.yml': 'x', 'middleware/results/dev-loop/a/figure.json': 'x'})
        self.refused_as_empty()


class Batch(Host):
    def test_the_merged_pull_requests_are_listed_and_those_that_cannot_move_a_figure_apart(self):
        self.a_batch()
        self.merge(8, 'docs: a note', {'NOTES.md': 'x'})
        self.commit('fix(runtime): squashed (#9)', {'src/a.ts': 'x'})
        status, said, why = self.run_command('batch')
        self.assertEqual(status, 0, why)
        self.assertIn('2 merged that can move a figure', said)
        self.assertIn('#7 fix(middleware): say clickable as the boxes do', said)
        self.assertIn('#9 fix(runtime): squashed', said)
        self.assertIn('changing only what cannot: #8', said)
        self.assertIn('a full pass may start now', said)
        self.assertFalse(os.path.exists(self.asked))

    def test_the_list_of_scored_rounds_can_move_a_figure(self):
        self.merge(8, 'feat: another round', {'middleware/results/dev-loop/rounds.txt': 'x'})
        self.assertEqual(self.run_command('batch')[0], 0)

    def test_a_suite_that_reads_the_pages_can_move_a_figure(self):
        self.merge(8, 'feat: the corpus walk', {'sample-suite/tests/corpus/corpus.spec.ts': 'x'})
        self.assertEqual(self.run_command('batch')[0], 0)

    def test_a_tree_that_is_not_the_merged_one_is_refused(self):
        self.a_batch()
        write(os.path.join(self.repository, 'emu', 'objlayer.py'), 'changed\n')
        status, _, why = self.start()
        self.assertEqual(status, 2); self.assertIn('uncommitted', why)
        self.git('add', '-A'); self.git('commit', '-q', '-m', 'mine')
        status, _, why = self.start()
        self.assertEqual(status, 2); self.assertIn('not origin/main', why)
        self.assertFalse(os.path.exists(self.asked))

    def test_a_last_pass_that_is_no_ancestor_or_is_not_named_is_refused(self):
        self.a_batch()
        self.git('checkout', '-q', '-b', 'aside', self.base); aside = self.commit('aside', {'a.py': 'x'}); self.git('checkout', '-q', 'main'); self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.named(self.before, aside)
        status, _, why = self.start()
        self.assertEqual(status, 2); self.assertIn('no ancestor', why)
        os.remove(os.path.join(self.home, '.local', 'share', 'a11ign', 'dev-loop-last-full.json'))
        status, _, why = self.start()
        self.assertEqual(status, 2); self.assertIn('no last full pass', why)
        self.assertFalse(os.path.exists(self.asked))

    def test_what_would_stop_the_report_is_told_before_the_pass(self):
        self.a_batch()
        tickets = os.path.join(self.d, 'tickets.json')
        for spoil, why_said in ((lambda: write(tickets, 'not json'), 'list of open tickets'), (lambda: os.remove(os.path.join(self.before, 'units', 'units.jsonl')), 'table of units'),
                                (lambda: os.remove(os.path.join(self.before, 'dev-figure.json')), 'figure')):
            self.tickets([]); self.before = self.a_pass('before', self.base, agreed(0)); spoil()
            status, _, why = self.start()
            self.assertEqual(status, 2, why); self.assertIn(why_said, why)
        self.before = self.a_pass('before', self.base, agreed(0))
        status, _, why = self.start('before')
        self.assertEqual(status, 2); self.assertIn('is the pass before itself', why); self.assertFalse(os.path.exists(self.asked))


class PassRunning(Host):
    def setUp(self):
        super().setUp()
        self.a_batch()
        self.a_pass('next', self.head, agreed(0))

    def refused_as_busy(self):
        status, _, why = self.start()
        self.assertEqual(status, 4, why)
        self.assertFalse(os.path.exists(self.asked))
        return why

    def test_a_full_pass(self):
        self.holding(self.lock(), ['--in-scope', '/out', '--full', 'why'])
        self.assertIn('--full why', self.refused_as_busy())

    def test_a_full_pass_in_the_second_slot(self):
        self.holding(reading_turn.second_of(self.lock()), ['/out', '--full', 'why'])
        self.refused_as_busy()

    def test_an_exam(self):
        os.makedirs(os.path.dirname(self.lock()), exist_ok=True)
        with reading_turn.every_slot(self.lock()) as taken:      # the holder is this test: no dev_loop.sh
            self.assertTrue(taken)
            self.refused_as_busy()

    def test_a_full_pass_that_waits_beside_a_few_pages_that_wait(self):
        self.holding(reading_turn.wanted_of(self.lock()), ['/a', '--only', '18001'], mode='-s')
        os.remove(os.path.join(self.d, 'ready'))
        self.holding(reading_turn.wanted_of(self.lock()), ['/b', '--full', 'why'], mode='-s')
        self.assertIn('--full why', self.refused_as_busy())

    def test_a_holder_that_cannot_be_told(self):
        self.holding(self.lock(), ['/out', '--only', '18001'])
        with mock.patch.object(reading_turn, 'holder_pid', return_value=None): self.assertIn('cannot be told', self.refused_as_busy())

    def test_a_few_pages_are_no_full_pass(self):
        self.holding(self.lock(), ['--in-scope', '/out', '--only', '18001'])
        status, _, why = self.start()
        self.assertEqual(status, 0, why)
        self.assertTrue(os.path.exists(self.asked))


class OneBatchOnePass(Host):
    def setUp(self):
        super().setUp()
        self.a_batch()
        self.a_pass('next', self.head, agreed(0))
        self.record = os.path.join(self.home, '.local', 'share', 'a11ign', 'dev-loop-batches', f'{self.base}.json')

    def test_the_pass_is_asked_for_the_batch_from_the_last_one_and_then_reported(self):
        status, said, why = self.start()
        self.assertEqual(status, 0, why)
        out, tickets = os.path.join(self.d, 'out'), os.path.join(self.d, 'tickets.json')
        self.assertEqual(read(self.asked).splitlines(), [out, '--full', 'after a named batch: pull requests #7', '--pass', f'batch-{self.head[:8]}', '--tickets', tickets, '--since', self.base, '--wait', '1800'])
        self.assertTrue(os.path.exists(os.path.join(out, 'next-batch.md')))
        record = json.loads(read(self.record))
        self.assertEqual((record['range'], record['out'], record['home'], record['pass'], record['pid']), (f'{self.base}..{self.head}', out, os.path.join(self.d, 'loop'), f'batch-{self.head[:8]}', os.getpid()))

    def test_the_report_is_made_though_the_pass_tidied_away_the_one_before(self):
        self.stands_in(f'cp -R "{self.d}/next/." "$1"; rm -rf "{self.before}"')
        status, _, why = self.start()
        self.assertEqual(status, 0, why)
        self.assertIn(os.path.join(self.d, 'out', 'before'), read(os.path.join(self.d, 'out', 'next-batch.md')))

    def recorded(self, **told):
        write(self.record, json.dumps({'home': os.path.join(self.d, 'loop'), 'pass': 'p', 'pid': 2 ** 30, 'startedAt': 1, **told}))

    def test_a_reading_finished_or_not_holds_the_batch(self):
        for reading in ('pass-p', os.path.join('unfinished', 'pass-p-20261226T000000Z-1')):
            self.recorded()
            folder = os.path.join(self.d, 'loop', 'readings', reading); os.makedirs(folder)
            for status, _, why in (self.start(), self.run_command('batch')):
                self.assertEqual(status, 5, why); self.assertIn(folder, why); self.assertIn(self.record, why); self.assertIn('`--pass`', why)
            shutil.rmtree(folder)
        self.assertFalse(os.path.exists(self.asked))

    def test_a_process_that_lives_holds_the_batch(self):
        self.recorded(pid=os.getpid(), startedAt=reading_turn.started_at(os.getpid()))
        status, _, why = self.start()
        self.assertEqual(status, 5, why); self.assertIn('runs now', why)
        self.assertFalse(os.path.exists(self.asked))

    def test_with_neither_nothing_was_read_and_the_record_is_replaced(self):
        self.recorded(pid=os.getpid())      # a PID that was given again: it started at another time
        os.makedirs(os.path.join(self.d, 'loop', 'readings', 'unfinished', 'pass-p-other-20261226T000000Z-1'))
        status, _, why = self.start()
        self.assertEqual(status, 0, why)
        self.assertEqual(json.loads(read(self.record))['pid'], os.getpid())

    def test_a_start_that_was_recorded_between_the_checks_and_the_record_is_refused(self):
        self.recorded(pid=os.getpid(), startedAt=reading_turn.started_at(os.getpid()))
        with self.assertRaisesRegex(nb.Refused, 'runs now'): nb.claim(self.base, {})

    def test_a_record_that_cannot_be_read_holds_the_batch(self):
        write(self.record, 'half')
        self.assertEqual(self.start()[0], 5)
        self.assertFalse(os.path.exists(self.asked))

    def test_a_pass_that_fails_gives_its_status_and_writes_no_report(self):
        write(os.path.join(self.d, 'out', 'next-batch.md'), 'an earlier run')
        self.stands_in('exit 75')
        status, _, why = self.start()
        self.assertEqual(status, 75, why)
        self.assertFalse(os.path.exists(os.path.join(self.d, 'out', 'next-batch.md')))


class Report(Host):
    def reported(self, before_rows, now_rows, tickets=()):
        self.before = self.a_pass('before', self.base, before_rows)
        if self.head == self.base: self.a_batch()
        now = self.a_pass('now', self.head, now_rows)
        self.tickets(list(tickets))
        status, self.said, why = self.run_command('report', now, '--before', self.before, '--tickets', os.path.join(self.d, 'tickets.json'), '--to', os.path.join(self.d, 'to'))
        self.assertEqual(status, 0, why)
        self.assertFalse(os.path.exists(os.path.join(now, 'next-batch.md')))
        self.text = read(os.path.join(self.d, 'to', 'next-batch.md'))
        return json.loads(read(os.path.join(self.d, 'to', 'next-batch.json')))

    def test_a_unit_newly_lost_on_both_builds_and_on_one_is_in_the_first_text(self):
        now = [*missed(0), row(1, 'thing 1, link', 'clickable, thing 1, link', build=A), row(1, 'thing 1, link', 'thing 1, link', 'agree', build=B)]
        found = self.reported([*agreed(0), *agreed(1)], now)
        self.assertEqual([(u['i'], u['builds'], u['onBoth']) for u in found['lost']], [(0, [A, B], True), (1, [A], False)])
        first = found['tickets'][0]
        self.assertEqual((first['priority'], first['repo']), ('high', 'announcement-emulator'))
        self.assertIn('2 units that agreed', first['title'])
        self.assertIn('Miss group: foresay-only/clickable', first['description'])
        self.assertIn('`middleware/agreement/compare_replays.py <base> --recordings <pass>:18001`, and the ports where the change fires; never on a whole pass', first['description'])
        self.assertRegex(first['description'], r'18001 stops 1 [\s\S]*it may vary between readings')
        self.assertEqual(len(found['tickets']), 1)      # the group's unit is in the first text: none is left for another

    def test_a_unit_whose_fleet_text_changed_is_not_lost(self):
        found = self.reported([*agreed(0), *agreed(1)], [*both(0, 'another, link', 'thing 0, link'), *agreed(1), *agreed(2)])
        self.assertEqual((found['lost'], found['notComparable'], found['tickets'][0]['priority']), ([], {A: 2, B: 2}, 'medium'))

    def test_a_unit_won_is_listed(self):
        found = self.reported([*missed(0)], [*agreed(0)])
        self.assertEqual([(u['i'], u['onBoth']) for u in found['won']], [(0, True)])
        self.assertEqual(found['tickets'], [])

    def test_the_figures_stand_beside_their_coverage(self):
        self.reported(agreed(0), agreed(0))
        self.assertIn(f'- {A}: before 99.00% (99 of 100; coverage 100 of 125 = 80.0%); now 99.00% (99 of 100; coverage 100 of 125 = 80.0%)', self.text)

    def test_a_group_on_an_open_ticket_gets_no_text(self):
        rows = [*missed(0), *missed(1)]
        found = self.reported(rows, rows, [ticket('A11-1', text='18001 stops 0, 1')])
        self.assertEqual((found['tickets'], found['groups'][0]['covered'], found['groups'][0]['by']), ([], 2, {'A11-1': 2}))
        self.assertIn('every unit on an open ticket: foresay-only/clickable', self.text)

    def test_a_group_covered_in_part_gets_a_text_for_the_rest_that_names_the_ticket(self):
        rows = [*missed(0), *missed(1)]
        text = self.reported(rows, rows, [ticket('A11-1', text='18001 stops 0')])['tickets'][0]['description']
        self.assertIn('1 are on open tickets (A11-1: 1)', text)
        self.assertIn('18001 stops 1 ', text)
        self.assertNotIn('18001 stops 0 ', text)

    def test_a_ticket_that_covers_a_unit_of_the_group_is_not_also_said_to_mention_the_page(self):
        rows = [*missed(0), *missed(1)]
        found = self.reported(rows, rows, [ticket('A11-1', text='18001 stops 0'), ticket('A11-2', text='guard page 18001')])
        self.assertEqual(found['groups'][0]['alsoMentions'], ['A11-2'])

    def test_the_line_of_a_group_covers_no_unit(self):
        rows = missed(0)
        found = self.reported(rows, rows, [ticket('A11-1', text='Miss group: foresay-only/clickable')])
        self.assertEqual((len(found['tickets']), found['groups'][0]['holdsLine']), (1, ['A11-1']))

    def test_a_port_in_a_title_covers_the_page_unless_the_ticket_names_units_of_it(self):
        rows = missed(0)
        self.assertEqual(self.reported(rows, rows, [ticket('A11-1', title='the page on 18001')])['tickets'], [])
        found = self.reported(rows, rows, [ticket('A11-1', title='the page on 18001', text='18001 stops 5')])
        self.assertEqual(len(found['tickets']), 1)

    def test_a_port_in_a_text_alone_covers_nothing_and_is_told(self):
        rows = missed(0)
        found = self.reported(rows, rows, [ticket('A11-1', text='guard page 18001')])
        self.assertEqual(len(found['tickets']), 1)
        self.assertIn('also mentions the page: A11-1', self.text)

    def test_a_lost_unit_on_an_open_ticket_is_left_out_of_the_first_text(self):
        found = self.reported([*agreed(0), *agreed(1)], [*missed(0), *missed(1)], [ticket('A11-1', text='18001 stops 0')])
        self.assertIn('1 more units were lost and are on an open ticket', found['tickets'][0]['description'])
        self.assertNotIn('18001 stops 0 ', found['tickets'][0]['description'])

    def test_the_pull_request_beside_a_unit_is_the_strongest_that_can_be_told(self):
        self.merge(7, 'chore: names it', {'middleware/results/x/note.json': '18001 stops 0\n'})
        self.merge(8, 'fix(middleware): say clickable as the boxes do', {'emu/a.py': 'x\n'})
        self.merge(9, 'chore: names the page', {'emu/b.py': '# seen on 18002\n'})
        now = [*missed(0), *missed(1), *both(2, 'thing 2, link', 'thing 2, visited, link', port=18002), *both(3, 'thing 3, link', 'thing 3, visited, link', port=18003)]
        found = self.reported([*agreed(0), *agreed(1), *agreed(2, port=18002), *agreed(3, port=18003)], now)
        self.assertEqual([u['pull'] for u in found['lost']], ['#7 names this unit', '#8 changed this symptom', '#9 names this page', 'not told'])

    def test_a_symptom_is_told_by_a_fix_commit_alone_and_by_a_squashed_one_as_by_a_merged_one(self):
        self.merge(7, 'chore: clickable', {'emu/a.py': 'x\n'})
        self.commit('fix(middleware): visited links (#9)', {'emu/b.py': 'x\n'}); self.head = self.git('rev-parse', 'HEAD')
        now = [*missed(0), *both(1, 'thing 1, link', 'thing 1, visited, link'), *both(2, 'one, link', 'two, link')]
        found = self.reported([{**r, 'verdict': 'agree'} for r in now], now)
        self.assertEqual([(u['rule'], u['pull']) for u in found['lost']], [('clickable', 'not told'), ('visited', '#9 changed this symptom'), ('not-grouped', 'not told')])

    def test_a_pull_request_that_cannot_move_a_figure_is_not_named_beside_a_unit(self):
        self.a_batch()
        self.merge(8, 'docs: names it', {'NOTES.md': '18002 stops 0\n'})
        found = self.reported(agreed(0, port=18002), both(0, 'thing 0, link', 'thing 0, visited, link', port=18002))
        self.assertEqual(found['lost'][0]['pull'], 'not told')

    def test_at_most_four_texts_the_lost_units_first_then_the_largest_groups(self):
        phrases = ('clickable', 'visited', 'unavailable', 'same page', 'off screen')
        groups = [row_ for n, phrase in enumerate(phrases) for k in range(5 - n) for row_ in both(10 * n + k, 'thing, link', f'{phrase}, thing, link', port=18010 + n)]
        found = self.reported([*groups, *agreed(99)], [*groups, *missed(99)])
        self.assertEqual([t['description'].split('\n')[0] for t in found['tickets']], ['Miss group: foresay-only/clickable', 'Miss group: foresay-only/clickable', 'Miss group: foresay-only/visited', 'Miss group: foresay-only/unavailable'])
        self.assertTrue(any('past the 4: foresay-only/same-page' in line for line in found['leftOut']))

    def test_a_long_text_leaves_out_whole_pages_of_fewest_units_and_says_how_many(self):
        rows = [r for port, n in ((18001, 30), (18002, 1), (18003, 2)) for i in range(n) for r in both(i, f'{"word " * 50}{i}', 'x', port=port)]
        found = self.reported(rows, rows)
        text = found['tickets'][0]['description']
        self.assertLessEqual(len(text), 7000)
        self.assertIn('## Done when', text); self.assertIn('## Time budget', text)
        self.assertNotIn('18002 stops', text)
        self.assertIn('[cut: 251 letters in all]', text)
        kept = len([line for line in text.splitlines() if line.startswith('- 1800') and ' stops ' in line])
        self.assertIn(f'{33 - kept} more units are left out of this text', text)
        self.assertTrue(any(line.startswith(f'{33 - kept} units left out of') for line in found['leftOut']))

    def test_a_whole_page_is_left_out_before_a_unit_of_a_larger_one(self):
        rows = [r for port, n in ((18001, 1), (18002, 30)) for i in range(n) for r in both(i, f'{"word " * 50}{i}', 'x', port=port)]
        text = self.reported(rows, rows)['tickets'][0]['description']
        self.assertNotIn('18001 stops', text)
        self.assertIn('18002 stops 0 ', text)

    def test_a_lost_unit_the_first_text_has_no_room_for_stays_in_its_group(self):
        now = [r for port in range(18001, 18031) for r in both(0, f'{"word " * 50}', 'x', port=port)]
        found = self.reported([{**r, 'verdict': 'agree'} for r in now], now)
        first, *others = [t['description'] for t in found['tickets']]
        cut_off = [port for port in range(18001, 18031) if f'{port} stops 0 ' not in first]
        self.assertTrue(cut_off and others)
        self.assertTrue(all(any(f'{port} stops 0 ' in text for text in others) for port in cut_off[:3]))

    def test_the_raw_captures_are_the_archive_members_or_the_hosts_files(self):
        address, folder = 'http://capture-host:18001/', os.path.join(self.repository, 'middleware', 'results', ROUND)
        self.a_batch()
        write(os.path.join(folder, 'fleet-job.json'), json.dumps({'jobs': [{'names': {address: {'1': 'old.f1.json'}}}, {'names': {address: {'1': 'a.f1.json', '2': 'a.f2.json'}}}]}))
        write(os.path.join(folder, 'host-records.json'), json.dumps({'folder': 'again', 'records': {'a.f2.json': 'hash'}}))
        self.git('add', '-A'); self.git('commit', '-q', '-m', 'records'); self.head = self.git('rev-parse', 'HEAD')
        rows = missed(0)
        text = self.reported(rows, rows)['tickets'][0]['description']
        self.assertIn(f'Members of middleware/results/{ROUND}/fleet-records.tar.gz:\n- 18001: a.f1.json\n', text)
        self.assertIn(f'In {os.path.join(self.home, ".local", "share", "a11ign", "fleet-records", "again", "")}:\n- 18001: a.f2.json\n', text)
        self.assertNotIn('old.f1.json', text)

    def test_the_command_prints_no_text_of_a_page(self):
        self.reported(agreed(0), missed(0))
        self.assertNotIn('thing', self.said)
        self.assertIn('1 units lost', self.said)


if __name__ == '__main__': unittest.main()
