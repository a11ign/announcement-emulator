# announcement-emulator

## Checking a fix to Foresay (A11-876)

* Fix and test on the failing pages: `middleware/agreement/dev_loop.sh <out> --only <ports | worst:<n> | cause:<name>>`, or `replay_pass.sh` with the same `--only` where the change is the predictor's alone.
* One full pass (`--full "<why>"`) after a batch of fixes, made by the Owner or by a ticket that says so.
* A ticket's acceptance asks for its pages' before and after, not for a new figure.
* The keep rule (`dev_loop.py keep`) judges the batch's full pass, not each fix.

How the loop works: [middleware/results/dev-loop/README.md](middleware/results/dev-loop/README.md) and [replay.md](middleware/results/dev-loop/replay.md).
