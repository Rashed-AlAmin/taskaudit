#!/bin/bash
# Audit every click task with the ORIGINAL upstream tests (before our supplementary additions).
R=~/Desktop/swe-task-bench; PY=$R/.venv/bin/python
for pr in $(ls $R/tasks | grep click | sed 's/click-//'); do
  t=test.patch; [ -f $R/tasks/click-$pr/test.upstream.patch ] && t=test.upstream.patch
  $PY -m taskaudit $R $pr --tests $t --out results-upstream
done
