"""Mutation operators for the lines a reference fix added. Pure functions: no I/O."""
from __future__ import annotations
import ast, re
from dataclasses import dataclass

@dataclass(frozen=True)
class Mutant:
    kind: str        # stmt-delete | cond | clause | return | operator | hunk
    file: str
    line: int
    desc: str
    source: str = "" # full mutated file text ("" for hunk mutants)
    hunk: int = -1   # index of the gold hunk dropped, for kind == "hunk"

SWAPS = [(r">=", ">"), (r"<=", "<"), (r"(?<![<>=!-])>(?![=>])", ">="), (r"(?<![<>=!-])<(?![=<])", "<="),
         (r"==", "!="), (r"!=", "=="), (r"\bis not\b", "is"), (r"(?<!not )\bis\b(?! not)", "is not"),
         (r"\bnot in\b", "in"), (r"(?<!not )\bin\b", "not in")]

def _seg(lines, node):
    """Source text of a single-line node, with its (row, c0, c1); None if multi-line."""
    if node.lineno != node.end_lineno: return None
    return node.lineno - 1, node.col_offset, node.end_col_offset

def _splice(lines, row, c0, c1, text):
    out = list(lines); line = out[row]
    b = line.encode(); out[row] = (b[:c0] + text.encode() + b[c1:]).decode()
    return "\n".join(out)

def _text(lines, row, c0, c1): return lines[row].encode()[c0:c1].decode()

def mutants_for_file(src: str, file: str, added: set[int]) -> list[Mutant]:
    try: tree = ast.parse(src)
    except SyntaxError: return []
    lines = src.split("\n"); out: list[Mutant] = []
    def add(kind, line, desc, new):
        if new != src:
            try: compile(new, file, "exec")
            except Exception: return
            out.append(Mutant(kind, file, line, desc, new))
    for node in ast.walk(tree):
        ln = getattr(node, "lineno", None)
        if ln is None: continue
        in_added = any(l in added for l in range(ln, getattr(node, "end_lineno", ln) + 1))
        if not in_added: continue
        if isinstance(node, (ast.Expr, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Return, ast.Raise, ast.Delete)):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant): continue  # docstring
            indent = re.match(r"\s*", lines[ln-1]).group()
            new = lines[:ln-1] + [indent + "pass"] + lines[node.end_lineno:]
            add("stmt-delete", ln, "delete statement", "\n".join(new))
        if isinstance(node, ast.Return) and node.value is not None and not (isinstance(node.value, ast.Constant) and node.value.value is None):
            s = _seg(lines, node.value)
            if s: add("return", ln, "return None", _splice(lines, *s, "None"))
        if isinstance(node, (ast.If, ast.While)) and node.lineno in added:
            s = _seg(lines, node.test)
            if s:
                for rep in ("True", "False"): add("cond", ln, f"condition -> {rep}", _splice(lines, *s, rep))
                add("cond", ln, "negate condition", _splice(lines, *s, f"not ({_text(lines, *s)})"))
        if isinstance(node, ast.BoolOp) and ln in added:
            for i, v in enumerate(node.values):
                keep = [x for j, x in enumerate(node.values) if j != i]
                if all(_seg(lines, x) for x in keep) and _seg(lines, node):
                    new = " ".join([]) or (" and " if isinstance(node.op, ast.And) else " or ").join(_text(lines, *_seg(lines, x)) for x in keep)
                    add("clause", ln, f"drop clause `{_text(lines, *_seg(lines, v)) if _seg(lines, v) else '?'}`", _splice(lines, *_seg(lines, node), new))
            sw = "or" if isinstance(node.op, ast.And) else "and"
            s = _seg(lines, node)
            if s:
                vals = [_text(lines, *_seg(lines, x)) for x in node.values if _seg(lines, x)]
                if len(vals) == len(node.values):
                    add("operator", ln, f"`{'and' if sw == 'or' else 'or'}` -> `{sw}`", _splice(lines, *s, f" {sw} ".join(vals)))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) and ln in added:
            s, t = _seg(lines, node), _seg(lines, node.operand)
            if s and t: add("operator", ln, "drop `not`", _splice(lines, *s, _text(lines, *t)))
        if isinstance(node, ast.Constant) and ln in added:
            s = _seg(lines, node)
            if not s: continue
            v = node.value
            if v is True or v is False: add("operator", ln, f"`{v}` -> `{not v}`", _splice(lines, *s, str(not v)))
            elif isinstance(v, int) and not isinstance(v, bool):
                for d in (1, -1): add("operator", ln, f"`{v}` -> `{v+d}`", _splice(lines, *s, str(v + d)))
    for ln in sorted(added):
        if not 1 <= ln <= len(lines): continue
        line = lines[ln-1]; code = line.split("#")[0]
        for pat, rep in SWAPS:
            for m in re.finditer(pat, code):
                add("operator", ln, f"`{m.group().strip()}` -> `{rep.strip()}`", "\n".join(lines[:ln-1] + [line[:m.start()] + rep + line[m.end():]] + lines[ln:]))
    seen, uniq = set(), []
    for m in out:
        k = (m.line, m.source)
        if k not in seen: seen.add(k); uniq.append(m)
    return uniq
