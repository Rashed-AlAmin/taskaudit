# Report card: swe-task-bench (click) tasks, original upstream tests

Each row breaks the reference fix one way at a time and checks whether the task's tests notice. Survivors are *needs review*: some are harmless equivalent changes.

| Task | Mutants | Killed | Strength | Survivors (need review) |
|---|---:|---:|---:|---|
| click-2940 | 8 | 1 | 0.12 | delete statement (line 356); delete statement (line 358); delete statement (line 368); delete statement (line  |
| click-3004 | 5 | 5 | 1.00 | none |
| click-3013 | 7 | 6 | 0.86 | `0` -> `-1` (line 409) |
| click-3021 | 21 | 17 | 0.81 | `is` -> `is not` (line 123); `is` -> `is not` (line 221); leave out hunk 1 of the fix; leave out hunk 3 of the |
| click-3152 | 7 | 5 | 0.71 | `is` -> `is not` (line 2786); drop clause `self.default is UNSET` (line 2786) |
| click-3208 | 3 | 3 | 1.00 | none |
| click-3225 | 23 | 23 | 1.00 | none |
| click-3299 | 8 | 8 | 1.00 | none |
| click-3434 | 8 | 8 | 1.00 | none |
| click-3484 | 8 | 5 | 0.62 | condition -> False (line 2665); delete statement (line 2667); leave out hunk 2 of the fix |
| click-3509 | 5 | 5 | 1.00 | none |
| click-3678 | 28 | 22 | 0.79 | `3` -> `2` (line 1144); `3` -> `2` (line 1154); `3` -> `4` (line 1144); `3` -> `4` (line 1154); `is` -> `is no |
| click-3805 | 7 | 7 | 1.00 | none |
| click-3818 | 41 | 30 | 0.73 | `!=` -> `==` (line 1609); condition -> False (line 1578); condition -> False (line 1591); condition -> False ( |
| click-3865 | 50 | 49 | 0.98 | `<` -> `<=` (line 93) |
| click-3884 | 17 | 17 | 1.00 | none |
