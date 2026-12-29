"""A11-909: two pictures the fleet's NVDA reads otherwise than Foresay did. An image with an image map is one graphic with its name, and no area of any map is in the buffer (18105, 18125; A11-1101, test_a11_1101_areas.py). An unnamed `<svg>` that is all a
link holds is a graphic of no text in it (18180): its graphics list has `graphic, link`. A11-1083 made that, and the image's below, one rule: test_a11_1083_graphics.py has NVDA's words for it.

The buffer is built by the stand-in alone, from trees made by hand: no NVDA. `WithNvda` puts the focus on an area with NVDA, and is skipped without it. An area takes no focus (A11-1007, test_a11_1007_focus.py)."""
import json, os, pathlib, subprocess, sys, unittest

from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'emu'))
import standin


def node(role, *kids, **raw):
    return (dict({'role': role, 'state': {}, 'nameFrom': 'attribute' if raw.get('name') else 'none'}, **raw), kids)


def built(*parts):
    """The buffer's fields under the root of a page that holds `parts`."""
    flat = []
    def add(part, depth):
        raw, kids = part
        flat.append(dict(raw, ix=len(flat), uid=len(flat) + 1, depth=depth))
        for kid in kids: add(kid, depth + 1)
    add(node('rootWebArea', *parts), 0)
    return standin.Builder(standin.build_platform_tree(flat)).build().root


def controls(field):
    return [field] + [found for kid in getattr(field, 'kids', []) if isinstance(kid, standin.Control) for found in controls(kid)]


def of_role(root, role): return [c for c in controls(root) if c.attrs.get('IAccessible::role') == str(standin.CONST[role])]
def text(field): return field.text if isinstance(field, standin.TextField) else ''.join(text(k) for k in field.kids)


def area(name): return node('link', name=name, htmlTag='area', state={'focusable': True, 'linked': True})
def image(*kids, **raw): return node('image', *kids, htmlTag='img', display='inline', **raw)


class AnImageMap(unittest.TestCase):
    def setUp(self): self.root = built(image(area('North'), area('South'), name='Map of states', url='http://x/map.png'))

    def test_it_is_a_graphic_with_its_name(self):
        self.assertEqual([text(g) for g in of_role(self.root, 'ROLE_SYSTEM_GRAPHIC')], ['Map of states'])

    def test_its_areas_are_not_in_the_buffer(self):
        self.assertEqual(of_role(self.root, 'ROLE_SYSTEM_LINK'), [])

    def test_one_in_editable_content_is_one_graphic_too(self):
        root = built(image(area('North'), name='Map', state={'richlyEditable': True, 'editable': True}))
        self.assertEqual(of_role(root, 'ROLE_SYSTEM_LINK'), [])

    def test_one_with_no_name_has_no_areas_either(self):
        """A11-909 kept them, from named maps alone: the fleet's NVDA reads none of an unlabelled map either (A11-1101)."""
        root = built(image(area('North'), area('South')))
        self.assertEqual(of_role(root, 'ROLE_SYSTEM_LINK'), [])
        self.assertEqual(len(of_role(root, 'ROLE_SYSTEM_GRAPHIC')), 1)

    def test_the_areas_of_an_image_left_out_of_the_tree_are_not_in_the_buffer(self):
        """With `alt=""` the image is not in the tree and its areas are under the box around it (A11-1101)."""
        root = built(node('genericContainer', area('North'), node('staticText', name='Shop'), area('South'), htmlTag='div', display='block'))
        self.assertEqual(of_role(root, 'ROLE_SYSTEM_LINK'), [])
        self.assertEqual(text(root), 'Shop')

    def test_no_box_has_the_text_of_an_area_it_holds(self):
        made = standin.build_platform_tree([{'ix': 0, 'uid': 1, 'depth': 0, 'role': 'genericContainer', 'state': {}, 'nameFrom': 'none'},
                                            {'ix': 1, 'uid': 2, 'depth': 1, 'role': 'link', 'state': {}, 'nameFrom': 'attribute', 'name': 'North', 'htmlTag': 'area'},
                                            {'ix': 2, 'uid': 3, 'depth': 2, 'role': 'staticText', 'state': {}, 'nameFrom': 'contents', 'name': 'North'}])
        self.assertEqual((made.text_content(), made.pkids, len(made.kids)), ('', [], 1))      # `kids` keeps it, for the focus

    def test_a_map_is_a_leaf_as_an_image_with_nothing_in_it_is(self):
        made = standin.build_platform_tree([{'ix': 0, 'uid': 1, 'depth': 0, 'role': 'image', 'state': {}, 'nameFrom': 'none', 'htmlTag': 'img'},
                                            {'ix': 1, 'uid': 2, 'depth': 1, 'role': 'link', 'state': {}, 'nameFrom': 'attribute', 'name': 'North', 'htmlTag': 'area'}])
        self.assertTrue(made.is_leaf)

    def test_a_control_of_text_alone_is_a_leaf_with_an_area_beside_the_text(self):
        made = standin.build_platform_tree([{'ix': 0, 'uid': 1, 'depth': 0, 'role': 'checkBox', 'state': {}, 'nameFrom': 'none'},
                                            {'ix': 1, 'uid': 2, 'depth': 1, 'role': 'link', 'state': {}, 'nameFrom': 'attribute', 'name': 'North', 'htmlTag': 'area'},
                                            {'ix': 2, 'uid': 3, 'depth': 1, 'role': 'staticText', 'state': {}, 'nameFrom': 'contents', 'name': 'Agree'}])
        self.assertTrue(made.is_leaf)

    def test_an_image_without_a_map_is_as_it_was(self):
        self.assertEqual(text(built(image(name='Logo'))), 'Logo')


