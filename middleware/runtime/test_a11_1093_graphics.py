"""A11-1093: a graphic with no name in a named link is left out however and whenever it got there, unless it has a description (gecko_ia2.cpp:1043-1046, 1262, 1310-1326).

The pages of `sample-suite/pages/a11-1093/graphics/` cross where the image sits, what the link is named by and when the image or its box arrived, and tell the image, its link or a group round it something after
the load. `fixtures/a11-1093/graphics/nvda.json` is what the fleet's NVDA 2026.3.2 said of them (jobs fj-20261228T163837Z-12d188, fj-20261228T165513Z-16817c and fj-20261228T171853Z-1c69a9, two boxes, both passes
alike), and `<page>.json.gz` is one DevTools read of each page in Chromium 160 (`read.py`), taken once everything had arrived."""
import gzip, json, os, subprocess, sys, unittest

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'emu'))      # appended: a name there must not shadow one here

import axtree
import standin               # noqa: E402
from test_a11_1083_graphics import LISTS, SAY
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, 'fixtures', 'a11-1093', 'graphics')
PAGES = ('first', 'late-image', 'late-box', 'late-element', 'focus', 'rule', 'told')
def tree(name):
    with gzip.open(os.path.join(FIXTURES, f'{name}.json.gz'), 'rt') as f: return dict(axtree.Converter().convert(json.load(f)), t=0, sel=None, page=1)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class GraphicsInALink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SAY, HERE], input=json.dumps([tree(name) for name in PAGES]), cwd=HERE, capture_output=True, text=True, timeout=600,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        cls.said = dict(zip(PAGES, json.loads(out.stdout.splitlines()[-1])))
        with open(os.path.join(FIXTURES, 'nvda.json'), encoding='utf-8') as f: cls.nvda = json.load(f)

    def test_each_list_is_nvdas(self):
        for page in PAGES:
            for kind in LISTS:
                with self.subTest(page=page, kind=kind): self.assertEqual(self.said[page][kind], self.nvda[page][kind])

    def test_each_tab_stop_is_nvdas(self):
        """`off screen` is set aside: each stop here is told over the tree as first read, which a browser would have scrolled."""
        for page in PAGES:
            with self.subTest(page): self.assertEqual([words.replace(', off screen', '') for words in self.said[page]['focusOrder']], self.nvda[page]['focusOrder'])

    def test_a_link_named_by_its_words_has_no_graphic_unless_the_image_has_a_description(self):
        """The rule, of the boxes' own words: of the cases with words (x0, x1), only the image told a description is said."""
        said = {entry for page in PAGES for entry in self.nvda[page]['graphics']}
        described = sorted(entry for entry in said if any(f'x {naming}' in entry for naming in (0, 1)))
        self.assertEqual(described, ['To get missing image descriptions, open the context menu., Unlabelled graphic, link, title e 0x 0',
                                     'To get missing image descriptions, open the context menu., Unlabelled graphic, told t 0x 0, link, title t 0x 0',
                                     'Unlabelled graphic, told t 0x 1, link', 'graphic, told t 1x 0, link, title t 1x 0', 'graphic, told t 1x 1, link'])


class Busy(unittest.TestCase):
    """`aria-busy` is the busy state, but not on a document that has content (ax_platform_node_win.cc `MSAAState`): the boxes say `busy` of the image so told on `told.html`."""

    def busy(self, role, *kids):
        flat = [{'ix': 0, 'depth': 0, 'role': role, 'state': {}, 'liveBusy': True}] + [{'ix': 1, 'depth': 1, 'role': kid, 'state': {}} for kid in kids]
        return bool(standin.build_platform_tree(flat).msaa_state() & standin.CONST['STATE_SYSTEM_BUSY'])

    def test_an_element_is_busy(self):
        self.assertTrue(self.busy('image'))
        self.assertTrue(self.busy('genericContainer', 'staticText'))

    def test_a_document_is_busy_only_while_it_is_empty(self):
        self.assertTrue(self.busy('rootWebArea'))
        self.assertFalse(self.busy('rootWebArea', 'staticText'))

    def test_an_element_not_marked_is_not(self):
        flat = [{'ix': 0, 'depth': 0, 'role': 'image', 'state': {}}]
        self.assertFalse(standin.build_platform_tree(flat).msaa_state() & standin.CONST['STATE_SYSTEM_BUSY'])


if __name__ == '__main__': unittest.main()
