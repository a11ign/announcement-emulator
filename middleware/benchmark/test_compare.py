"""A11-1202: `compare.py` over this checkout and copies of it that are slower on purpose. It needs the bundle's Python and NVDA's source (`EMU_DOWNLOADS`), and takes minutes."""
import contextlib, io, json, os, pathlib, shutil, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import compare, judge, sides      # noqa: E402

LAYOUT = os.environ.get('EMU_DOWNLOADS') or ''


def copy_with(folder, file, old, new):
    """This checkout's counted code copied into `folder`, with one place of one file changed."""
    for name in sides.compare_replays.COUNTED: shutil.copytree(os.path.join(sides.REPO, name), os.path.join(folder, name), ignore=shutil.ignore_patterns('__pycache__'))
    path = pathlib.Path(folder, file)
    text = path.read_text(encoding='utf-8')
    if text.count(old) != 1: raise AssertionError(f'{file} no longer has the one place this test slows')
    path.write_text(text.replace(old, new), encoding='utf-8')


def run(*argv):
    """(the exit status, `result.json`, `result.md`) of one command."""
    with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
        status = compare.main([*argv, '--layout', LAYOUT, '--out', out])
        return status, json.loads(pathlib.Path(out, 'result.json').read_text()), pathlib.Path(out, 'result.md').read_text()


@unittest.skipUnless(os.path.exists(os.path.join(LAYOUT, 'python', 'bin', 'python3')), 'EMU_DOWNLOADS names no layout with the bundle\'s Python')
class OneCommand(unittest.TestCase):
    TIMED = ('--case', 'form-100', '--pairs', '3')

    def test_a_revision_against_itself_is_not_slower_and_both_files_hold_the_figures(self):
        status, result, markdown = run(sides.REPO, *self.TIMED)
        self.assertNotIn(judge.SLOWER, {each['verdict'] for each in result['figures']}, markdown)
        self.assertIn(status, (judge.NOTHING_SLOWER, judge.UNDECIDED), markdown)
        self.assertEqual((result['sameAsBase'], result['differences']), ('yes', []))
        figures = {each['figure']: each for each in result['figures']}
        for name in ('form-100 replay event to prediction, median, warm', 'form-100 replay event to prediction, p95, warm', 'peak memory of the process tree'):
            self.assertEqual({'median', 'p95', 'count', 'samples'} - set(figures[name]['base']), set())
            self.assertEqual(len(figures[name]['interval']), 2)
        self.assertGreater(figures['peak memory of the process tree']['base']['median'], 10 * 1024 ** 2)
        for heading in ('base median', 'base p95', '95% interval', 'samples (base, candidate)', 'peak memory'): self.assertIn(heading, markdown)

    def test_a_slowed_revision_is_reported_as_slower(self):
        with tempfile.TemporaryDirectory() as slowed:
            # a loop that makes no call: the counts do not see it, and the times must
            copy_with(slowed, 'middleware/runtime/predictor/trees.py', "    pos = {n['ix']: n for n in snap['nodes']}\n", "    for _ in range(3_000_000): pass\n    pos = {n['ix']: n for n in snap['nodes']}\n")
            status, result, markdown = run(sides.REPO, slowed, *self.TIMED)
        self.assertEqual(status, judge.SOMETHING_SLOWER, markdown)
        self.assertTrue(all(row['passed'] for row in result['limits']), markdown)
        self.assertIn(judge.SLOWER, {each['verdict'] for each in result['figures'] if 'replay' in each['figure']}, markdown)

    def test_a_stage_that_grows_with_the_square_of_its_page_passes_the_growth_limit(self):
        with tempfile.TemporaryDirectory() as quadratic:
            copy_with(quadratic, 'middleware/runtime/axtree.py', "        flagged = [i for i, nd in enumerate(nodes)", "        for upto in range(len(nodes)): max((0 for _ in range(upto)), default=0)\n        flagged = [i for i, nd in enumerate(nodes)")
            status, result, markdown = run(sides.REPO, quadratic, '--counts-only')
        self.assertEqual(status, judge.SOMETHING_SLOWER, markdown)
        grown = {(row['case'], row['stage'], row['metric']): row for row in result['limits'] if row['kind'] == 'growth'}
        self.assertFalse(grown['mixed-2000', 'conversion', 'calls']['passed'], markdown)
        self.assertTrue(grown['mixed-2000', 'transport', 'calls']['passed'], markdown)


if __name__ == '__main__': unittest.main()
