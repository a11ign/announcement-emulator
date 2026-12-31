`production_exam.sh read` of fewer than 20 held-out pages takes one reading slot and at most 3 copies, beside another reading; an exam stays alone on both slots; both wait in the line `dev_loop.sh` waits in, and each asks the board for one lease.

The block runs stand-in locks, a stand-in `atomaut` and scope, and a temporary `HOME`: no saved page is opened.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_reading_turn test_production_exam test_next_batch monitor.test_send
```
