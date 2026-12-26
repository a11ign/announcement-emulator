"""A11-659: a focus move whose DOM node the browser named, and that no tree holds, is lost as `no-node`; an element of the same name in the tree is another element and is never told in its place (gutenberg `Contact Us`,
timeanddate `Home`, canada.ca `Taxes`). A tree with no DOM nodes (the extension's recordings) is still matched by the name the browser computed."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import matching, trees
from test_pure import snap, node


def tree(backend):
    return trees.index_children(snap([node(0, 'rootWebArea', kids=[1, 2]),
                                        node(1, 'link', 'Contact Us', htmlTag='a', **({'backendId': 40} if backend else {})),
                                        node(2, 'link', 'Home', htmlTag='a', **({'backendId': 41} if backend else {}))], focus=2))


NAMED = {'tag': 'a', 'id': None, 'names': ['Contact Us'], 'axName': 'Contact Us', 'axRole': 'link', 'backendNodeId': 99}


class ANamesakeOfAnotherDomNode(unittest.TestCase):
    def test_is_not_the_element_at_any_try(self):
        for last_resort in (False, True):
            self.assertIsNone(matching.match_focus(tree(True), NAMED, last_resort=last_resort))

    def test_the_element_itself_is_still_found_by_its_dom_node(self):
        self.assertEqual(matching.match_focus(tree(True), dict(NAMED, backendNodeId=40))['ix'], 1)

    def test_a_tree_with_no_dom_nodes_is_matched_by_the_browsers_name(self):
        self.assertEqual(matching.match_focus(tree(False), NAMED, last_resort=False)['ix'], 1)


if __name__ == '__main__': unittest.main()
