#!/usr/bin/env python3
"""1.20.5+: Entity#defineSynchedData() -> defineSynchedData(SynchedEntityData.Builder builder);
   entityData.define(..) is only legal on the builder, inside that method.
   Handles (a) overrides and (b) @Inject(method="defineSynchedData") mixin handlers."""
import re, sys
from javautil import iter_java, mask_literals, read, write

root = sys.argv[1]
RECV = r'(?:\(\([^()]*\)\s*\(Object\)\s*this\)\.|\bself\.|\bthis\.)?'
DEF = RECV + r'(?:entityData|getEntityData\(\))\.define\('
IMPORT = "import net.minecraft.network.syncher.SynchedEntityData;"

def body_span(masked, open_brace):
    depth = 0
    for i in range(open_brace, len(masked)):
        c = masked[i]
        if c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: return open_brace, i
    raise ValueError("unbalanced braces")

def strip_hasitem_guards(body):
    """In 1.21 entityData is still null while defineSynchedData runs, so `if (!x.hasItem(..)) {..}`
    guards would NPE (and are unnecessary: the builder rejects duplicates itself). Unwrap them."""
    from javautil import parse_args
    while True:
        m = None
        mk = mask_literals(body)
        for cand in re.finditer(r'\bif\s*\(', mk):
            args, close = parse_args(body, cand.end() - 1)
            cond = args[0] if args else ""
            if cond.startswith("!") and "hasItem(" in cond:
                j = close + 1
                while body[j] in " \t\r\n": j += 1
                if body[j] == "{":
                    _, cb = body_span(mk, j)
                    after = mk[cb + 1:cb + 12].lstrip()
                    if after.startswith("else"): continue
                    m = (cand.start(), j, cb); break
        if not m: return body
        a, ob, cb = m
        body = body[:a] + body[ob + 1:cb].strip("\r\n").rstrip() + body[cb + 1:]

def add_import(s):
    if IMPORT in s or "import net.minecraft.network.syncher.*;" in s: return s
    m = list(re.finditer(r'^import [^\n]+;[ \t]*\r?\n', s, re.M))
    eol = "\r\n" if "\r\n" in s else "\n"
    if m:
        i = m[-1].end(); return s[:i] + IMPORT + eol + s[i:]
    m = re.search(r'^package [^\n]+;[ \t]*\r?\n', s, re.M)
    return s[:m.end()] + eol + IMPORT + eol + s[m.end():]

stats = dict(overrides=0, injectors=0, files=0)
leftovers = []
for path in iter_java(root):
    s = read(path); masked = mask_literals(s); edits = []   # (start, end, replacement)

    # (a) overrides: <mods> void defineSynchedData() {
    for m in re.finditer(r'\bvoid\s+defineSynchedData\s*\(\s*\)\s*\{', masked):
        ob = m.end() - 1; _, cb = body_span(masked, ob)
        body = s[ob:cb + 1]
        var = "roundabout$builder" if re.search(r'\bbuilder\b', body) else "builder"
        body = re.sub(r'super\.defineSynchedData\(\s*\)', f'super.defineSynchedData({var})', body)
        body = re.sub(DEF, f'{var}.define(', body)
        edits.append((m.start(), cb + 1, f'void defineSynchedData(SynchedEntityData.Builder {var}) {{' + body[1:]))
        stats["overrides"] += 1

    # (b) @Inject(method = "defineSynchedData" ...) handler(CallbackInfo ci) {
    for m in re.finditer(r'@Inject\s*\(\s*method\s*=\s*"defineSynchedData"', s):
        h = re.compile(r'(\bvoid\s+[\w$]+\s*\()\s*(CallbackInfo\s+\w+\s*\))\s*\{').search(masked, m.end())
        if not h: leftovers.append((path, "injector handler not matched")); continue
        ob = h.end() - 1; _, cb = body_span(masked, ob)
        body = s[ob:cb + 1]
        var = "roundabout$builder" if re.search(r'\bbuilder\b', body) else "builder"
        body = re.sub(DEF, f'{var}.define(', body)
        body = strip_hasitem_guards(body)
        edits.append((h.start(), cb + 1, f'{h.group(1)}SynchedEntityData.Builder {var}, {h.group(2)} {{' + body[1:]))
        stats["injectors"] += 1

    if not edits: continue
    edits.sort(); out, pos = [], 0
    for a, b, r in edits:
        if a < pos: continue
        out.append(s[pos:a]); out.append(r); pos = b
    out.append(s[pos:]); new = add_import("".join(out))
    write(path, new); stats["files"] += 1

# report any define() still on entityData
for path in iter_java(root):
    for n, line in enumerate(read(path).splitlines(), 1):
        if re.search(DEF, line) and not line.lstrip().startswith(("//", "*")):
            leftovers.append((path.split("jojomod/")[-1] + f":{n}", line.strip()[:110]))
print(stats)
print(f"leftover entityData.define / unmatched: {len(leftovers)}")
for l in leftovers[:25]: print("  ", l)
