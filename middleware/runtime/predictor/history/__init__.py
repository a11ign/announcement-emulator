"""A11-1137: why each phrase was said, written beside the run. Off unless `AE_HISTORY=<folder>` is set: `boot_nvda` (../nvda.py) imports this only then, so that a run without it wraps and watches nothing.

It changes no phrase and adds nothing to a record or a message of the runtime. What a row holds, and what it cannot say, is in middleware/results/dev-loop/history.md."""
import os, sys
from .output import HistoryError, Output, read

__all__ = ['HistoryError', 'read', 'start']


def start(modules):
    """Writes the history of this process to the folder `AE_HISTORY` names. `modules` is what `boot_nvda` answers. A history that cannot be kept is said once, and the run goes on without one."""
    output = None
    try:
        from .hooks import install
        output = Output(os.environ['AE_HISTORY'])
        install(modules, output)
    except Exception as e:
        if output: output.end()      # what was wrapped before the failure writes nothing
        print(f'history: not kept: {type(e).__name__}: {e}', file=sys.stderr, flush=True)
