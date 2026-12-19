"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)"""
import json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macos_gap as mg

PAGES = {'sample': [{'address': 'http://capture-host:1/', 'live': 'https://a.example/'}, {'address': 'http://capture-host:2/', 'live': 'https://b.example/'}]}


def row(address, i, verdict, round_='macos', in_figure=True, build='1'):
    return {'build': build, 'address': address, 'channel': 'stops', 'i': i, 'verdict': verdict, 'in_figure': in_figure, 'round': round_, 'class': 'x', 'whose': 'foresay'}


def write(directory, name, rows):
    path = os.path.join(directory, name)
    with open(path, 'w', encoding='utf-8') as f: f.write(''.join(json.dumps(r) + '\n' for r in rows))
    return path


class Classify(unittest.TestCase):
    def test_a_unit_takes_the_cause_of_the_first_link_at_which_it_turns_from_agreed_to_missed(self):
        self.assertEqual(mg.classify(['miss', 'miss', 'miss', 'miss']), 'already missed on Linux frozen')
        self.assertEqual(mg.classify(['agree', 'miss', 'miss', 'miss']), 'viewport (harness)')
        self.assertEqual(mg.classify(['agree', 'agree', 'miss', 'miss']), 'page drift')
        self.assertEqual(mg.classify(['agree', 'agree', 'agree', 'miss']), 'platform')

    def test_a_unit_that_turns_from_missed_back_to_agreed_is_a_flip_flop(self):
        self.assertEqual(mg.classify(['miss', 'agree', 'agree', 'miss']), 'flip-flop')
        self.assertEqual(mg.classify(['agree', 'miss', 'agree', 'miss']), 'flip-flop')

    def test_a_unit_that_one_earlier_reading_did_not_judge_is_counted_apart(self):
        self.assertEqual(mg.classify([None, 'agree', 'agree', 'miss']), 'not judged on an earlier reading')
        self.assertEqual(mg.classify(['agree', None, 'agree', 'miss']), 'not judged on an earlier reading')

    def test_two_readings_cannot_tell_the_page_from_the_platform(self):
        self.assertEqual(mg.classify(['agree', 'miss']), 'page drift or platform (not separated)')
        self.assertEqual(mg.classify(['miss', 'miss']), 'already missed on Linux frozen')

    def test_an_agreed_unit_has_no_cause(self):
        with self.assertRaises(ValueError): mg.classify(['agree', 'agree'])


class Chain(unittest.TestCase):
    def test_units_of_a_frozen_page_are_followed_by_its_live_address_and_counted_by_cause_and_page(self):
        with tempfile.TemporaryDirectory() as d:
            frozen = write(d, 'frozen.jsonl', [row('http://capture-host:1/', 0, 'agree', 'frozen'), row('http://capture-host:1/', 1, 'miss', 'frozen'), row('http://capture-host:2/', 0, 'agree', 'frozen', in_figure=False)])
            macos = write(d, 'macos.jsonl', [row('https://a.example/', 0, 'miss'), row('https://a.example/', 1, 'miss'), row('https://a.example/', 2, 'agree'), row('https://b.example/', 0, 'miss')])
            out = mg.chain(PAGES, [('F-rec', frozen + '@frozen'), ('M-live', macos + '@macos')])['1']
        self.assertEqual((out['units'], out['agreed'], out['misses']), (4, 1, 3))
        self.assertEqual(out['byCause'], {'already missed on Linux frozen': 1, 'page drift or platform (not separated)': 1, 'not judged on an earlier reading': 1})
        self.assertEqual(out['byPage']['https://a.example/'], {'page drift or platform (not separated)': 1, 'already missed on Linux frozen': 1})
        self.assertEqual(out['readings']['F-rec'], {'agreed': 1, 'units': 2})

    def test_only_the_round_asked_for_is_read(self):
        with tempfile.TemporaryDirectory() as d:
            both = write(d, 'both.jsonl', [row('https://a.example/', 0, 'agree', 'frozen'), row('https://a.example/', 0, 'miss', 'macos')])
            out = mg.chain(PAGES, [('F-rec', both + '@frozen'), ('M-live', both + '@macos')])['1']
        self.assertEqual(out['byCause'], {'page drift or platform (not separated)': 1})

    def test_a_reading_made_twice_agrees_only_where_both_readings_agree(self):
        with tempfile.TemporaryDirectory() as d:
            one = write(d, 'one.jsonl', [row('https://a.example/', 0, 'agree', 'live'), row('https://a.example/', 1, 'agree', 'live'), row('https://a.example/', 2, 'agree', 'live')])
            two = write(d, 'two.jsonl', [row('https://a.example/', 0, 'agree', 'live'), row('https://a.example/', 1, 'miss', 'live')])
            states, _ = mg.read_reading(f'{one}@live+{two}@live', mg.live_addresses(PAGES))
        self.assertEqual(states, {('1', 'https://a.example/', 'stops', 0): 'agree', ('1', 'https://a.example/', 'stops', 1): 'miss'})

    def test_the_estimate_takes_the_platform_units_off_the_linux_figure_and_says_it_is_one(self):
        self.assertEqual(mg.estimate_frozen({'agreed': 100, 'units': 120}, 7), {'agreed': 93, 'units': 120, 'estimate': True})


