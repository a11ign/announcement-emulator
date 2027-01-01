"""A11-1202: `compare.py` over this checkout and copies of it that are slower on purpose. It needs the bundle's Python and NVDA's source (`EMU_DOWNLOADS`), and takes minutes."""
import contextlib, io, json, os, pathlib, shutil, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import compare, judge, short, sides      # noqa: E402

LAYOUT = os.environ.get('EMU_DOWNLOADS') or ''


def copy_with(folder, file, added):
    """This checkout's counted code copied into `folder`, with `added` at the end of one file: by the names it wraps, and not by the lines of the product, which every fix changes."""
    for name in sides.compare_replays.COUNTED: shutil.copytree(os.path.join(sides.REPO, name), os.path.join(folder, name), ignore=shutil.ignore_patterns('__pycache__'))
    path = pathlib.Path(folder, file)
    path.write_text(path.read_text(encoding='utf-8') + added, encoding='utf-8')


# a loop that makes no call: the counts do not see it, and the times must
SLOWED = """

_unslowed = index_children


def index_children(snap):
    for _ in range(3_000_000): pass
    return _unslowed(snap)
"""
QUADRATIC = """

_linear = Converter.convert


def _quadratic(self, raw, retain=False):
    tree = _linear(self, raw, retain)
    for upto in range(len(tree['nodes'])): max((0 for _ in range(upto)), default=0)
    return tree


Converter.convert = _quadratic
"""


def run(*argv):
    """(the exit status, `result.json`, `result.md`) of one command."""
    # these runs are the test's own: a slowed copy's report is not the summary of the change under CI
    with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()), mock.patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': ''}):
        status = compare.main([*argv, '--layout', LAYOUT, '--out', out])
        return status, json.loads(pathlib.Path(out, 'result.json').read_text()), pathlib.Path(out, 'result.md').read_text()


@unittest.skipUnless(os.path.exists(os.path.join(LAYOUT, 'python', 'bin', 'python3')), 'EMU_DOWNLOADS names no layout with the bundle\'s Python')
class OneCommand(unittest.TestCase):
    TIMED = ('--long', '--case', 'form-100', '--pairs', '3', '--half', 'replay')

    def test_the_short_form_of_a_revision_against_itself_tells_no_change(self):
        with tempfile.TemporaryDirectory() as bases, mock.patch.object(short.kept_base, 'STORE', bases), mock.patch.object(short.kept_base, 'SELF_RUNS', os.path.join(bases, 'self')):
            status, result, markdown = run(sides.REPO, '--case', 'form-100')
        self.assertIn(status, (judge.NOTHING_SLOWER, judge.UNDECIDED), markdown)
        verdicts = {each['figure']: each['verdict'] for each in result['figures']}
        self.assertEqual((verdicts['form-100 processor time'], verdicts['form-100 peak memory']), (judge.NO_DIFFERENCE, judge.NO_DIFFERENCE), markdown)
        self.assertEqual((result['sameAsBase'], result['notMeasured']), ('yes', []), markdown)

    def test_the_short_form_of_a_slowed_revision_says_worse(self):
        with tempfile.TemporaryDirectory() as slowed, tempfile.TemporaryDirectory() as bases, mock.patch.object(short.kept_base, 'STORE', bases), mock.patch.object(short.kept_base, 'SELF_RUNS', os.path.join(bases, 'self')):
            copy_with(slowed, 'middleware/runtime/predictor/trees.py', SLOWED)
            status, result, markdown = run(sides.REPO, slowed, '--case', 'form-100')
        self.assertEqual(status, judge.SOMETHING_SLOWER, markdown)
        self.assertEqual({each['verdict'] for each in result['figures'] if each['figure'] == 'form-100 processor time'}, {judge.WORSE}, markdown)

    def test_a_revision_against_itself_is_not_slower_and_both_files_hold_the_figures(self):
        status, result, markdown = run(sides.REPO, *self.TIMED)
        self.assertNotIn(judge.SLOWER, {each['verdict'] for each in result['figures']}, markdown)
        self.assertIn(status, (judge.NOTHING_SLOWER, judge.UNDECIDED), markdown)
        self.assertEqual((result['sameAsBase'], result['differences']), ('yes', []))
        figures = {each['figure']: each for each in result['figures']}
        self.assertNotIn('form-100 replay event to prediction, p95, warm', figures)      # the form has 19 predictions, and a run's p95 is given from 20
        for name in ('form-100 replay event to prediction, median, warm', 'form-100 peak memory of the process tree'):
            self.assertEqual({'median', 'p95', 'count', 'samples'} - set(figures[name]['base']), set())
            self.assertEqual(len(figures[name]['interval']), 2)
        self.assertGreater(figures['form-100 peak memory of the process tree']['base']['median'], 10 * 1024 ** 2)
        for heading in ('base median', 'base p95', '95% interval', 'samples (base, candidate)', 'peak memory'): self.assertIn(heading, markdown)

    def test_a_slowed_revision_is_reported_as_slower(self):
        with tempfile.TemporaryDirectory() as slowed:
            copy_with(slowed, 'middleware/runtime/predictor/trees.py', SLOWED)
            status, result, markdown = run(sides.REPO, slowed, *self.TIMED)
        self.assertEqual(status, judge.SOMETHING_SLOWER, markdown)
        self.assertTrue(all(row['passed'] for row in result['limits']), markdown)
        self.assertIn(judge.SLOWER, {each['verdict'] for each in result['figures'] if 'replay' in each['figure']}, markdown)

    def test_a_stage_that_grows_with_the_square_of_its_page_passes_the_growth_limit(self):
        with tempfile.TemporaryDirectory() as quadratic:
            copy_with(quadratic, 'middleware/runtime/axtree.py', QUADRATIC)
            status, result, markdown = run(sides.REPO, quadratic, '--counts-only')
        self.assertEqual(status, judge.SOMETHING_SLOWER, markdown)
        grown = {(row['case'], row['stage'], row['metric']): row for row in result['limits'] if row['kind'] == 'growth'}
        self.assertFalse(grown['mixed-2000', 'conversion', 'calls']['passed'], markdown)
        self.assertTrue(grown['mixed-2000', 'transport', 'calls']['passed'], markdown)


if __name__ == '__main__': unittest.main()
