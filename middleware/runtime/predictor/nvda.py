"""The predictor (predictor.py): NVDA's boot, the sessions it reads a tree through and the form of its speech. Importing it puts NVDA's side on the path."""
import os, re, sys, types
from .trees import without_aria_hidden, address_of
from .read_again import as_buffered
from .modals import behind_a_modal_dialog, rooted_at_the_dialog

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # middleware/runtime
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for sub in ('emu', 'q3'): sys.path.insert(0, os.path.join(ROOT, sub))      # the bundle keeps the repository's own layout
os.environ.setdefault('EMU_NVDA_INI', os.path.join(ROOT, 'q3', 'nvda-fleet.ini'))      # the fleet's NVDA settings, as q3/emulate.py runs them
os.environ.setdefault('EMU_FLEET_VOICES', '1')


JS_SPACE = r'[\s\ufeff]'      # JavaScript's `\s`, which takes the zero-width mark U+FEFF; Python's does not


def as_logged(text):
    r"""A string of speech as the fleet's records have it: Guidepup, which logs NVDA there, trims it and makes one space of a run, by JavaScript's `\s` (q3/sweep.py `phrase_of`). A single mark inside a word stays."""
    text = re.sub(r'\s+', ' ', re.sub(JS_SPACE + '{2,}', ' ', text))
    return re.sub(f'^{JS_SPACE}+|{JS_SPACE}+$', '', text)


def phrase(strings, placeholder=None):
    """A sequence's strings as `as_logged` has them, joined; one that leaves nothing is dropped. Not where `placeholder`, that of the control spoken of, is white space alone: NVDA says it as an empty string, which the fleet's record keeps (18122)."""
    keeps_empty = bool(placeholder) and not as_logged(placeholder)
    return ', '.join(said for said in (as_logged(x) for x in strings if isinstance(x, str)) if said or keeps_empty)


def placeholder_to_keep(node):
    """`speak`'s `placeholder` argument for a focus move to `node`: given where its placeholder is white space alone, the one kind `phrase` acts on, and left out for every other control."""
    placeholder = node.get('placeholder')
    return {'placeholder': placeholder} if placeholder and not as_logged(placeholder) else {}


class SnapshotSession:
    """What `session.Session` answers for a browser nobody here launched: the tree of one snapshot, and a refusal for each thing that would reach the page.
    Everything refused is counted, so that a sweep can say how many keys it did not deliver."""
    def __init__(self, snap):
        self.snap = snap; self.sel = snap['sel']; self.refused = []

    def dump(self):
        """The nodes as the emulator reads them, with the document's value (its address) the one it has as of this tree: the web area's own `url` is the one it had when it was made, and a link is "same page" or not by the document's."""
        self.sel = self.snap['sel']; nodes = self.snap['nodes']
        return [dict(nodes[0], url=address_of(self.snap)), *nodes[1:]], self.snap['focusIx']
    def _refuse(self, what, *args, **kwargs): self.refused.append(what)
    def key(self, *a, **k): self._refuse('key')
    def focus(self, *a, **k): self._refuse('focus')
    def action(self, *a, **k): self._refuse('action')
    def scroll(self, *a, **k): self._refuse('scroll')
    def click(self, *a, **k): self._refuse('click')
    def eval(self, *a, **k): self._refuse('eval')
    def close(self): pass


class SweepSession(SnapshotSession):
    """The session a sweep reads a tree through: a tree that is a modal dialog alone is read from the dialog (`rooted_at_the_dialog`), as NVDA's buffer of it is, and what the page marks `aria-hidden` is left out
    (`without_aria_hidden`). A list says what NVDA's buffer holds, which can be older words than the browser's (`keep_read_words`). The speech of a page is made from `SnapshotSession`, from the document."""
    def dump(self):
        nodes, focus_ix = super().dump()
        nodes = without_aria_hidden(nodes, focus_ix)      # first: what is hidden beside a dialog leaves the dialog alone in the tree, as the page's was
        if self.snap.get('rootedAt') is not None: nodes = rooted_at_the_dialog(nodes, self.snap['rootedAt'])      # the dialog that holds the focus, by its uid (`walked_for`)
        elif behind_a_modal_dialog({'nodes': nodes, 'focusIx': focus_ix}): nodes = rooted_at_the_dialog(nodes)
        return [as_buffered(node) for node in nodes], focus_ix


def boot_nvda():
    """NVDA and its stand-ins, and the emulator's modules that drive it; takes seconds. One to a process: the runtime's, and its sweeper's (sweeper.py)."""
    history = os.environ.get('AE_HISTORY')
    if history: os.environ['AE_HISTORY'] = os.path.abspath(history)      # before NVDA's boot changes the working directory
    import boot
    boot.FAKE_APP_MODULE.__dict__.setdefault('_browseModeRememberedCaretPositions', {})      # what a buffer asks the app module for when a document first has the focus
    import driver, live, livepage, sweep
    modules = types.SimpleNamespace(boot=boot, driver=driver, live=live, livepage=livepage, sweep=sweep)
    if history:      # A11-1137: why each phrase was said (history/); without the option nothing of it is imported
        from .history import start
        start(modules)
    return modules
