#!/usr/bin/env python3
"""Assorted mechanical 1.21.1 API renames.  Usage: 18_misc_api.py <repo-root>

getFirstItem()                       -> getTheItem()                    (ContainerSingleItem / JukeboxBlockEntity)
AbstractGlassBlock / GlassBlock      -> BlockTypeUtil.isGlass(block)    (both are gone; TransparentBlock now also covers
                                        ice, slime and honey, which the old checks did not match, so those are excluded)
StemGrownBlock                       -> BlockTypeUtil.isGourd(block)    (pumpkin and melon)
Item.Properties#defaultDurability    -> durability
Entity#setMaxUpStep(x)               -> STEP_HEIGHT attribute base value
DamageSource#isIndirect()            -> !isDirect()
EntityType#getAABB(x, y, z)          -> getDimensions().makeBoundingBox(x, y, z)
x.getNameTagOffsetY()                -> (x.getBbHeight() + 0.5F)        (the old default; name tags use attachments now)
`stack.getItem() instanceof RecordItem` -> stack.has(JUKEBOX_PLAYABLE)  (RecordItem is gone, discs carry the component)
Binding forms (`instanceof RecordItem disc`), the Stereo jukebox, ride offsets and name tag overrides need hand work
and are reported at the end.
Safe to re-run.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from javautil import iter_java

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
changed = set()
CHAIN = r"((?:[\w$]+(?:\(\))?\.)*[\w$]+(?:\(\))?)"
NOT_BINDING = r"(?!\s+[A-Za-z_$])"


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    changed.add(os.path.relpath(p, ROOT))


def add_import(s, imp):
    line = f"import {imp};"
    if line in s:
        return s
    pkg = imp.rsplit(".", 1)[0]
    if re.search(r"^package " + re.escape(pkg) + r";", s, re.M):
        return s
    m = re.search(r"^import ", s, re.M)
    nl = "\r\n" if "\r\n" in s else "\n"
    if not m:
        m = re.search(r"^package [^\n]*\n", s, re.M)
        return s[:m.end()] + nl + line + nl + s[m.end():]
    return s[:m.start()] + line + nl + s[m.start():]


def operand_start(s, end):
    """Start index of the expression that ends at `end` (a call chain, possibly parenthesised)."""
    i = end
    while i > 0:
        c = s[i - 1]
        if c == ")":
            depth, j = 0, i - 1
            while j >= 0:
                if s[j] == ")":
                    depth += 1
                elif s[j] == "(":
                    depth -= 1
                    if depth == 0:
                        break
                j -= 1
            i = j
            continue
        if c.isalnum() or c in "_$.":
            i -= 1
            continue
        break
    return i


def instanceof_to_call(s, class_names, make):
    """Rewrite `<operand> instanceof <class>` (no pattern binding) with make(operand)."""
    pat = re.compile(r"\binstanceof\s+(?:net\.minecraft\.world\.level\.block\.)?(?:" + "|".join(class_names) + r")\b" + NOT_BINDING)
    while True:
        m = pat.search(s)
        if not m:
            return s
        end = m.start()
        while end > 0 and s[end - 1] in " \t":
            end -= 1
        start = operand_start(s, end)
        operand = s[start:end]
        s = s[:start] + make(operand) + s[m.end():]


BLOCK_TYPE_UTIL = '''package net.hydra.jojomod.util;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HoneyBlock;
import net.minecraft.world.level.block.IceBlock;
import net.minecraft.world.level.block.SlimeBlock;
import net.minecraft.world.level.block.TransparentBlock;

/** Replacements for block classes that no longer exist in 1.21.1. */
public final class BlockTypeUtil {
    private BlockTypeUtil() {}

    /** Old AbstractGlassBlock / GlassBlock check. TransparentBlock also covers ice, slime and honey, so those are excluded. */
    public static boolean isGlass(Block block) {
        return block instanceof TransparentBlock && !(block instanceof IceBlock) && !(block instanceof SlimeBlock)
                && !(block instanceof HoneyBlock);
    }

    /** Old StemGrownBlock check (pumpkin and melon). */
    public static boolean isGourd(Block block) {
        return block == Blocks.PUMPKIN || block == Blocks.MELON;
    }
}
'''

util = os.path.join(ROOT, "common/src/main/java/net/hydra/jojomod/util/BlockTypeUtil.java")
if not os.path.exists(util):
    write(util, BLOCK_TYPE_UTIL)

for p in iter_java(ROOT, ("common/src", "fabric/src", "forge/src")):
    s = read(p)
    o = s
    if "BlockTypeUtil.java" in p:
        continue

    s = re.sub(r"\bgetFirstItem\(\)", "getTheItem()", s)
    s = re.sub(r"\.defaultDurability\(", ".durability(", s)

    if re.search(r"AbstractGlassBlock|GlassBlock|StemGrownBlock", s):
        s = instanceof_to_call(s, ("AbstractGlassBlock", "GlassBlock"), lambda x: f"BlockTypeUtil.isGlass({x})")
        s = instanceof_to_call(s, ("StemGrownBlock",), lambda x: f"BlockTypeUtil.isGourd({x})")
        if "BlockTypeUtil." in s:
            s = add_import(s, "net.hydra.jojomod.util.BlockTypeUtil")
        for dead in ("AbstractGlassBlock", "GlassBlock", "StemGrownBlock"):
            if not re.search(r"\b" + dead + r"\b", re.sub(r"^import [^\n]*\n", "", s, flags=re.M)):
                s = re.sub(r"^import net\.minecraft\.world\.level\.block\." + dead + r";\r?\n", "", s, flags=re.M)

    if "setMaxUpStep(" in s:
        s = re.sub(r"\bthis\.setMaxUpStep\(([^;]*)\);", r"this.getAttribute(Attributes.STEP_HEIGHT).setBaseValue(\1);", s)
        if "Attributes.STEP_HEIGHT" in s:
            s = add_import(s, "net.minecraft.world.entity.ai.attributes.Attributes")

    if ".isIndirect()" in s:
        s = re.sub(r"!" + CHAIN + r"\.isIndirect\(\)", r"\1.isDirect()", s)
        s = re.sub(CHAIN + r"\.isIndirect\(\)", r"!\1.isDirect()", s)

    if ".getAABB(" in s:
        s = re.sub(r"\b((?:ModEntities|EntityType)\.\w+)\.getAABB\(", r"\1.getDimensions().makeBoundingBox(", s)

    if ".getNameTagOffsetY()" in s:
        s = re.sub(r"(?<![\w$.])" + CHAIN + r"\.getNameTagOffsetY\(\)", lambda m: f"({m.group(1)}.getBbHeight() + 0.5F)"
                   if m.group(1) != "super" else m.group(0), s)

    if "RecordItem" in s:
        s = re.sub(CHAIN + r"\.getItem\(\) instanceof RecordItem\b" + NOT_BINDING, r"\1.has(DataComponents.JUKEBOX_PLAYABLE)", s)
        s = re.sub(r"\b(\w+) instanceof RecordItem\b" + NOT_BINDING, r"\1.components().has(DataComponents.JUKEBOX_PLAYABLE)", s)
        if "JUKEBOX_PLAYABLE" in s:
            s = add_import(s, "net.minecraft.core.component.DataComponents")
        if not re.search(r"\bRecordItem\b", re.sub(r"^import [^\n]*\n", "", s, flags=re.M)):
            s = re.sub(r"^import net\.minecraft\.world\.item\.RecordItem;\r?\n", "", s, flags=re.M)

    if s != o:
        write(p, s)

REPORT = r"instanceof RecordItem\s+\w|Deserializer<|getMyRidingOffset|getPassengersRidingOffset|getNameTagOffsetY|\bRecordItem\b"
for p in iter_java(ROOT, ("common/src", "fabric/src", "forge/src")):
    for m in re.finditer(r".*(" + REPORT + r").*", read(p)):
        line = m.group(0).strip()
        if not line.startswith(("import ", "//", "*", "/*")):
            print(f"  left over: {os.path.relpath(p, ROOT)}: {line[:110]}")
print(f"18_misc_api: {len(changed)} files changed")
