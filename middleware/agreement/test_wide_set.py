"""A11-1052: the wide set. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_wide_set.py'   (from the repository root)"""
import contextlib, hashlib, io, json, os, random, subprocess, tempfile, unittest

import quiet_monitoring  # noqa: F401
import test_production_exam_5 as five
import wide_set

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, '..', 'results', 'wide-set-1')
BUILT = 'http://capture-host'


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def read(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def page(n, category='gov'):
    return {'address': f'{BUILT}:{19200 + n}/', 'url': f'{BUILT}:{19200 + n}/', 'live': f'https://site{n}.example/', 'category': category}


def a_home(root, pages, **checks):
    """A batch's home as exam 8's stages leave it, every page passing unless `checks` says otherwise."""
    home = os.path.join(root, 'home')
    write(os.path.join(home, 'frozen-pages-real.json'), {'rule': 'r', 'sample': pages})
    write(os.path.join(home, 'selection-raw.json'), {'sample': pages + checks.get('gated_out', []), 'rejected': checks.get('rejected', [])})
    write(os.path.join(home, 'dropped.json'), checks.get('dropped', []))
    write(os.path.join(home, 'check.json'), {'kept': [p['live'] for p in pages]})
    write(os.path.join(home, 'logins.json'), {p['address']: checks.get('logins', {}).get(p['live'], False) for p in pages})
    write(os.path.join(home, 'check-live.json'), {p['live']: {'reasons': checks.get('live', {}).get(p['live'], [])} for p in pages})
    write(os.path.join(home, 'check-copy.json'), {p['address']: {'reasons': checks.get('copy', {}).get(p['live'], [])} for p in pages})
    for i, p in enumerate(pages):
        folder = os.path.join(home, 'snapshots', f'page-{i:03}')
        write(os.path.join(folder, 'index.json'), {'address': p['live'], 'entries': {f"GET {p['live']}": {'status': 200, 'contentType': 'text/html', 'file': 'doc'}}})
        with open(os.path.join(folder, 'doc'), 'w', encoding='utf-8') as f: f.write(checks.get('documents', {}).get(p['live'], '<title>t</title>'))
        write(os.path.join(home, 'hars', f'page-{i:03}.har'), {'of': p['live']})
    return home


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): status = wide_set.main(list(argv))
    return status, out.getvalue()


