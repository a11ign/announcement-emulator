`tree-record.stream.gz`: the gesture and speech events of the record that nvda-speech-stream's `test/tree-record.mjs` made on a Windows runner with a real NVDA 2026.3.2 and a real Edge, over the page that test
generates (build-nvda run 52668683678, artifact `tree-record`). It holds that page's text and no other (ADR 0047).

Its name does not end in `.jsonl.gz`: every such file under `fixtures` is replayed as a recording of page events.
