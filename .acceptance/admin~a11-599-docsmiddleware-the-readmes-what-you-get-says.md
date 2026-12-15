# A11-599: the middleware README says a report names the events it could not tell

`middleware/README.md`, "What you get", now says that when some of a test's events could not be told, the text attachment says how many and why, the JSON attachment lists them under `lostEvents`, and `run.json` counts them for each worker and in total. It also says that a runtime that stops before the end of a run does not count them. Documentation only: the report itself is A11-591's code and is unchanged.

The first four lines read that section alone and fail on the base, where it says none of this. The last two install the package and run the test that reads the README's required wording, which passes on the base and here.

Acceptance:
```bash
awk '/^## What you get/{on=1;next} /^## /{on=0} on' middleware/README.md | grep -q 'lostEvents'
awk '/^## What you get/{on=1;next} /^## /{on=0} on' middleware/README.md | grep -q 'run\.json'
awk '/^## What you get/{on=1;next} /^## /{on=0} on' middleware/README.md | grep -qi 'could not be told'
awk '/^## What you get/{on=1;next} /^## /{on=0} on' middleware/README.md | grep -q 'events may be missing'
pnpm --dir middleware install --frozen-lockfile
pnpm --dir middleware exec rstest run src/package-files.test.ts
```
