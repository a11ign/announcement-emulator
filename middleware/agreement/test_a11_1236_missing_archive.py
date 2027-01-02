"""A11-1236: a round with a records manifest and no archive is refused, where it read as a round with no records and its pages were read at no recorded size and under no step plan. A round with neither
(a pages file alone) still gives no records."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring                  # noqa: E402,F401
import capture_viewport as cv            # noqa: E402
import round2_records as records         # noqa: E402

PAGE = 'https://a.example/'
PASSED_ON = {'url': PAGE, 'address': PAGE}


def round_with(folder, name, manifest=False, archive=False):
    """A round of one page: its pages file, and of the fleet's records the manifest, or the manifest and the archive, as `records.pack` writes them."""
    round_dir = os.path.join(folder, name); os.makedirs(round_dir)
    with open(os.path.join(round_dir, records.PAGES), 'w') as f: json.dump({'sample': [PASSED_ON]}, f)
    if not manifest: return round_dir
    fleet = os.path.join(folder, name + '-records'); os.makedirs(os.path.join(fleet, records.PENDING))
    names = records.names_of(PAGE)
    for file in names:
        with open(os.path.join(fleet, file), 'w') as f: json.dump({'capture': {'environment': {'innerWidth': 1000, 'innerHeight': 676}}}, f)
    with open(os.path.join(fleet, records.PENDING, 'fj-20261217T000000Z-abc123.json'), 'w') as f:
        json.dump({'job': 'fj-20261217T000000Z-abc123', 'submittedAt': '2026-12-17T00:00:00Z', 'names': {PAGE: dict(zip('12', names))}}, f)
    records.pack(fleet, round_dir)
    if not archive: os.remove(os.path.join(round_dir, records.ARCHIVE))
    return round_dir


class ARoundAndItsArchive(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory(); self.addCleanup(held.cleanup)
        self.root = held.name

    def dev_loop(self, command, *rest):
        return subprocess.run([sys.executable, os.path.join(HERE, 'dev_loop.py'), command, *rest], capture_output=True, text=True)

    def test_a_pages_file_alone_gives_no_records(self):
        self.assertEqual(cv.records_in_round(round_with(self.root, 'bare'))(PASSED_ON), [])

    def test_a_manifest_with_no_archive_is_refused_by_name(self):
        round_dir = round_with(self.root, 'unpacked', manifest=True)
        with self.assertRaises(SystemExit) as refused: cv.records_in_round(round_dir)
        said = str(refused.exception.code)
        for named in (round_dir, records.ARCHIVE, records.MANIFEST): self.assertIn(named, said)

    def test_a_manifest_that_lists_records_alone_is_refused_too(self):
        round_dir = round_with(self.root, 'listed')      # the shape of results/banner-state and results/wide-set-1
        with open(os.path.join(round_dir, records.MANIFEST), 'w') as f: f.write(f'{records.sha256(b"{}")}  record-0001\n')
        with self.assertRaisesRegex(SystemExit, records.ARCHIVE): cv.records_in_round(round_dir)

    def test_a_manifest_with_its_archive_is_read(self):
        held = cv.records_in_round(round_with(self.root, 'whole', manifest=True, archive=True))(PASSED_ON)
        self.assertEqual(cv.viewport_of(held), {'width': 1000, 'height': 676})

    def test_both_commands_of_the_loop_that_read_the_round_end_with_one_line(self):
        round_dir = round_with(self.root, 'unpacked', manifest=True)
        pages = os.path.join(self.root, 'dev-pages.json'); out = os.path.join(self.root, 'out.json')
        with open(pages, 'w') as f: json.dump({'sample': [{**PASSED_ON, 'round': 'unpacked'}]}, f)
        for command in (('pages', out, round_dir), ('sweep-plans', pages, out, round_dir)):
            with self.subTest(command=command[0]):
                done = self.dev_loop(*command)
                self.assertEqual(done.returncode, 1, done.stderr)
                self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
                self.assertIn(round_dir, done.stderr)
                self.assertFalse(os.path.exists(out))


if __name__ == '__main__': unittest.main()
