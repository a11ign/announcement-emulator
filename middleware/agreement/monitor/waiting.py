"""A11-1062: the readings of this computer that wait for their turn, found in /proc. The sender never takes a reading lock to look: even for a moment, that can cost a reading its turn.

A `reading_turn.py start` with no pass under it waits (for the lock, or for the board's lease): dev_loop.sh's reading, or production_exam.sh's (A11-1177)."""
import os


def processes(proc='/proc'):
    """{pid: (parent, [the words of its command line by their base names])}."""
    found = {}
    for entry in os.listdir(proc):
        if not entry.isdigit(): continue
        try:
            with open(f'{proc}/{entry}/stat', encoding='utf-8', errors='replace') as f: parent = int(f.read().rsplit(')', 1)[1].split()[1])
            with open(f'{proc}/{entry}/cmdline', encoding='utf-8', errors='replace') as f: words = [os.path.basename(w) for w in f.read().split('\0') if w]
        except (OSError, ValueError, IndexError): continue      # it ended meanwhile
        found[int(entry)] = (parent, words)
    return found


def script_with(words, script, verb):
    """Whether `script` is run, by an interpreter, with `verb` as its first word."""
    return words[1:3] == [script, verb]


def waiting(proc='/proc'):
    found = processes(proc)
    turns = {pid for pid, (_, words) in found.items() if script_with(words, 'reading_turn.py', 'start')}
    for pid, (parent, words) in found.items():
        if 'pass_scope.py' not in words: continue
        while parent in found: turns.discard(parent); parent = found[parent][0]
    return len(turns)
