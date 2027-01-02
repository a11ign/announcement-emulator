---
"@a11ign/foresay": patch
---

`foresay record <address> --output <file>` keeps what is predicted in a file readable by its owner alone, with typed text masked, and `foresay replay <file>` prints it again. `--with-input` keeps the engine's rows too, so that `--recompute` can make new predictions. The SDK has `launch({ recording })`, `readRecording` and `replayRecording`. Nothing changes for a session that is not recorded.
