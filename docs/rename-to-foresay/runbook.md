# Renaming this repository to `a11ign/foresay` (A11-1229)

The owner's runbook. Nothing in it has been run: the repository still has its old name. What each step rests on is in [uses.md](uses.md).

## Never create the old name again

**Nobody may ever create a repository called `a11ign/announcement-emulator` again, not even for a moment.** GitHub's redirect from the old name ends for good for every old link, clone and commit address. There is no stand-in repository and no shim under the old name.

## Where and how long

* **The held pull request is [#554](https://github.com/a11ign/announcement-emulator/pull/554).** It names `foresay` in Dependabot's two trust policies.

* Run every command on the agents host, as `agent`, in a shell whose `gh` is signed in as an owner of `a11ign`. Renaming needs that; the workers' App cannot do it.
* `pause` and `unpause` are tools of the board's MCP server (`atomaut mcp`).
* **The board is paused for about 10 minutes.** Steps 1 to 9 are one command each. Timed on the agents host on 1 January 2027: reading GitHub 1 to 2 s a call, `git fetch` under 1 s, `atomaut doctor` 22 s, the `arm` job of `auto-arm` 9 to 15 s. The longest wait is the 5 minutes between step 2 and step 9. The rest of the 10 is for reading and copying.
* **Stop rule:** if a step does not pass and the board has been paused for 20 minutes, [go back](#going-back). That leaves 10 of the 30 minutes for it.
* Runs that are already working go on. Nothing here touches a worktree's files, branches or commits.

## Before the board is paused

| | Command | Passes when |
|---|---|---|
| B1 | `gh pr view 533 -R a11ign/announcement-emulator --json state --jq .state` | `MERGED`: the arming policy takes both names |
| B2 | `gh pr view 554 -R a11ign/announcement-emulator --json reviewDecision,labels,autoMergeRequest --jq '[.reviewDecision, .labels[].name, .autoMergeRequest == null]'` | `APPROVED`, `hold:after-rename` and `true` (not armed) |
| B3 | `gh pr checks 554 -R a11ign/announcement-emulator --required` | every check `pass` |
| B4 | `gh api graphql -f query='{repository(owner:"a11ign",name:"announcement-emulator"){mergeQueue(branch:"main"){entries{totalCount}}}}' --jq .data.repository.mergeQueue.entries.totalCount` | `0` |
| B5 | the command under this table | `0`: a run queued before the rename may still hold the old name |
| B6 | `gh api repos/a11ign/foresay` | `404` |
| B7 | the second command under this table | the old address twice. `claude` is the login the inventory's example names (`control`, `ansible/compute/inventory.example.yml`); use yours if it differs. `sudo` may ask for its password. **Not run on that server.** If it does not pass, do not pause |

B7's command, under the table too, shows before anything is paused that step 4 can be run:

```sh
ssh -t claude@"$(cat ~/.config/a11ign/compute-server)" 'sudo -u foresay sh -c "set -e; for c in /home/foresay/repo /home/foresay/.local/share/a11ign/frozen-pages-service/announcement-emulator; do git -C \$c remote get-url origin; done"'
```

B5's command:

```sh
gh run list -R a11ign/announcement-emulator -L 50 --json workflowName,status --jq '[.[] | select(.status != "completed" and (.workflowName == "auto-arm" or .workflowName == "dependabot-auto"))] | length'
```

If 554 is behind `main` or no longer approved, that is mended first, while the board runs.

Then record the worktrees that hold commits nobody has pushed (6 s):

```sh
R=~/repos/announcement-emulator; git -C $R worktree list --porcelain | awk '/^worktree /{w=$2} /^HEAD /{print w, $2}' | while read -r w h; do n=$(git -C $R rev-list --count "$h" --not --remotes); [ "$n" = 0 ] || echo "$w $h $n"; done > ~/foresay-rename-unpushed.before
```

## The steps

### 1. Pause the board

```
pause {"confirm": true}
```

* **Passes:** it answers `paused the board: it starts no new run`.
* **Back:** `unpause {}`.

### 2. Rename, and repoint the main clone

One command: between the two, the board could hold the clone or make a second one. Note the time: step 9 waits for it.

```sh
gh api -X PATCH repos/a11ign/announcement-emulator -f name=foresay --silent && git -C ~/repos/announcement-emulator remote set-url origin https://github.com/a11ign/foresay.git && date
```

* **Passes:** `gh api repos/a11ign/foresay --jq .id` prints `1423581964`, and `git -C ~/repos/announcement-emulator remote get-url origin` prints `https://github.com/a11ign/foresay.git`. Every ticket's worktree shares that setting.
* **Back:** [go back](#going-back). If the rename worked and `set-url` did not, run `set-url` alone.

### 3. Repoint the page service's clone on agents

```sh
c=~/.local/share/a11ign/frozen-pages-service/announcement-emulator; git -C $c remote set-url origin https://github.com/a11ign/foresay.git && git -C $c fetch -q origin && systemctl --user is-active announcement-emulator-frozen-pages.service
```

* **Passes:** it prints `active`.
* **Back:** the same `set-url` with `https://github.com/a11ign/announcement-emulator.git`.

### 4. Repoint the compute server's two clones, and check it still fetches

The login is the one B7 tried. **This command has not been run on that server;** only its quoting was tried, on two scratch clones.

```sh
ssh -t claude@"$(cat ~/.config/a11ign/compute-server)" 'sudo -u foresay sh -c "set -e; for c in /home/foresay/repo /home/foresay/.local/share/a11ign/frozen-pages-service/announcement-emulator; do git -C \$c remote set-url origin https://github.com/a11ign/foresay.git; git -C \$c fetch -q origin; git -C \$c remote get-url origin; done"'
```

Then check it the way a pass is handed in, with `foresay-server`. `submit` first fetches in the server's clone, and then refuses a commit that is on no branch, so no pass is started.

```sh
foresay-server submit rename-check 0000000000000000000000000000000000000000 --only 00000 --before own1-oldclock
```

* **Passes:** the first command prints the new address twice, and the second prints `foresay-gate: 0000000000000000000000000000000000000000 is in no branch of the repository`. Anything else, or a command that cannot be run: do not unpause, [go back](#going-back). On 1 January 2027, before the rename, the second printed that line and left no pass.
* **Back:** the first command with `https://github.com/a11ign/announcement-emulator.git`.

### 5. Write the new name in `host.json`

```sh
sed -i.before-foresay 's#"a11ign/announcement-emulator"#"a11ign/foresay"#' ~/.atomaut/host.json
```

* **Passes:** all three of these.
  * `grep -c '"a11ign/foresay"' ~/.atomaut/host.json` prints `1`.
  * `atomaut doctor 2>&1 | grep -E '^ *(FAIL|WARN) .*(clone|origin)'` prints nothing, as it did on 1 January 2027 before the rename.
  * `ls -d ~/repos/foresay` says there is no such folder: the board made no second clone.
* A hold the board put on the repository is looked for in step 9.
* **Back:** `sed -i 's#"a11ign/foresay"#"a11ign/announcement-emulator"#' ~/.atomaut/host.json`. Do not copy the `.before-foresay` file back: the board may have written to `host.json` since.

### 6. Try a push from a ticket's worktree, as the workers' App, without pushing

`GH_CONFIG_DIR` is the one a worker's shell has, so that `gh` answers git as the App.

```sh
GH_CONFIG_DIR=/home/agent/workers/gh git -C "$(git -C ~/repos/announcement-emulator worktree list --porcelain | sed -n 's/^worktree //p' | grep '/repos/.tickets/' | head -n 1)" push --dry-run origin origin/main:refs/heads/a11-1229-trial
```

* **Passes:** `To https://github.com/a11ign/foresay.git` and `[new branch]`, with no refusal and no `This repository moved`.
* **Back:** nothing was written.

### 7. Start `auto-arm` by hand

The merge queue and this mint have not been tried on a renamed repository. The `arm` job may fail without turning the run red, so the command reads its token step, in each run started since: other dispatches of `auto-arm` skip the `arm` job and print nothing.

```sh
since=$(date -u +%Y-%m-%dT%H:%M:%SZ); gh workflow run auto-arm.yml -R a11ign/foresay --ref main && sleep 60 && for i in $(gh run list -R a11ign/foresay -w auto-arm.yml -e workflow_dispatch -L 30 --json databaseId,createdAt --jq ".[] | select(.createdAt >= \"$since\") | .databaseId"); do gh run view "$i" -R a11ign/foresay --json jobs --jq '.jobs[] | select(.name == "arm") | .steps[] | select(.name | startswith("Mint")) | .conclusion'; done
```

* **Passes:** `success`. An empty answer means the run has not ended: run the part from `for` again, in the same shell.
* **Back:** [go back](#going-back).

### 8. Release the held pull request

```sh
gh pr edit 554 -R a11ign/foresay --remove-label hold:after-rename
```

* **Passes:** about a minute later, the command below shows `"state": "MERGED"`, `"isInMergeQueue": true` or an `autoMergeRequest` that is not `null`; and `grep -c '"repo":"a11ign/foresay"' ~/.local/state/atomaut/events/queue.jsonl` is above `0`. Do not wait for the merge.
  ```sh
  gh api graphql -f query='{repository(owner:"a11ign",name:"foresay"){pullRequest(number:554){state isInMergeQueue autoMergeRequest{enabledAt}}}}' --jq .data.repository.pullRequest
  ```
* **Back:** the label first, so that nothing arms it again, then out of the queue. An error from either of the last two means there was nothing for it to undo.
  ```sh
  gh pr edit 554 -R a11ign/foresay --add-label hold:after-rename; gh pr merge 554 -R a11ign/foresay --disable-auto; gh api graphql -f query='mutation($id:ID!){dequeuePullRequest(input:{id:$id}){clientMutationId}}' -f id="$(gh pr view 554 -R a11ign/foresay --json id --jq .id)"
  ```

### 9. Unpause the board

Not before 5 minutes have passed since step 2: the board keeps the `origin` it has read for that long. Then ask `check_in` whether it holds the repository: a check of the board's inside those 5 minutes would have compared the old `origin` with the new name. If it does, `release_repo {"repo": "announcement-emulator", "confirm": true}`.

```
unpause {}
```

* **Passes:** `check_in` shows the board not paused and no held repository. Where a ticket of this repository is queued and a place is free, it starts.
* **Back:** `pause {"confirm": true}`.

## Afterwards

* **No work lost** (prints nothing):
  ```sh
  while read -r w h n; do git -C "$w" merge-base --is-ancestor "$h" HEAD 2>/dev/null || echo "LOST $w $h"; done < ~/foresay-rename-unpushed.before
  ```
  A line means the worktree is gone or no longer holds that commit. For a ticket that has ended since the record it is its worktree being cleared, and a run that rebased or amended shows too: look at the ticket. A push made during the rename goes through the redirect (tried on a scratch repository).
* **The merge queue:** `gh pr view 554 -R a11ign/foresay --json state --jq .state` prints `MERGED`. If the queue does not move, that is the one thing no trial could try: [go back](#going-back).
* **npm:** nothing is published or renamed by this. Before the first publish, the trusted-publisher entry names repository `a11ign/foresay` and workflow `release.yml`, and `repository` in `middleware/package.json` names the new address.
* File the ticket [below](#the-later-ticket).

## Going back

With the board paused, in this order:

1. `gh api -X PATCH repos/a11ign/foresay -f name=announcement-emulator --silent && git -C ~/repos/announcement-emulator remote set-url origin https://github.com/a11ign/announcement-emulator.git && date`
2. The old address in the clones of steps 3 and 4, if those steps ran.
3. The back command of step 5, if that step ran.
4. The back command of step 8, if that step ran. If 554 has merged, revert it with a pull request: its two Dependabot policies name `foresay` only.
5. 5 minutes after the first command, ask `check_in` whether the board holds the repository, release it as in step 9, and `unpause {}`.

`auto-arm` takes both names, so it needs nothing. Renaming back has not been tried.

## The later ticket

To file after the rename.

> **Foresay's repository is named by its new name where the old one still works**
>
> The repository is `a11ign/foresay` (A11-1229). The old name is still written where GitHub's redirect carries it.
>
> * `a11ign/foresay`: `repository` in `middleware/package.json`; `REPOSITORY_FILES` in `middleware/src/user-docs.test.ts` with the links it holds; the READMEs and `CLAUDE.md`; `SERVICE_SOURCE` in `middleware/agreement/frozen_pages.sh`; the repository that `gh run rerun`, `gh release download` and `gh run download` are given in `middleware/agreement/macos_shards.py` and `middleware/docs/`; the comment in `release.yml` about the npm entry; "What these decisions leave undone" in `docs/release-decisions.md`; and the old name out of `.github/chainguard/auto-arm.sts.yaml` and its test.
> * `a11ign/control`: the address in `ansible/compute-server.yml` and its test. The task has `update: false`, so check whether it repoints a clone that is there already.
> * `a11ign/a11ign`: the row in `SECURITY.md`.
>
> Acceptance: `git grep -I 'a11ign/announcement-emulator'` finds only history (`results`, `.acceptance`, changelogs, old decisions and this folder). The local folder and the board's `clones` key keep their names: whether they ever change is the owner's to raise, when no ticket of this repository is under way.

## Never create the old name again

**No repository called `a11ign/announcement-emulator`, ever.** It would end the redirect for every old link, clone and commit address.
