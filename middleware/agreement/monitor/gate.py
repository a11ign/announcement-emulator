"""A11-1062: what may leave this computer. Every label of a figure and every word of a line is a name of this list with a value that matches the name's pattern. No page address, page text or speech has a name here
(ADR 0047), and a value that does not match is dropped with what holds it, and counted as lost."""
import re

KINDS = ('browser-crashed', 'browser-not-started', 'page-timed-out', 'memory-limit', 'list-empty', 'page-failed', 'reading-discarded', 'copy-stopped-answering')
LISTS = ('headings', 'links', 'graphics', 'landmarks', 'formFields', 'lists', 'frames')
REASONS = ('memory-limit', 'runtime-failed', 'pass-failed', 'pass-killed')      # of a reading discarded
LOSSES = ('not-sent', 'word-refused', 'unreadable')                             # of a figure or a line lost
WHAT = ('figure', 'line')
FIGURES = ('foresay_copies_running', 'foresay_pages_total', 'foresay_page_seconds_total', 'foresay_page_longest_seconds', 'foresay_copy_memory_bytes', 'foresay_readings', 'foresay_info',
           'foresay_figure_percent', 'foresay_coverage_percent', 'foresay_misses', 'foresay_figure_valid', 'foresay_idle_copy_minutes', 'foresay_pass_open', 'foresay_errors_total', 'foresay_lost_total')


def one_of(*values): return '|'.join(re.escape(v) for v in values)


VALUES = {name: re.compile(pattern) for name, pattern in {
    'host': r'[A-Za-z0-9.-]{1,63}', 'chromium': r'\d{1,4}(\.\d{1,5}){3}|unknown', 'page': r'\d{1,5}', 'pass': r'[A-Za-z0-9._-]{1,40}', 'set': r'[a-z0-9][a-z0-9-]{0,60}',
    'version': r'\d+\.\d+\.\d+(-[a-z0-9.]{1,20})?|unknown', 'commit': r'[0-9a-f]{4,40}|unknown', 'kind': one_of(*KINDS), 'list': one_of(*LISTS), 'reason': one_of(*REASONS, *LOSSES),
    'result': one_of('read', 'failed'), 'state': one_of('waiting', 'running'), 'what': one_of(*WHAT), 'source': one_of('pass', 'exam')}.items()}


def refused(words):
    """The names of `words` that are not on the list, or whose value does not match."""
    return [name for name, value in words.items() if not (name in VALUES and isinstance(value, str) and VALUES[name].fullmatch(value))]


def allows(words):
    """Whether every name of `words` is on the list and its value matches."""
    return not refused(words)
