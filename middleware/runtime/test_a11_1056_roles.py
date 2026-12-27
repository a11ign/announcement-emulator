"""A11-1056: the 29 roles `gen_roles.py` skipped (every line of Chromium's Role enum with `[MinVersion=N]`) were read as `unknown`, a pane. Among them a <section> with no name, which Chromium gives IA2_ROLE_SECTION
(ax_platform_node_win.cc ComputeIA2Role), <sub> and <sup> (IA2_ROLE_TEXT_FRAME), MathML and a menu's separator.

The pages are made up here, as `(role number, tag, name, *children)`, and shaped as the DevTools protocol gives them. The numbers are Chromium's own, written out, so that a roles.json without them fails."""
import sys, unittest

import axtree, node_facts
from test_replay import ROOT

sys.path.insert(0, str(ROOT / 'emu'))
import standin      # noqa: E402

C = standin.CONST

ROOT_WEB_AREA, STATIC_TEXT, PARAGRAPH, MAIN, LINK, LIST, LIST_ITEM, HEADING, MENU, MENU_ITEM = (
    next(n for n, name in node_facts.ROLES.items() if name == role) for role in ('rootWebArea', 'staticText', 'paragraph', 'main', 'link', 'list', 'listItem', 'heading', 'menu', 'menuItem'))
SUBSCRIPT, SUPERSCRIPT, MATH, FRACTION, NUMBER, SECTION, SEPARATOR = 185, 186, 187, 188, 192, 211, 213
BLOCK = {'#document', 'main', 'section', 'p', 'ul', 'li', 'h2', 'hr', 'div'}


def text(words): return (STATIC_TEXT, '#text', words)


