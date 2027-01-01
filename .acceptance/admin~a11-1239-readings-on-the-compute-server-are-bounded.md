A pass started inside a lease of `atomaut budget run` is held to that lease with the copies beside it: it runs in a slice below the caller's that has the caller's `MemoryMax`, its scope ends with what the caller's ends with, and at the cap it ends whole with 137. With no lease it starts as before.

The `Leased` tests make real systemd scopes and skip where none can be made. The `LeaseSlice` tests make none.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest -v test_pass_scope.LeaseSlice test_pass_scope.Leased
```