class Repeat(unittest.TestCase):
    def test_the_units_that_turn_between_two_readings_of_one_side_are_counted_each_way(self):
        with tempfile.TemporaryDirectory() as d:
            one = write(d, 'one.jsonl', [row('https://a.example/', i, v, 'live') for i, v in enumerate(['agree', 'agree', 'miss', 'miss', 'agree'])])
            two = write(d, 'two.jsonl', [row('https://a.example/', i, v, 'live') for i, v in enumerate(['agree', 'miss', 'agree', 'miss'])])
            out = mg.repeat(PAGES, [one, 'live'], [two, 'live'])['1']
        self.assertEqual(out, {'inBoth': 4, 'agreeAgree': 1, 'missMiss': 1, 'agreeThenMiss': 1, 'missThenAgree': 1, 'onlyInFirst': 1, 'onlyInSecond': 0})


class Spread(unittest.TestCase):
    def test_the_two_runs_are_compared_by_page_and_on_the_pages_both_compared(self):
        def agreement(pages): return {'rows': [{'kind': 'fleet-vs-passive', 'address': a, 'ok': ok} for a, oks in pages.items() for ok in oks] + [{'kind': 'page-state', 'address': 'p', 'ok': False}]}
        with tempfile.TemporaryDirectory() as d:
            for folder, pages in (('devtools-macos', {'a': [True, False], 'only-first': [False, False]}), ('devtools-macos-second', {'a': [True, False], 'only-second': [True, True]})):
                os.makedirs(f'{d}/1/{folder}')
                with open(f'{d}/1/{folder}/agreement.json', 'w') as f: json.dump(agreement(pages), f)
            out = mg.spread(d, '1')
        self.assertEqual(out['figure']['first'], {'agreed': 1, 'units': 4, 'percent': 25.0})
        self.assertEqual(out['figure']['second'], {'agreed': 3, 'units': 4, 'percent': 75.0})
        self.assertEqual(out['pagesInBoth'], {'pages': 1, 'first': {'agreed': 1, 'units': 2, 'percent': 50.0}, 'second': {'agreed': 1, 'units': 2, 'percent': 50.0}})
        self.assertEqual(list(out['onlyFirst']), ['only-first']); self.assertEqual(list(out['onlySecond']), ['only-second'])
        self.assertEqual(out['movedPoints'], 50.0)


def snapshot(url, nodes, seq=1):
    return json.dumps({'k': 'snap', 'arrived': 1, 'body': {'kind': 'snap', 'seq': seq, 'url': url, 'viewport': {'clientWidth': 1920, 'clientHeight': 1009}, 'nodes': [{'role': r, 'name': n, 'unclippedLocation': {'top': t, 'height': 10}} for r, n, t in nodes]}}, separators=(',', ':')) + '\n'


class Digest(unittest.TestCase):
    def test_the_last_tree_of_a_page_is_kept_as_hashes_and_no_name_is_in_it(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'r.jsonl')
            with open(path, 'w') as f:
                f.write(json.dumps({'k': 'meta'}) + '\n' + snapshot('https://a.example/', [('link', 'old', 0)], 1) + snapshot('https://a.example/', [('link', 'Secret name', 0), ('heading', 'H', 990)], 2))
            out = mg.digest([path])
        page = out['https://a.example/']
        self.assertEqual((page['nodes'], page['window'], page['scrollExtent']), (2, [1920, 1009], 1000))
        self.assertNotIn('Secret', json.dumps(out)); self.assertEqual(len(page['hashes'][0]), mg.HASH_DIGITS)

    def test_a_row_that_is_not_whole_is_skipped_and_the_rest_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'r.jsonl')
            with open(path, 'w') as f: f.write(snapshot('https://a.example/', [('link', 'x', 0)]) + '{"k":"snap","body":{"kind":"snap","nodes":[{"role"' + '\n' + '{"k":"snap"}\n')
            out = mg.digest([path])
        self.assertEqual(out['https://a.example/']['nodes'], 1)

    def test_a_name_with_a_lone_surrogate_is_hashed_like_any_other(self):
        self.assertEqual(len(mg.node_hash('link', 'a \ud83c b')), mg.HASH_DIGITS)
        self.assertEqual(len(mg.name_hash('a \ud83c b')), mg.HASH_DIGITS)

    def test_a_page_read_from_its_copy_is_named_by_its_live_address(self):
        pages = {'sample': [{'url': 'http://host:1/', 'address': 'http://host:1/', 'live': 'https://a.example/'}]}
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'r.jsonl')
            with open(path, 'w') as f: f.write(snapshot('http://host:1/', [('link', 'x', 0)]))
            out = mg.digest([path], mg.live_addresses(pages))
        self.assertEqual(list(out), ['https://a.example/'])

    def test_two_digests_are_compared_as_multisets_of_nodes(self):
        left = {'u': {'nodes': 3, 'hashes': ['a', 'a', 'b'], 'window': [1, 1], 'scrollExtent': 5}, 'gone': {'nodes': 1, 'hashes': ['z'], 'window': [1, 1], 'scrollExtent': 0}}
        right = {'u': {'nodes': 3, 'hashes': ['a', 'b', 'c'], 'window': [1, 1], 'scrollExtent': 9}}
        out = mg.tree_diff(left, right)
        self.assertEqual(out, {'u': {'left': 3, 'right': 3, 'onlyLeft': 1, 'onlyRight': 1, 'same': 2, 'window': [[1, 1], [1, 1]], 'scrollExtent': [5, 9]}})


