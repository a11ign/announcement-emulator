"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_host_network.py   (from the repository root)

host_network.py with stand-in connections and a stand-in clock: no socket is opened (A11-967)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import host_network


def refusal_of(*taken):
    """What `refusal` says when connection i takes `taken[i]` seconds, None for one that fails; those not given take 10 ms."""
    taken = [*taken, *[0.01] * (host_network.TRIES - len(taken))]
    now = [0.0]

    def connection():
        seconds = taken.pop(0)
        if seconds is None: raise OSError
        now[0] += seconds

    found = host_network.refusal(connection, clock=lambda: now[0])
    assert not taken, 'every connection is tried'
    return found


class Check(unittest.TestCase):
    def test_all_quick_passes(self):
        self.assertIsNone(refusal_of(0.02, 0.999))

    def test_one_slow_refuses_and_gives_the_times(self):
        self.assertIn('0.010 s, 1.000 s, 0.010 s', refusal_of(0.01, 1.0))

    def test_one_failed_refuses(self):
        self.assertIn('failed, 0.010 s', refusal_of(None))


if __name__ == '__main__': unittest.main()
