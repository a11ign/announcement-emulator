"""A11-1040: two rules exam 8 showed wrong. Native radio buttons with no `name` are one group, as Chromium groups them (19133), and the buffer of a dialog has no address, so NVDA calls no link in it "same page" (19110).

The nodes and snapshots are made up for this. A snapshot is shaped as Chromium 160.0.8195.19 gives it: no node for a shadow root, what is in a shadow tree hangs on its host, and each node of the tree carries
`shadowRootType`."""
import json, os, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import axtree, page_dom, node_facts, focus_tree
from test_a11_935_focused_dialog import window
from test_empty_load_sweep import notice
from test_modal_at_load import deepened, read_for_a_sweep
from test_replay import DOWNLOADS, HAVE, PYTHON

PAGE = 'http://shop.example/page'


def radio(**attrs): return ('input', {'type': 'radio', **attrs})


def item(*kids): return ('li', {}, *kids)


def shadow(*kids): return ('#shadow', {}, *kids)


def slotted(*kids): return ('#light', {}, *kids)      # of the host's own tree, shown in a slot of its shadow tree


def converted(*tree):
    """The radio buttons of a page, read from a DOMSnapshot and the accessibility nodes of its elements: each `(tag, attributes, *children)`, `shadow(...)` among the children for what the element's shadow tree holds and `slotted(...)` for what a slot of it shows."""
    strings = []
    def s(text):
        if text not in strings: strings.append(text)
        return strings.index(text)
    def role(name): return {'value': next(number for number, chrome in node_facts.ROLES.items() if chrome == name)}
    elements = {'backendNodeId': [1], 'parentIndex': [-1], 'nodeName': [s('#document')], 'nodeType': [9], 'attributes': [[]], 'shadowRootType': {'index': [], 'value': []}}
    ax = [{'nodeId': '1', 'chromeRole': role('rootWebArea'), 'name': {'value': 'Shop'}, 'childIds': [], 'backendDOMNodeId': 1}]

    def add(element, above, shadowed):
        tag, attrs, *kids = element
        if tag in ('#shadow', '#light'):
            for kid in kids: add(kid, above, tag == '#shadow')
            return
        number = len(elements['backendNodeId']); backend = number + 1
        for column, value in (('backendNodeId', backend), ('parentIndex', above), ('nodeName', s(tag.upper())), ('nodeType', 1), ('attributes', [s(part) if part else -1 for pair in attrs.items() for part in pair])): elements[column].append(value)      # -1: how a snapshot gives an empty value
        if shadowed: elements['shadowRootType']['index'].append(number); elements['shadowRootType']['value'].append(s('open'))
        kind = 'radioButton' if attrs.get('type', '').lower() == 'radio' or attrs.get('role') == 'radio' else 'listItem' if tag == 'li' else 'genericContainer'
        ax.append({'nodeId': str(backend), 'parentId': str(above + 1), 'chromeRole': role(kind), 'childIds': [], 'backendDOMNodeId': backend})
        ax[above]['childIds'].append(str(backend))
        for kid in kids: add(kid, number, shadowed)

    for element in tree: add(element, 0, False)
    dom = {'strings': strings, 'documents': [{'nodes': elements, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}, 'baseURL': s(PAGE)}]}
    raw = {'ax': ax, '_dom': page_dom.Dom(dom), 'page': {'url': PAGE, 'title': 'Shop', 'readyState': 'complete', 'lang': 'en'}, 'viewport': {}, 'frames': {}}
    return [n for n in axtree.Converter().convert(raw)['nodes'] if n['role'] == 'radioButton']


def places(*tree): return [(n.get('posInSet'), n.get('setSize')) for n in converted(*tree)]


