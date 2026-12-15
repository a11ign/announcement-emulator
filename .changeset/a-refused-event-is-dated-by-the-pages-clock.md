---
"@a11ign/foresay": patch
---

A replay of a recording is the same on every run. The `error` record the predictor tells for an event whose time is not a number (a recording made on a page that patches its clock) was dated by the wall clock at replay time, so two replays of the same recording differed in its `t`, and the `transcripts` check was red on every middleware pull request. It is now dated by the latest time the pages had given the predictor (a tree's or an accepted event's), as the run itself dated it, which a replay gives back as it was; the wall clock is only the time when nothing has been given yet.