class RecordedRun(unittest.TestCase):
    """A macOS run with `record` on must fail when it makes no digest (the Owner's decision on #152)."""
    def test_the_digest_command_fails_when_there_is_no_recording(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(FileNotFoundError):
            mg.main(['digest', os.path.join(d, 'rec', '*.jsonl'), '--out', os.path.join(d, 'digest.json')])      # an unmatched glob reaches the command as it is written

    def test_the_workflow_step_runs_the_script_without_swallowing_its_failure(self):
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'production-exam.yml'), encoding='utf-8') as f: lines = f.read().splitlines()
        calls = [line for line in lines if 'record_digest.sh' in line and line.lstrip().startswith('sh ')]
        self.assertEqual(len(calls), 1); self.assertNotIn('||', calls[0])


class RecordDigestScript(unittest.TestCase):
    """The runner-side end of `record`: record_digest.sh, run as the workflow runs it."""
    def run_script(self, files, shell='sh', rec_name='rec', run_name='run'):
        d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d)
        rec, run = os.path.join(d, rec_name), os.path.join(d, run_name); os.makedirs(rec); os.makedirs(run)
        for name, text in files.items():
            with open(os.path.join(rec, name), 'w') as f: f.write(text)
        done = subprocess.run([shell, os.path.join(HERE, 'record_digest.sh'), rec, run], capture_output=True, text=True)
        return done, rec, run

    def test_a_recording_gives_a_digest_and_the_recording_is_deleted(self):
        done, rec, run = self.run_script({'r.jsonl': snapshot('https://a.example/', [('link', 'Secret name', 0)])})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(list(json.load(open(os.path.join(run, 'digest.json')))), ['https://a.example/'])
        self.assertFalse(os.path.exists(rec)); self.assertNotIn('Secret', open(os.path.join(run, 'digest.json')).read())

    def test_no_recording_fails_and_leaves_no_digest(self):
        done, rec, run = self.run_script({})
        self.assertNotEqual(done.returncode, 0); self.assertFalse(os.path.exists(os.path.join(run, 'digest.json'))); self.assertFalse(os.path.exists(rec))

    def test_a_recording_with_no_page_in_it_fails_and_leaves_no_digest(self):
        done, rec, run = self.run_script({'r.jsonl': '{"k":"meta"}\n'})
        self.assertNotEqual(done.returncode, 0); self.assertFalse(os.path.exists(os.path.join(run, 'digest.json'))); self.assertFalse(os.path.exists(rec))


    def test_a_folder_and_a_recording_named_with_an_apostrophe_still_give_a_digest(self):
        """The script runs under `/bin/sh` (what the workflow calls: dash on Linux) and under `bash` (the shell that reproduces macOS's bash 3.2 failure of run 50547718500, `unexpected EOF` at an apostrophe in `${2:?...}`, which dash accepts)."""
        for shell in ('/bin/sh', 'bash'):
            with self.subTest(shell=shell):
                self.assertTrue(shutil.which(shell), shell + ' is missing: this test needs it and does not skip')
                done, rec, run = self.run_script({"page's recording.jsonl": snapshot('https://a.example/', [('link', 'x', 0)])}, shell, "rec's", "run's")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(list(json.load(open(os.path.join(run, 'digest.json')))), ['https://a.example/'])
                self.assertFalse(os.path.exists(rec))


if __name__ == '__main__': unittest.main()
