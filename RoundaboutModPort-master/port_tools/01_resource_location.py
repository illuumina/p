#!/usr/bin/env python3
"""1.21: ResourceLocation constructors are private.
   new ResourceLocation(ns, path) -> ResourceLocation.fromNamespaceAndPath(ns, path)
   new ResourceLocation(str)      -> ResourceLocation.parse(str)
   ResourceLocation::new          -> ResourceLocation::parse
   ResourceLocation.tryParse stays (still exists)."""
import re, sys
from javautil import iter_java, parse_args, mask_literals, read, write

root = sys.argv[1]
pat = re.compile(r"new\s+((?:net\.minecraft\.resources\.)?ResourceLocation)\s*\(")
total = files = 0
for path in iter_java(root):
    src = read(path)
    masked = mask_literals(src)
    out, pos, n = [], 0, 0
    for m in pat.finditer(masked):
        if m.start() < pos:      # nested inside an arg we already rewrote
            continue
        open_idx = m.end() - 1
        args, close = parse_args(src, open_idx)
        # rewrite nested constructors inside args first (recursive via re-run below)
        cls = m.group(1)
        if len(args) == 2:   repl = f"{cls}.fromNamespaceAndPath({args[0]}, {args[1]})"
        elif len(args) == 1: repl = f"{cls}.parse({args[0]})"
        else:
            print("SKIP (odd arity)", path, args); continue
        out.append(src[pos:m.start()]); out.append(repl); pos = close + 1; n += 1
    out.append(src[pos:]); new = "".join(out)
    new = new.replace("ResourceLocation::new", "ResourceLocation::parse")
    if new != src or n:
        write(path, new); files += 1; total += n
print(f"ResourceLocation: rewrote {total} constructions in {files} files")
