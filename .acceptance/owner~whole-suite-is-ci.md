# The whole Python suite is run by CI, not on the agents host

`CLAUDE.md` tells a worker to run the test modules its change reaches and to leave the whole suite to CI.

Acceptance:

```bash
grep -q "The whole Python suite is CI's" CLAUDE.md
```

Mutation: none -- words only; no code or test changes.
