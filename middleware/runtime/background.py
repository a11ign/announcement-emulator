"""AE_BACKGROUND (A11-1205), an experiment that is off by default: `nice` lowers the priority of the process that makes the sweeps, so that the reading of a page and the prediction of a focus or a key get a core before
a sweep does. There is no queue and no lock, so nothing can wait for ever or be lost, and idle cores are still used. Measured in results/performance/a11-1205: it does not pay for itself, as a run's sweeps move to its end."""
import os, sys

VARIABLE = 'AE_BACKGROUND'
NICE = 10      # added to the priority the process was started with


def give_way(environ=os.environ):
    """Lowers this process's priority where the switch says so. Called as the process starts: on Linux a priority is a thread's, and the threads made later take it from the one that made them."""
    value = environ.get(VARIABLE)
    if value == 'nice': os.nice(NICE)
    elif value: print(f'{VARIABLE}={value!r} is not known, so it is off: the one value is nice', file=sys.stderr, flush=True)
