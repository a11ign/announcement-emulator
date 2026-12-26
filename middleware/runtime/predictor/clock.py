"""The predictor (predictor.py): the clock it reads, and what a time is. Every part of it reads `clock.time`, so that a run that is recorded or replayed replaces it here (main.py, replay.py)."""
import math, time


def is_time(t):
    """Whether `t` is a time that events can be ordered by: a finite number (a boolean is not one, and neither is a string that reads as one)."""
    return type(t) is int or (type(t) is float and math.isfinite(t))      # an int is finite however large: `math.isfinite` would raise for one
