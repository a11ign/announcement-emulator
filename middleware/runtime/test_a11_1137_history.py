"""A11-1137: why each phrase was said (predictor/history/, `AE_HISTORY`).

The recordings of fixtures/a11-1137 are of the runtime on the generated pages beside them, in a real Chromium, and `<name>.history.json.gz` is the history that live run wrote (test_a11_1137_live.py makes both). The
tests that boot NVDA replay them: they skip without the emulator's virtualenv and NVDA's source."""
import contextlib, gzip, io, json, os, pathlib, stat, subprocess, sys, tempfile, unittest

from test_replay import HAVE, PYTHON, DOWNLOADS
from predictor.history import HistoryError, read
from predictor.history.makers import Makers, node_at
from predictor.history.nodes import Values, values_of, path_of
from predictor.history.output import Output, private_folder
from predictor.history.recorder import Recorder, region_that_says
from predictor.history.rules import CHANGES, CALCULATED, rule_of

RUNTIME = pathlib.Path(__file__).resolve().parent
ROOT = RUNTIME.parent.parent
FIXTURES = RUNTIME / 'fixtures' / 'a11-1137'
PAGES = ('heading-link', 'live', 'cancelled', 'state')
_cache = {}


def without_times(value):
    """Records but the milliseconds it took to make them."""
    if isinstance(value, dict): return {k: without_times(v) for k, v in value.items() if k not in ('ms', 'sweepMs', 'speechMs')}
    return [without_times(v) for v in value] if isinstance(value, list) else value


def replayed(recording, history=None):
    """(the records, the history, what was said of the history on stderr) of a replay with the history written to `history`, or with the option unset."""
    env = {k: v for k, v in os.environ.items() if k != 'AE_HISTORY'}
    env.update(EMU_DOWNLOADS=str(DOWNLOADS), **({} if history is None else {'AE_HISTORY': str(history)}))
    ran = subprocess.run([str(PYTHON), '-I', str(RUNTIME / 'replay.py'), str(recording)], capture_output=True, text=True, env=env, timeout=600)
    if ran.returncode: raise RuntimeError(ran.stderr[-3000:])
    said = [line for line in ran.stderr.splitlines() if line.startswith('history:')]
    return without_times(json.loads(ran.stdout)), None if history is None or not os.path.isdir(history) else read(history), said


def of(recording):
    """`replayed` with the history on, once for each recording."""
    if recording not in _cache:
        with tempfile.TemporaryDirectory() as folder: _cache[recording] = replayed(RUNTIME / 'fixtures' / f'{recording}.jsonl.gz', folder)
    return _cache[recording]


def rows(page, event=None):
    return [r for r in of(f'a11-1137/{page}')[1]['runtime'] if event is None or r['answers']['event'] == event]


def parts(row): return [(p['spoken'], p['element'] and p['element']['role'], p['function'], p['line']) for p in row['parts']]


