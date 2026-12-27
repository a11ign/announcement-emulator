"""A11-1032: dev_loop.sh re-installs the bundle of its home as it reads, and others replay from that home. So from a ticket's worktree it reads in no home of another ticket and none of the Owner's.

    python3 loop_home.py <the script's checkout> <the home>      exit 0, or 2 with the reason and the home to use"""
import os, re, sys

CHECKOUT = re.compile(r'(?:run-t-)?a11-(\d+)', re.I)                                        # a folder that says whose checkout this is
HOME = re.compile(r'(?:(?:dev-loop-)?a11-(\d+)(?:-.+)?|run-t-a11-(\d+))', re.I)             # a folder that says whose home this is
SHARE = '~/.local/share/a11ign'


def ticket_of(path, pattern):
    """The number of the ticket the deepest folder of `path` that names one names, or None."""
    for name in reversed(os.path.realpath(path).split(os.sep)):
        found = pattern.fullmatch(name)
        if found: return int(next(number for number in found.groups() if number))
    return None


def owner_of_home(home):
    """Who the home belongs to, or None where nobody is known to: a ticket's number, or 'Owner'."""
    real = os.path.realpath(home); name = os.path.basename(real)
    # a loop home beside the default one is the Owner's unless its own name says a ticket: what lies above it is nobody's claim
    if os.path.dirname(real) == os.path.realpath(os.path.expanduser(SHARE)) and (name == 'dev-loop' or name.startswith('dev-loop-')):
        found = HOME.fullmatch(name)
        return int(found.group(1)) if found else 'Owner'
    return ticket_of(real, HOME)


def refusal(checkout, home):
    """Why the checkout may not read in this home, or None."""
    ticket, owner = ticket_of(checkout, CHECKOUT), owner_of_home(home)
    if ticket is None or owner in (None, ticket): return None
    whose = "the Owner's loop home" if owner == 'Owner' else f'the loop home of A11-{owner}'
    own = os.path.join(os.path.expanduser(SHARE), f'dev-loop-a11-{ticket}')
    return (f'{os.path.realpath(home)} is {whose}, and this is a worktree of A11-{ticket}: a reading there re-installs the bundle others use. '
            f'Use a home of its own: DEV_LOOP_HOME={own}')


def main(argv):
    why = refusal(*argv)
    if why is None: return 0
    print(f'dev_loop.sh: {why}', file=sys.stderr)
    return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
