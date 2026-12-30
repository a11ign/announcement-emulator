# A11-1145: `production_exam.sh read frozen` refuses a host pages file that is not the exam's

`read frozen` reads the pages `$FROZEN_HOME/frozen-pages-real.json` lists. It now refuses, before anything is removed or written, a file whose addresses differ from `$EXAM_RESULTS/frozen-pages.json` (default `middleware/results/$EXAM`), and prints the `production_exam.py cut-to-exam` command that cuts the host's file to the exam's pages. A wide set commits no such file and is not checked.

no-release: only the measuring tools in `middleware/agreement/` change, which are not part of the published package.

The last step reads the exam homes of the agents host and writes nothing; elsewhere it says that it was skipped.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_scope.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page_repeat.py'
bash -c 'H="$HOME/.local/share/a11ign"; if [ ! -f "$H/production-exam-8/frozen-pages-real-all.json" ]; then echo "host checks skipped: the exam homes are not on this host"; exit 0; fi; check() { python3 -B middleware/agreement/production_exam.py refuse-other-pages "$H/$1" "middleware/results/$2/frozen-pages.json" "$H/${1%/*}/serve.json"; }; for p in production-exam production-exam-2 production-exam-3 production-exam-3-steady:production-exam-3 production-exam-4 production-exam-4-a11-765 production-exam-5 production-exam-5-a11-805:production-exam-5 production-exam-6 production-exam-7 production-exam-8; do check "${p%%:*}/frozen-pages-real.json" "${p##*:}" || { echo "refused: ${p%%:*}"; exit 1; }; done; check production-exam-8/frozen-pages-real-all.json production-exam-8 2>/dev/null; [ $? -eq 1 ] && echo "host checks: every home matches its exam, and the old list of exam 8 is refused"'
```
