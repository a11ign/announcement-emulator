# A11-873: a development pass shares a checked page server, or waits and names the holder

`dev_loop.sh` asked one question of an extra snapshot home's first port, with `curl`: a server that answered was read unchecked, and one that did not answer while a port of the block was held left the pass to end with `Errno 98`, naming nobody. `middleware/agreement/page_ports.py` now decides for each home: start the pass's own server where no port is held; borrow a holder that answers every recorded request of the pages the pass reads as this working tree would; else wait (`DEV_LOOP_PORT_WAIT`, 600 s), name the holder, and end with exit 1. A reading during which a borrowed server was replaced or stopped is not kept.

The command runs real servers on 127.0.0.1 and free ports in 19000-19999. `TheShellsOwnSteps` runs `dev_loop.sh`'s own `serve_extra_homes` and `stop_frozen`: a port held by a server of the same snapshots, one held by something else, and one freed during the wait. All three fail on the base. `AReadingOfABorrowedServer` runs `dev_loop.sh`'s own `read_pages`, browsers stubbed: a reading is kept while the borrowed server stays, and discarded with status 1 where it was stopped; the second fails without that branch.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_ports.py'
```