class NamelessRadios(unittest.TestCase):
    def test_six_in_one_form_each_in_a_list_item_are_one_group(self):
        self.assertEqual(places(('form', {}, ('ul', {}, *[item(radio(value=str(k))) for k in range(6)]))), [(k, 6) for k in range(1, 7)])

    def test_two_forms_and_no_form_are_three_groups(self):
        self.assertEqual(places(('form', {}, radio(), radio()), ('form', {}, radio()), radio(), radio()), [(1, 2), (2, 2), (1, 1), (1, 2), (2, 2)])

    def test_nameless_and_named_radios_of_one_form_are_two_groups(self):
        self.assertEqual(places(('form', {}, radio(), radio(name='q'), radio(), radio(name='q'))), [(1, 2), (1, 2), (2, 2), (2, 2)])

    def test_an_empty_name_is_no_name(self):
        self.assertEqual(places(radio(), radio(name='')), [(1, 2), (2, 2)])

    def test_the_type_is_compared_without_case(self):
        self.assertEqual(places(radio(), ('input', {'type': 'RADIO'})), [(1, 2), (2, 2)])

    def test_a_checkbox_with_the_radio_role_joins_no_group(self):
        self.assertEqual(places(radio(), ('input', {'type': 'checkbox', 'role': 'radio'}), radio()), [(1, 2), (None, None), (2, 2)])

    def test_an_element_that_is_no_input_joins_no_group(self):
        self.assertEqual(places(radio(), ('div', {'type': 'radio'}), radio()), [(1, 2), (None, None), (2, 2)])


    def test_an_empty_type_is_no_radio_and_stops_nothing(self):
        self.assertEqual(places(radio(), ('input', {'type': '', 'role': 'radio'}), radio()), [(1, 2), (None, None), (2, 2)])


class RadiosOfAFocusTree(unittest.TestCase):
    def test_nameless_radios_of_two_forms_under_the_focus_are_two_groups(self):
        """`focus_tree.Described` reads the elements of a menu that took the focus, not a DOMSnapshot."""
        def element(backend, tag, *children, **attrs): return {'backendNodeId': backend, 'nodeName': tag.upper(), 'nodeType': 1, 'attributes': [part for pair in attrs.items() for part in pair], 'children': list(children)}
        dom = focus_tree.Described(element(1, 'div', element(2, 'form', element(3, 'div', element(4, 'input', type='radio'))), element(5, 'form', element(6, 'input', type='radio')), element(7, 'input', type='radio')))
        self.assertEqual([dom.get(backend)['form'] for backend in (4, 6, 7)], [2, 5, None])


class RadiosInShadowTrees(unittest.TestCase):
    def test_nameless_radios_of_two_shadow_trees_are_two_groups(self):
        hosts = [('div', {}, shadow(('div', {}, radio()), ('div', {}, radio()))) for _ in range(2)]
        self.assertEqual(places(*hosts), [(1, 2), (2, 2), (1, 2), (2, 2)])

    def test_radios_of_one_name_in_two_shadow_trees_are_two_groups(self):
        self.assertEqual(places(*[('div', {}, shadow(radio(name='q'))) for _ in range(2)]), [(1, 1), (1, 1)])

    def test_a_shadow_tree_and_the_document_are_two_groups(self):
        self.assertEqual(places(radio(), ('div', {}, shadow(radio())), radio()), [(1, 2), (1, 1), (2, 2)])

    def test_a_radio_put_in_a_slot_is_of_the_document(self):
        """The snapshot hangs it on the `<slot>`, which is in the host's shadow tree; it is not marked itself."""
        self.assertEqual(places(radio(), ('div', {}, shadow(('slot', {}, slotted(radio()))))), [(1, 2), (2, 2)])


class TheBufferOfADialog(unittest.TestCase):
    def test_a_dialog_alone_has_no_address(self):
        self.assertEqual(read_for_a_sweep(deepened(notice(1)))[0]['url'], '')

    def test_nor_has_the_dialog_that_holds_the_focus(self):
        self.assertEqual(read_for_a_sweep(dict(window(1), rootedAt=106))[0]['url'], '')


SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda
nvda.boot_nvda()
import controlTypes
from utils.urlUtils import getLinkType
print(json.dumps([getLinkType(sys.argv[1] + '#', root) == controlTypes.State.INTERNAL_LINK for root in sys.argv[2:]]))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class NvdaOnTheRoots(unittest.TestCase):
    def test_a_link_to_the_document_is_same_page_in_its_buffer_and_not_in_a_dialog_s(self):
        document = read_for_a_sweep(deepened(dict(notice(1), nodes=[notice(1)['nodes'][0]])))[0]['url']
        dialog = read_for_a_sweep(deepened(notice(1)))[0]['url']
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, 'http://x/', document, dialog], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1]), [True, False])


if __name__ == '__main__': unittest.main()
