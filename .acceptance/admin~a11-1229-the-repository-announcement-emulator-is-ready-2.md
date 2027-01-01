# The owner's runbook for renaming the repository to `foresay` (A11-1229, step 2 of 2)

`docs/rename-to-foresay/runbook.md` gives the order of the rename, one command for each step, how each is checked and how to go back. Nothing is renamed.

Acceptance:

```bash
node -e 'const s=require("fs").readFileSync("docs/rename-to-foresay/runbook.md","utf8"),n=(r)=>(s.match(r)||[]).length;require("assert").deepStrictEqual([n(/^### [1-9]\. /gm),n(/\*\*Passes:\*\*/g),n(/\*\*Back:\*\*/g),n(/Never create the old name again/g)],[9,9,9,2]);require("assert").doesNotMatch(s,/\bHELD\b/);const a=require("assert"),four=s.slice(s.indexOf("\n### 4. "),s.indexOf("\n### 5. "));a.match(s,/\| B7 \|[\s\S]*?### 1\. /);a.match(four,/remote set-url origin[\s\S]*?foresay-server submit rename-check 0{40}[\s\S]*?\*\*Passes:\*\*[\s\S]*?do not unpause/);a.doesNotMatch(four,/carry on/)'
node --test middleware/src/ci-shape.test.ts
```
