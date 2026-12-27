"""A11-1043: a link with `inert` on it, or above it, is no link to the top: Chromium ignores every inert node (`AXObject::ShouldIgnoreForHiddenOrInert`), however far the page is scrolled, so NVDA never gets it.
The pages are the tests' own."""
import unittest

from test_a11_1043_unrendered_line_breaks import BOX, MAIN, converted, element, text


def home(**attributes):
    """A link to the page itself with a graphic in it, which the browser's tree leaves out (`ignored`, as an inert or a hidden one is)."""
    image = dict(element('image', 'svg', name='Logo'), ignored=True)
    return dict(element('link', 'a', image, name='Home', href='/page#top', **{'aria-label': 'Home', **attributes}), ignored=True)


def found(*body):
    """The names of the links to the top of a page of these elements, the browser's tree without what it ignores."""
    return [t['nodes'][0]['name'] for t in converted(MAIN, *body).get('topLinks', [])]


def container(*kids, **attributes):
    return element('genericContainer', 'div', *kids, **attributes)


class AnInertLink(unittest.TestCase):
    def test_a_link_that_is_not_inert_is_a_link_to_the_top(self):
        self.assertEqual(found(container(container(home()))), ['Home'])

    def test_one_that_is_inert_itself_is_not(self):
        self.assertEqual(found(container(container(home(inert='')))), [])

    def test_one_whose_container_is_inert_is_not(self):
        self.assertEqual(found(container(container(home()), inert='')), [])


if __name__ == '__main__': unittest.main()
