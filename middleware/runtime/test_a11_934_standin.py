"""A11-934: two things the fleet's NVDA says nothing of and Foresay read out. The document of a refused frame is Chromium's own error page, whose address is no words of the page (18150, 18712). A list marker drawn by
an image (`list-style-image`) is named with spaces, and the fleet says none of them (18704).

The buffer is built by the stand-in alone, from trees made by hand: no NVDA."""
import unittest

from test_a11_909_pictures import built, node, text

REFUSED = 'chrome-error://chromewebdata/'


def frame(url): return node('iframe', node('rootWebArea', url=url, htmlTag='#document'), name='Advertisement', htmlTag='iframe')


def item(marker): return node('list', node('listItem', marker, node('staticText', name='free trial', nameFrom='contents'), htmlTag='li'), htmlTag='ul')


def marker(name, *kids): return node('listMarker', *kids, name=name, nameFrom='contents', htmlTag='::marker', display='inline-block')


class ARefusedFrame(unittest.TestCase):
    def test_its_address_is_not_read(self):
        self.assertNotIn('chrome', text(built(frame(REFUSED))))

    def test_an_empty_frame_at_an_ordinary_address_is_read_as_before(self):
        self.assertIn('http://x/ad.html', text(built(frame('http://x/ad.html'))))


class AListMarker(unittest.TestCase):
    def test_one_drawn_by_an_image_gives_no_text(self):
        self.assertEqual(text(built(item(marker('  ', node('image'))))), 'free trial')

    def test_one_with_a_bullet_keeps_it(self):
        self.assertEqual(text(built(item(marker('• ')))), '• free trial')


if __name__ == '__main__':
    unittest.main()
