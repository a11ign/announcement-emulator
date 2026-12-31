"""The figures of docs/two-readers-final-a11-933.md, read back from the files beside this one."""
import collections, csv, json, pathlib

HERE = pathlib.Path(__file__).parent


def checked():
    report = json.loads((HERE / "report.json").read_text())
    with open(HERE / "units.csv", newline="") as file: answers = list(csv.DictReader(file))
    apart = {(d["port"], d["channel"], d["number"]) for d in report["differences"] if d["class"] == "caused by a reader"}
    assert report["units"] == {"alike": 42034, "the page": 8804, "not asked of both": 351, "caused by a reader": 42}
    assert report["verdicts"] == {"alike": 50, "varies": 40, "cut by the clock": 26, "apart": 11}
    assert not [d for d in report["differences"] if d["class"] == "candidate"], "every flagged unit was read again"
    assert apart == {(int(a["port"]), a["channel"], int(a["number"])) for a in answers}
    counts, rests = collections.Counter(a["answer"] for a in answers), collections.Counter(a["rests on"] for a in answers)
    assert (counts["the page's time"], rests["inference"]) == (28, 5) and not counts["our reader is wrong"]
    assert min(channel["chance"] for channel in report["how often"].values()) > 0.01
    seconds = report["seconds a page"]
    slower = [port for port, own in seconds["own"]["pages"].items() if own >= seconds["guidepup"]["pages"][port]]
    assert (round(seconds["guidepup"]["overall"]), round(seconds["own"]["overall"]), slower) == (344, 186, [])
    return counts


if __name__ == "__main__": print(dict(checked()))
