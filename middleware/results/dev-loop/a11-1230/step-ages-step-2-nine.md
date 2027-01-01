# A11-1230 step 2: the page's age at each step, the nine changing pages

`before`: step 1's walk with a log of when each kind began (branch `owner-trial/a11-1230-step2-before`, pass `a11-1230-s2-before-all`). `after`: passes `a11-1230-s2-nine-3` (commit a553cc7e) and, for 18170 and 18109, `a11-1230-s2-check3` (c312b79e). The table for every page is read from `a11-1230-s2-final-all2`.

| Page | Build | Step | Box f1, s | Box f2, s | before, s | after, s | Why over 100 ms |
|---|---|---|---|---|---|---|---|
| 18104 | 159.0.8154.6 | lists | 26.2 | 26.4 | 62.5 | 28.7 | the walk came to the step after its age |
| 18104 | 159.0.8154.6 | heading list | 26.2 | 26.4 | 67.5 | 34.4 | the walk came to the step after its age |
| 18104 | 159.0.8154.6 | landmark list | 30.3 | 30.9 | 68.8 | 35.8 | the walk came to the step after its age |
| 18104 | 159.0.8154.6 | link list | 32.9 | 33.7 | 69.8 | 36.9 | the walk came to the step after its age |
| 18104 | 159.0.8154.6 | formField list | 44.8 | 45.4 | 73.2 | 44.8 |  |
| 18104 | 159.0.8154.6 | list list | 50.4 | 51.4 | 74.9 | 50.4 |  |
| 18104 | 159.0.8154.6 | frame list | 53.6 | 55.5 | 75.8 | 53.7 |  |
| 18104 | 159.0.8154.6 | graphic list | 54.5 | 56.2 | 76.1 | 54.5 |  |
| 18104 | 159.0.8154.6 | first Tab | 58.8 | 60.4 | 93.0 | 74.0 | the walk came to the step after its age |
| 18104 | 159.0.8154.6 | Tab 2 | 59.3 | 61.1 | 93.2 | 74.2 | the walk came to the step after its age |
| 18104 | 159.0.8154.6 | Escape | 1.8 | 1.9 | 3.3 | 1.9 |  |
| 18104 | 159.0.8154.6 | typing | 6.5 | 6.6 | 3.5 | 6.5 |  |
| 18104 | 160.0.8195.19 | lists | 26.2 | 26.4 | 62.5 | 28.7 | the walk came to the step after its age |
| 18104 | 160.0.8195.19 | heading list | 26.2 | 26.4 | 67.3 | 34.4 | the walk came to the step after its age |
| 18104 | 160.0.8195.19 | landmark list | 30.3 | 30.9 | 68.7 | 35.6 | the walk came to the step after its age |
| 18104 | 160.0.8195.19 | link list | 32.9 | 33.7 | 69.5 | 36.7 | the walk came to the step after its age |
| 18104 | 160.0.8195.19 | formField list | 44.8 | 45.4 | 72.8 | 44.8 |  |
| 18104 | 160.0.8195.19 | list list | 50.4 | 51.4 | 74.6 | 50.4 |  |
| 18104 | 160.0.8195.19 | frame list | 53.6 | 55.5 | 75.4 | 53.7 |  |
| 18104 | 160.0.8195.19 | graphic list | 54.5 | 56.2 | 75.7 | 54.5 |  |
| 18104 | 160.0.8195.19 | first Tab | 58.8 | 60.4 | 92.7 | 73.8 | the walk came to the step after its age |
| 18104 | 160.0.8195.19 | Tab 2 | 59.3 | 61.1 | 93.0 | 74.0 | the walk came to the step after its age |
| 18104 | 160.0.8195.19 | Escape | 1.8 | 1.9 | 3.3 | 1.9 |  |
| 18104 | 160.0.8195.19 | typing | 6.5 | 6.6 | 3.5 | 6.5 |  |
| 18107 | 159.0.8154.6 | lists | 48.2 | 48.8 | 6.8 | 48.2 |  |
| 18107 | 159.0.8154.6 | heading list | 48.2 | 48.8 | 31.4 | 71.3 | the walk came to the step after its age |
| 18107 | 159.0.8154.6 | landmark list | 60.3 | 61.0 | 36.9 | 76.6 | the walk came to the step after its age |
| 18107 | 159.0.8154.6 | link list | 62.2 | 62.9 | 37.6 | 77.3 | the walk came to the step after its age |
| 18107 | 159.0.8154.6 | formField list | 83.0 | 83.8 | 45.7 | 84.6 | the walk came to the step after its age |
| 18107 | 159.0.8154.6 | list list | 90.1 | 90.9 | 49.6 | 90.1 |  |
| 18107 | 159.0.8154.6 | frame list | 93.4 | 94.4 | 50.5 | 93.4 |  |
| 18107 | 159.0.8154.6 | graphic list | 93.9 | 95.0 | 50.8 | 94.0 |  |
| 18107 | 159.0.8154.6 | first Tab | 106.3 | 108.0 | 97.8 | 140.2 | the walk came to the step after its age |
| 18107 | 159.0.8154.6 | Tab 2 | 106.9 | 108.5 | 98.0 | 140.6 | the walk came to the step after its age |
| 18107 | 159.0.8154.6 | Escape | 3.0 | 3.0 | 3.4 | 3.0 |  |
| 18107 | 159.0.8154.6 | typing | 8.0 | 8.1 | 3.5 | 8.1 |  |
| 18107 | 160.0.8195.19 | lists | 48.2 | 48.8 | 6.8 | 48.2 |  |
| 18107 | 160.0.8195.19 | heading list | 48.2 | 48.8 | 30.1 | 70.2 | the walk came to the step after its age |
| 18107 | 160.0.8195.19 | landmark list | 60.3 | 61.0 | 35.4 | 75.2 | the walk came to the step after its age |
| 18107 | 160.0.8195.19 | link list | 62.2 | 62.9 | 36.0 | 75.9 | the walk came to the step after its age |
| 18107 | 160.0.8195.19 | formField list | 83.0 | 83.8 | 43.6 | 83.3 | the walk came to the step after its age |
| 18107 | 160.0.8195.19 | list list | 90.1 | 90.9 | 47.8 | 90.1 |  |
| 18107 | 160.0.8195.19 | frame list | 93.4 | 94.4 | 48.7 | 93.4 |  |
| 18107 | 160.0.8195.19 | graphic list | 93.9 | 95.0 | 49.0 | 94.0 |  |
| 18107 | 160.0.8195.19 | first Tab | 106.3 | 108.0 | 91.8 | 138.2 | the walk came to the step after its age |
| 18107 | 160.0.8195.19 | Tab 2 | 106.9 | 108.5 | 92.2 | 138.4 | the walk came to the step after its age |
| 18107 | 160.0.8195.19 | Escape | 3.0 | 3.0 | 3.4 | 3.0 |  |
| 18107 | 160.0.8195.19 | typing | 8.0 | 8.1 | 3.5 | 8.1 |  |
| 18109 | 159.0.8154.6 | lists | 18.6 | 18.9 | 62.4 | 18.6 |  |
| 18109 | 159.0.8154.6 | heading list | 18.6 | 18.9 | 74.3 | 20.4 | the walk came to the step after its age |
| 18109 | 159.0.8154.6 | landmark list | 23.4 | 23.6 | 76.3 | 23.4 |  |
| 18109 | 159.0.8154.6 | link list | 25.5 | 25.7 | 77.6 | 25.5 |  |
| 18109 | 159.0.8154.6 | formField list | 42.5 | 42.9 | 83.2 | 42.5 |  |
| 18109 | 159.0.8154.6 | list list | 48.1 | 48.1 | 85.8 | 48.1 |  |
| 18109 | 159.0.8154.6 | frame list | 51.4 | 51.2 | 86.9 | 51.4 |  |
| 18109 | 159.0.8154.6 | graphic list | 52.2 | 51.6 | 87.1 | 52.2 |  |
| 18109 | 159.0.8154.6 | first Tab | 6.9 | 6.8 | 3.3 | 7.0 |  |
| 18109 | 159.0.8154.6 | Tab 43 | 26.5 | 26.3 | 22.4 | 28.6 | the walk came to the step after its age |
| 18109 | 159.0.8154.6 | Escape | 2.3 | 3.2 | 3.3 | 2.4 |  |
| 18109 | 159.0.8154.6 | typing | 11.8 | 12.7 | 3.5 | 11.8 |  |
| 18109 | 160.0.8195.19 | lists | 18.6 | 18.9 | 62.4 | 18.6 |  |
| 18109 | 160.0.8195.19 | heading list | 18.6 | 18.9 | 74.5 | 20.4 | the walk came to the step after its age |
| 18109 | 160.0.8195.19 | landmark list | 23.4 | 23.6 | 76.2 | 23.4 |  |
| 18109 | 160.0.8195.19 | link list | 25.5 | 25.7 | 77.3 | 25.5 |  |
| 18109 | 160.0.8195.19 | formField list | 42.5 | 42.9 | 82.9 | 42.5 |  |
| 18109 | 160.0.8195.19 | list list | 48.1 | 48.1 | 85.3 | 48.1 |  |
| 18109 | 160.0.8195.19 | frame list | 51.4 | 51.2 | 86.3 | 51.4 |  |
| 18109 | 160.0.8195.19 | graphic list | 52.2 | 51.6 | 86.7 | 52.2 |  |
| 18109 | 160.0.8195.19 | first Tab | 6.9 | 6.8 | 3.3 | 7.0 |  |
| 18109 | 160.0.8195.19 | Tab 43 | 26.5 | 26.3 | 22.4 | 28.6 | the walk came to the step after its age |
| 18109 | 160.0.8195.19 | Escape | 2.3 | 3.2 | 3.3 | 2.4 |  |
| 18109 | 160.0.8195.19 | typing | 11.8 | 12.7 | 3.5 | 11.8 |  |
| 18135 | 159.0.8154.6 | lists | 44.1 | 44.9 | 14.3 | 44.1 |  |
| 18135 | 159.0.8154.6 | heading list | 44.1 | 44.9 | 29.4 | 56.4 | the walk came to the step after its age |
| 18135 | 159.0.8154.6 | landmark list | 46.3 | 47.0 | 29.8 | 56.7 | the walk came to the step after its age |
| 18135 | 159.0.8154.6 | link list | 46.8 | 47.5 | 29.8 | 56.8 | the walk came to the step after its age |
| 18135 | 159.0.8154.6 | formField list | 64.5 | 65.7 | 36.2 | 64.5 |  |
| 18135 | 159.0.8154.6 | list list | 77.5 | 78.8 | 42.1 | 77.6 |  |
| 18135 | 159.0.8154.6 | frame list | 78.9 | 80.1 | 42.3 | 78.9 |  |
| 18135 | 159.0.8154.6 | graphic list | 79.2 | 80.4 | 42.4 | 79.2 |  |
| 18135 | 159.0.8154.6 | first Tab | 3.2 | 3.4 | 3.3 | 3.2 |  |
| 18135 | 159.0.8154.6 | Tab 22 | 12.3 | 12.5 | 9.6 | 12.3 |  |
| 18135 | 159.0.8154.6 | Escape | 76.4 | 77.4 | 51.3 | 80.8 | the walk came to the step after its age |
| 18135 | 159.0.8154.6 | typing | 80.9 | 81.9 | 51.5 | 81.0 |  |
| 18135 | 160.0.8195.19 | lists | 44.1 | 44.9 | 14.3 | 44.1 |  |
| 18135 | 160.0.8195.19 | heading list | 44.1 | 44.9 | 31.8 | 59.6 | the walk came to the step after its age |
| 18135 | 160.0.8195.19 | landmark list | 46.3 | 47.0 | 32.1 | 60.0 | the walk came to the step after its age |
| 18135 | 160.0.8195.19 | link list | 46.8 | 47.5 | 32.2 | 60.0 | the walk came to the step after its age |
| 18135 | 160.0.8195.19 | formField list | 64.5 | 65.7 | 39.1 | 66.4 | the walk came to the step after its age |
| 18135 | 160.0.8195.19 | list list | 77.5 | 78.8 | 45.4 | 77.6 |  |
| 18135 | 160.0.8195.19 | frame list | 78.9 | 80.1 | 45.5 | 78.9 |  |
| 18135 | 160.0.8195.19 | graphic list | 79.2 | 80.4 | 45.6 | 79.2 |  |
| 18135 | 160.0.8195.19 | first Tab | 3.2 | 3.4 | 3.3 | 3.2 |  |
| 18135 | 160.0.8195.19 | Tab 22 | 12.3 | 12.5 | 9.6 | 12.3 |  |
| 18135 | 160.0.8195.19 | Escape | 76.4 | 77.4 | 51.3 | 80.8 | the walk came to the step after its age |
| 18135 | 160.0.8195.19 | typing | 80.9 | 81.9 | 51.5 | 81.0 |  |
| 18170 | 159.0.8154.6 | lists | 30.4 | 26.7 | 47.0 | 30.4 |  |
| 18170 | 159.0.8154.6 | heading list | 30.4 | 26.7 | 52.0 | 33.1 | the walk came to the step after its age |
| 18170 | 159.0.8154.6 | landmark list | 32.6 | 28.5 | 52.7 | 33.6 | the walk came to the step after its age |
| 18170 | 159.0.8154.6 | link list | 35.0 | 30.8 | 53.7 | 35.1 |  |
| 18170 | 159.0.8154.6 | formField list | 47.4 | 38.5 | 57.1 | 47.4 |  |
| 18170 | 159.0.8154.6 | list list | 53.0 | 43.2 | 59.1 | 53.0 |  |
| 18170 | 159.0.8154.6 | frame list | 55.7 | 45.6 | 59.8 | 55.8 |  |
| 18170 | 159.0.8154.6 | graphic list | 56.1 | 45.9 | 59.9 | 56.1 |  |
| 18170 | 159.0.8154.6 | first Tab | 5.0 | 5.1 | 3.3 | 5.0 |  |
| 18170 | 159.0.8154.6 | Tab 8 | 9.0 | 8.4 | 5.5 | 9.1 |  |
| 18170 | 159.0.8154.6 | Escape | 4.7 | 4.4 | 3.3 | 4.7 |  |
| 18170 | 160.0.8195.19 | lists | 30.4 | 26.7 | 47.0 | 30.4 |  |
| 18170 | 160.0.8195.19 | heading list | 30.4 | 26.7 | 51.5 | 32.9 | the walk came to the step after its age |
| 18170 | 160.0.8195.19 | landmark list | 32.6 | 28.5 | 52.1 | 33.5 | the walk came to the step after its age |
| 18170 | 160.0.8195.19 | link list | 35.0 | 30.8 | 53.1 | 35.1 |  |
| 18170 | 160.0.8195.19 | formField list | 47.4 | 38.5 | 56.0 | 47.4 |  |
| 18170 | 160.0.8195.19 | list list | 53.0 | 43.2 | 57.8 | 53.0 |  |
| 18170 | 160.0.8195.19 | frame list | 55.7 | 45.6 | 58.4 | 55.8 |  |
| 18170 | 160.0.8195.19 | graphic list | 56.1 | 45.9 | 58.5 | 56.1 |  |
| 18170 | 160.0.8195.19 | first Tab | 5.0 | 5.1 | 3.3 | 5.0 |  |
| 18170 | 160.0.8195.19 | Tab 8 | 9.0 | 8.4 | 5.5 | 9.1 |  |
| 18170 | 160.0.8195.19 | Escape | 4.7 | 4.4 | 3.3 | 4.7 |  |
| 18174 | 159.0.8154.6 | lists | 70.9 | 70.3 | 6.8 | 71.0 |  |
| 18174 | 159.0.8154.6 | heading list | 70.9 | 70.3 | 15.5 | 81.9 | the walk came to the step after its age |
| 18174 | 159.0.8154.6 | landmark list | 81.3 | 80.9 | 18.9 | 85.7 | the walk came to the step after its age |
| 18174 | 159.0.8154.6 | link list | 84.3 | 83.7 | 19.8 | 86.7 | the walk came to the step after its age |
| 18174 | 159.0.8154.6 | formField list | 104.1 | 103.4 | 25.4 | 104.2 |  |
| 18174 | 159.0.8154.6 | list list | 109.2 | 108.3 | 27.0 | 109.2 |  |
| 18174 | 159.0.8154.6 | frame list | 112.0 | 111.1 | 27.6 | 112.0 |  |
| 18174 | 159.0.8154.6 | graphic list | 112.4 | 111.4 | 27.6 | 112.4 |  |
| 18174 | 159.0.8154.6 | first Tab | 120.9 | 119.8 | 71.6 | 156.6 | the walk came to the step after its age |
| 18174 | 159.0.8154.6 | Tab 2 | 121.4 | 120.3 | 71.9 | 156.8 | the walk came to the step after its age |
| 18174 | 159.0.8154.6 | Escape | 195.1 | 193.9 | 119.6 | 204.6 | the walk came to the step after its age |
| 18174 | 159.0.8154.6 | typing | 199.5 | 198.4 | 119.8 | 204.7 | the walk came to the step after its age |
| 18174 | 160.0.8195.19 | lists | 70.9 | 70.3 | 6.8 | 71.0 |  |
| 18174 | 160.0.8195.19 | heading list | 70.9 | 70.3 | 16.5 | 78.4 | the walk came to the step after its age |
| 18174 | 160.0.8195.19 | landmark list | 81.3 | 80.9 | 20.0 | 81.7 | the walk came to the step after its age |
| 18174 | 160.0.8195.19 | link list | 84.3 | 83.7 | 20.9 | 84.3 |  |
| 18174 | 160.0.8195.19 | formField list | 104.1 | 103.4 | 26.4 | 104.2 |  |
| 18174 | 160.0.8195.19 | list list | 109.2 | 108.3 | 27.8 | 109.2 |  |
| 18174 | 160.0.8195.19 | frame list | 112.0 | 111.1 | 28.3 | 112.0 |  |
| 18174 | 160.0.8195.19 | graphic list | 112.4 | 111.4 | 28.4 | 112.4 |  |
| 18174 | 160.0.8195.19 | first Tab | 120.9 | 119.8 | 66.2 | 155.7 | the walk came to the step after its age |
| 18174 | 160.0.8195.19 | Tab 2 | 121.4 | 120.3 | 66.5 | 155.9 | the walk came to the step after its age |
| 18174 | 160.0.8195.19 | Escape | 195.1 | 193.9 | 114.2 | 203.7 | the walk came to the step after its age |
| 18174 | 160.0.8195.19 | typing | 199.5 | 198.4 | 114.3 | 203.8 | the walk came to the step after its age |
| 18511 | 159.0.8154.6 | lists | 78.3 | 78.8 | 7.8 | 78.3 |  |
| 18511 | 159.0.8154.6 | heading list | 78.3 | 78.8 | 17.1 | 87.0 | the walk came to the step after its age |
| 18511 | 159.0.8154.6 | landmark list | 84.2 | 84.7 | 19.4 | 89.2 | the walk came to the step after its age |
| 18511 | 159.0.8154.6 | link list | 89.1 | 89.7 | 21.7 | 91.5 | the walk came to the step after its age |
| 18511 | 159.0.8154.6 | formField list | 113.2 | 113.1 | 30.6 | 113.2 |  |
| 18511 | 159.0.8154.6 | list list | 120.2 | 120.2 | 34.2 | 120.2 |  |
| 18511 | 159.0.8154.6 | frame list | 123.1 | 123.3 | 35.0 | 123.2 |  |
| 18511 | 159.0.8154.6 | graphic list | 123.5 | 123.6 | 35.0 | 123.5 |  |
| 18511 | 159.0.8154.6 | first Tab | 128.9 | 129.0 | 68.6 | 156.4 | the walk came to the step after its age |
| 18511 | 159.0.8154.6 | Tab 2 | 129.4 | 129.5 | 68.9 | 156.8 | the walk came to the step after its age |
| 18511 | 159.0.8154.6 | Escape | 5.4 | 5.5 | 3.3 | 5.5 |  |
| 18511 | 159.0.8154.6 | typing | 10.2 | 10.3 | 3.8 | 10.2 |  |
| 18511 | 160.0.8195.19 | lists | 78.3 | 78.8 | 7.8 | 78.3 |  |
| 18511 | 160.0.8195.19 | heading list | 78.3 | 78.8 | 16.1 | 85.8 | the walk came to the step after its age |
| 18511 | 160.0.8195.19 | landmark list | 84.2 | 84.7 | 18.6 | 88.0 | the walk came to the step after its age |
| 18511 | 160.0.8195.19 | link list | 89.1 | 89.7 | 20.8 | 89.8 | the walk came to the step after its age |
| 18511 | 160.0.8195.19 | formField list | 113.2 | 113.1 | 29.4 | 113.2 |  |
| 18511 | 160.0.8195.19 | list list | 120.2 | 120.2 | 32.9 | 120.2 |  |
| 18511 | 160.0.8195.19 | frame list | 123.1 | 123.3 | 33.5 | 123.2 |  |
| 18511 | 160.0.8195.19 | graphic list | 123.5 | 123.6 | 33.6 | 123.5 |  |
| 18511 | 160.0.8195.19 | first Tab | 128.9 | 129.0 | 67.3 | 156.7 | the walk came to the step after its age |
| 18511 | 160.0.8195.19 | Tab 4 | 130.2 | 130.5 | 68.4 | 157.8 | the walk came to the step after its age |
| 18511 | 160.0.8195.19 | Escape | 5.4 | 5.5 | 3.2 | 5.5 |  |
| 18511 | 160.0.8195.19 | typing | 10.2 | 10.3 | 3.7 | 10.2 |  |
| 18602 | 159.0.8154.6 | lists | 28.7 | 28.6 | 5.8 | 28.8 |  |
| 18602 | 159.0.8154.6 | heading list | 28.7 | 28.6 | 12.7 | 36.1 | the walk came to the step after its age |
| 18602 | 159.0.8154.6 | landmark list | 32.2 | 31.9 | 13.8 | 37.4 | the walk came to the step after its age |
| 18602 | 159.0.8154.6 | link list | 35.6 | 35.7 | 15.1 | 38.6 | the walk came to the step after its age |
| 18602 | 159.0.8154.6 | formField list | 49.5 | 49.7 | 20.4 | 49.5 |  |
| 18602 | 159.0.8154.6 | list list | 54.6 | 54.7 | 21.9 | 54.6 |  |
| 18602 | 159.0.8154.6 | frame list | 57.8 | 57.7 | 22.5 | 57.9 |  |
| 18602 | 159.0.8154.6 | graphic list | 58.1 | 58.0 | 22.6 | 58.1 |  |
| 18602 | 159.0.8154.6 | first Tab | 64.0 | 63.8 | 42.1 | 77.4 | the walk came to the step after its age |
| 18602 | 159.0.8154.6 | Tab 2 | 64.5 | 64.7 | 42.5 | 77.7 | the walk came to the step after its age |
| 18602 | 159.0.8154.6 | Escape | 2.3 | 2.3 | 3.7 | 2.3 |  |
| 18602 | 159.0.8154.6 | typing | 7.3 | 7.3 | 3.9 | 7.3 |  |
| 18602 | 160.0.8195.19 | lists | 28.7 | 28.6 | 5.8 | 28.8 |  |
| 18602 | 160.0.8195.19 | heading list | 28.7 | 28.6 | 13.1 | 35.4 | the walk came to the step after its age |
| 18602 | 160.0.8195.19 | landmark list | 32.2 | 31.9 | 14.3 | 36.6 | the walk came to the step after its age |
| 18602 | 160.0.8195.19 | link list | 35.6 | 35.7 | 15.6 | 37.9 | the walk came to the step after its age |
| 18602 | 160.0.8195.19 | formField list | 49.5 | 49.7 | 20.6 | 49.5 |  |
| 18602 | 160.0.8195.19 | list list | 54.6 | 54.7 | 22.1 | 54.6 |  |
| 18602 | 160.0.8195.19 | frame list | 57.8 | 57.7 | 23.0 | 57.9 |  |
| 18602 | 160.0.8195.19 | graphic list | 58.1 | 58.0 | 23.1 | 58.1 |  |
| 18602 | 160.0.8195.19 | first Tab | 64.0 | 63.8 | 42.4 | 77.7 | the walk came to the step after its age |
| 18602 | 160.0.8195.19 | Tab 2 | 64.5 | 64.7 | 42.7 | 78.0 | the walk came to the step after its age |
| 18602 | 160.0.8195.19 | Escape | 2.3 | 2.3 | 3.7 | 2.3 |  |
| 18602 | 160.0.8195.19 | typing | 7.3 | 7.3 | 3.9 | 7.3 |  |
| 18634 | 159.0.8154.6 | lists | 63.0 | 63.6 | 9.8 | 63.0 |  |
| 18634 | 159.0.8154.6 | heading list | 63.0 | 63.6 | 68.6 | 80.0 | the walk came to the step after its age |
| 18634 | 159.0.8154.6 | landmark list | 76.0 | 77.8 | 88.7 | 86.2 | the walk came to the step after its age |
| 18634 | 159.0.8154.6 | link list | 78.0 | 79.9 | 91.4 | 87.1 | the walk came to the step after its age |
| 18634 | 159.0.8154.6 | formField list | 100.2 | 102.3 | 117.6 | 100.2 |  |
| 18634 | 159.0.8154.6 | list list | 110.3 | 112.9 | 142.4 | 110.3 |  |
| 18634 | 159.0.8154.6 | frame list | 113.1 | 115.7 | 146.1 | 113.1 |  |
| 18634 | 159.0.8154.6 | graphic list | 113.5 | 116.0 | 147.2 | 113.5 |  |
| 18634 | 159.0.8154.6 | first Tab | 3.5 | 3.3 | 3.4 | 3.5 |  |
| 18634 | 159.0.8154.6 | Tab 27 | 15.8 | 15.9 | 11.2 | 15.8 |  |
| 18634 | 159.0.8154.6 | Escape | 24.8 | 25.0 | 51.4 | 76.2 | the walk came to the step after its age |
| 18634 | 160.0.8195.19 | lists | 63.0 | 63.6 | 9.8 | 63.0 |  |
| 18634 | 160.0.8195.19 | heading list | 63.0 | 63.6 | 23.9 | 80.5 | the walk came to the step after its age |
| 18634 | 160.0.8195.19 | landmark list | 76.0 | 77.8 | 29.5 | 86.4 | the walk came to the step after its age |
| 18634 | 160.0.8195.19 | link list | 78.0 | 79.9 | 30.2 | 87.2 | the walk came to the step after its age |
| 18634 | 160.0.8195.19 | formField list | 100.2 | 102.3 | 38.8 | 100.2 |  |
| 18634 | 160.0.8195.19 | list list | 110.3 | 112.9 | 46.5 | 110.3 |  |
| 18634 | 160.0.8195.19 | frame list | 113.1 | 115.7 | 47.4 | 113.1 |  |
| 18634 | 160.0.8195.19 | graphic list | 113.5 | 116.0 | 47.6 | 113.5 |  |
| 18634 | 160.0.8195.19 | first Tab | 3.5 | 3.3 | 3.4 | 3.5 |  |
| 18634 | 160.0.8195.19 | Tab 27 | 15.8 | 15.9 | 11.2 | 15.8 |  |
| 18634 | 160.0.8195.19 | Escape | 24.8 | 25.0 | 51.4 | 76.2 | the walk came to the step after its age |

Within 100 ms of the first capture, of 212 rows: before 2, after 130.
Over, the walk came to the step after its age: 82 rows.
Pages whose paced walk ran out of its step plan (the ages are of that walk; lists outside the plan are of a second one, which waits for none): 18104, 18107, 18109, 18135, 18174, 18511, 18602, 18634.