def value_of(row, role, prop):
    element = next(e for e in row['read'] if e['element']['role'] == role)
    return next(v for v in element['values'] if v['property'] == prop)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class OnGeneratedPages(unittest.TestCase):
    def test_a_replay_gives_the_history_the_live_run_wrote(self):
        for page in PAGES:
            with gzip.open(FIXTURES / f'{page}.history.json.gz') as f: live = json.load(f)
            self.assertEqual(of(f'a11-1137/{page}')[1], live, page)
            self.assertEqual(of(f'a11-1137/{page}')[2], [], page)

    def test_a_heading_in_a_link_is_two_elements_in_one_phrase(self):
        row = rows('heading-link', 'focus')[0]
        self.assertEqual(parts(row), [('Read the news', 'heading', 'getTextInfoSpeech', 1795), ('heading', 'heading', 'getPropertiesSpeech', 2051), ('level 2', 'heading', 'getPropertiesSpeech', 2192),
                                      ('same page', 'link', 'processAndLabelStates', 204), ('link', 'link', 'getPropertiesSpeech', 2051)])
        self.assertEqual({p['file'] for p in row['parts']}, {'speech/speech.py', 'controlTypes/processAndLabelStates.py'})
        self.assertEqual({p['askedBy'] for p in row['parts']}, {'browseMode.py BrowseModeDocumentTreeInterceptor.event_gainFocus'})
        self.assertEqual([p['element']['path'] for p in row['parts'][1::3]], ['link[1] > heading[1]', 'link[1]'])
        self.assertIsInstance(row['element']['backendId'], int)
        self.assertEqual((row['element']['role'], row['element']['path'], row['answers']['key']['key']), ('link', 'link[1]', 'Tab'))
        self.assertEqual(value_of(row, 'heading', 'hierarchicalLevel')['value'], 2)
        self.assertEqual(value_of(row, 'link', 'state.offscreen'), {**value_of(row, 'link', 'state.offscreen'), 'value': False, 'from': 'ours', 'by': 'predictor.as_at_focus.focused_on', 'rule': 'off-screen'})
        self.assertIn('STATE_SYSTEM_LINKED', value_of(row, 'link', 'msaaState')['value'])
        self.assertIn({'role': 'LINK'}, [{'role': v.get('role')} for e in row['read'] for v in e['nvda']])

    def test_a_live_region_is_named_by_its_words_and_told_from_the_report(self):
        row = rows('live', 'live')[0]
        self.assertEqual(parts(row), [('1 item added', 'status', '_getSpeakMessageSpeech', 256)])
        self.assertEqual((row['element']['path'], row['answers']['key']['key']), ('status[1]', 'Enter'))
        told = value_of(row, 'status', 'text')
        self.assertEqual((told['value'], told['from'], told['readAt'], told['age']), (['1 item added'], 'report', row['answers']['t'], 0))
        self.assertEqual(value_of(row, 'status', 'liveStatus')['value'], 'polite')

    def test_a_phrase_nvda_cancelled_says_what_cancelled_it(self):
        link, field = rows('cancelled', 'focus')
        self.assertEqual(parts(link)[-1], ('link', 'link', 'getPropertiesSpeech', 2051))
        self.assertEqual(link['outcome']['outcome'], 'cancelled')
        self.assertEqual(link['outcome']['by'], {'file': 'browseMode.py', 'function': 'BrowseModeDocumentTreeInterceptor.event_gainFocus', 'line': 2299})
        self.assertEqual(link['outcome']['msAfter'], field['answers']['t'] - link['answers']['t'])
        self.assertEqual((field['element']['role'], field['outcome']), ('textField', {'outcome': 'spoken'}))

    def test_a_state_that_changed_just_before_the_key_has_the_value_before_it_and_its_age(self):
        row = rows('state', 'focus')[0]
        self.assertIn(('expanded', 'button', 'processAndLabelStates', 204), parts(row))
        expanded, collapsed = value_of(row, 'button', 'state.expanded'), value_of(row, 'button', 'state.collapsed')
        self.assertEqual((expanded['value'], collapsed['value'], collapsed['before']), (True, None, True))
        self.assertEqual((collapsed['since'], collapsed['sinceAge']), (expanded['since'], row['answers']['t'] - expanded['since']))
        self.assertTrue(0 < collapsed['sinceAge'] < 2000, collapsed)
        self.assertEqual(expanded['age'], row['answers']['t'] - expanded['readAt'])

    def test_the_sweeper_writes_the_keys_of_its_walks(self):
        sweeper = of('a11-1137/heading-link')[1]['sweeper']
        walked = [r for r in sweeper if r['answers']['event'] == 'sweep:heading']
        self.assertEqual({r['record']['walk'] for r in walked}, {'heading'})
        self.assertIn('heading', [p['spoken'] for r in walked for p in r['parts']])

    def test_an_nvda_focus_phrase_expires_when_the_focus_moves_on(self):
        derived = [r['outcome'] for r in of('devtools-tab-order')[1]['runtime'] if r['outcome'].get('derived')]
        self.assertTrue(derived)
        self.assertEqual({(o['outcome'], o['by']['file'], o['by']['line']) for o in derived}, {('cancelled', 'eventHandler.py', 186)})
        self.assertTrue(all(o['by']['move']['from'] != o['by']['move']['to'] for o in derived))

    def test_the_words_are_the_same_with_the_option_on(self):
        for recording in ('devtools-tab-order', 'devtools-typing', 'devtools-spa-route', *[f'a11-1137/{p}' for p in PAGES]):
            if not (RUNTIME / 'fixtures' / f'{recording}.jsonl.gz').exists(): recording = f'incremental/{recording}'
            off = replayed(RUNTIME / 'fixtures' / f'{recording}.jsonl.gz')[0]
            self.assertEqual(of(recording)[0], off, recording)

    def test_a_tree_without_backend_ids_has_a_history(self):
        history = of('tab-order')[1]['runtime']
        self.assertEqual({r['element']['backendId'] for r in history if r['element']}, {None})
        self.assertTrue(any(r['parts'] for r in history))

    def test_a_page_clock_that_says_a_word_is_no_failure(self):
        self.assertEqual(of('event-time/patched-date-now')[2], [])

    def booted(self, code, env, cwd=None):
        script = f'import sys; sys.path.insert(0, {str(RUNTIME)!r})\nfrom predictor.nvda import boot_nvda\nmodules = boot_nvda()\n{code}'
        return subprocess.run([str(PYTHON), '-I', '-c', script], cwd=cwd, capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), **env}, timeout=300)

    def test_a_relative_folder_is_under_where_the_run_started(self):
        with tempfile.TemporaryDirectory() as folder:
            ran = self.booted('', {'AE_HISTORY': 'history'}, cwd=folder)
            self.assertEqual(os.listdir(folder), ['history'], ran.stderr[-2000:])

    def test_speech_outside_an_action_keeps_its_makers_and_a_silent_cancel_is_not_heard(self):
        with tempfile.TemporaryDirectory() as folder:
            code = ('import speech, controlTypes\n'
                    'speech.speech.speak(speech.speech.getPropertiesSpeech(role=controlTypes.Role.LINK))\n'
                    'from predictor import speaking\nimport types\n'
                    'speaking.Speaking.muted(types.SimpleNamespace(driver=modules.driver, muting=False), speech.cancelSpeech)\n')
            ran = self.booted(code, {'AE_HISTORY': folder})
            row = read(folder)['runtime'][0]
            self.assertEqual([(p['spoken'], p['function']) for p in row['parts']], [('link', 'getPropertiesSpeech')], ran.stderr[-2000:])
            self.assertEqual(row['outcome'], {'outcome': 'spoken'})

    def test_with_the_option_unset_nothing_is_imported_or_watched(self):
        env = {k: v for k, v in os.environ.items() if k != 'AE_HISTORY'}
        script = f'import sys; sys.path.insert(0, {str(RUNTIME)!r})\nfrom predictor.nvda import boot_nvda\nboot_nvda()\nprint([m for m in sys.modules if "history" in m and "predictor" in m], [sys.monitoring.get_tool(i) for i in range(6)])'
        ran = subprocess.run([str(PYTHON), '-I', '-c', script], capture_output=True, text=True, env={**env, 'EMU_DOWNLOADS': str(DOWNLOADS)}, timeout=300)
        self.assertEqual(ran.stdout.strip(), '[] [None, None, None, None, None, None]', ran.stderr[-2000:])

    def test_a_folder_in_a_checkout_is_said_and_the_run_goes_on(self):
        with tempfile.TemporaryDirectory() as folder:
            os.mkdir(os.path.join(folder, '.git'))
            records, history, said = replayed(FIXTURES / 'live.jsonl.gz', os.path.join(folder, 'history'))
            self.assertEqual((history, records), (None, replayed(FIXTURES / 'live.jsonl.gz')[0]))
            self.assertIn('inside the git checkout', said[0])

    def said_with(self, broken, folder):
        """The words of a replay of the live region's page with a part of the history replaced by one that raises, and what was said on stderr."""
        script = (f'import sys, json; sys.path.insert(0, {str(RUNTIME)!r})\nfrom predictor.history import recorder, makers\n'
                  f'def fail(*a, **k): raise ValueError("broken")\n{broken}\nimport replay\n'
                  f'records, stats = replay.replay_recorded(*(lambda rows: (next(rows), rows))(replay.read_rows({str(FIXTURES / "live.jsonl.gz")!r})), sweeps=False)\n'
                  'print(json.dumps([r.get("text") for r in records if r["kind"] == "speech"]))')
        ran = subprocess.run([str(PYTHON), '-I', '-c', script], capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), 'AE_HISTORY': folder}, timeout=300)
        self.assertEqual(json.loads(ran.stdout.splitlines()[-1]), [r.get('text') for r in replayed(FIXTURES / 'live.jsonl.gz')[0]['records'] if r['kind'] == 'speech'], ran.stderr[-2000:])
        return ran.stderr

    def test_an_exception_inside_the_history_changes_no_word(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn('history: fail failed: ValueError: broken', self.said_with('recorder.Recorder.made = fail; recorder.Recorder.spoke = fail', folder))

    def test_a_failure_of_the_watching_ends_the_history_with_no_word_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn('history: the watching of NVDA ended: ValueError: broken', self.said_with('makers.Makers.on_line = fail', folder))
            self.assertEqual(read(folder), {})      # no row with a wrong maker

    def test_a_wrapped_name_that_is_gone_stops_the_install_and_says_it(self):
        with tempfile.TemporaryDirectory() as folder:
            script = (f'import sys; sys.path.insert(0, {str(RUNTIME)!r})\nfrom predictor import speaking\ndel speaking.Speaking.muted\n'
                      'from predictor.nvda import boot_nvda\nboot_nvda()\nprint(sys.monitoring.get_tool(3))')
            ran = subprocess.run([str(PYTHON), '-I', '-c', script], capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), 'AE_HISTORY': folder}, timeout=300)
            self.assertIn('history: not kept: HistoryError: Speaking.muted is not there', ran.stderr)
            self.assertEqual(ran.stdout.strip(), 'None')


