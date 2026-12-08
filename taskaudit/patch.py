"""Unified-diff helpers: which lines a patch added, and the patch split into hunks."""
from __future__ import annotations
import re

def added_lines(patch: str, only=lambda f: f.endswith(".py")) -> dict[str, set[int]]:
    res: dict[str, set[int]] = {}; f = None; ln = 0
    for l in patch.splitlines():
        if l.startswith("+++ b/"): f = l[6:]; continue
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", l)
        if m: ln = int(m.group(1)); continue
        if f is None or not only(f): continue
        if l.startswith("+") and not l.startswith("+++"): res.setdefault(f, set()).add(ln); ln += 1
        elif not l.startswith("-") and not l.startswith("\\"): ln += 1
    return res

def split_hunks(patch: str) -> list[tuple[str, str]]:
    """-> [(file_header, hunk_text)] for every hunk of every file."""
    out, header, hunk = [], "", []
    def flush():
        if hunk: out.append((header, "\n".join(hunk) + "\n"))
    for l in patch.splitlines():
        if l.startswith("diff --git"): flush(); hunk = []; header = l + "\n"
        elif l.startswith("@@"): flush(); hunk = [l]
        elif hunk: hunk.append(l)
        else: header += l + "\n"
    flush(); return out

def patch_without(patch: str, drop: int, only=lambda f: f.endswith(".py")) -> str:
    """The gold patch with hunk number `drop` removed (counting only matching files)."""
    keep = []; i = -1
    for header, hunk in split_hunks(patch):
        f = re.search(r"\+\+\+ b/(\S+)", header); f = f.group(1) if f else ""
        if only(f):
            i += 1
            if i == drop: continue
        keep.append(header + hunk)
    return "".join(keep)

def hunk_count(patch: str, only=lambda f: f.endswith(".py")) -> int:
    n = 0
    for header, _ in split_hunks(patch):
        f = re.search(r"\+\+\+ b/(\S+)", header)
        if f and only(f.group(1)): n += 1
    return n
