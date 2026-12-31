# A memory-limit test that finds no report says how the reading ended (A11-1179)

A copy that leaves no report, or a `copies.log` without exactly one line, or has not ended in time, now fails with its exit code (or that it had not ended), its whole output and its log. The download of the boxes' fonts is tried up to 3 times.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1057_two_copies.py' -k HowACopyEnded -v && pnpm --dir middleware exec rstest run src/box-fonts.test.ts
```