class Folder(unittest.TestCase):
    def test_it_is_made_private(self):
        with tempfile.TemporaryDirectory() as folder:
            made = private_folder(os.path.join(folder, 'a', 'history'))
            self.assertEqual(stat.S_IMODE(os.stat(made).st_mode), 0o700)

    def test_it_is_refused_inside_a_checkout(self):
        with self.assertRaisesRegex(HistoryError, 'inside the git checkout'): private_folder(str(RUNTIME / 'history'))
        with tempfile.TemporaryDirectory() as folder:
            os.symlink(RUNTIME, os.path.join(folder, 'link'))
            with self.assertRaisesRegex(HistoryError, 'inside the git checkout'): private_folder(os.path.join(folder, 'link', 'history'))

    def test_the_outcome_told_later_is_the_row_s_and_a_cut_line_is_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Output(folder)
            number = out.row({'outcome': {'outcome': 'spoken'}})
            out.update(number, {'outcome': 'cancelled'})
            out.file.write('{"n": 9, "outc')
            out.file.flush()
            self.assertEqual(read(folder), {'runtime': [{'n': 1, 'outcome': {'outcome': 'cancelled'}}]})
            self.assertEqual([stat.S_IMODE(os.stat(os.path.join(folder, name)).st_mode) for name in os.listdir(folder)], [0o600])
            out.file.close()

    def test_a_write_that_fails_ends_the_history_and_not_the_run(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Output(folder)
            out.file.close()
            with contextlib.redirect_stderr(io.StringIO()) as said:
                out.row({}); out.row({})
            self.assertEqual(said.getvalue().count('history: ended: ValueError'), 1)


class Node:
    def __init__(self, ix, role, parent=None, raw=None):
        self.ix, self.role, self.parent, self.kids = ix, role, parent, []
        self.uid = ix; self.raw = raw or {}
        if parent: parent.kids.append(self)


class Frame:
    def __init__(self, local, back=None): self.f_locals, self.f_back, self.f_code = local, back, (lambda: None).__code__


class World:
    def __init__(self, *nodes): self.by_ix = self.by_id = {n.ix: n for n in nodes}


class Elements(unittest.TestCase):
    def test_a_path_counts_among_the_same_role(self):
        root = Node(0, 'rootWebArea'); main = Node(1, 'main', root)
        Node(2, 'link', main); Node(3, 'heading', main); second = Node(4, 'link', main)
        self.assertEqual((path_of(second), path_of(root)), ('main[1] > link[2]', ''))

    def test_the_element_of_a_field_being_built_and_of_an_object_asked(self):
        node = Node(5, 'link')
        class Asked:
            def __init__(self): self.IAccessibleObject = type('Facade', (), {'pn': node})()
        world = World(node)
        for local in ({'attrs': {'controlIdentifier_ID': '5'}}, {'newControlFieldStack': [{'controlIdentifier_ID': 5}]}, {'obj': Asked()}, {'self': Asked()}):
            self.assertIs(node_at(Frame({}, Frame(local)), world), node, local)

    def test_an_element_that_has_since_gone_is_none(self):
        self.assertIsNone(node_at(Frame({'attrs': {'controlIdentifier_ID': 9}}), World()))

    def test_two_parts_with_the_same_words_keep_their_own_maker_and_one_string_twice_the_first(self):
        first, second = ''.join(['li', 'nk']), ''.join(['l', 'ink'])
        makers = Makers(lambda: None, None)
        frame = Frame({'textList': [first]})
        makers.on_line(frame, 1); makers.on_line(frame, 2)
        frame.f_locals['textList'].append(second); makers.on_line(frame, 3)
        self.assertEqual([r['line'] for r in makers.parts([first, second], frame)], [1, 2])
        frame.f_locals['textList'].append(first); makers.on_line(frame, 4)
        self.assertEqual([r['line'] for r in makers.parts([first, second, first], frame)], [1, 2, 1])

    def test_a_live_region_is_the_smallest_that_holds_the_words(self):
        nodes = [{'ix': 0, 'uid': 0, 'depth': 0, 'role': 'rootWebArea'}, {'ix': 1, 'uid': 1, 'depth': 1, 'role': 'group', 'liveStatus': 'polite'},
                 {'ix': 2, 'uid': 2, 'depth': 2, 'role': 'status', 'liveStatus': 'polite'}, {'ix': 3, 'uid': 3, 'depth': 3, 'role': 'staticText', 'name': '1 item added'},
                 {'ix': 4, 'uid': 4, 'depth': 2, 'role': 'staticText', 'name': ' and more'}]
        sys.path.insert(0, str(ROOT / 'emu'))
        self.assertEqual(region_that_says({'nodes': nodes}, '1 item added').uid, 2)
        self.assertIsNone(region_that_says({'nodes': nodes}, 'nothing'))
        self.assertIsNone(region_that_says({'nodes': nodes}, ''))


class ValuesAndTheirAge(unittest.TestCase):
    def tree(self, t, **node): return {'page': 0, 't': t, 'nodes': [{'ix': 0, 'uid': 7, 'role': 'button', 'state': {}, **node}]}

    def test_since_is_the_first_tree_with_the_value_and_before_the_one_it_had(self):
        values = Values()
        values.arrived(self.tree(100, name='Play')); values.arrived(self.tree(200, name='Pause')); values.arrived(self.tree(300, name='Pause'))
        self.assertEqual(values.told(0, 7, 'name', 'Pause', 300, 350), {'property': 'name', 'value': 'Pause', 'from': 'tree', 'readAt': 300, 'age': 50, 'since': 200, 'sinceAge': 150, 'before': 'Play'})

    def test_a_value_of_ours_names_the_function_and_the_value_that_arrived(self):
        values = Values()
        values.arrived(self.tree(100, name='Play'))
        code, (name, rules) = next(item for item in values.functions.items() if item[1][0] == 'predictor.read_again.keep_read_words')
        snap = self.tree(200, name='Pause')
        given = values.changing({'snap': snap})
        snap['nodes'][0]['name'] = 'Play now'
        values.changed(code, given, None, {'snap': snap}, 0)
        told = values.told(0, 7, 'name', 'Play now', 200, 200)
        self.assertEqual((told['from'], told['by'], told['rule'], told['arrived']), ('ours', 'predictor.read_again.keep_read_words', 'name', 'Play'))

    def test_a_value_taken_from_the_report_is_of_the_event_s_time(self):
        values = Values()
        values.arrived(self.tree(100, value='a'))
        code = next(code for code, (name, _) in values.functions.items() if name == 'predictor.control_note.as_noted')
        node = self.tree(100, value='a')['nodes'][0]
        values.changed(code, values.changing({'node': node}), (None, {**node, 'value': 'ab'}), {}, 0)
        told = values.told(0, 7, 'value', 'ab', 100, 500)
        self.assertEqual((told['from'], told['readAt'], told['age'], told['rule']), ('report', 500, 0, 'field-value'))

    def test_a_node_s_values_leave_out_its_place_in_the_tree(self):
        self.assertEqual(values_of({'ix': 1, 'depth': 2, 'labelledByIx': [3], 'childrenIx': [4], 'role': 'link', 'state': {'focused': True}}), {'role': 'link', 'state.focused': True})


class WhatAReviewFound(unittest.TestCase):
    def tree(self, t, page=0, **node): return {'page': page, 't': t, 'nodes': [{'ix': 0, 'uid': 7, 'role': 'button', 'state': {}, **node}]}

    def code_of(self, values, function): return next(code for code, (name, _) in values.functions.items() if name.endswith(function))

    def change(self, values, function, node, name, local=None, page=0):
        local = {'node': node} if local is None else local
        given = values.changing(local)
        node['name'] = name
        values.changed(self.code_of(values, function), given, node, local, page)

    def test_a_value_changed_and_changed_back_does_not_loop(self):
        script = ('from test_a11_1137_history import *\n'
                  'case = WhatAReviewFound(); values = Values(); node = case.tree(1, name="Play")["nodes"][0]\n'
                  'case.change(values, "keep_read_words", node, "Pause"); case.change(values, "keep_read_words", node, "Play"); case.change(values, "keep_read_words", node, "Pause")\n'
                  'print(values.told(0, 7, "name", "Pause", 1, 1)["from"])')
        ran = subprocess.run([sys.executable, '-c', script], cwd=RUNTIME, capture_output=True, text=True, timeout=60)
        self.assertEqual(ran.stdout.strip(), 'ours', ran.stderr)

    def test_a_new_tree_of_the_page_forgets_what_ours_made_of_the_old_one(self):
        values = Values()
        values.arrived(self.tree(100, name='Play'))
        self.change(values, 'keep_read_words', self.tree(100, name='Play')['nodes'][0], 'Pause')
        values.arrived(self.tree(200, name='Stop'))
        self.assertEqual(values.told(0, 7, 'name', 'Pause', 200, 200)['from'], 'tree')

    def test_a_change_to_a_tree_is_of_that_tree_s_page(self):
        values = Values()
        snap = self.tree(100, page=3, name='Play')
        given = values.changing({'snap': snap})
        snap['nodes'][0]['name'] = 'Pause'
        values.changed(self.code_of(values, 'keep_read_words'), given, None, {'snap': snap}, 0)
        self.assertEqual(values.told(3, 7, 'name', 'Pause', 100, 100)['from'], 'ours')

    def test_what_was_copied_from_a_node_told_earlier_is_not_the_report(self):
        values = Values()
        self.change(values, 'with_node_told', self.tree(1, name='a')['nodes'][0], 'b')
        self.assertEqual(values.told(0, 7, 'name', 'b', 1, 9)['from'], 'ours')

    def test_the_trees_of_old_pages_are_not_kept_for_good(self):
        values = Values()
        for page in range(40): values.arrived(self.tree(page, page=page, name='x'))
        self.assertLessEqual(len(values.seen), 8)

    def test_a_region_is_matched_by_whole_words_and_two_alike_are_none(self):
        def nodes(*words):
            found = [{'ix': 0, 'uid': 0, 'depth': 0, 'role': 'rootWebArea'}]
            for text in words:
                ix = len(found)
                found += [{'ix': ix, 'uid': ix, 'depth': 1, 'role': 'status', 'liveStatus': 'polite'}, {'ix': ix + 1, 'uid': ix + 1, 'depth': 2, 'role': 'staticText', 'name': text}]
            return {'nodes': found}
        sys.path.insert(0, str(ROOT / 'emu'))
        self.assertIsNone(region_that_says(nodes('11 items added'), '1 items added'))
        self.assertIsNone(region_that_says(nodes('saved', 'saved'), 'saved'))
        self.assertEqual(region_that_says(nodes('all saved now', 'saved'), 'saved').uid, 3)

    def test_a_process_number_used_again_does_not_overwrite_the_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            for word in ('first', 'second'): Output(folder).row({'word': word})
            self.assertEqual([r['word'] for r in read(folder)['runtime']], ['first', 'second'])


class TheWordsSpoken(unittest.TestCase):
    """A11-1195: `makers.py` `parts` makes no part of an exact empty string, so the words as spoken are not told for one either."""
    def test_each_part_is_told_its_own_words(self):
        recorder = Recorder.__new__(Recorder)
        recorder.pending = {'parts': [{'spoken': None}, {'spoken': None}]}; recorder.finish_pending = lambda said: None
        recorder.spoke(['Name  ', '', 'button  '])
        self.assertEqual([part['spoken'] for part in recorder.pending['parts']], ['Name', 'button'])


class Outcomes(unittest.TestCase):
    def recorder(self, folder):
        recorder = Recorder.__new__(Recorder)
        recorder.output = Output(folder); recorder.uncancelled = {}; recorder.focus_rows = {}; recorder.context = None
        return recorder

    def test_a_cancel_that_came_first_is_not_overwritten_by_the_focus_moving_on(self):
        with tempfile.TemporaryDirectory() as folder:
            recorder = self.recorder(folder)
            number = recorder.output.row({'outcome': {'outcome': 'spoken'}})
            recorder.uncancelled[number] = 10
            recorder.expire(number, {'uid': 1}, 10, expires=True, above=())
            recorder.cancelled()
            recorder.expire(recorder.output.row({'outcome': {'outcome': 'spoken'}}), {'uid': 2}, 30, expires=True, above=())
            self.assertNotIn('derived', read(folder)['runtime'][0]['outcome'])

    def test_a_focus_phrase_of_the_same_element_does_not_expire(self):
        with tempfile.TemporaryDirectory() as folder:
            recorder = self.recorder(folder)
            for t in (10, 30):
                number = recorder.output.row({'outcome': {'outcome': 'spoken'}}); recorder.uncancelled[number] = t
                recorder.expire(number, {'uid': 1}, t, expires=True, above=())
            self.assertEqual([r['outcome'] for r in read(folder)['runtime']], [{'outcome': 'spoken'}] * 2)

    def test_what_was_said_unheard_or_left_nothing_is_dropped_by_name(self):
        with tempfile.TemporaryDirectory() as folder:
            recorder = self.recorder(folder)
            for muted, said in ((1, 'Home'), (0, '')):
                recorder.muted = muted
                recorder.pending = {'answers': {'event': 'focus', 't': 1}, 'element': None}
                recorder.finish_pending(said)
            self.assertEqual([r['outcome']['outcome'] for r in read(folder)['runtime']], ['dropped', 'dropped'])
            self.assertIn('muted', read(folder)['runtime'][0]['outcome']['by'])
            self.assertEqual((read(folder)['runtime'][1]['outcome']['by'], recorder.uncancelled), ('an empty phrase', {}))

    def test_only_a_phrase_with_nvda_s_command_expires_and_not_an_ancestor_of_the_focus(self):
        with tempfile.TemporaryDirectory() as folder:
            recorder = self.recorder(folder)
            for uid, expires, above in ((1, False, ()), (2, True, ()), (3, True, ()), (4, True, (3,))):
                number = recorder.output.row({'outcome': {'outcome': 'spoken'}}); recorder.uncancelled[number] = uid
                recorder.expire(number, {'uid': uid}, uid, expires=expires, above=above)
            self.assertEqual([r['outcome']['outcome'] for r in read(folder)['runtime']], ['spoken', 'cancelled', 'spoken', 'spoken'])

    def test_an_event_given_up_on_is_a_row_with_no_phrase(self):
        with tempfile.TemporaryDirectory() as folder:
            self.recorder(folder).lost(0, 5, 'focusin', 'no-tree')
            row = read(folder)['runtime'][0]
            self.assertEqual((row['parts'], row['outcome']), ([], {'outcome': 'dropped', 'by': 'the event was lost: no-tree'}))


class Rules(unittest.TestCase):
    def test_every_row_named_is_a_row_of_the_rules_table(self):
        table = (RUNTIME.parent / 'docs' / 'rules.md').read_text(encoding='utf-8').split('<!-- rules -->')[1].split('<!-- /rules -->')[0]
        rows_of_table = {line.split('|')[1].strip() for line in table.splitlines() if line.startswith('|')}
        named = {rule for functions in CHANGES.values() for rules in functions.values() for rule in rules.values() if rule} | {rule for _, rule in CALCULATED.values()}
        self.assertEqual(named - rows_of_table, set())

    def test_every_function_named_is_there(self):
        self.assertEqual({name for name, _ in Values().functions.values()}, {f'{module}.{name}' for module, functions in CHANGES.items() for name in functions})
        standin = (ROOT / 'emu' / 'standin.py').read_text(encoding='utf-8')
        for method, _ in CALCULATED.values(): self.assertIn(f'    def {method}(self):', standin)

    def test_a_property_has_its_own_row_or_the_function_s(self):
        rules = CHANGES['predictor.control_note']['as_noted']
        self.assertEqual((rule_of(rules, 'value'), rule_of(rules, 'state.checked')), ('field-value', 'stop-states'))


if __name__ == '__main__': unittest.main()
