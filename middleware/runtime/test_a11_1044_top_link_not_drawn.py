"""A11-1044: a link to the top that the page hides with `visibility` keeps its box, and is no more drawn than one with none (A11-1018): the links' walk that goes on from the top does not meet it.

The tree is the made-up page of A11-689 (fixtures/scrolled-top-link), its link given a box and the state `visibility: hidden` gives a node."""
import unittest

import sweeper
from test_a11_1018_no_counterpart import TOP, walks
from test_scrolled_top_link import converted

BOX = {'left': 0, 'top': 0, 'width': 46, 'height': 46}


def shown(**state):
    """The page with its link to the top given a box and `state`."""
    tree = converted('tree-clear.json.gz')
    link = tree['topLinks'][0]['nodes'][0]
    link['location'] = BOX
    link['state'] = {**link['state'], **state}
    return sweeper.with_top_links_shown(tree)


class AHiddenLinkWithABox(unittest.TestCase):
    def test_the_links_walk_from_the_top_does_not_meet_it(self):
        lists, _ = walks(shown(invisible=True), {'link': 'fromTop'})
        self.assertNotIn(TOP, lists['links'])

    def test_one_that_is_drawn_is_met(self):
        lists, _ = walks(shown(), {'link': 'fromTop'})
        self.assertIn(TOP, lists['links'])


if __name__ == '__main__': unittest.main()
