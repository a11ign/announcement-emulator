# A11-1132: a same-box comparison of the two readers, and the idle boxes while its jobs waited

The note is `docs/two-readers-same-box-idle.md`; the samples, the report and the units' answers are in `middleware/results/two-readers-same-box-idle/`. The run needed 11 boxes and is not part of the block, which checks the note's figures against the committed files.

Acceptance:

```bash
python3 middleware/results/two-readers-same-box-idle/check.py
```
