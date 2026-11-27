#!/usr/bin/env python3
"""1.20.5+ item predicates dropped "tag": use "items": "#<tag>". Usage: 05_item_predicates.py <repo-root>
Run after 02_data_migration.py. Safe to re-run. Edits text in place so formatting and line endings survive."""
import json, pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
files = total = 0
for path in sorted(root.glob("*/src/main/resources/data/*/advancement/**/*.json")):
    text = path.read_bytes().decode("utf-8")
    wanted = []

    def convert(node):
        if isinstance(node, dict):
            items = node.get("items")
            if isinstance(items, list):
                for entry in items:
                    if isinstance(entry, dict) and "tag" in entry:
                        if "items" in entry:
                            sys.exit(f"{path}: predicate has both tag and items, fix by hand")
                        entry["items"] = "#" + entry.pop("tag")
                        wanted.append(entry["items"])
            for value in node.values():
                convert(value)
        elif isinstance(node, list):
            for value in node:
                convert(value)

    expected = json.loads(text.lstrip("﻿"))
    convert(expected)
    if not wanted:
        continue
    new, n = re.subn(r'"tag"(\s*:\s*)"([^"#]+)"', r'"items"\1"#\2"', text)
    # refuse to write unless the text edit matches the structural edit exactly
    if n != len(wanted) or json.loads(new.lstrip("﻿")) != expected:
        sys.exit(f"{path}: unexpected 'tag' usage, fix by hand")
    path.write_bytes(new.encode("utf-8"))
    files += 1
    total += n
print(f"item predicates: converted {total} in {files} files")
