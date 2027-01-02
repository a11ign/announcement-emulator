"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_changed_pages.py'   (from the repository root)

A11-1034: the pages `compare_replays.py --changed` picks, with the made-up bundle and checkouts of test_compare_replays.py."""
import contextlib, gzip, io, json, os, shutil, subprocess, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import changed_pages as cp
import compare_replays as cr
import replay_pass as rp
from test_compare_replays import ADDRESS, BUILD, SCRIPT, WORDS, Host, write

PREDICTOR = 'middleware/runtime/predictor/'
ROLE = lambda role: {'nodes': [{'role': 'rootWebArea'}, {'role': role}]}
SCROLLED = {'viewport': {'pageY': 340}}
# what one page's rows hold, by the port it is served at
PAGES = {
    19001: [('snap', ROLE('alert'))], 19002: [('page', {'e': 'alert', 'text': WORDS})], 19003: [('page', {'e': 'live', 'text': WORDS})],
    19004: [('snap', ROLE('dialog'))], 19005: [('snap', ROLE('alertDialog'))], 19006: [('page', {'e': 'observe', 'dialogs': [], 'shared': {'open': [{'modal': True}]}})],
    19007: [('snap', ROLE('banner'))], 19008: [('snap', SCROLLED)], 19009: [('snap', ROLE('banner')), ('snap', SCROLLED)],
    19010: [('snap', {'nodes': [{'role': 'button', 'defaultActionVerb': 'click'}]})],
    19011: [('snap', {'viewport': {'pageY': 0}, 'nodes': [{'role': 'alertish', 'name': '"role":"banner"'}]}), ('page', {'e': 'observe', 'dialogs': [], 'shared': {'open': []}, 'frameDialogs': []})],
    19012: [('page', {'e': 'native-dialog'})], 19013: [('page', {'e': 'observe', 'dialogs': [{'tag': 'div'}]})], 19014: [('page', {'e': 'observe', 'dialogs': [], 'frameDialogs': [{'modal': True}]})],
}
NEEDED = {      # what a change in (file, function) picks
    ('alerts.py', 'Alerts.note_alert'): [19001, 19002],
    ('modals.py', 'behind_a_modal_dialog'): [19004, 19005, 19006, 19012, 19013, 19014],
    ('speaking.py', 'Speaking.speak_live'): [19002, 19003],
    ('scrolling.py', 'redrawn_banner'): [19009],
    ('scrolling.py', 'needs_a_scroll'): [19008, 19009],
    ('page_states.py', 'PageStates.keep_scrolled_trees'): [19008, 19009],
    ('page_states.py', 'PageStates.walked_for'): [19004, 19005, 19008, 19009],
    ('read_again.py', 'keep_read_actions'): [19010],
}


def source(*names, says='1'):
    """A file that defines `names` (`Class.method` in its class), each answering `says`."""
    lines, classes = [], {}
    for name in names:
        owner, _, last = name.rpartition('.')
        if owner: classes.setdefault(owner, []).append(f'    def {last}(self): return {says}\n')
        else: lines.append(f'def {last}(): return {says}\n')
    return ''.join(lines) + ''.join(f'class {owner}:\n' + ''.join(methods) for owner, methods in classes.items())


class Picks(Host):
    def setUp(self):
        super().setUp()
        shutil.rmtree(os.path.join(self.pass_, BUILD))
        self.pages(PAGES)

    def pages(self, pages, per=None, build=BUILD):
        """Recordings of `pages` ({port: rows}), `per` pages in each, and a page's units its port's last two digits (one of them spoken)."""
        ports = list(pages)
        for n in range(0, len(ports), per or len(ports)):
            self.one(n // (per or len(ports)), {port: pages[port] for port in ports[n:n + (per or len(ports))]}, build)

    def one(self, number, pages, build=BUILD, units=None):
        batch = os.path.join(self.pass_, build, 'batches', f'pages-{number:03}')
        rows, records, specs = [{'k': 'meta'}, {'k': 'ready', 'body': {'t': number}}], [{'kind': 'start', 'what': 'tree-source', 't': number}], []
        for page, (port, held) in enumerate(pages.items()):
            url = ADDRESS.format(port)
            rows += [{'k': kind, 'body': {'page': page, 'url': url, 't': number, **body}} for kind, body in held]
            if not page: records.append({'kind': 'observe', 'what': 'navigation', 't': number, 'page': page, 'url': url})
            count = units[port] if units else port % 100
            records += [{'kind': 'speech', 'page': page, 'url': url}, {'kind': 'sweep', 'page': page, 'lists': {'links': ['x'] * (count - 1)}}]
            specs.append({'title': rp.WALK + url, 'tests': [{'results': [{'parallelIndex': 0}]}]})
        first = next(row for row in rows if row['k'] == 'snap') if any(row['k'] == 'snap' for row in rows) else None
        if first is None: rows.insert(2, {'k': 'snap', 'body': {'page': 0, 'url': records[1]['url'], 't': number}})
        records[1]['t'] = next(row['body']['t'] for row in rows if row['k'] == 'snap')
        records[1]['url'] = next(row['body']['url'] for row in rows if row['k'] == 'snap')
        self.rows(os.path.join(batch, f'recording-{number + 1}.jsonl.gz'), [*rows, {'k': 'drained', 'id': 1}])
        rp.loop.write_json(os.path.join(batch, 'records-0.json'), records)
        rp.loop.write_json(os.path.join(batch, 'report.json'), {'suites': [{'specs': specs}]})

    def change(self, path, before, after):
        for root, text in ((self.base, before), (self.other, after)):
            target = os.path.join(root, path)
            if text is None:
                if os.path.exists(target): os.remove(target)
            else: write(target, text)

    def function(self, file, name): self.change(PREDICTOR + file, source(name), source(name, says='2'))

    def changed(self, *args, env=None):
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--changed', '--recordings', 'pass-1', *args], capture_output=True, text=True, env=self.environ(**(env or {})))
        return done.returncode, done.stdout, done.stderr

    def taken(self, out):
        line = next(line for line in out.splitlines() if ' taken, most units first' in line)
        return sorted(int(entry.split()[0]) for entry in line.split('recordings: ', 1)[1].split(', '))

    def test_a_changed_function_picks_the_pages_that_hold_its_thing_and_no_other(self):
        for (file, name), expected in NEEDED.items():
            with self.subTest(name):
                self.setUp()
                self.function(file, name)
                out = self.assertEnds(0, self.changed())
                self.assertEqual(self.taken(out), expected, out)
                self.assertIn(f'{PREDICTOR}{file} {name}; {len(expected)} pages of build {BUILD} have ', out)
                self.assertIn('The next full pass proves the rest.', out)
                self.assertIn('1 same', out)
                self.assertNotIn(WORDS, out)

    def test_two_changed_functions_pick_both_sets_of_pages(self):
        self.function('read_again.py', 'keep_read_actions'); self.function('speaking.py', 'Speaking.speak_live')
        out = self.assertEnds(0, self.changed())
        self.assertEqual(self.taken(out), [19002, 19003, 19010])
        self.assertIn('have a node with the click action in a tree, or a live region event, or an alert event\n', out)

    def test_a_change_outside_a_function_of_a_file_named_whole_picks_its_pages(self):
        self.change(PREDICTOR + 'modals.py', 'LIMIT = 1\n', 'LIMIT = 2\n')
        self.assertEqual(self.taken(self.assertEnds(0, self.changed())), NEEDED['modals.py', 'behind_a_modal_dialog'])

    def refused(self):
        status, out, err = self.changed()
        self.assertEqual((status, self.replays()), (2, []), out + err)
        return err

    def test_what_is_not_in_the_table_is_named_and_nothing_is_picked(self):
        self.change('middleware/runtime/sweeper.py', source('Sweeper.next_result'), source('Sweeper.next_result', says='2'))
        self.change('emu/standin.py', 'N = 1\n', 'N = 2\n')
        self.change('q3/nvda.ini', 'n', 'm')
        self.change('emu/broken.py', 'x = 1\n', 'def (\n')
        self.function('read_again.py', 'keep_read_actions')      # one it could tell, beside them
        err = self.refused()
        self.assertIn('--changed cannot tell which pages these reach: emu/broken.py (does not parse), emu/standin.py (outside a function), middleware/runtime/sweeper.py Sweeper.next_result, q3/nvda.ini (not Python)\n', err)
        self.assertIn('Name the pages: --recordings pass-1:<port>,<port>', err)
        self.assertNotIn('keep_read_actions', err)
        self.assertEqual(self.asks(), [])

    def test_a_function_or_a_statement_the_table_does_not_name_is_refused(self):
        for file, before, after, told in (('speaking.py', source('Speaking.speak'), source('Speaking.speak', says='2'), 'speaking.py Speaking.speak\n'),
                                          ('scrolling.py', 'SAME_PLACE = 3\n', 'SAME_PLACE = 4\n', 'scrolling.py (outside a function)'),
                                          ('page_states.py', 'class PageStates:\n    pass\n', 'class PageStates(Base):\n    pass\n', 'page_states.py (outside a function)'),
                                          ('read_again.py', 'class A:\n    LIMIT = 1\n', 'class A:\n    LIMIT = 2\n', 'read_again.py (outside a function)')):
            with self.subTest(told):
                self.change(PREDICTOR + file, before, after)
                self.assertIn(told, self.refused())
                self.change(PREDICTOR + file, None, None)

    def test_an_import_that_gives_a_name_another_source_counts(self):
        for before, after in (('from .a import f\n', 'from .b import f\n'), ('from .a import f, g\n', 'from .a import g as f, g\n'), ('import a as x\n', 'import b as x\n'),
                              ('class C:\n    from .a import f\n', 'class C:\n    from .b import f\n')):
            with self.subTest(after):
                self.change('middleware/runtime/sweeper.py', before, after)
                self.assertIn('middleware/runtime/sweeper.py (an import gives a name another source)', self.refused())

    def test_a_function_of_a_stand_in_counts_though_no_line_names_it(self):
        for root in ('emu', 'q2', 'q3'):
            with self.subTest(root):
                self.change(f'{root}/added.py', None, source('Facade.accName'))
                self.assertIn(f'{root}/added.py Facade.accName', self.refused())
                self.change(f'{root}/added.py', None, None)

    def test_a_function_of_a_stand_in_that_is_renamed_counts_under_both_names(self):
        self.change('emu/objlayer.py', source('Facade.accName'), source('Facade.accTitle'))
        err = self.refused()
        for name in ('accName', 'accTitle'): self.assertIn(f'emu/objlayer.py Facade.{name}', err)

    def test_a_change_that_no_page_holds_is_refused_though_another_has_its_pages(self):
        shutil.rmtree(os.path.join(self.pass_, BUILD))
        self.pages({19008: PAGES[19008]})
        self.function('scrolling.py', 'needs_a_scroll'); self.function('alerts.py', 'Alerts.note_alert')
        self.assertIn(f'there is nothing to prove {PREDICTOR}alerts.py Alerts.note_alert on', self.refused())

    def test_a_change_whose_pages_the_24_of_most_units_leave_out_is_refused_by_their_ports(self):
        shutil.rmtree(os.path.join(self.pass_, BUILD))
        pages = {port: [('snap', SCROLLED)] for port in range(19031, 19061)}
        pages[19002] = PAGES[19002]
        self.pages(pages)
        self.function('scrolling.py', 'needs_a_scroll'); self.function('alerts.py', 'Alerts.note_alert')
        err = self.refused()
        self.assertIn(f'leave none that {PREDICTOR}alerts.py Alerts.note_alert reaches, of 19002\nName the pages: --recordings pass-1:', err)

    def test_a_recording_with_no_drain_offers_only_the_pages_its_replay_reaches(self):
        def row(kind, page, port, **body): return json.dumps({'k': kind, 'body': {'page': page, 'url': f'http://h:{port}/', 't': 1, **body}}, separators=(',', ':')).encode()
        rows = [b'{"k":"ready","body":{}}', row('page', 0, 1, e='live'), row('page', 0, 1, e='closed'), row('page', 1, 2, e='alert')]
        self.assertEqual(dict(cp.held_in(rows)), {1: {'live-event'}})
        self.assertEqual(dict(cp.held_in([*rows, b'{"k":"drained","id":1}'])), {1: {'live-event'}, 2: {'alert-event'}})

    def test_a_comment_a_docstring_or_an_added_import_line_is_no_change(self):
        self.change(PREDICTOR + 'speaking.py', '"""One."""\nimport os\nclass S:\n    """One."""\n    def f(self):\n        """One."""\n        return 1\n',
                    '"""Two."""\nimport os, sys\nclass S:\n    """Two."""\n    def f(self):      # a comment\n        """Two."""\n        return 1\n')
        status, out, err = self.changed()
        self.assertEqual((status, self.replays(), self.asks()), (0, [], []), out + err)
        self.assertIn('nothing that runs differs', out)

    def test_an_added_or_removed_function_that_the_other_side_names_nowhere_is_left_out(self):
        self.change(PREDICTOR + 'read_again.py', source('keep_read_actions', 'gone'), source('keep_read_actions', 'added', says='2'))
        out = self.assertEnds(0, self.changed())
        self.assertIn(f'--changed: {PREDICTOR}read_again.py keep_read_actions; ', out)

    def test_an_added_or_removed_function_whose_name_was_in_use_counts(self):
        for before, after in (('x = helper\n', 'x = helper\n' + source('helper')), ('x = helper\n' + source('helper'), 'x = helper\n')):
            with self.subTest(before):
                self.change('middleware/runtime/sweeper.py', before, after)      # not a stand-in, where every function counts
                self.assertIn('middleware/runtime/sweeper.py helper', self.refused())

    def test_a_function_that_nvda_or_python_calls_by_itself_counts_though_no_line_names_it(self):
        for name in ('Obj._get_states', 'Obj._set_states', 'Obj.event_gain', 'Obj.script_next', 'Obj.__len__'):
            with self.subTest(name):
                self.change('middleware/runtime/sweeper.py', 'class Obj:\n    pass\n', source(name))
                self.assertIn(f'middleware/runtime/sweeper.py {name}', self.refused())

    def test_a_name_in_a_file_that_is_not_python_is_no_use_of_it(self):
        self.change('middleware/runtime/notes.json', '["helper"]', '["helper"]')
        self.change('middleware/runtime/sweeper.py', 'x = 1\n', 'x = 1\n' + source('helper'))
        self.assertIn('nothing that runs differs', self.assertEnds(0, self.changed()))

    def test_an_async_function_is_named_as_a_function(self):
        self.change('middleware/runtime/sweeper.py', 'async def f(): return 1\n', 'async def f(): return 2\n')
        self.assertIn('these reach: middleware/runtime/sweeper.py f\n', self.refused())

    def test_an_import_in_a_class_is_not_the_module_s_of_the_same_name(self):
        self.change('middleware/runtime/sweeper.py', 'from .a import f\nclass C:\n    from .b import f\n', 'from .b import f\nclass C:\n    from .a import f\n')
        self.assertIn('an import gives a name another source', self.refused())

    def test_no_page_that_holds_the_thing_is_said_and_refused(self):
        shutil.rmtree(os.path.join(self.pass_, BUILD))
        self.pages({19011: PAGES[19011]})
        self.function('read_again.py', 'keep_read_actions')
        self.assertIn(f'no page of build {BUILD} has a node with the click action in a tree', self.refused())

    def test_only_the_newest_build_is_replayed(self):
        self.pages({19020: PAGES[19010]}, build='99.0.1.1')
        rp.loop.write_json(os.path.join(self.pass_, rp.RECORDINGS), {'bind': '127.0.0.1', 'builds': {'99.0.1.1': {}, BUILD: {}}})
        self.function('read_again.py', 'keep_read_actions')
        out = self.assertEnds(0, self.changed())
        self.assertIn(f'1 pages of build {BUILD} have', out)
        self.assertEqual(self.taken(out), [19010])
        self.assertEqual({recording for recording, _ in self.replays()}, {'recording-1.jsonl.gz'})

    def scrolled(self, ports, per):
        shutil.rmtree(os.path.join(self.pass_, BUILD))
        self.pages({port: [('snap', SCROLLED)] for port in ports}, per=per)
        self.function('scrolling.py', 'needs_a_scroll')

    def test_the_24_pages_of_most_units_are_taken_and_the_others_named(self):
        self.scrolled(range(19031, 19061), per=30)
        out = self.assertEnds(0, self.changed())
        self.assertEqual(self.taken(out), list(range(19037, 19061)))
        self.assertIn('24 taken, most units first, in 1 recordings: 19060 (60), 19059 (59), ', out)
        self.assertIn('left out, over the 24 pages: 19036, 19035, 19034, 19033, 19032, 19031\n', out)
        self.assertNotIn('fifth', out)

    def test_pages_of_a_fifth_recording_are_left_out_and_a_lower_port_goes_first_between_equals(self):
        shutil.rmtree(os.path.join(self.pass_, BUILD))
        units = {19101: 9, 19102: 8, 19103: 7, 19104: 6, 19105: 5, 19106: 1, 19107: 5}
        for number, ports in enumerate(([19101, 19106], [19102], [19103], [19104], [19107], [19105])):
            self.one(number, {port: [('snap', SCROLLED)] for port in ports}, units=units)
        self.function('scrolling.py', 'needs_a_scroll')
        out = self.assertEnds(0, self.changed())
        self.assertIn('5 taken, most units first, in 4 recordings: 19101 (9), 19102 (8), 19103 (7), 19104 (6), 19106 (1)\n', out)
        self.assertIn('left out, in a fifth recording: 19105, 19107\n', out)
        self.assertEqual({recording for recording, _ in self.replays()}, {f'recording-{n}.jsonl.gz' for n in (1, 2, 3, 4)})

    def test_what_a_recording_holds_is_kept_and_holds_none_of_the_pages_words(self):
        self.function('speaking.py', 'Speaking.speak_live')
        self.assertEnds(0, self.changed()); self.asks()
        [name] = [n for n in os.listdir(self.store) if n.endswith('.pages')]
        with open(os.path.join(self.store, name)) as f: kept = f.read()
        self.assertNotIn(WORDS, kept); self.assertNotIn('third', kept)
        self.assertEqual(json.loads(kept)['19003'], {'has': ['live-event'], 'units': 3})
        write(os.path.join(self.store, name), json.dumps({'19010': {'has': ['live-event'], 'units': 1}}))      # what a second run goes by
        out = self.assertEnds(0, self.changed())
        self.assertEqual(self.taken(out), [19010])
        self.assertEqual(self.asks(), [])

    def test_a_kept_reading_that_is_damaged_is_read_again_and_one_that_is_used_is_marked_so(self):
        self.function('read_again.py', 'keep_read_actions')
        self.assertEnds(0, self.changed())
        [path] = [os.path.join(self.store, n) for n in os.listdir(self.store) if n.endswith('.pages')]
        write(path, 'not JSON')
        self.assertEqual(self.taken(self.assertEnds(0, self.changed())), [19010])
        os.utime(path, (1, 1))
        self.assertEnds(0, self.changed())
        self.assertGreater(os.stat(path).st_mtime, 1)

    def test_things_a_page_must_hold_together_are_said_with_and(self):
        self.function('scrolling.py', 'redrawn_banner')
        self.assertIn('have a banner in a tree and a tree read scrolled down\n', self.assertEnds(0, self.changed()))

    def test_a_reading_that_is_not_kept_asks_for_the_lease_and_says_the_choice_once(self):
        self.function('read_again.py', 'keep_read_actions')
        out = self.assertEnds(0, self.changed())
        self.assertIn('budget run', self.asks())
        self.assertEqual(out.count('--changed: '), 1, out)

    def test_pages_that_are_not_read_yet_are_read_under_a_lease_though_every_answer_is_kept(self):
        self.function('read_again.py', 'keep_read_actions')
        self.assertEnds(0, self.changed()); self.asks()
        for name in os.listdir(self.store):
            if name.endswith('.pages'): os.remove(os.path.join(self.store, name))
        self.assertEnds(0, self.changed())
        self.assertIn('budget run', self.asks())

    def test_the_pages_that_are_read_and_the_replays_are_both_held_for_a_full_pass_or_an_exam(self):
        """A11-1036: under a caller's lease nothing has waited yet, so both pools must hold."""
        self.function('read_again.py', 'keep_read_actions')
        environ = self.environ(**{cr.BUDGETED: '1'})
        with mock.patch.dict(os.environ, environ, clear=True), mock.patch.object(cr.elastic_pool, 'run', wraps=cr.elastic_pool.run) as pool, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cr.main([self.base, self.other, '--changed', '--recordings', 'pass-1']), 0)
        self.assertEqual([call.kwargs['hold'] for call in pool.call_args_list], [cr.reading_turn.alone_words] * 3)      # the pages read, the recordings cut, the replays

    def test_what_a_run_read_is_not_tidied_away_by_it(self):
        self.function('read_again.py', 'keep_read_actions')
        environ = self.environ(**{cr.BUDGETED: '1'})
        with mock.patch.dict(os.environ, environ, clear=True), mock.patch.object(cr, 'tidy') as tidy, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cr.main([self.base, self.other, '--changed', '--recordings', 'pass-1']), 0)
        kept = {name.split('.')[0] for name in os.listdir(self.store) if name.endswith('.pages')}
        self.assertLessEqual(kept, tidy.call_args.args[1])
        self.assertEqual(len(kept), 1)

    def test_a_port_that_no_test_of_the_recording_walked_is_no_page(self):
        self.one(0, {19010: PAGES[19010]})
        with gzip.open(os.path.join(self.pass_, BUILD, 'batches', 'pages-000', 'recording-1.jsonl.gz'), 'at') as f:
            f.write(json.dumps({'k': 'snap', 'body': {'page': 7, 'url': ADDRESS.format(19999), **PAGES[19010][0][1]}}, separators=(',', ':')) + '\n')
        self.function('read_again.py', 'keep_read_actions')
        self.assertEqual(self.taken(self.assertEnds(0, self.changed())), [19010])

    def test_a_page_keeps_the_port_of_its_first_address(self):
        rows = [b'{"k":"page","body":{"e":"live","url":"http://h:1/","page":0}}', b'{"k":"page","body":{"e":"alert","url":"http://h:2/","page":0}}', b'{"k":"page","body":{"e":"live","url":"http://h:3/"}}']      # the last is of no page
        self.assertEqual(dict(cp.held_in(rows)), {1: {'live-event', 'alert-event'}})

    def test_a_browser_reached_again_numbers_its_pages_from_the_start(self):
        rows = [b'{"k":"ready","body":{}}', b'{"k":"snap","body":{"page":0,"url":"http://h:1/","nodes":[{"role":"banner"}]}}',
                b'{"k":"ready","body":{}}', b'{"k":"page","body":{"e":"live","url":"http://h:2/","page":0}}', b'{"k":"tick"}']
        self.assertEqual(dict(cp.held_in(rows)), {1: {'banner'}, 2: {'live-event'}})

    def test_options_that_contradict_are_refused(self):
        for args, told in ((('--whole', 'why'), '--changed picks a few pages'),):
            with self.subTest(args):
                status, out, err = self.changed(*args)
                self.assertEqual(status, 2, out + err)
                self.assertIn(told, err)
        for recordings, told in ((('pass-1:19001',), 'with no ports'), (('pass-1', 'pass-1'), 'from one pass')):
            with self.subTest(recordings):
                done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--changed', *(part for name in recordings for part in ('--recordings', name))], capture_output=True, text=True, env=self.environ())
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr); self.assertIn(told, done.stderr)

    def test_with_no_recordings_the_current_pass_is_read(self):
        current = os.path.join(self.home, 'recordings', 'current'); os.makedirs(os.path.dirname(current)); os.symlink(self.pass_, current)
        self.function('read_again.py', 'keep_read_actions')
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--changed'], capture_output=True, text=True, env=self.environ())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.taken(done.stdout), [19010])


class Table(unittest.TestCase):
    def test_each_file_and_function_of_the_table_is_in_this_tree(self):
        for path, rows in cp.NEEDS.items():
            with open(os.path.join(cr.REPO, path), encoding='utf-8') as f: functions = cp.parts_of(f.read())[0]
            self.assertEqual(set(rows) - set(functions) - {'*', '()'}, set(), path)
            for alternatives in rows.values():
                for alternative in alternatives: self.assertLessEqual(set(alternative), set(cp.HOLDS))


if __name__ == '__main__': unittest.main()
