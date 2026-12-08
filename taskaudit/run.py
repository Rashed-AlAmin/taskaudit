"""Audit one task: mutate the reference fix, rerun the task's tests, report survivors."""
from __future__ import annotations
import json, os, queue, shutil, subprocess as sp, tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from .mutate import Mutant, mutants_for_file
from .patch import added_lines, hunk_count, patch_without

@dataclass
class Task:
    name: str; repo: str; base: str; test_patch: str; gold_patch: str
    test_files: list; fail_to_pass: list; python: str; pythonpath: str = "src"

@dataclass
class Result:
    task: str; total: int = 0; killed: int = 0
    survivors: list = field(default_factory=list); notes: list = field(default_factory=list)
    @property
    def score(self): return round(self.killed / self.total, 3) if self.total else None

def sh(cmd, cwd, env=None, timeout=None):
    return sp.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)

class Sandbox:
    """A worktree sitting on commit B (base+tests) with the gold fix applied as commit G."""
    def __init__(self, t: Task, root: str, i: int):
        self.t, self.dir = t, os.path.join(root, f"w{i}")
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        sh(["git", "worktree", "add", "--detach", self.dir, t.base], t.repo).check_returncode()
        for name, patch in (("tests", t.test_patch), ("gold", t.gold_patch)):
            p = os.path.join(root, f"{name}-{i}.patch"); open(p, "w").write(patch)
            sh(["git", "apply", p], self.dir).check_returncode()
            sh(g + ["add", "-A"], self.dir); sh(g + ["commit", "-qm", name], self.dir).check_returncode()
        self.G = sh(["git", "rev-parse", "HEAD"], self.dir).stdout.strip()
        self.B = sh(["git", "rev-parse", "HEAD~1"], self.dir).stdout.strip()
        self.env = {**os.environ, "PYTHONPATH": os.path.join(self.dir, t.pythonpath)}
    def reset(self): sh(["git", "checkout", "-q", self.G, "--", "."], self.dir)
    def passes(self, timeout=180) -> bool:
        base = [self.t.python, "-m", "pytest", "-p", "no:randomly", "-p", "no:cacheprovider", "-x", "-q", "--tb=no"]
        try:
            if self.t.fail_to_pass and sh(base + self.t.fail_to_pass, self.dir, self.env, timeout).returncode: return False
            return sh(base + self.t.test_files, self.dir, self.env, timeout).returncode == 0
        except sp.TimeoutExpired: return False   # a hang is a kill
    def remove(self): sh(["git", "worktree", "remove", "--force", self.dir], self.t.repo)

def audit(t: Task, workers: int = 3, max_mutants: int | None = None) -> Result:
    res, root = Result(t.name), tempfile.mkdtemp(prefix="taskaudit-")
    boxes = [Sandbox(t, root, i) for i in range(workers)]
    try:
        if not boxes[0].passes(): res.notes.append("tests do not pass on the reference fix; nothing to audit"); return res
        jobs: list[Mutant] = []
        for f, lines in added_lines(t.gold_patch, only=lambda f: f.endswith(".py") and "test" not in f.split("/")[0:1] + [os.path.basename(f)][0:1] and not os.path.basename(f).startswith("test_")).items():
            jobs += mutants_for_file(open(os.path.join(boxes[0].dir, f)).read(), f, lines)
        only = lambda f: f.endswith(".py") and not os.path.basename(f).startswith("test_") and not f.startswith("tests/")
        for i in range(hunk_count(t.gold_patch, only)):
            jobs.append(Mutant("hunk", "", 0, f"leave out hunk {i + 1} of the fix", hunk=i))
        if max_mutants and len(jobs) > max_mutants:
            step = len(jobs) / max_mutants; jobs = [jobs[int(k * step)] for k in range(max_mutants)]
        pool: queue.Queue = queue.Queue(); [pool.put(b) for b in boxes]
        def run(m: Mutant):
            b = pool.get()
            try:
                b.reset()
                if m.kind == "hunk":
                    sh(["git", "checkout", "-q", b.B, "--", "."], b.dir)
                    p = os.path.join(root, f"h{m.hunk}-{os.path.basename(b.dir)}.patch"); open(p, "w").write(patch_without(t.gold_patch, m.hunk, only))
                    if open(p).read().strip() and sh(["git", "apply", "--recount", p], b.dir).returncode: return m, None
                else: open(os.path.join(b.dir, m.file), "w").write(m.source)
                return m, b.passes()
            finally: b.reset(); pool.put(b)
        with ThreadPoolExecutor(workers) as ex:
            for m, survived in ex.map(run, jobs):
                if survived is None: res.notes.append(f"skipped: {m.desc}"); continue
                res.total += 1
                if survived: res.survivors.append({"kind": m.kind, "file": m.file, "line": m.line, "desc": m.desc, "status": "needs review"})
                else: res.killed += 1
        return res
    finally:
        for b in boxes: b.remove()
        shutil.rmtree(root, ignore_errors=True)

def load_swebench_dir(root: str, pr: str, tests: str = "test.patch") -> Task:
    """Adapter for the swe-task-bench layout (tasks/click-<PR>/...)."""
    T = os.path.join(root, "tasks", f"click-{pr}"); d = json.load(open(f"{T}/task.json"))
    return Task(f"click-{pr}", os.path.join(root, "repo"), d["base_commit"], open(f"{T}/{tests}").read(),
                open(f"{T}/gold.patch").read(), d["test_files"], d["fail_to_pass"], os.path.join(root, ".venv/bin/python"))