def page(*kids):
    """The converter's tree of a page whose body holds `kids`."""
    strings, rows = [], []

    def s(word):
        if word not in strings: strings.append(word)
        return strings.index(word)

    def add(element, parent):
        number, tag, name, *children = element
        ix = len(rows); rows.append((parent, number, tag, name))
        for child in children: add(child, ix)

    add((ROOT_WEB_AREA, '#document', 'Page', *kids), -1)
    ax = [{'nodeId': str(i), 'ignored': False, 'chromeRole': {'value': number}, 'backendDOMNodeId': i, 'name': {'value': name}, 'childIds': [str(j) for j, row in enumerate(rows) if row[0] == i],
           **({'parentId': str(parent)} if i else {})} for i, (parent, number, _, name) in enumerate(rows)]
    nodes = {'parentIndex': [row[0] for row in rows], 'nodeName': [s(row[2]) for row in rows], 'nodeType': [{'#document': 9, '#text': 3}.get(row[2], 1) for row in rows],
             'nodeValue': [s(row[3]) if row[2] == '#text' else -1 for row in rows], 'backendNodeId': list(range(len(rows))), 'attributes': [[] for _ in rows]}
    layout = {'nodeIndex': list(range(len(rows))), 'styles': [[s('block' if row[2] in BLOCK else 'inline')] for row in rows], 'bounds': [[0, 20 * i, 100, 20] for i in range(len(rows))], 'text': [-1] * len(rows)}
    dom = {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': layout}]}
    return axtree.Converter().convert({'ax': ax, 'dom': dom, 'viewport': {}, 'page': {'url': 'http://a11-1056.test/', 'title': 'Page', 'readyState': 'complete', 'lang': 'en'}})


def walk(node):
    yield node
    for kid in node.kids: yield from walk(kid)


def platform(tree, role):
    """The stand-in's node of the first `role` of `tree`."""
    return next(n for n in walk(standin.build_platform_tree(tree['nodes'])) if n.role == role)


def words(node):
    return ''.join(words(kid) for kid in node.kids) if isinstance(node, standin.Control) else node.text


class TheRoles(unittest.TestCase):
    def test_every_role_of_the_enum_has_its_number(self):
        self.assertEqual(sorted(node_facts.ROLES), list(range(214)))
        self.assertEqual([node_facts.ROLES[n] for n in (SUBSCRIPT, SUPERSCRIPT, MATH, SECTION, SEPARATOR)], ['subscript', 'superscript', 'mathMLMath', 'sectionWithoutName', 'menuItemSeparator'])

    def test_a_section_with_no_name_is_a_section_and_not_a_pane(self):
        held = {'text': text('Words'), 'heading': (HEADING, 'h2', 'Title', text('Title')), 'list': (LIST, 'ul', '', (LIST_ITEM, 'li', '', text('One'))),
                'link': (LINK, 'a', 'Go', text('Go'))}
        for what, kid in held.items():
            node = platform(page((SECTION, 'section', '', kid)), 'sectionWithoutName')
            self.assertEqual((node.ia2_role(), node.role), (C['IA2_ROLE_SECTION'], 'sectionWithoutName'), what)

    def test_a_section_that_is_a_landmarks_only_content_is_a_section(self):
        tree = page((MAIN, 'main', '', (SECTION, 'section', '', (PARAGRAPH, 'p', '', text('Words')))))
        self.assertEqual(platform(tree, 'sectionWithoutName').ia2_role(), C['IA2_ROLE_SECTION'])

    def test_a_section_with_a_name_is_a_region_as_it_was(self):
        region = next(n for n, name in node_facts.ROLES.items() if name == 'region')
        self.assertEqual(platform(page((region, 'section', 'News', text('Words'))), 'region').ia2_attrs()['xml-roles'], 'region')

    def test_sub_and_sup_are_text_frames_and_their_words_stay_in_the_sentence(self):
        tree = page((PARAGRAPH, 'p', '', text('H'), (SUBSCRIPT, 'sub', '', text('2')), text('O and x'), (SUPERSCRIPT, 'sup', '', text('3'))))
        for role in ('subscript', 'superscript'): self.assertEqual(platform(tree, role).ia2_role(), C['IA2_ROLE_TEXT_FRAME'], role)
        buffer = standin.Builder(standin.build_platform_tree(tree['nodes'])).build()
        self.assertEqual(words(buffer.root), 'H2O and x3')

    def test_a_formula_is_an_equation(self):
        tree = page((MATH, 'math', '', (FRACTION, 'mfrac', '', (NUMBER, 'mn', '', text('1')), (NUMBER, 'mn', '', text('2')))))
        self.assertEqual(platform(tree, 'mathMLMath').ia2_role(), C['ROLE_SYSTEM_EQUATION'])
        self.assertEqual(platform(tree, 'mathMLFraction').ia2_role(), C['ROLE_SYSTEM_GROUPING'])

    def test_a_formulas_words_are_kept_as_no_math_provider_is_there_to_say_them(self):
        tree = page((PARAGRAPH, 'p', '', text('Area is '), (MATH, 'math', '', (FRACTION, 'mfrac', '', (NUMBER, 'mn', '', text('1')), (NUMBER, 'mn', '', text('2')))), text(' units')))
        self.assertEqual(words(standin.Builder(standin.build_platform_tree(tree['nodes'])).build().root), 'Area is 12 units')

    def test_an_element_with_the_math_role_renders_no_child_as_before(self):
        math_role = next(n for n, name in node_facts.ROLES.items() if name == 'math')
        tree = page((PARAGRAPH, 'p', '', (math_role, 'div', 'half', text('1/2'))))
        self.assertNotIn('1/2', words(standin.Builder(standin.build_platform_tree(tree['nodes'])).build().root))

    def test_a_separator_of_a_menu_is_a_separator(self):
        tree = page((MENU, 'div', '', (MENU_ITEM, 'div', 'Cut', text('Cut')), (SEPARATOR, 'hr', ''), (MENU_ITEM, 'div', 'Copy', text('Copy'))))
        self.assertEqual(platform(tree, 'menuItemSeparator').ia2_role(), C['ROLE_SYSTEM_SEPARATOR'])

    def test_an_item_of_a_list_under_a_section_is_not_the_lists_item_as_chromium_counts(self):
        """AXNode::IsIgnoredContainerForOrderedSet looks through `unknown` and not through a section (ax_node.cc:2045), so the item's set is the section."""
        def places(number):
            tree = page((LIST, 'ul', '', (number, 'section', '', (LIST_ITEM, 'li', '', text('One')))))
            return [n.get('setSize') for n in tree['nodes'] if n['role'] == 'listItem']
        self.assertEqual(places(SECTION), [None])
        self.assertEqual(places(9999), [1])


if __name__ == '__main__': unittest.main()
