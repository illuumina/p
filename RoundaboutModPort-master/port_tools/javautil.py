"""Tiny Java-aware helpers for codemods: skips strings/chars/comments when matching parens."""
import os, re

def iter_java(root, subdirs=("common/src", "fabric/src", "forge/src")):
    for sd in subdirs:
        for dp, _, fns in os.walk(os.path.join(root, sd)):
            for fn in fns:
                if fn.endswith(".java"):
                    yield os.path.join(dp, fn)

def skip_literal(s, i):
    """If s[i] starts a string/char/comment, return index just past it; else i."""
    c = s[i]
    if c == '"':
        if s.startswith('"""', i):
            j = s.find('"""', i + 3)
            while j != -1 and s[j - 1] == "\\":
                j = s.find('"""', j + 1)
            return j + 3 if j != -1 else len(s)
        j = i + 1
        while j < len(s):
            if s[j] == "\\": j += 2; continue
            if s[j] == '"': return j + 1
            j += 1
        return len(s)
    if c == "'":
        j = i + 1
        while j < len(s):
            if s[j] == "\\": j += 2; continue
            if s[j] == "'": return j + 1
            j += 1
        return len(s)
    if s.startswith("//", i):
        j = s.find("\n", i)
        return j if j != -1 else len(s)
    if s.startswith("/*", i):
        j = s.find("*/", i + 2)
        return j + 2 if j != -1 else len(s)
    return i

def parse_args(s, open_idx):
    """s[open_idx] == '('. Returns (args:list[str], close_idx). Splits on top-level commas."""
    assert s[open_idx] == "("
    depth, args, cur, i = 0, [], open_idx + 1, open_idx
    start = open_idx + 1
    i = open_idx
    while i < len(s):
        j = skip_literal(s, i)
        if j != i:
            i = j; continue
        c = s[i]
        if c in "([{": depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                args.append(s[start:i])
                return [a.strip() for a in args] if any(a.strip() for a in args) else [], i
        elif c == "," and depth == 1:
            args.append(s[start:i]); start = i + 1
        i += 1
    raise ValueError("unbalanced")

def mask_literals(s):
    """Return s with string/comment contents replaced by spaces (same length) for safe regex searching."""
    out, i = [], 0
    while i < len(s):
        j = skip_literal(s, i)
        if j != i:
            seg = s[i:j]
            out.append("".join(ch if ch == "\n" else " " for ch in seg)); i = j
        else:
            out.append(s[i]); i += 1
    return "".join(out)

def read(path):
    with open(path, encoding="utf-8", newline="") as f:   # newline="" preserves CRLF
        return f.read()

def write(path, s):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(s)

def parse_arg_spans(s, open_idx):
    """Like parse_args but returns ([(start,end) raw spans], close_idx) so callers can edit in place."""
    assert s[open_idx] == "("
    depth, spans, start, i = 0, [], open_idx + 1, open_idx
    while i < len(s):
        j = skip_literal(s, i)
        if j != i:
            i = j; continue
        c = s[i]
        if c in "([{": depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                spans.append((start, i)); return spans, i
        elif c == "," and depth == 1:
            spans.append((start, i)); start = i + 1
        i += 1
    raise ValueError("unbalanced")
