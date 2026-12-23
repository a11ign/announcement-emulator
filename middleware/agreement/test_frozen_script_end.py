"""A script ends where a browser ends it: at any `</script` end tag, whatever stands between its name and its `>`."""
import unittest

from frozen_pages import without_inline_script


class ScriptEnd(unittest.TestCase):
    def test_each_end_tag_a_browser_takes_ends_the_script(self):
        for end in ('</script>', '</SCRIPT >', '</script\n>', '</script foo="1">', '</script/>'):
            with self.subTest(end=end):
                html = f'<p>before</p><script>marker(){end}<p>between</p><script>other()</script>'
                self.assertEqual(without_inline_script(html, 'marker'), '<p>before</p><p>between</p><script>other()</script>')

    def test_a_longer_tag_name_does_not_end_the_script(self):
        html = '<script>marker("</scripted>")</script><p>after</p>'
        self.assertEqual(without_inline_script(html, 'marker'), '<p>after</p>')


if __name__ == '__main__': unittest.main()
