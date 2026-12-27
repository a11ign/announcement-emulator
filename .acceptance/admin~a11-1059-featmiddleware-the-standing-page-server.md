# A11-1059: the standing page server serves every development page

`announcement-emulator-frozen-pages.service` serves every home `middleware/results/dev-loop/rounds.txt` names, beside its own, each at the ports its `serve.json` records. `frozen_pages.sh check-pages` says of each development page whether it answers.

The blocks run on generated pages, on 127.0.0.1, under a `HOME` of the test's own. They need no saved page of a third party. In order: two homes and a broken third; a reading that finds every home up and starts no server; the check command naming a page that does not answer; the follower; and `record` on a home the service serves.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_standing_homes.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_ports.py' -k StandingServer -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_check_pages.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_follow_service.py' -k MovingEveryHome -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages_service.py' -k AHomeTheServiceStandsIn -v
```
