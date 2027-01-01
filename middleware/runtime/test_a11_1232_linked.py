"""A11-1232: Chromium marks a link, an image or a text linked where its anchor goes somewhere, and the anchor is the nearest node of a link role at or above it (`AXNodeObject::IsLinked`, `AnchorElement`, ax_node_object.cc:3228 and
:6890 at 160; `ui::IsLink`, ax_role_properties.cc:482). MSAA has every node of role `link` linked besides (ax_platform_node_win.cc:8242).

`fixtures/a11-1232/linked-160.json.gz` is one DevTools read of sample-suite/pages/a11-1232/linked.html in Chromium 160.0.8195.19 (read.py there). No NVDA."""
import gzip, json, pathlib, sys, unittest

import axtree

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'emu'))
import standin      # noqa: E402

LINKABLE = ('image', 'staticText')


def walk(node):
    yield node
    for kid in node.kids: yield from walk(kid)


def blocks():
    """The stand-in's node of each paragraph of the page, by its `id`."""
    with gzip.open(HERE / 'fixtures' / 'a11-1232' / 'linked-160.json.gz', 'rt') as f: nodes = axtree.Converter().convert(json.load(f))['nodes']
    return {n.raw['htmlId']: n for n in walk(standin.build_platform_tree(nodes)) if n.raw.get('htmlId')}


def linked(node): return bool(node.msaa_state() & standin.CONST['STATE_SYSTEM_LINKED'])


def marks(block):
    """(name, linked) of each image and text of a block."""
    return [(n.raw['name'].strip(), linked(n)) for n in walk(block) if n.role in LINKABLE]


def image_and_words(kind, is_linked): return [(f'{kind} image', is_linked), (f'{kind} words', is_linked)]


class WhatIsLinked(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.blocks = blocks()

    def test_an_image_and_a_text_under_any_of_the_five_link_roles_with_an_address_are_linked(self):
        for block, kind in (('plain', 'Plain'), ('noteref', 'Note'), ('backlink', 'Back'), ('biblioref', 'Reference'), ('glossref', 'Glossary')):
            with self.subTest(block=block): self.assertEqual(marks(self.blocks[block]), image_and_words(kind, True))

    def test_the_nearest_link_decides_and_one_with_no_address_ends_the_search(self):
        self.assertEqual(marks(self.blocks['nearer']), [('Outer words', True), *image_and_words('Nearer', False)])

    def test_without_an_address_or_a_link_role_nothing_is_linked(self):
        for block, kind in (('aria', 'Aria'), ('noaddress', 'Anchor'), ('button', 'Button'), ('alone', 'Lone')):
            with self.subTest(block=block): self.assertEqual(marks(self.blocks[block]), image_and_words(kind, False))

    def test_the_text_of_an_svg_link_is_not_linked_and_that_of_an_html_link_inside_an_svg_is(self):
        self.assertEqual(marks(self.blocks['vector']), [('Vector words', False), ('Embedded words', True)])

    def test_a_node_of_role_link_is_linked_with_an_address_or_without(self):
        self.assertEqual([linked(n) for n in walk(self.blocks['aria']) if n.role == 'link'], [True])


if __name__ == '__main__': unittest.main()
