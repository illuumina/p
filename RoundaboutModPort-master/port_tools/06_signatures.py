#!/usr/bin/env python3
"""1.20.5+ signature changes for Item#appendHoverText and BlockEntity save/load. Usage: 06_signatures.py <repo-root>
Safe to re-run. Does NOT migrate item NBT (hasTag/getTagElement); that is a separate design decision."""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
src = root / "common/src/main/java"
REG = "HolderLookup.Provider registries"
counts = {"tooltip": 0, "tooltip_mixin": 0, "block_entity": 0, "callers": 0}

def add_import(text, name, nl):
    if f"import {name};" in text:
        return text
    return re.sub(r"^import ", f"import {name};{nl}import ", text, count=1, flags=re.M)

def block_end(text, start):
    depth = 0
    for i in range(text.index("{", start), len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return i + 1
    raise ValueError("unbalanced braces")

def methods(text, header, fix):
    """Apply fix(match, method_text) to every method whose header matches."""
    for m in reversed(list(re.finditer(header, text))):
        end = block_end(text, m.start())
        text = text[:m.start()] + fix(m, text[m.start():end]) + text[end:]
    return text

def tooltip(m, body):
    counts["tooltip"] += 1
    level = re.escape(m["level"])
    head, rest = body.split("{", 1)
    head = re.sub(r"@[\w.]*Nullable\s+Level\s+" + level + r"(?![\w$])", "Item.TooltipContext context", head)
    # an empty context (formerly a null level) has no registries
    rest = re.sub(r"(?<![\w$])" + level + r"\s*!=\s*null", "context.registries() != null", rest)
    rest = re.sub(r"(super\.appendHoverText\([\w$]+\s*,\s*)" + level + r"(?![\w$])", r"\1context", rest)
    return head + "{" + rest

def block_entity(m, body):
    counts["block_entity"] += 1
    name, p = m["name"], m["param"]
    head, rest = body.split("{", 1)
    if name == "getUpdateTag":
        head = head.replace("getUpdateTag()", f"getUpdateTag({REG})")
        rest = rest.replace("super.getUpdateTag()", "super.getUpdateTag(registries)")
    else:
        head = head.replace(f"CompoundTag {p})", f"CompoundTag {p}, {REG})")
        if name == "load":
            head = head.replace("public void load(", "protected void loadAdditional(")
            rest = rest.replace(f"super.load({p})", f"super.loadAdditional({p}, registries)")
        else:
            rest = rest.replace(f"super.saveAdditional({p})", f"super.saveAdditional({p}, registries)")
    rest = rest.replace("saveWithoutMetadata()", "saveWithoutMetadata(registries)")
    rest = re.sub(r"((?<![\w.])|(?<=this\.))saveAdditional\(([\w$]+)\)", r"saveAdditional(\2, registries)", rest)
    rest = re.sub(r"\.save\(new CompoundTag\(\)\)", ".save(registries, new CompoundTag())", rest)
    rest = rest.replace("ItemStack.of(", "ItemStack.parseOptional(registries, ")
    return head + "{" + rest

# call sites outside the overrides: (file, old, new)
CALLERS = [
    ("block/InvisiBlockEntity.java", "restored.load(originalTag)", "restored.loadWithComponents(originalTag, level.registryAccess())"),
    ("stand/powers/PowersAchtungBaby.java", "replacedEntity.saveWithFullMetadata()", "replacedEntity.saveWithFullMetadata(sl.registryAccess())"),
    ("util/MainUtil.java", "blockentity.saveToItem(itemstack)", "blockentity.saveToItem(itemstack, player.registryAccess())"),
]

for path in sorted(src.rglob("*.java")):
    old = path.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in old else "\n"
    text = methods(old, r"public void appendHoverText\(ItemStack [\w$]+,\s*@[\w.]*Nullable\s+Level\s+(?P<level>[\w$]+)", tooltip)
    if text != old:
        text = add_import(text, "net.minecraft.world.item.Item", nl)
    if re.search(r"@Mixin\((Potion)?Item\.class\)", text):
        text, n = re.subn(r"(void \w+\(ItemStack [\w$]+, )Level ([\w$]+)(, List<Component> [\w$]+, TooltipFlag [\w$]+, CallbackInfo)",
                          r"\1Item.TooltipContext context\3", text)
        if n:
            counts["tooltip_mixin"] += n
            text = add_import(text, "net.minecraft.world.item.Item", nl)
    if re.search(r"class \w+ extends BlockEntity\b", text):
        before = text
        text = methods(text, r"(public|protected) (void|CompoundTag) (?P<name>load|saveAdditional|getUpdateTag)\((CompoundTag (?P<param>[\w$]+))?\)(?=\s*\{)", block_entity)
        if text != before:
            text = add_import(text, "net.minecraft.core.HolderLookup", nl)
    for file, a, b in CALLERS:
        if path.as_posix().endswith("jojomod/" + file):
            counts["callers"] += text.count(a)
            text = text.replace(a, b)
    if text != old:
        path.write_bytes(text.encode("utf-8"))
print(counts)
