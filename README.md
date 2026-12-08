# taskaudit

Do a coding task's tests notice when its reference fix is broken? `taskaudit` breaks the fix one way at a time (delete a statement, flip a condition, drop one clause of an `or`, leave out a whole hunk) and reruns the task's tests. A break the tests miss is a hole where a wrong answer could still score full marks. It makes no model calls and needs no API key.

```
python -m taskaudit <swe-task-bench checkout> 2940 3484 --tests test.upstream.patch
```

## Does it work? Checked against real model attempts

`swe-task-bench` has 96 real attempts by Haiku 4.5 and Sonnet 5 on 16 click tasks. An independent audit (taskvet) found three tasks where an attempt passed every upstream test but was wrong: click-2940, click-3484 and click-3152.

Of the 11 tasks that had at least one passing attempt, the three with the lowest kill rate were exactly those three (0.12, 0.62, 0.71). Every other task scored 0.86 or higher. Run on the original upstream tests, `taskaudit` flagged all three without being told about them.

### Attempt level

61 of the 96 attempts passed the original upstream tests. Re-grading them with the strengthened tests (no model calls) flipped 3 to failed: 2 on click-2940 and 1 on click-3484. Flagging every passing attempt on a task with kill rate below 0.9 gives 18 attempts (the 3 tasks above, 6 each) and catches all 3 confirmed false passes. Precision is low, 3 of 18, because a weak task still has mostly correct passing attempts. Treat a flag as "re-check these", not "these are wrong". The click-3152 attempts were not re-graded with a stronger test, so its false pass rests on the independent audit alone.

Limits: three positives is a small sample; the independent audit is not exhaustive; mutants are sampled and some survivors are harmless equivalents, hence "needs review". The full table is in [REPORT.md](REPORT.md).
