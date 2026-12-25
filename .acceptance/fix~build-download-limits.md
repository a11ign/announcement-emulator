A download of the bundle build whose connection hangs is given up after 20 s without data and made again, up to 8 times; git's fetches there are given up after 20 s without data, and end the build. What is downloaded, and the check of its pinned checksum, are unchanged.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_bundle.py' -v
```