class Split(unittest.TestCase):
    PAGES = [page(n) for n in range(23)]

    def test_every_fifth_page_by_the_hash_of_the_seed_and_the_address_is_sealed(self):
        ordered = sorted(self.PAGES, key=lambda p: hashlib.sha256(f"wide-set-1:{p['live']}".encode()).hexdigest())
        learning, sealed = wide_set.split(self.PAGES)
        self.assertEqual(sealed, [ordered[4], ordered[9], ordered[14], ordered[19]])
        self.assertEqual(learning, [p for p in ordered if p not in sealed])

    def test_the_split_is_the_same_in_whatever_order_the_pages_come(self):
        shuffled = list(self.PAGES)
        random.Random(1).shuffle(shuffled)
        self.assertEqual(wide_set.split(shuffled), wide_set.split(self.PAGES))

    def test_the_command_seals_a_fifth_and_names_no_sealed_page_outside_its_folder(self):
        with tempfile.TemporaryDirectory() as root:
            home, results, sealed_dir = a_home(root, self.PAGES), os.path.join(root, 'results'), os.path.join(root, 'sealed')
            _, said = run('split', 'a', home, results, sealed_dir)
            sealed = read(os.path.join(sealed_dir, 'list.json'))['sample']
            learning = read(os.path.join(home, 'frozen-pages-real.json'))['sample']
            self.assertEqual((len(learning), len(sealed)), (19, 4))
            self.assertFalse({p['live'] for p in learning} & {p['live'] for p in sealed})
            committed = ''.join(json.dumps(read(os.path.join(results, n))) for n in sorted(os.listdir(results)))
            for p in [*sealed, *learning]:      # a learning address committed beside the candidates would show which pages are sealed
                for named in (p['live'], p['address']): self.assertNotIn(named, committed + said)
            self.assertEqual(os.listdir(results), ['split-a.json'])
            self.assertEqual([p['url'] for p in read(os.path.join(home, 'learn-a.json'))['sample']], [p['live'] for p in learning])
            with open(os.path.join(home, 'learn-a.json'), 'rb') as f: self.assertEqual(read(os.path.join(results, 'split-a.json'))['learningListSha256'], hashlib.sha256(f.read()).hexdigest())
            counted = read(os.path.join(results, 'split-a.json'))
            with open(os.path.join(sealed_dir, 'list.json'), 'rb') as f: self.assertEqual(counted['sealedListSha256'], hashlib.sha256(f.read()).hexdigest())
            self.assertEqual((counted['learning']['category'], counted['sealed']['builder']), ({'gov': 19}, {'none recognised': 4}))
            self.assertEqual(os.stat(sealed_dir).st_mode & 0o777, 0o700)
            for p in sealed:      # the snapshot and HAR copied are the sealed page's own
                name = f'page-{self.PAGES.index(p):03}'
                self.assertEqual(read(os.path.join(sealed_dir, 'snapshots', name, 'index.json'))['address'], p['live'])
                self.assertEqual(read(os.path.join(sealed_dir, 'hars', f'{name}.har'))['of'], p['live'])
            self.assertEqual(len(os.listdir(os.path.join(sealed_dir, 'hars'))), 4)

    def test_a_second_split_of_a_batch_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            args = ('split', 'a', a_home(root, self.PAGES), os.path.join(root, 'results'), os.path.join(root, 'sealed'))
            run(*args)
            before = read(os.path.join(root, 'results', 'split-a.json'))
            with self.assertRaises(SystemExit): run(*args)
            self.assertEqual(read(os.path.join(root, 'results', 'split-a.json')), before)

    def test_a_seal_that_fails_names_no_page_leaves_no_folder_and_can_be_run_again(self):
        with tempfile.TemporaryDirectory() as root:
            home, sealed_dir = a_home(root, self.PAGES), os.path.join(root, 'sealed')
            args = ('split', 'a', home, os.path.join(root, 'results'), sealed_dir)
            last = wide_set.split(self.PAGES)[1][-1]
            har = os.path.join(home, 'hars', f'page-{self.PAGES.index(last):03}.har')
            os.rename(har, har + '.away')
            with self.assertRaises(SystemExit) as failed: run(*args)
            self.assertEqual(str(failed.exception), 'wide_set.py: sealing failed (FileNotFoundError): nothing was written')
            self.assertTrue(failed.exception.__suppress_context__)
            self.assertEqual(sorted(os.listdir(root)), ['home'])
            os.rename(har + '.away', har)
            run(*args)
            self.assertTrue(os.path.exists(os.path.join(sealed_dir, 'list.json')))

    def test_the_most_in_all_counts_earlier_batches(self):
        with tempfile.TemporaryDirectory() as root:
            results = os.path.join(root, 'results')
            write(os.path.join(results, 'split-a.json'), {'learning': {'pages': 390, 'builder': {}}, 'sealed': {'pages': 97}})
            run('split', 'b', a_home(root, self.PAGES), results, os.path.join(root, 'sealed'))
            counted = read(os.path.join(results, 'split-b.json'))
            self.assertEqual(counted['learning']['pages'] + counted['sealed']['pages'], 13)
            self.assertEqual(counted['refused'], {'passed, after the most the set takes': 10})

    def test_the_builders_of_earlier_batches_come_from_their_learning_counts(self):
        with tempfile.TemporaryDirectory() as root:
            write(os.path.join(root, 'split-a.json'), {'learning': {'pages': 3, 'builder': {'Drupal': 2, 'Wix': 1}}, 'sealed': {'pages': 1}})
            write(os.path.join(root, 'split-b.json'), {'learning': {'pages': 9, 'builder': {'Ghost': 9}}, 'sealed': {'pages': 2}})
            self.assertEqual(wide_set.earlier_batches(root, 'b'), (4, ['Drupal', 'Drupal', 'Wix']))

    def test_the_rarest_builders_are_kept_first_then_the_listed_order(self):
        pages = [page(n) for n in range(5)]
        builders = dict(zip((p['live'] for p in pages), ('WordPress', 'WordPress', 'Drupal', 'WordPress', 'Wix')))
        self.assertEqual(wide_set.rarest_first(pages, builders, [], 3), [pages[0], pages[2], pages[4]])
        self.assertEqual(wide_set.rarest_first(pages, builders, ['Drupal'] * 5, 2), [pages[0], pages[4]])
        self.assertEqual(wide_set.rarest_first(pages, builders, [], -1), [])


