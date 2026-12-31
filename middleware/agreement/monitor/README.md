# Reporting what readings do (A11-1062)

A computer that reads pages with the reading tools here (`dev_loop.sh`, `production_exam.sh read`) can report its work, speed and errors to a monitoring store, shown on the Grafana dashboard **Foresay**. **It is off unless a settings file names an address.** It is not part of the `@a11ign/foresay` package, which never sends anything by itself.

## Settings

`~/.config/a11ign/foresay-monitor.json`, or the file `FORESAY_MONITOR` names:

```json
{ "name": "agents", "address": "http://127.0.0.1" }
```

- `address`: the store's host. Figures go to port 8428 (Prometheus remote write), lines to 9428 (JSON lines). `metrics` and `logs` override either with a whole URL.
- `name`: what this computer is called (`host`): letters, digits, `.` and `-`.
- `"alwaysReading": true`: a computer that does nothing but read. It then shows red 10 minutes after it stops reading.

**To add a computer**, give it this file with the address and its name. Nothing is installed or enabled: a reading starts the sender, which ends once no reading is left.

## What is sent

Each figure but an exam's score has the label `host`. Figures are sent every 15 s while a pass runs.

| figure | what |
|---|---|
| `foresay_copies_running{chromium}` | copies of the browser running |
| `foresay_pages_total{result,chromium}` | pages `read` and `failed`, counted once their copy is kept. A page is `read` where its test passed, or failed only the check of its text field (`toHaveValue`, `toContainText`): typing is the walk's last step, so the page was read. The Playwright report still shows the failed test |
| `foresay_page_seconds_total{chromium}`, `foresay_page_longest_seconds` | time on pages |
| `foresay_copy_memory_bytes` | peak memory of the largest copy of the reading |
| `foresay_readings{state}` | readings `running` and `waiting` |
| `foresay_info{chromium,version,commit}` | browser build, Foresay version and commit |
| `foresay_figure_percent`, `foresay_coverage_percent`, `foresay_misses` `{chromium,set,source}` | after a score, stamped with the time it was scored. `source="pass"`: a full development pass, `set` each set it sums, `combined` and `secondary`. `source="exam"`: an exam, `set` its name |
| `foresay_figure_valid{chromium}` | 0 where pages were lost |
| `foresay_idle_copy_minutes{chromium}` | for each kept build of a reading whose copies take pages from a queue (A11-1150): the copy-minutes no page used, stamped with the time it was kept. The builds are read side by side (A11-1194), so the reading's whole figure is told of the build whose page ended last and 0 of the others: add the builds up |
| `foresay_pass_open` | 1 while a reading runs, 0 once it has ended |
| `foresay_errors_total{kind}` | failures |
| `foresay_lost_total{what,reason}` | figures and lines lost, told once the address answers again. `reason` is `not-sent` (the address refused, failed or did not answer in time), `word-refused` (a name or value the gate does not allow) or `unreadable` (an event that could not be read) |

A line for each failure (`unit` `foresay`, `level` `error`, `event` the kind), for example `list-empty page=18171 list=landmarks chromium=160.0.8195.19 pass=owner-13`:

| kind | when |
|---|---|
| `browser-crashed`, `browser-not-started` | the page's test says so |
| `page-timed-out` | the page's test ran out of time |
| `memory-limit` | a page's tab was over its limit, or a copy had a process killed and was read again or refused |
| `list-empty` | a list of the load sweep is empty though the same report shows the page has such elements |
| `page-failed` | a page failed for another reason |
| `reading-discarded` | a reading was spoiled or refused, or a pass that had started a copy failed or was killed. One line a pass, with the first reason |
| `copy-stopped-answering` | a living copy gave no sign for 5 minutes, or a copy ended and its reporter never said it had |

## What was lost

Each loss is a line of `~/.local/share/a11ign/foresay-monitor/sender.log`: the time, `what`, `reason`, the count, and the event's kind with the names of the refused words (`word-refused`), the exception's class (`unreadable`), or its class and the HTTP status (`not-sent`). It holds no value of an event and no exception's message. Past 256 KB it is renamed to `sender.log.1`. It stays on the computer: it is not the journal.

## An exam's score

`production_exam.sh score` sends the agreement, coverage and misses of the frozen Linux reading of each Chromium build, once the score is whole. A score that is stopped or fails sends none, and neither does an old walk's. Only these totals leave: no page, address or word of an exam, and nothing of how one page did. The series names the exam and the build, not the computer, so a score recorded again is the same figure.

## What is never sent

No page address, page text, speech or error message (ADR 0047). A page is named by the port of a saved page, else by its place in the set. Each label and word must be on the list in `gate.py` and match its pattern; anything else is dropped and counted as lost.

## A test never reports

A test that names a reading's scripts imports `../quiet_monitoring.py`, which gives what it starts a settings file that is not there and a folder of passes and state of its own (`FORESAY_MONITOR_HOME`); `test_quiet.py` fails for a module that does not. `python3 middleware/agreement/monitor/quiet_suite.py` runs the whole suite in a home folder whose settings name a stand-in store and fails where that store is sent anything.

## A reading is never slowed or failed

A reading only appends short lines to files under `~/.local/share/a11ign/foresay-monitor/passes/`. One sender for the computer, in a scope of its own, sends them, with a limit of 10 s on each request. What cannot be sent is dropped and counted, not sent later.

**Red:** a computer whose last `foresay_pass_open` is 1 and is more than 600 s old is red on the dashboard: it, its network or its sender stopped while reading.

## The dashboard

`foresay.dashboard.json` (title "Foresay", uid `foresay`) asks the data sources `victoriametrics` and `victorialogs`. Copy it into the dashboards folder of the installed monitoring stack, where Grafana's file provider finds it. Remove the file to remove the dashboard.
