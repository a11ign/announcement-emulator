# A11-1150: a reading's copies take the next page as they come free, slowest first

In a reading with `SHARDS` above 1, each build's pages are a queue that the copies take from when they are free: pages with no time first, then the slowest first by each page's last time. Each page is a run of the corpus of its own. A page whose run died is read again once, by another copy. The reading prints the idle copy-minutes, sends them to the monitoring and names its three slowest pages.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_queue.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_times.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_send.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
sh -n middleware/agreement/dev_loop.sh
```