class Passing(unittest.TestCase):
    def test_each_check_refuses_and_is_counted_without_an_address(self):
        pages = [page(n) for n in range(6)]
        with tempfile.TemporaryDirectory() as root:
            home = a_home(root, pages, logins={pages[0]['live']: True}, live={pages[1]['live']: ['a consent wall: a layer']}, copy={pages[2]['live']: ['a bot check: the title is "x"']},
                          gated_out=[page(90)], dropped=[{'why': 'not resolved from two boxes'}],
                          rejected=[{'why': 'fewer than 10 tab stops or no text field'}, {'why': f"redirects to {pages[0]['live']}: another host"}])
            write(os.path.join(home, 'check.json'), {'kept': [p['live'] for p in pages if p != pages[3]]})
            kept, refused = wide_set.passing(home)
        self.assertEqual(kept, [pages[4], pages[5]])
        self.assertEqual(refused, {'DOM test: too few tab stops or no text field': 1, 'bot check': 1, 'consent wall': 1, 'frozen gate': 2, 'login wall': 1, 'not resolved': 1, 'redirected away': 1})

    def test_a_page_that_did_not_load_for_the_password_check_is_refused_after_the_page_checks_own_reason(self):
        """A11-1237."""
        pages = [page(n) for n in range(3)]
        with tempfile.TemporaryDirectory() as root:
            home = a_home(root, pages, logins={pages[0]['live']: None, pages[1]['live']: None}, copy={pages[1]['live']: ['a bot check: the title is "x"']})
            kept, refused = wide_set.passing(home)
        self.assertEqual(kept, [pages[2]])
        self.assertEqual(refused, {'bot check': 1, 'password field not checked': 1})

    def test_a_page_with_no_check_is_an_error(self):
        with tempfile.TemporaryDirectory() as root:
            home = a_home(root, [page(1)])
            write(os.path.join(home, 'check-copy.json'), {})
            with self.assertRaises(ValueError): wide_set.passing(home)


class Builders(unittest.TestCase):
    def test_by_generator_tag_then_by_assets_and_only_from_the_list(self):
        self.assertEqual(wide_set.builder_of('<meta content="WordPress 6.5" name="generator">', []), 'WordPress')
        self.assertEqual(wide_set.builder_of("<meta name='Generator' content='Drupal 10 (https://drupal.org)'>", ['https://x.example/wp-content/a.js']), 'Drupal')
        self.assertEqual(wide_set.builder_of('<p>WordPress</p>', ['https://cdn.shopify.com/s/a.js']), 'Shopify')
        self.assertEqual(wide_set.builder_of('<meta name="generator" content="Town Hall of X CMS">', []), 'other generator')
        self.assertEqual(wide_set.builder_of('<title>t</title>', ['https://x.example/a.js']), 'none recognised')


class Starts(unittest.TestCase):
    BROWSER = [{'event': 'browserStateCleared'}, {'event': 'browserLaunched'}]

    def record(self, *marks): return {'capture': {'diagnostics': list(marks)}}

    def test_each_case(self):
        fresh = {'event': 'nvdaStart', 'ok': True, 'reused': False}
        self.assertEqual(wide_set.started(self.record(*self.BROWSER, fresh)), 'new')
        self.assertEqual(wide_set.started(self.record(*self.BROWSER, {'event': 'nvdaStart', 'reused': True})), 'not new')
        self.assertEqual(wide_set.started(self.record(*self.BROWSER, {'event': 'nvdaStart', 'adopted': True})), 'not new')
        self.assertEqual(wide_set.started(self.record(*self.BROWSER, {'event': 'nvdaStart', 'reused': True}, fresh)), 'not new')      # the first mark decides
        self.assertEqual(wide_set.started(self.record(*self.BROWSER)), 'not recorded')
        self.assertEqual(wide_set.started(self.record(self.BROWSER[1], fresh)), 'not recorded')
        self.assertEqual(wide_set.started(self.record(self.BROWSER[0], fresh)), 'not recorded')
        self.assertEqual(wide_set.started({}), 'not recorded')

    def test_the_command_fails_unless_every_capture_is_new(self):
        with tempfile.TemporaryDirectory() as root:
            write(os.path.join(root, 'a.json'), self.record(*self.BROWSER, {'event': 'nvdaStart', 'reused': False}))
            self.assertEqual(run('starts', root), (0, '1 captures: 1 new, 0 not new, 0 not recorded\n'))
            write(os.path.join(root, 'b.json'), self.record())
            self.assertEqual(run('starts', root)[0], 1)

    def test_no_record_is_not_all_new(self):
        with tempfile.TemporaryDirectory() as root: self.assertEqual(run('starts', root)[0], 1)