def svg(**raw): return node('image', htmlTag='svg', display='block', **raw)
def link(*kids, url='http://x/shop', **raw): return node('link', *kids, htmlTag='a', url=url, state={'focusable': True, 'linked': True}, **raw)


class AnUnnamedSvgInALink(unittest.TestCase):
    def graphics(self, *parts): return [text(g) for g in of_role(built(*parts), 'ROLE_SYSTEM_GRAPHIC')]

    def test_it_is_a_graphic_of_no_text(self):
        self.assertEqual(self.graphics(link(svg())), [standin.EMPTY_TEXT])

    def test_it_is_one_in_a_box_that_holds_nothing_else(self):
        self.assertEqual(self.graphics(link(node('genericContainer', svg(), htmlTag='span', display='inline'))), [standin.EMPTY_TEXT])

    def test_one_beside_other_content_stays_out(self):
        self.assertEqual(self.graphics(link(svg(), node('staticText', name='Shop'), name='Shop', nameFrom='contents')), [''])

    def test_one_in_a_link_with_a_name_of_its_own_is_not_rendered(self):
        self.assertEqual(self.graphics(link(svg(), name='Shop')), [])

    def test_one_named_empty_stays_out(self):
        self.assertEqual(self.graphics(link(svg(nameFrom='attributeExplicitlyEmpty'))), [''])

    def test_one_in_a_link_with_no_address_stays_out(self):
        self.assertEqual(self.graphics(link(svg(), url='')), [''])

    def test_one_outside_a_link_stays_out(self):
        self.assertEqual(self.graphics(node('paragraph', svg(), display='block')), [''])

    def test_an_unnamed_canvas_stays_out(self):
        self.assertEqual(self.graphics(link(node('canvas', htmlTag='canvas'))), [''])      # Chromium marks no canvas linked (A11-1083)


def picture(**raw): return node('image', htmlTag='img', display='inline', url='http://x/bluehat.png', **raw)


class AnUnnamedImageInALink(unittest.TestCase):
    """The tree does not mark such an image linked, and the fleet says it in a link: by its file's name, then `graphic, link`."""
    def graphics(self, *parts): return [text(g) for g in of_role(built(*parts), 'ROLE_SYSTEM_GRAPHIC')]

    def test_it_is_said_by_its_file_s_name_and_the_link_says_no_address_of_its_own(self):
        root = built(link(node('genericContainer', picture(), htmlTag='div', display='block')))
        self.assertEqual([text(g) for g in of_role(root, 'ROLE_SYSTEM_GRAPHIC')], ['bluehat'])
        self.assertEqual(text(of_role(root, 'ROLE_SYSTEM_LINK')[0]), 'bluehat')

    def test_one_in_a_link_with_a_name_stays_out(self):
        self.assertEqual(self.graphics(link(picture(), node('staticText', name='Shop'), name='Shop', nameFrom='contents')), [''])

    def test_one_with_an_empty_alt_stays_out(self):
        self.assertEqual(self.graphics(link(picture(nameFrom='attributeExplicitlyEmpty'))), [''])

    def test_one_in_a_link_with_no_address_stays_out(self):
        self.assertEqual(self.graphics(link(picture(), url='')), [''])

    def test_one_outside_a_link_stays_out(self):
        self.assertEqual(self.graphics(node('paragraph', picture(), display='block')), [''])


FOCUS_ON_AN_AREA = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda
from predictor.predictor import Predictor
top = json.load(open('fixtures/pseudo-element-image/snapshot.json'))
nodes = top['nodes']
def add(like, depth, above, **changed):
    made = dict(next(n for n in nodes if n['role'] == like), ix=len(nodes), uid=9000 + len(nodes), backendId=9000 + len(nodes), depth=depth, childrenIx=[], **changed)
    nodes.append(made); above['childrenIx'] = above.get('childrenIx', []) + [made['ix']]
    return made
image = add('image', 2, nodes[1], htmlTag='img', name='Map of states', nameFrom='attribute', url='http://fixture.invalid/map.png')
area = add('link', 3, image, htmlTag='area', name='North', nameFrom='attribute', url='http://fixture.invalid/north', state={'focusable': True, 'linked': True})
records = []
nvda.boot_nvda()
predictor = Predictor(records.append, sweeps=False)
there = dict(t=top['t'], tag='area', names=['North'], backendNodeId=area['backendId'], url=top['url'], pageUrl=top['url'], page=top['page'])
predictor.on_snapshot(dict(top, focusIx=0))
predictor.on_page_event(dict(there, e='focusin', t=top['t'] + 1001))
predictor.on_snapshot(dict(top, focusIx=area['ix'], t=top['t'] + 1100, seq=top['seq'] + 1))
predictor.finish()
print(json.dumps({'index': predictor.doc.obj(area['ix']).IAccessibleObject.indexInParent}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def test_asking_where_an_area_of_a_named_map_is_does_not_fail(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', FOCUS_ON_AN_AREA], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1])['index'], -1)      # it is in no node's children

if __name__ == '__main__': unittest.main()
