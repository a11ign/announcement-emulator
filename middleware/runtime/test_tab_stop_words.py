"""The words of a Tab stop that round two's records showed predicted otherwise than NVDA says them (A11-607, middleware/results/tab-stop-causes): a native <select> with "N of M", a placeholder said twice,
and a "same page" lost on every page a worker read after its first. The pages are written for the faults (sample-suite/pages/misses/tab-stop-words.html); the strings are NVDA's own, from the fleet's records.

The stand-in's rules run with nothing built. The replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import json, os, subprocess, sys, unittest

from test_replay import DOWNLOADS, HAVE, HERE, PYTHON, ROOT, replay

sys.path.insert(0, str(ROOT / 'emu'))
import standin

RECORDING = 'misses/devtools-tab-stop-words'


def nodes(*specs):
    """Platform nodes under one document, from (role, fields) pairs as the tree source gives them."""
    flat = [{'depth': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}}]
    flat += [{'depth': 1, 'ix': i, 'role': role, 'state': {}, **fields} for i, (role, fields) in enumerate(specs, 1)]
    return standin.build_platform_tree(flat).kids


class StandIn(unittest.TestCase):
    def test_a_select_and_a_pop_up_button_have_no_set_size_and_no_position(self):
        for role in ('comboBoxSelect', 'popUpButton'):
            node, = nodes((role, {'setSize': 4, 'posInSet': 2}))
            self.assertEqual(node.group_position(), (0, 0, 0))
            self.assertNotIn('setsize', node.ia2_attrs())
            self.assertNotIn('posinset', node.ia2_attrs())

    def test_an_option_of_the_list_and_a_radio_button_keep_their_set_size_and_position(self):
        for role in ('menuListOption', 'radioButton'):
            node, = nodes((role, {'setSize': 4, 'posInSet': 2}))
            self.assertEqual((node.ia2_attrs()['setsize'], node.ia2_attrs()['posinset']), ('4', '2'))

    def test_the_group_position_of_an_option_is_its_level_set_size_and_position(self):
        node, = nodes(('menuListOption', {'hierarchicalLevel': 3, 'setSize': 4, 'posInSet': 2}))
        self.assertEqual(node.group_position(), (3, 4, 2))

    def test_a_field_named_by_its_placeholder_has_no_placeholder_attribute(self):
        node, = nodes(('textField', {'name': 'Search Departments', 'nameFrom': 'placeholder', 'placeholder': 'Search Departments'}))
        self.assertNotIn('placeholder', node.ia2_attrs())

    def test_a_field_named_by_its_label_keeps_its_placeholder_attribute(self):
        node, = nodes(('textField', {'name': 'Enter your email address', 'nameFrom': 'relatedElement', 'placeholder': 'Enter your email address'}))
        self.assertEqual(node.ia2_attrs()['placeholder'], 'Enter your email address')


# Replays the recording and then says how many buffers NVDA's table holds: one stale one is what answers for a later page's object, and which of several answers is a set's order, so the strings alone could pass by luck.
BUFFERS = ("import sys; sys.path.insert(0, %r); import replay; replay.replay(%r, sweeps=False, report_focus=True); "
           "import treeInterceptorHandler; print(len(treeInterceptorHandler.runningTable))")


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Replay(unittest.TestCase):
    """The recording is of sample-suite/tests/misses/tab-stop-words.spec.ts: three pages, then the page of the faults, one worker."""
    @classmethod
    def setUpClass(cls):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        cls.state_speech = [r['text'] for r in records if r['kind'] == 'speech' and r['cause'] == 'state']
        cls.stops = [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['url'].endswith('tab-stop-words.html')]      # what measure.passive_channels compares

    def test_a_link_to_the_page_is_same_page_after_the_worker_has_read_other_pages(self):
        self.assertEqual(self.stops[0], 'Skip to content, link, focused, linked, same page')

    def test_an_earlier_pages_buffer_says_no_change_of_state(self):
        """Its address made a link of the page being read "same page" out of nothing, between two keys."""
        self.assertEqual(self.state_speech, [])

    def test_a_collapsed_select_says_no_position(self):
        self.assertEqual(self.stops[1:3], ['Show per page, combo box, 25, focused, collapsed', 'Product Type, combo box, - Any -, focused, collapsed'])

    def test_a_placeholder_that_is_the_name_is_said_once(self):
        self.assertEqual(self.stops[3], 'Search Departments, edit, focused, blank')

    def test_a_placeholder_under_a_label_is_still_said(self):
        self.assertEqual(self.stops[4], 'Enter your email address, edit, focused, Enter your email address, blank')

    def test_a_link_says_the_title_that_describes_it(self):
        self.assertEqual(self.stops[5], 'Contact Us, link, focused, linked, How to contact Project Gutenberg')

    def test_only_the_document_in_use_is_in_nvdas_table_of_buffers(self):
        probe = BUFFERS % (str(HERE), str(HERE / 'fixtures' / f'{RECORDING}.jsonl.gz'))
        out = subprocess.run([str(PYTHON), '-I', '-c', probe], capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)}, timeout=300)
        self.assertEqual(out.returncode, 0, out.stderr[-1500:])
        self.assertEqual(out.stdout.strip().splitlines()[-1], '1')


if __name__ == '__main__': unittest.main()
