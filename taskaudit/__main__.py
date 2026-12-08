import argparse, json, os, sys
from .run import audit, load_swebench_dir

def main():
    ap = argparse.ArgumentParser(prog="taskaudit", description="Do a task's tests notice when its reference fix is broken?")
    ap.add_argument("root", help="swe-task-bench checkout"); ap.add_argument("prs", nargs="+")
    ap.add_argument("--workers", type=int, default=3); ap.add_argument("--max", type=int); ap.add_argument("--out", default="audit"); ap.add_argument("--tests", default="test.patch", help="test patch file name inside each task dir")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    for pr in a.prs:
        r = audit(load_swebench_dir(os.path.expanduser(a.root), pr, a.tests), a.workers, a.max)
        json.dump(r.__dict__ | {"score": r.score}, open(f"{a.out}/{r.task}.json", "w"), indent=2)
        print(f"{r.task}: {r.killed}/{r.total} killed ({r.score}); {len(r.survivors)} survivors need review", *r.notes[:2], flush=True)
main()
