"""A11-1192: what is asked of every node of a tree is answered once an element, not by a walk up to the root for each node, which on a page of thousands of nodes was most of the time of converting its tree.

Small made trees of elements: the answers are those of the walk to the root, and how often an element is looked at is counted, not timed."""
import pathlib, random, sys, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_dom

STYLES = ({}, {'position': 'fixed'}, {'transform': 'matrix(1, 0, 0, 1, 0, 0)'}, {'position': 'fixed', 'filter': 'blur(1px)'}, {'position': 'absolute'}, {'contain': 'paint'}, {'will-change': 'opacity, transform'})
MARKS = ({}, {}, {'aria-hidden': 'true'}, {'aria-hidden': 'false'}, {'aria-hidden': 'TRUE'})


def made(elements):
    """A `Dom` of `{number: element}`."""
    dom = page_dom.Dom.__new__(page_dom.Dom)
    dom.by_backend = elements
    return dom


def random_tree(seed, size=60):
    pick = random.Random(seed)
    return made({n: {'tag': 'html' if n == 1 else 'div', 'seq': n, 'up': None if n == 1 else pick.randrange(max(1, n - 4), n), 'style': pick.choice(STYLES), 'attrs': pick.choice(MARKS)} for n in range(1, size + 1)}), pick


def chain(dom, number):
    """The numbers and elements from `number` up to the root."""
    while number is not None:
        yield number, dom.get(number)
        number = dom.get(number).get('up')


def pinned_by_the_walk(dom, number):
    pinned = False
    for _, element in chain(dom, number):
        if page_dom.holds_fixed(element): pinned = False
        if element['style'].get('position') == 'fixed': pinned = True
    return pinned


def hidden_by_the_walk(dom, number):
    return next((n for n, element in reversed(list(chain(dom, number))) if page_dom.is_aria_hidden(element)), None)


class TheAnswers(unittest.TestCase):
    def test_they_are_those_of_the_walk_to_the_root_in_whatever_order_they_are_asked(self):
        for seed in range(200):
            dom, pick = random_tree(seed)
            numbers = list(dom.by_backend); pick.shuffle(numbers)
            for n in numbers:
                self.assertEqual(dom.is_pinned(n), pinned_by_the_walk(dom, n), (seed, n))
                self.assertEqual(dom.hidden_by(n), hidden_by_the_walk(dom, n), (seed, n))

    def test_an_element_that_is_not_held_or_is_not_of_the_main_document(self):
        dom = made({1: {'tag': 'div', 'up': None, 'style': {'position': 'fixed'}, 'attrs': {'aria-hidden': 'true'}}})
        self.assertEqual((dom.is_pinned(1), dom.is_pinned(9), dom.is_pinned(None)), (False, False, False))      # no `seq`: a frame's
        self.assertEqual((dom.hidden_by(1), dom.hidden_by(9), dom.hidden_by(None)), (1, None, None))

    def test_what_was_answered_is_forgotten_with_the_styles_and_attributes_it_was_answered_from(self):
        dom = made({1: {'tag': 'div', 'seq': 0, 'up': None, 'style': {}, 'attrs': {}}, 2: {'tag': 'div', 'seq': 1, 'up': 1, 'style': {}, 'attrs': {}}})
        self.assertEqual((dom.is_pinned(2), dom.hidden_by(2)), (False, None))
        dom.by_backend[1].update(style={'position': 'fixed'}, attrs={'aria-hidden': 'true'})
        dom.forget_answers()
        self.assertEqual((dom.is_pinned(2), dom.hidden_by(2)), (True, 1))


class TheCost(unittest.TestCase):
    DEPTH = 500

    def deep(self):
        return made({n: {'tag': 'div', 'seq': n, 'up': n - 1 if n else None, 'style': {}, 'attrs': {}} for n in range(self.DEPTH)})

    def looked_at(self, name, ask):
        dom = self.deep()
        with mock.patch.object(page_dom, name, wraps=getattr(page_dom, name)) as looked:
            for n in range(self.DEPTH): ask(dom, n)
        return looked.call_count

    def test_each_element_is_looked_at_once_for_all_the_nodes_that_ask_whether_no_scroll_moves_them(self):
        self.assertEqual(self.looked_at('holds_fixed', page_dom.Dom.is_pinned), self.DEPTH)

    def test_each_element_is_looked_at_once_for_all_the_nodes_that_ask_what_hides_them(self):
        self.assertEqual(self.looked_at('is_aria_hidden', page_dom.Dom.hidden_by), self.DEPTH)


class TheEditableNodes(unittest.TestCase):
    STRINGS = ['contenteditable', 'class', '', 'false', 'x']

    def read(self, attributes):
        asked = []
        def string(n):
            asked.append(n)
            return self.STRINGS[n]
        found = page_dom.editable_nodes({'attributes': attributes, 'parentIndex': list(range(-1, len(attributes) - 1))}, string)
        return found, len(asked)

    def test_a_page_with_no_contenteditable_attribute_is_not_asked_node_by_node(self):
        found, asked = self.read([[1, 4]] * 100)
        self.assertEqual((found, asked), (set(), 1))      # the one name the page's attributes have

    def test_the_nearest_attribute_decides_as_before(self):
        found, _ = self.read([[], [0, 2], [1, 4], [0, 3], []])
        self.assertEqual(found, {1, 2})


if __name__ == '__main__': unittest.main()
