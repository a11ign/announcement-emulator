# A11-871, step 2 of 2: a killed run leaves no process

The end of its input is all that a process of the runtime's hears of a parent that was killed. The runtime now ends 2 s after its input does, and its sweeper and page readers 1 s after theirs, whatever they are doing (a drain, a sweep, a read). A line that the kill cut short ends them too. (Step 1, a closed page leaves nothing behind, was the pull request before this one.)

The command kills a stand-in parent with SIGKILL and needs no NVDA. The six cases it names fail on the base. The cases of `TheRuntimeAndItsProcesses` run the real runtime, sweeper and readers (idle, booting, mid-sweep, drain with a sweep out) and need NVDA's source: CI's `runtime-nvda` job runs them and fails if they are skipped. To run them by hand, set `EMU_DOWNLOADS` to a layout with the pinned release.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_871_runtime_ends.py' -k AProcessWhoseParentIsKilled -k AnInputThatIsCutShort -k TheWaits -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweeper.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_page_reader.py'
```
