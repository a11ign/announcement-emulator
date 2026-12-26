"""A11-920: an anchor that a script's click listener makes a link while the document loads is still a link after `read_again.keep_read_actions`. Keeping the role of the loading tree there would hide one that the fleet reads
(`results/dev-loop/a11-920/cause.md`). The trees are the tests' own."""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from predictor import read_again
from test_a11_883_clickable import CLICK, node, tree
from test_a11_909_loading_and_frames import loading


class AnAnchorThatTurnsIntoALinkWhileTheDocumentLoads(unittest.TestCase):
    def test_it_is_still_a_link(self):
        before, after = loading(tree(node(1, htmlTag='a'))), tree(node(1, 'link', htmlTag='a', verb=CLICK))
        read_again.keep_read_actions(before, after)
        self.assertEqual(after['nodes'][1]['role'], 'link')


if __name__ == '__main__':
    unittest.main()
