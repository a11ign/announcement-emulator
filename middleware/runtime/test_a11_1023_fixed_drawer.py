"""A11-1023 (18115): a link in a drawer fixed right of the window is `off screen` whether the tree after the focus was read before the next Tab scrolled the page or after it (`right_of_the_window`). Its box keeps its
place in the window, so its place in the document moves with the scroll. The trees are the tests' own."""
import unittest

from predictor.off_screen import stays_off_screen

WIDTH, TOP, SCROLLED = 1881, 889, 735


def tree(t, page_y):
    """The page scrolled `page_y` down: the link fixed right of the window, and a button of the page that is on the screen only once it is scrolled."""
    link = {'uid': 1, 'ix': 1, 'role': 'link', 'state': {'offscreen': True}, 'location': {'left': 2105, 'top': TOP + page_y, 'width': 24, 'height': 24}}
    button = {'uid': 2, 'ix': 2, 'role': 'button', 'state': {} if page_y else {'offscreen': True}, 'location': {'left': 0, 'top': 1200, 'width': 100, 'height': 20}}
    return {'t': t, 'nodes': [{'uid': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}, 'childrenIx': [1, 2]}, link, button],
            'viewport': {'pageX': 0, 'pageY': page_y, 'clientWidth': WIDTH, 'clientHeight': 960}}


class ALinkFixedRightOfTheWindow(unittest.TestCase):
    def says_off_screen(self, *after):
        """By the trees read after the focus moved, at the `pageY` of each."""
        trees = [tree(0, 0), *(tree(300 + 100 * place, page_y) for place, page_y in enumerate(after))]
        return stays_off_screen(trees, {'uid': 1}, {'t': 100})

    def test_with_the_tree_read_after_the_next_scroll(self):
        self.assertTrue(self.says_off_screen(SCROLLED, SCROLLED))

    def test_with_the_tree_read_before_it(self):
        self.assertTrue(self.says_off_screen(0, SCROLLED))


if __name__ == '__main__':
    unittest.main()
