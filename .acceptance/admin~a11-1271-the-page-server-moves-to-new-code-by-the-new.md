# The page server moves to new code by the new code's own rules (A11-1271)

The follower asks the target commit's own code which homes its `rounds.txt` names, before it moves and after the restart, so a commit may change the form of that file together with the code that reads it.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_follow_service.py' -v
```
