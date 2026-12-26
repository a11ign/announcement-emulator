"""Where the words and the sentences of a text start (axtree.py `Converter.text_marks`)."""
import re

WORD = re.compile(r'\w+|[^\w\s]', re.UNICODE)      # a run of word characters, or one mark of punctuation: each starts a word as ICU breaks them (measured against chrome.automation's wordStarts, 'Pick a section.' -> 0 5 7 14)
SENTENCE_END = re.compile(r'[.!?]+["\')\]]*\s+')


MARKS = {}      # a container holds the text of what is in it, so that text is marked once for each distinct string and not once for each level of the tree
MARKED = [0]      # the characters of the strings in MARKS: the table is emptied when they are more than MARKED_LIMIT, and a long text (a whole page's) is not kept
MARKED_LIMIT = 2_000_000
MARKED_LONGEST = 2000


def remember(key, text, found):
    if len(text) > MARKED_LONGEST: return
    if MARKED[0] + len(text) > MARKED_LIMIT: MARKS.clear(); MARKED[0] = 0
    MARKS[key] = found; MARKED[0] += len(text)


def word_bounds(text):
    """Where the words of a text start and end, by `WORD`: ICU's rules (which Chromium uses) differ at hyphens, apostrophes and numbers with separators. NOT PORTED: ICU's."""
    found = MARKS.get(('words', text))
    if found is None:
        ms = list(WORD.finditer(text)); found = ([m.start() for m in ms], [m.end() for m in ms]); remember(('words', text), text, found)
    return list(found[0]), list(found[1])


def sentence_starts(text):
    """Where the sentences of a text start: the start, and after each full stop, question mark or exclamation mark followed by a space. NOT PORTED: ICU's rules."""
    if not text.strip(): return []
    found = MARKS.get(('sentences', text))
    if found is None:
        found = [0] + [m.end() for m in SENTENCE_END.finditer(text) if m.end() < len(text)]; remember(('sentences', text), text, found)
    return list(found)
