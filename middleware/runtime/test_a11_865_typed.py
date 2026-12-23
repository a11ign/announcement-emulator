"""A11-865: a search box writes each character typed into it into the page's address, and the test ends before a tree is read at the new address. The characters are told: the document is the same."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_lost_events import Predicting, key, page_tree


def typed(t, url, name='1', doc='a', editable=True, **extra):
    return key(t, url=url, name=name, page=1, doc=doc, at={'editable': editable}, **extra)


class CharactersTypedAtAnAddressNoTreeWasReadAt(Predicting):
    def setUp(self):
        super().setUp()
        self.keys = []
        self.predictor.on_key = lambda page, event: self.keys.append(event['key'])

    def keys_told(self, *events, first='a'):
        """The keys that reach `on_key`, after one typed at the tree's own address by the document `first`."""
        self.predictor.on_snapshot(page_tree(1))
        self.hear(typed(2, 'http://x/', '1', doc=first), *events)
        self.predictor.finish()
        return self.keys

    def test_the_characters_of_the_same_document_are_told(self):
        self.assertEqual(self.keys_told(typed(3, 'http://x/?q=1', '2'), typed(4, 'http://x/?q=12', '3')), ['1', '2', '3'])
        self.assertEqual(self.lost(), [])

    def test_a_character_of_another_document_is_lost(self):
        self.assertEqual(self.keys_told(typed(3, 'http://x/next', '2', doc='b')), ['1'])
        self.assertEqual(self.lost_events(), [(3, 'keydown', 'no-tree')])

    def test_a_key_that_does_not_say_its_document_is_lost(self):
        self.assertEqual(self.keys_told(typed(3, 'http://x/next', '2', doc=None), first=None), ['1'])
        self.assertEqual(self.lost_events(), [(3, 'keydown', 'no-tree')])

    def test_a_key_that_is_not_a_typed_character_is_lost(self):
        self.assertEqual(self.keys_told(typed(3, 'http://x/next', 'Enter'), typed(4, 'http://x/next', 'a', editable=False)), ['1'])
        self.assertEqual(self.lost_events(), [(3, 'keydown', 'no-tree'), (4, 'keydown', 'no-tree')])


class WhileATreeOfTheNewAddressMayStillCome(Predicting):
    def setUp(self):
        super().setUp()
        self.keys = []
        self.predictor.on_key = lambda page, event: self.keys.append((event['key'], page.last['t']))
        self.predictor.on_snapshot(page_tree(1))
        self.hear(typed(2, 'http://x/', '1'), typed(30, 'http://x/search?q=a', 'a'))

    def test_the_runtime_still_waits_for_that_tree(self):
        self.assertTrue(self.predictor.awaiting_tree(0.03))

    def test_the_character_is_told_against_that_tree_and_not_the_one_left(self):
        self.predictor.on_snapshot(page_tree(40, url='http://x/search?q=a'))
        self.predictor.finish()
        self.assertEqual(self.keys, [('1', 1), ('a', 40)])


if __name__ == '__main__': unittest.main()
