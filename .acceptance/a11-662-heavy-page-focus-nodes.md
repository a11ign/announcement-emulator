# A11-662: a focus move keeps the DOM node the browser named, and says when each answer came

When the wait for a focus move's resolution ends with the DOM node answered and the role and name not, the move is told with the node (`resolution` `node`); an answer that comes after the move was told does not write to it; the move carries `resolveMs` and `readInFlight`; `count_nodes.py` counts moves with and without a node from a recording. The tests use a stand-in browser, so no browser is needed.

no-release: the runtime bundle (Python) only; nothing of the published package changes.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_resolution_wait.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_cdp.py'
f=$(mktemp) && python3 -c "import json,sys; [print(json.dumps({'k':'page','body':{'e':'focusin','pageUrl':'http://x/',**m}})) for m in ({'backendNodeId':1,'resolution':'node'},{'resolution':'timeout','readInFlight':True,'resolveMs':{'element':4.0}})]" > "$f" && python3 middleware/results/heavy-page-nodes/count_nodes.py "$f" | grep -q '1 of 2 with a node'; rm -f "${f:?}"
```
