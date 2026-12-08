from taskaudit.mutate import mutants_for_file
from taskaudit.patch import added_lines, hunk_count, patch_without

SRC = "def f(x, d):\n    if x >= 5 and d is None:\n        return x + 1\n    return 0\n"
PATCH = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,2 +1,3 @@
 def f(x, d):
+    y = 1
     return x
@@ -9,1 +10,2 @@
 z = 1
+w = 2
"""

def kinds(src, lines): return {(m.kind, m.desc) for m in mutants_for_file(src, "a.py", lines)}

def test_condition_clause_and_return_mutants():
    k = kinds(SRC, {2, 3})
    assert ("clause", "drop clause `d is None`") in k
    assert ("clause", "drop clause `x >= 5`") in k
    assert ("cond", "condition -> True") in k
    assert ("return", "return None") in k and ("stmt-delete", "delete statement") in k

def test_operator_swap_and_constant():
    k = kinds(SRC, {2, 3})
    assert ("operator", "`>=` -> `>`") in k and ("operator", "`5` -> `6`") in k

def test_only_added_lines_are_mutated():
    orig = SRC.split("\n")
    for m in mutants_for_file(SRC, "a.py", {4}):
        new = m.source.split("\n")
        assert new[:3] == orig[:3]   # lines 1-3 were not added, so they stay untouched

def test_every_mutant_compiles_and_differs():
    for m in mutants_for_file(SRC, "a.py", {2, 3, 4}):
        compile(m.source, "a.py", "exec"); assert m.source != SRC

def test_added_lines_and_hunks():
    assert added_lines(PATCH) == {"a.py": {2, 11}}
    assert hunk_count(PATCH) == 2
    assert "w = 2" not in patch_without(PATCH, 1) and "y = 1" in patch_without(PATCH, 1)
