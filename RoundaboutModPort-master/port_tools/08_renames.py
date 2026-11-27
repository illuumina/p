#!/usr/bin/env python3
"""Mechanical 1.21.1 renames. Usage: 08_renames.py <repo-root>   (safe to re-run)
  * SynchedEntityData#hasItem is gone: unwrap `if (!has)` guards inside defineSynchedData, elsewhere test for null data
  * Entity#setSecondsOnFire(int) -> igniteForSeconds(float); overrides -> igniteForTicks
  * BlockPathTypes -> PathType (methods that use it may still need new signatures)"""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
src = root / "common/src/main/java"
counts = {"unwrapped": 0, "null_checks": 0, "fire": 0, "pathtype": 0}
RECEIVER = r"(?:\(\((?:Player|LivingEntity)\)\s*\(Object\)\s*this\)\.getEntityData\(\)|(?:this\.)?(?:entityData|getEntityData\(\)))"

def close(text, i, pair="{}"):
    depth = 0
    for j in range(i, len(text)):
        depth += (text[j] == pair[0]) - (text[j] == pair[1])
        if depth == 0:
            return j
    raise ValueError("unbalanced")

def unwrap(path, text):
    """Inside methods taking the data builder, entityData is still null: guards must go, bodies stay."""
    for m in reversed(list(re.finditer(r"\([^()]*SynchedEntityData\.Builder [\w$]+[^()]*\)\s*\{", text))):
        start = m.end() - 1
        end = close(text, start)
        body = text[start:end]
        while True:
            g = re.search(r"\n([ \t]*)if \(\s*!\s*\(?" + RECEIVER + r"\.hasItem\([\w$.]+\)\)?\s*\)\s*\{", body)
            if not g:
                break
            a = g.end() - 1
            b = close(body, a)
            if body[b + 1:].lstrip().startswith("else"):
                sys.exit(f"{path}: guard with else, fix by hand")
            inner = body[a + 1:b].rstrip()
            inner = re.sub(r"\n    ", "\n", inner)
            body = body[:g.start()] + inner + body[b + 1:]
            counts["unwrapped"] += 1
        if "hasItem(" in re.sub(r"//.*|/\*.*?\*/", "", body, flags=re.S) and re.search(RECEIVER + r"\.hasItem", body):
            print(f"  check by hand (guard left in define method): {path}")
        if body.count("super.defineSynchedData(") > 1:
            sys.exit(f"{path}: super.defineSynchedData called twice")
        text = text[:start] + body + text[end:]
    return text

for path in sorted(src.rglob("*.java")):
    old = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in old
    text = unwrap(path, old.replace("\r\n", "\n"))
    text, n = re.subn(r"(" + RECEIVER + r")\.hasItem\([\w$.]+\)", r"(\1 != null)", text)
    counts["null_checks"] += n
    # igniteForSeconds is final; overrides and injections go on igniteForTicks
    if path.name == "WardingEntityMixin.java":
        text = text.replace('"setSecondsOnFire(I)V"', '"igniteForTicks(I)V"').replace(
            "rdbt$setSecondsOnFire(int $$0,", "rdbt$igniteForTicks(int $$0,")
    text = re.sub(r"public void setSecondsOnFire\(int (\w+)\)", r"public void igniteForTicks(int ticks)", text)
    text, n = re.subn(r"(?<![\w$])setSecondsOnFire\((?!int )", "igniteForSeconds(", text)
    counts["fire"] += n
    text, n = re.subn(r"\bBlockPathTypes\b", "PathType", text)
    counts["pathtype"] += n
    if crlf:
        text = text.replace("\n", "\r\n")
    if text != old:
        path.write_bytes(text.encode("utf-8"))
print(counts)
