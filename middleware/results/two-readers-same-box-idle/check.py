"""The figures of docs/two-readers-same-box-idle.md, read back from the files beside this one."""

import collections
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
FIRST_SUBMIT, LAST_END = "2026-12-29T23:51:09Z", "2026-12-30T05:22:58Z"
BOXES = 11


def rows(name):
    with open(HERE / name, newline="") as file:
        return list(csv.DictReader(file))


def checked_idle_figure():
    samples = [row for row in rows("samples.csv") if FIRST_SUBMIT <= row["at"] <= LAST_END]
    read = [row for row in samples if row["idle_boxes_while_jobs_wait"]]
    idle = [int(row["idle_boxes_while_jobs_wait"]) for row in read]
    assert (len(samples), len(read), sum(idle), max(idle)) == (332, 313, 34, 5)
    assert all(int(row["jobs_waiting"]) > 0 for row in read)
    mean = sum(idle) / len(read)
    worst = (sum(idle) + BOXES * (len(samples) - len(read))) / len(samples)
    assert mean < 1 and worst < 1
    return mean, worst


def checked_answer_counts():
    report = json.loads((HERE / "report.json").read_text())
    candidates = {(d["port"], d["channel"], d["number"]) for d in report["differences"] if d["class"] == "candidate"}
    answers = rows("units.csv")
    assert candidates == {(int(a["port"]), a["channel"], int(a["number"])) for a in answers}
    counts = collections.Counter(a["answer"] for a in answers)
    assert (len(answers), counts["not explained"], counts["the page's time"]) == (72, 1, 44)
    assert counts["the page's own script"] == 4 and counts["guidepup's: a Tab before its NVDA has the new document"] == 2
    assert not counts["our reader is wrong"]
    for row in answers:
        assert bool(row["settled by"]) == (row["answer"] == "not explained"), "an open unit names the capture that would settle it"
    return dict(counts)


if __name__ == "__main__":
    print("idle mean %.2f, with every unread sample all idle %.2f" % checked_idle_figure())
    print(checked_answer_counts())
