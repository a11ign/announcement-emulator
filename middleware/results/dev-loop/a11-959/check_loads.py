"""Fails where the busy reading of proof.md was not clearly busier than the calm one (loads.json). The figure compared is the 5 minute load average at a reading's end: each reading took about 5 minutes, so it is
the load while it read. The 1 minute figure at the start and the end says little: the load had not built up at the start, and had ended at the end."""
import json, os, sys

CLEARLY = 1.5      # times the calm reading's load
loads = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'loads.json')))
calm, busy = (loads[name]['end']['load'][1] for name in ('calm', 'busy'))
print(f'calm {calm}, busy {busy}: {busy / calm:.2f} times')
if busy < CLEARLY * calm: sys.exit(f'the busy reading was not busy: its load is under {CLEARLY} times the calm one\'s')
