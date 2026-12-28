"""Ports on 127.0.0.1 that a test holds until it ends, for a page server it starts to bind (A11-1087). A port that is only looked at and let go is anybody's until the server binds it.

    python3 held_ports.py take    takes free ports of the same range all the time, to run the tests beside (until it is stopped)

A port is held by a socket bound without SO_REUSEADDR, which gets the option after the bind and never listens. On Linux an ordinary bind of it is then refused, while a server
that sets SO_REUSEADDR itself (every http.server does) binds and listens beside it, and page_ports.is_held answers "free" until something listens. A program that sets
SO_REUSEADDR and binds the port by its number can still take it: only a listening socket stops that."""
import errno, random, socket, sys, time

BIND = '127.0.0.1'
FIRSTS = range(19000, 19900)      # outside every block the repository serves from
MOST_TAKEN = 300


def hold(port):
    """A socket that holds the port; OSError where another socket has it."""
    holder = socket.socket()
    try: holder.bind((BIND, port))
    except OSError:
        holder.close()
        raise
    holder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    return holder


def hold_all(ports):
    """A holder for each port, or None with none held where one of them is taken."""
    holders = []
    for port in ports:
        try: holders.append(hold(port))
        except OSError as e:
            for holder in holders: holder.close()
            if e.errno != errno.EADDRINUSE: raise
            return None
    return holders


def block(test, size):
    """The first of `size` ports in a row, all held until the test's cleanup."""
    while True:
        first = random.randrange(FIRSTS.start, FIRSTS.stop)
        holders = hold_all(range(first, first + size))
        if holders is None: continue
        for holder in holders: test.addCleanup(holder.close)
        return first


def take():
    """Binds and listens on free ports of the range, as an ordinary program would, and lets some go: up to MOST_TAKEN at once."""
    taken = []
    print('taking', flush=True)
    while True:
        listener = socket.socket()
        try:
            listener.bind((BIND, random.randrange(FIRSTS.start, FIRSTS.stop)))
            listener.listen(1)
            taken.append(listener)
        except OSError: listener.close()      # another has it: the next draw
        if len(taken) > MOST_TAKEN: taken.pop(random.randrange(len(taken))).close()
        time.sleep(0.001)


if __name__ == '__main__':
    if sys.argv[1:] != ['take']: sys.exit('usage: held_ports.py take')
    take()