class Parts(unittest.TestCase):
    PAGES = [page(n, c) for n, c in enumerate(['gov'] * 4 + ['news'] * 3)]

    def test_categories_in_turn_with_a_first_part_of_its_own_size(self):
        found = wide_set.parts(self.PAGES, 4, first=2)
        self.assertEqual([[p['category'] for p in part] for part in found], [['gov', 'news'], ['gov', 'news', 'gov', 'news'], ['gov']])
        self.assertEqual(sorted(p['live'] for part in found for p in part), sorted(p['live'] for p in self.PAGES))

    def test_no_part_is_written_for_a_file_that_holds_a_sealed_page(self):
        with tempfile.TemporaryDirectory() as root:
            pages, sealed, out = os.path.join(root, 'pages.json'), os.path.join(root, 'sealed'), os.path.join(root, 'out')
            write(pages, {'sample': self.PAGES})
            write(os.path.join(sealed, 'list.json'), {'sample': [self.PAGES[0]]})
            with self.assertRaises(SystemExit): run('parts', pages, sealed, out, '--size', '3')
            self.assertFalse(os.path.exists(out))
            write(os.path.join(sealed, 'list.json'), {'sample': [page(99)]})
            run('parts', pages, sealed, out, '--size', '3')
            self.assertEqual(sorted(os.listdir(out)), ['part-1.json', 'part-2.json', 'part-3.json'])


class Committed(unittest.TestCase):
    def test_the_results_folder_holds_no_records_reading_or_sealed_list(self):
        names = [n for _, _, files in os.walk(RESULTS) for n in files]
        for name in names: self.assertNotRegex(name, r'fleet-records\.tar|^misses\.json$|^causes\.txt$|^list\.json$|^learn-|sealed')

    def test_a_split_file_names_no_address(self):
        for name in os.listdir(RESULTS):
            if name.startswith('split-'):
                with open(os.path.join(RESULTS, name), encoding='utf-8') as f: self.assertNotIn('http', f.read(), name)


class Registered(unittest.TestCase):
    CODE = "import production_exam as pe, inspect; print(pe.MOST, pe.FEWEST_FROZEN, inspect.signature(pe.take_first_passing).parameters['interleave'].default, pe.WINDOW, pe.ROUND_NAME in pe.UNQUOTED)"

    def test_the_wide_set_is_registered(self):
        self.assertEqual(five.in_exam('wide-set-1', self.CODE), '500 450 True (1920, 1009) True')

    def test_the_earlier_exams_keep_their_values(self):
        for name, expected in (('production-exam', '30 26 False (1008, 729) False'), ('production-exam-7', '56 44 True (1920, 1009) False'), ('production-exam-8', '60 48 True (1920, 1009) True')):
            with self.subTest(name): self.assertEqual(five.in_exam(name, self.CODE), expected)

    def test_the_wide_set_is_read_at_its_records_viewport(self):
        with open(os.path.join(HERE, 'production_exam.sh'), encoding='utf-8') as f: script = f.read()
        function = script[script.index('from_exam_3() {'):]
        function = function[:function.index('\n}') + 2]
        for name, expected in (('wide-set-1', 0), ('production-exam-8', 0), ('production-exam-2', 1), ('wide', 1)):
            with self.subTest(name): self.assertEqual(subprocess.run(['sh', '-c', f'{function}\nfrom_exam_3'], env={**os.environ, 'EXAM': name}).returncode, expected)


if __name__ == '__main__': unittest.main()
