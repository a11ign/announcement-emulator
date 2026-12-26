"""A11-845: a page's `aria-live="off"` reaches the tree as `liveStatus: 'off'`. NVDA reads it: a part of a label that is off is not the label's text, so the name of the control it names is always reported (`PN.has_accessible_text`, emu/standin.py).

Chromium's DevTools tree gives `live` for an active live region only, so an `off` element has no `live` property: the answers below are in that shape, and `off` is read from the page's attribute."""
import sys, unittest

from test_replay import ROOT

sys.path.insert(0, str(ROOT / 'emu'))
import axtree, node_facts
import standin

ROLES = {name: number for number, name in node_facts.ROLES.items()}


def element(parent, role, tag, attrs=None, name='', **properties):
    return {'parent': parent, 'role': role, 'tag': tag, 'attrs': attrs or {}, 'name': name, 'properties': properties}


def convert(*elements, boxes=None, viewport=None):
    """The nodes of a page of `elements`, numbered from 1 below the document (0): the raw answers in the shape the DevTools protocol gives them. `boxes` is the box of each element that is laid out, by its number."""
    strings = []

    def s(text):
        if text not in strings: strings.append(text)
        return strings.index(text)

    rows = [element(-1, 'rootWebArea', '#document'), *elements]
    ax = [{'nodeId': str(i), 'ignored': False, 'chromeRole': {'value': ROLES[row['role']]}, 'backendDOMNodeId': i,
           'name': {'value': row['name'], 'sources': [{'type': 'relatedElement', 'value': {'value': row['name']}}]},
           'properties': [{'name': k, 'value': {'relatedNodes' if k == 'labelledby' else 'value': v}} for k, v in row['properties'].items()],
           'childIds': [str(j) for j, child in enumerate(rows) if child['parent'] == i],
           **({'parentId': str(row['parent'])} if i else {})} for i, row in enumerate(rows)]
    nodes = {'parentIndex': [row['parent'] for row in rows], 'nodeName': [s(row['tag']) for row in rows], 'nodeType': [{'#document': 9, '#text': 3}.get(row['tag'], 1) for row in rows],
             'backendNodeId': list(range(len(rows))), 'attributes': [[s(x) for pair in row['attrs'].items() for x in pair] for row in rows]}
    boxes = boxes or {}
    layout = {'nodeIndex': list(boxes), 'styles': [[] for _ in boxes], 'bounds': list(boxes.values()), 'text': [-1 for _ in boxes]}
    dom = {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': layout}]}
    return axtree.Converter().convert({'ax': ax, 'dom': dom, 'viewport': viewport or {}, 'page': {'url': 'http://x/', 'title': '', 'readyState': 'complete', 'lang': 'en'}})['nodes']


def labelled(attrs, role='genericContainer'):
    """`<label for=x><span ...>City</span></label><input id=x>`: the label (node 1), the span (2), its text (3) and the field the label names (4)."""
    return convert(element(0, 'labelText', 'label', {'for': 'x'}), element(1, role, 'span', attrs), element(2, 'staticText', '#text', name='City'),
                   element(0, 'textField', 'input', {'id': 'x'}, name='City', focusable=True, labelledby=[{'backendDOMNodeId': 1}]))


def span(attrs, role='genericContainer'):
    return labelled(attrs, role)[2]


def always_reports_name(nodes):
    """Whether NVDA is told to always report the name of the page's text field."""
    field = next(node['ix'] for node in nodes if node['role'] == 'textField')
    builder = standin.Builder(standin.build_platform_tree(nodes)); builder.build()
    return builder.buf.by_id[(builder.doc_handle, field)].attrs.get('alwaysReportName') == 'true'


class OffFromTheAttribute(unittest.TestCase):
    def test_a_label_whose_words_are_off_has_no_text_so_the_controls_name_is_reported(self):
        nodes = labelled({'aria-live': 'off'})
        self.assertEqual(nodes[2]['liveStatus'], 'off')
        self.assertTrue(always_reports_name(nodes))

    def test_a_label_without_it_names_its_control(self):
        nodes = labelled({})
        self.assertNotIn('liveStatus', nodes[2])
        self.assertFalse(always_reports_name(nodes))

    def test_case_and_outer_space_do_not_matter(self):
        self.assertEqual(span({'aria-live': ' OFF '})['liveStatus'], 'off')

    def test_a_role_alone_gives_no_off(self):
        self.assertNotIn('liveStatus', span({}, role='timer'))

    def test_an_unknown_value_is_left_alone(self):
        self.assertNotIn('liveStatus', span({'aria-live': 'loud'}))

    def test_an_active_region_is_as_the_protocol_says(self):
        for live in ('polite', 'assertive'):
            node = convert(element(0, 'genericContainer', 'div', {'aria-live': live}, live=live))[1]
            self.assertEqual((node['liveStatus'], node['containerLiveStatus']), (live, live))


class OffIsNoLiveRegion(unittest.TestCase):
    def test_off_alone_has_no_container(self):
        self.assertNotIn('containerLiveStatus', span({'aria-live': 'off'}))

    def test_off_inside_a_polite_region_keeps_that_regions_fields(self):
        nodes = convert(element(0, 'genericContainer', 'div', {'aria-live': 'polite'}, live='polite', atomic=True, relevant='additions'),
                        element(1, 'genericContainer', 'span', {'aria-live': 'off'}), element(2, 'genericContainer', 'b'))
        for node in nodes[2:]:
            self.assertEqual({k: v for k, v in node.items() if k.startswith('containerLive')},
                             {'containerLiveStatus': 'polite', 'containerLiveAtomic': True, 'containerLiveBusy': False, 'containerLiveRelevant': 'additions'})


if __name__ == '__main__': unittest.main()
