"""A11-950: NVDA's objects have their children everywhere, and an ARIA tab panel or dialog is not a `Dialog` object.

NVDA keeps a child only where `winUser.isDescendantWindow` says yes. It describes a dialog by the text of its children, and takes that class away again where `xml-roles` has the word `tabpanel` or `dialog`
(`ia2Web.py` `findExtraOverlayClasses`). The two are one fix: with no children the wrong class found no text."""
import gzip, json, os, subprocess, sys, unittest

import axtree
from test_replay import HAVE, PYTHON, ROOT, DOWNLOADS

sys.path.insert(0, str(ROOT / 'emu'))
import standin

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = 'Flights leave at nine'


def box(role, **fields):
    """A focused `role` holding one paragraph, as the tree source writes it."""
    return [{'depth': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}, 'htmlTag': '#document'},
            {'depth': 1, 'ix': 1, 'role': role, 'state': {'focusable': True, 'focused': True}, 'name': 'Menu', **fields},
            {'depth': 2, 'ix': 2, 'role': 'paragraph', 'state': {}, 'htmlTag': 'p'},
            {'depth': 3, 'ix': 3, 'role': 'staticText', 'state': {}, 'name': TEXT, 'nameFrom': 'contents'}]


WRITTEN = {'description': 'Times are local', 'descriptionFrom': 'relatedElement'}
CASES = {'tabpanel': box('tabPanel', htmlTag='div', authorRole='tabpanel'),
         'div dialog': box('dialog', htmlTag='div', authorRole='dialog'),
         'native dialog': box('dialog', htmlTag='dialog'),
         'native dialog with the role': box('dialog', htmlTag='dialog', authorRole='dialog'),
         'alertdialog': box('alertDialog', htmlTag='div', authorRole='alertdialog'),
         'alert': box('alert', htmlTag='div'),
         'tabpanel, described': box('tabPanel', htmlTag='div', authorRole='tabpanel', **WRITTEN),
         'div dialog, described': box('dialog', htmlTag='div', authorRole='dialog', **WRITTEN),
         'native dialog, described': box('dialog', htmlTag='dialog', **WRITTEN),
         'alertdialog, described': box('alertDialog', htmlTag='div', authorRole='alertdialog', **WRITTEN)}

PROBE = """
import json, sys, types
sys.path[:0] = [%r, %r]
from predictor import nvda
nvda = nvda.boot_nvda()
import NVDAObjects.behaviors
seen = {}
for name, nodes in json.load(sys.stdin).items():
    session = types.SimpleNamespace(dump=lambda nodes=nodes: (nodes, 1), sel={'focusIx': -1}, close=lambda: None)
    obj = nvda.live.LiveDoc(session=session).obj(1)
    seen[name] = {'children': len(obj.children), 'dialog': isinstance(obj, NVDAObjects.behaviors.Dialog), 'description': obj.description or ''}
print(json.dumps(seen))
"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheObjectsNvdaMakes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', PROBE % (str(ROOT / 'emu'), HERE)], input=json.dumps(CASES), capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)}, timeout=300)
        if out.returncode: raise RuntimeError(out.stderr[-2000:])
        cls.seen = json.loads(out.stdout.strip().splitlines()[-1])

    def of(self, name): return self.seen[name]['dialog'], self.seen[name]['description']

    def test_an_object_has_the_child_its_node_has(self):
        self.assertEqual({name: seen['children'] for name, seen in self.seen.items()}, dict.fromkeys(CASES, 1))

    def test_an_aria_tab_panel_or_dialog_is_not_described_by_its_text(self):
        for name in ('tabpanel', 'div dialog', 'native dialog with the role'):
            self.assertEqual(self.of(name), (False, ''), name)

    def test_a_native_dialog_an_alert_dialog_and_an_alert_are_described_by_their_text(self):
        for name in ('native dialog', 'alertdialog', 'alert'):      # NVDA gives an alert the same class (ia2Web.py), and takes it from none of these
            self.assertEqual(self.of(name), (True, TEXT), name)

    def test_a_written_description_is_still_the_description(self):
        for name in ('tabpanel, described', 'div dialog, described', 'native dialog, described', 'alertdialog, described'):
            self.assertEqual(self.seen[name]['description'], 'Times are local', name)


def xml_roles(role, **fields):
    tree = standin.build_platform_tree(box(role, **fields))
    return tree.kids[0].ia2_attrs().get('xml-roles')


class TheXmlRolesOfATreeWithoutTheWrittenRole(unittest.TestCase):
    """A recording made before the tree source carried `authorRole` for these three roles."""

    def test_no_element_is_natively_a_tab_panel_or_an_alert_dialog(self):
        self.assertEqual((xml_roles('tabPanel', htmlTag='div'), xml_roles('alertDialog', htmlTag='div')), ('tabpanel', 'alertdialog'))

    def test_a_dialog_has_the_role_only_where_its_element_is_not_a_dialog(self):
        self.assertEqual((xml_roles('dialog', htmlTag='div'), xml_roles('dialog', htmlTag='dialog'), xml_roles('dialog')), ('dialog', None, None))

    def test_the_written_role_is_the_one_given(self):
        self.assertEqual(xml_roles('dialog', htmlTag='dialog', authorRole='dialog modal'), 'dialog modal')


class TheTreeSource(unittest.TestCase):
    ROLE_NUMBERS = {'tabPanel': 166, 'dialog': 35, 'alertDialog': 3}      # Chromium's own, as roles.json names them

    def converted(self, role, written):
        """The recorded `signup` page with its `<nav>` made a `role`, with the role attribute `written` (or none)."""
        with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
        next(n for n in raw['ax'] if n.get('role', {}).get('value') == 'navigation')['chromeRole']['value'] = self.ROLE_NUMBERS[role]
        if written:
            strings = raw['dom']['strings']; strings.extend(['role', written])
            nodes = raw['dom']['documents'][0]['nodes']
            nav = next(i for i, name in enumerate(nodes['nodeName']) if strings[name].lower() == 'nav')
            nodes['attributes'][nav] = [*nodes['attributes'][nav], len(strings) - 2, len(strings) - 1]
        return next(n for n in axtree.Converter().convert(raw)['nodes'] if n['role'] == role)

    def test_a_tab_panel_and_both_dialogs_carry_the_role_the_page_wrote(self):
        for role, written in (('tabPanel', 'tabpanel'), ('dialog', 'dialog'), ('alertDialog', 'alertdialog')):
            self.assertEqual(self.converted(role, written).get('authorRole'), written, role)

    def test_an_element_with_no_role_attribute_has_none(self):
        self.assertNotIn('authorRole', self.converted('dialog', None))


if __name__ == '__main__': unittest.main()
