#!/usr/bin/env python3
"""Data pack migration 1.20.1 -> 1.21.1:
  * singularised folders: recipes, loot_tables, advancements, structures, functions, predicates,
    item_modifiers, tags/{blocks,items,entity_types,fluids,game_events}
  * recipe result stacks: {"item":..} -> {"id":..}; string results (cooking/stonecutting) -> {"id":..}
  * advancement icon: {"item":..} -> {"id":..}
  * loot: match_tool enchantment predicate -> predicates/minecraft:enchantments
          random_chance_with_looting -> random_chance_with_enchanted_bonus
          looting_enchant            -> enchanted_count_increase
"""
import json, os, re, shutil, sys, glob

root = sys.argv[1]
FOLDER_RENAMES = {"recipes": "recipe", "loot_tables": "loot_table", "advancements": "advancement",
                  "structures": "structure", "functions": "function", "predicates": "predicate",
                  "item_modifiers": "item_modifier"}
TAG_RENAMES = {"blocks": "block", "items": "item", "entity_types": "entity_type", "fluids": "fluid",
               "game_events": "game_event"}
log = []

def move_merge(src, dst):
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(s): move_merge(s, d)
        else:
            if os.path.exists(d): raise SystemExit(f"collision: {s} -> {d}")
            shutil.move(s, d)
    os.rmdir(src)

def rename_folders():
    for datadir in glob.glob(os.path.join(root, "*", "src", "*", "resources", "data")) + \
                   glob.glob(os.path.join(root, "*", "src", "generated", "resources", "data")):
        for ns in os.listdir(datadir):
            nsdir = os.path.join(datadir, ns)
            if not os.path.isdir(nsdir): continue
            for old, new in FOLDER_RENAMES.items():
                if os.path.isdir(os.path.join(nsdir, old)):
                    move_merge(os.path.join(nsdir, old), os.path.join(nsdir, new)); log.append(f"{ns}/{old} -> {new}")
            tags = os.path.join(nsdir, "tags")
            if os.path.isdir(tags):
                for old, new in TAG_RENAMES.items():
                    if os.path.isdir(os.path.join(tags, old)):
                        move_merge(os.path.join(tags, old), os.path.join(tags, new)); log.append(f"{ns}/tags/{old} -> tags/{new}")

def load(path):
    raw = open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    m = re.search(r"\n( +)\"", raw.replace("\r\n", "\n"))
    indent = len(m.group(1)) if m else 2
    return json.loads(raw), indent, crlf, raw.endswith("\n")

def save(path, data, indent, crlf, trailing):
    s = json.dumps(data, indent=indent, ensure_ascii=False)
    if trailing: s += "\n"
    if crlf: s = s.replace("\n", "\r\n")
    open(path, "w", encoding="utf-8", newline="").write(s)

def fix_stack(r):
    if isinstance(r, str): return {"id": r}
    if isinstance(r, dict) and "item" in r:
        r = {("id" if k == "item" else k): v for k, v in r.items()}
        if "nbt" in r: log.append("WARN result has nbt (needs manual components conversion)")
    return r

def fix_recipe(d):
    t = d.get("type", "")
    if "result" in d:
        count = d.pop("count", None) if t == "minecraft:stonecutting" else None
        d["result"] = fix_stack(d["result"])
        if count is not None: d["result"]["count"] = count
    return d

def fix_loot(x):
    if isinstance(x, list): return [fix_loot(v) for v in x]
    if not isinstance(x, dict): return x
    x = {k: fix_loot(v) for k, v in x.items()}
    if x.get("condition") == "minecraft:match_tool":
        pr = x.get("predicate", {})
        if "enchantments" in pr:
            ench = [{"enchantments": e["enchantment"], **({"levels": e["levels"]} if "levels" in e else {})} for e in pr.pop("enchantments")]
            pr.setdefault("predicates", {})["minecraft:enchantments"] = ench
    if x.get("condition") == "minecraft:random_chance_with_looting":
        chance, mult = x.get("chance", 0.0), x.get("looting_multiplier", 0.0)
        x = {"condition": "minecraft:random_chance_with_enchanted_bonus", "enchanted_chance":
             {"type": "minecraft:linear", "base": round(chance + mult, 6), "per_level_above_first": mult},
             "enchantment": "minecraft:looting", "unenchanted_chance": chance}
    if x.get("function") == "minecraft:looting_enchant":
        x["function"] = "minecraft:enchanted_count_increase"; x["enchantment"] = "minecraft:looting"
        if "limit" in x: log.append("NOTE looting_enchant had 'limit' (kept as-is; verify)")
    return x

rename_folders()
counts = {"recipe": 0, "advancement": 0, "loot": 0}
for f in glob.glob(os.path.join(root, "*", "src", "**", "data", "*", "*", "**", "*.json"), recursive=True):
    parts = f.replace(root, "").split(os.sep)
    if "recipe" in parts:
        d, i, c, t = load(f); save(f, fix_recipe(d), i, c, t); counts["recipe"] += 1
    elif "advancement" in parts:
        d, i, c, t = load(f)
        ic = d.get("display", {}).get("icon")
        if isinstance(ic, dict) and "item" in ic:
            d["display"]["icon"] = fix_stack(ic); save(f, d, i, c, t); counts["advancement"] += 1
    elif "loot_table" in parts:
        d, i, c, t = load(f); n = fix_loot(d)
        if n != d: save(f, n, i, c, t); counts["loot"] += 1
print("folder renames:"); [print("  ", l) for l in log if "->" in l]
print("json files updated:", counts)
[print(l) for l in log if "->" not in l]
