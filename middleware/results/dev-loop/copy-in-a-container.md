# A copy in a container beside a copy in a scope (2026-12-31)

Measured on the compute server (16 cores, 128 GB, K3s 1.37.4) with `copy_pod.py` and the image of `copy-image/Containerfile`: 16 development pages in eight copies at once, two pages a copy, Chromium 160.0.8195.19. The direct rounds ran the same command with no cluster and no limit.

| | direct, 5 rounds | containers, 2 rounds |
|---|---|---|
| a round | 182 to 183 s | 193 s and 184 s |
| copies that ended well | 40 of 40 | 16 of 16 |
| lines of speech | 2580 or 2581 | 2580 and 2579 |
| lines that differ between two rounds of the kind, on average | 7.5 | 6.0 |

Between a direct round and one in containers 8.4 lines differ on average. Of the 21 ways to pick five of the seven rounds, 6 set the two groups at least as far apart as the real one, so these rounds do not show a difference that the containers cause. Two rounds are few: a small difference would not be seen.

A run with nothing to do takes 0.8 s in all. With a limit of 200 MiB the kernel ended the one process that grew and the rest of the run went on. With the caller killed (SIGKILL) nothing of the copy was left 1.5 s later, a process in a session of its own included.

Two faults came out only with real pages, and both are tested now:

* The host's language is not in the image. Foresay's runtime ended at once, the tests still passed, and no speech was recorded. The command is given `C.UTF-8`.
* Each container had process numbers of its own, so two copies wrote the fonts' settings under one name. The containers share the computer's numbers.
