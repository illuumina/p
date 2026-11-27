#!/usr/bin/env python3
"""Second round of 1.21.1 API changes. Usage: 10_api_renames.py <repo-root>  (run once)"""
import collections, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import javautil as ju

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
base = root / "common/src/main/java/net/hydra/jojomod"
counts = collections.Counter()

def imports(text, *names):
    add = "".join(f"import {n};\n" for n in names if f"import {n};" not in text)
    return re.sub(r"^(package [^\n]+\n\n?)", lambda m: m.group(1) + add, text, count=1, flags=re.M)

def apply(text, edits):
    for a, b, new in sorted(edits, reverse=True):
        text = text[:a] + new + text[b:]
    return text

def receiver_start(mask, dot):
    """Start of the expression that ends just before mask[dot] == '.'."""
    i = dot
    while True:
        while i and mask[i - 1].isspace(): i -= 1
        if i and mask[i - 1] == ")":
            depth = 0
            while True:
                i -= 1
                depth += (mask[i] == ")") - (mask[i] == "(")
                if depth == 0: break
            if mask[i - 1].isalnum() or mask[i - 1] in "_$": continue
            return i
        j = i
        while j and (mask[j - 1].isalnum() or mask[j - 1] in "_$"): j -= 1
        if j == i: raise ValueError("no receiver")
        k = j
        while k and mask[k - 1].isspace(): k -= 1
        if k and mask[k - 1] == ".":
            i = k - 1; continue
        return j

# ---- item durability ---------------------------------------------------------------------------
def hurt_and_break(path, text):
    mask, edits = ju.mask_literals(text), []
    for m in re.finditer(r"\.hurtAndBreak\(", mask):
        spans, _ = ju.parse_arg_spans(text, m.end() - 1)
        if len(spans) != 3: continue
        a, b = spans[2]
        lam = text[a:b]
        if "->" not in lam: continue
        ev = re.search(r"broadcastBreakEvent\(", lam)
        if not ev:
            slot = "EquipmentSlot.MAINHAND"
        else:
            arg = ju.parse_args(lam, ev.end() - 1)[0][0]
            if arg.startswith("EquipmentSlot."):
                slot = arg
            elif arg.startswith("InteractionHand.") or arg.endswith(("Hand()", ".getHand()")):
                slot = f"LivingEntity.getSlotForHand({arg})"
            else:
                types = set(re.findall(r"\b(InteractionHand|EquipmentSlot)\s+" + re.escape(arg) + r"(?![\w$])", text[:a]))
                kind = re.findall(r"\b(InteractionHand|EquipmentSlot)\s+" + re.escape(arg) + r"(?![\w$])", text[:a])
                if not kind: sys.exit(f"{path}: unknown type of {arg}")
                slot = arg if kind[-1] == "EquipmentSlot" else f"LivingEntity.getSlotForHand({arg})"
        lead = len(lam) - len(lam.lstrip())
        edits.append((a + lead, b, slot))
    if edits:
        counts["hurtAndBreak"] += len(edits)
        new = apply(text, edits)
        need = [n for n, c in (("net.minecraft.world.entity.EquipmentSlot", "EquipmentSlot."),
                               ("net.minecraft.world.entity.LivingEntity", "LivingEntity.getSlotForHand")) if c in new]
        text = imports(new, *need)
    return text

def item_hurt(path, text):
    while True:
        mask = ju.mask_literals(text)
        for m in re.finditer(r"\.hurt\(", mask):
            spans, close = ju.parse_arg_spans(text, m.end() - 1)
            if len(spans) != 3: continue
            n, rnd, who = (text[a:b].strip() for a, b in spans)
            if not rnd.endswith(".getRandom()"): continue
            s = receiver_start(mask, m.start())
            stack = text[s:m.start()].strip()
            level = rnd[:-len(".getRandom()")]
            text = text[:s] + f"ItemDamage.hurt({stack}, {n}, {level}, {who})" + text[close + 1:]
            text = imports(text, "net.hydra.jojomod.util.ItemDamage")
            counts["itemHurt"] += 1
            break
        else:
            return text

# ---- vertex consumers --------------------------------------------------------------------------
def vertex_chains(path, text):
    while True:
        mask = ju.mask_literals(text)
        end = re.search(r"\.\s*endVertex\(\)", mask)
        if not end: return text
        start = max(mask.rfind(c, 0, end.start()) for c in ";{}") + 1
        first = re.search(r"\.\s*vertex\(", mask[start:end.start()])
        if not first: sys.exit(f"{path}: endVertex without vertex")
        edits, i, depth = [(len(text[:end.start()].rstrip()), end.end(), "")], start + first.start(), 0
        while i < end.start():
            c = mask[i]
            depth += (c in "([") - (c in ")]")
            m = re.compile(r"\.(\s*)(vertex|color|uv|overlayCoords|uv2|normal)\(").match(mask, i) if depth == 0 else None
            if m:
                name = m.group(2)
                spans, _ = ju.parse_arg_spans(text, m.end() - 1)
                args = [text[a:b].strip() for a, b in spans]
                new = {"vertex": "addVertex", "color": "setColor", "uv": "setUv", "normal": "setNormal",
                       "overlayCoords": "setOverlay" if len(args) == 1 else "setUv1",
                       "uv2": "setLight" if len(args) == 1 else "setUv2"}[name]
                edits.append((m.start(2), m.end(2), new))
                if name == "vertex":
                    for (a, b), arg in zip(spans, args):
                        if arg.startswith("(double)"):
                            a += len(text[a:b]) - len(text[a:b].lstrip())
                            edits.append((a, a + len("(double)"), "(float)"))
                if name == "normal" and len(args) == 4:
                    a, b = spans[0]
                    pose = None
                    if args[0].endswith(".normal()"):
                        pose = args[0][:-len(".normal()")]
                    else:
                        found = re.findall(r"Matrix3f " + re.escape(args[0]) + r" = ([^;]+)\.normal\(\);", text[:a])
                        if found: pose = found[-1]
                    if pose:
                        a += len(text[a:b]) - len(text[a:b].lstrip())
                        edits.append((a, b, pose))
                    else:
                        print(f"  normal matrix to fix by hand: {path.name}: {args[0]}")
            i += 1
        text = apply(text, edits)
        counts["vertexChains"] += 1

# ---- block overrides ---------------------------------------------------------------------------
def pathfindable(path, text):
    pat = r"boolean isPathfindable\(\s*BlockState ([\w$]+),\s*BlockGetter ([\w$]+),\s*BlockPos ([\w$]+),\s*PathComputationType ([\w$]+)\)\s*\{"
    for m in reversed(list(re.finditer(pat, text))):
        state, getter, pos, kind = m.groups()
        depth, j = 0, m.end() - 1
        while True:
            depth += (text[j] == "{") - (text[j] == "}")
            if depth == 0: break
            j += 1
        body = text[m.end() - 1:j + 1]
        body = re.sub(r"super\.isPathfindable\([^()]*\)", f"super.isPathfindable({state}, {kind})", body)
        if re.search(r"(?<![\w$])(" + re.escape(getter) + "|" + re.escape(pos) + r")(?![\w$])", body):
            sys.exit(f"{path}: isPathfindable body needs the level")
        text = text[:m.start()] + f"boolean isPathfindable(BlockState {state}, PathComputationType {kind}) " + body + text[j + 1:]
        counts["isPathfindable"] += 1
    return text

def clone_stack(path, text):
    text, n = re.subn(r"(ItemStack getCloneItemStack\(\s*)BlockGetter( [\w$]+,\s*BlockPos)", r"\1LevelReader\2", text)
    counts["getCloneItemStack"] += n
    return imports(text, "net.minecraft.world.level.LevelReader") if n else text

def will_destroy(path, text):
    pat = r"void playerWillDestroy\(\s*Level [\w$]+,\s*BlockPos [\w$]+,\s*BlockState ([\w$]+),\s*Player [\w$]+\)\s*\{"
    for m in reversed(list(re.finditer(pat, text))):
        state = m.group(1)
        mask, depth, j = ju.mask_literals(text), 0, m.end() - 1
        while True:
            depth += (mask[j] == "{") - (mask[j] == "}")
            if depth == 0: break
            j += 1
        body = text[m.end() - 1:j]
        if "->" in body: sys.exit(f"{path}: lambda in playerWillDestroy, fix by hand")
        body = re.sub(r"\breturn;", f"return {state};", body).rstrip()
        last = re.search(r"\n([ \t]*)(super\.playerWillDestroy\([^;]*\);)$", body)
        if last:
            body = body[:last.start()] + f"\n{last.group(1)}return {last.group(2)}"
        else:
            body += f"\n        return {state};"
        header = text[m.start():m.end()].replace("void playerWillDestroy", "BlockState playerWillDestroy", 1)
        text = text[:m.start()] + header + body[1:] + "\n    " + text[j:]
        counts["playerWillDestroy"] += 1
    return text

# ---- simple renames ----------------------------------------------------------------------------
SKIN_FILES = {"FirstPersonArmsModel", "FirstPersonArmsSlimModel", "PlayerChestPart", "PlayerSmallChestPart",
              "FakeCapeLayer", "VisagePartLayer", "PlayerNPCRenderer", "PlayerAlexRenderer",
              "PlayerModifiedRenderer", "CloneRenderer", "ManhattanCapeLayer", "ZPlayerModel", "ZPlayerRender",
              "ZItemInHandRenderer", "AchtungCapeLayer"}
MC = r"((?<![\w$.])(?:mc|minecraft|this\.minecraft|Minecraft\.getInstance\(\)))"

def renames(path, text):
    def r(key, pat, new, *need):
        nonlocal text
        text, n = re.subn(pat, new, text)
        counts[key] += n
        if n and need: text = imports(text, *need)
    r("frameDelta", MC + r"\.getDeltaFrameTime\(\)", r"\1.getTimer().getGameTimeDeltaTicks()")
    r("partialTick", MC + r"\.getFrameTime\(\)", r"\1.getTimer().getGameTimeDeltaPartialTick(true)")
    r("dimension", r"\.dimensionTypeId\(\)", ".dimensionTypeRegistration().unwrapKey().orElseThrow()")
    r("setThrower", r"\.setThrower\(((?:this\.)?[\w$]+(?:\.getSelf\(\))?)\.getUUID\(\)\)", r".setThrower(\1)")
    r("modelLocation", r'new ModelResourceLocation\(\s*(Roundabout\.MOD_ID),\s*("[^"]*"),\s*("[^"]*")\)',
      r"new ModelResourceLocation(ResourceLocation.fromNamespaceAndPath(\1, \2), \3)",
      "net.minecraft.resources.ResourceLocation")
    r("terrainParticles", r"\.noParticlesOnBreak\(\)", ".noTerrainParticles()")
    r("sneak", r"0\.3F \+ EnchantmentHelper\.getSneakingSpeedBonus\((this\.getSelf\(\)|self)\)",
      r"MainUtil.getSneakingSpeed(\1)", "net.hydra.jojomod.util.MainUtil")
    r("sneak", r"EnchantmentHelper\.getSneakingSpeedBonus\((this\.getSelf\(\)|self)\)",
      r"(MainUtil.getSneakingSpeed(\1) - 0.3F)", "net.hydra.jojomod.util.MainUtil")
    if path.stem in SKIN_FILES:
        r("skin", r"\.getSkinTextureLocation\(\)", ".getSkin().texture()")
        r("cape", r"\.getCloakTextureLocation\(\)", ".getSkin().capeTexture()")
        r("cape", r"[\w$]+\.isCapeLoaded\(\) && ", "")
    if "Vanishable" in text:
        r("vanishable", r"import net\.minecraft\.world\.item\.Vanishable;\n", "")
        r("vanishable", r" implements Vanishable(?=\s*\{)", "")
        r("vanishable", r"\(([\w$]+)\.getItem\(\) instanceof Vanishable\)", r"\1.isDamageableItem()")
    if "net.minecraft.core.BlockSource" in text:
        r("blockSource", r"net\.minecraft\.core\.BlockSource;", "net.minecraft.core.dispenser.BlockSource;")
        for v in set(re.findall(r"\bBlockSource ([\w$]+)", text)):
            e = re.escape(v)
            for old, new in (("getLevel", "level"), ("getPos", "pos"), ("getBlockState", "state")):
                r("blockSource", r"(?<![\w$])" + e + r"\." + old + r"\(\)", v.replace("\\", "") + "." + new + "()")
            for axis in "xyz":
                r("blockSource", r"(?<![\w$])" + e + r"\." + axis + r"\(\)", v + ".center()." + axis + "()")
    return text

for path in sorted((root / "common/src/main/java").rglob("*.java")):
    raw = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    old = text = raw.replace("\r\n", "\n")
    for step in (hurt_and_break, item_hurt, vertex_chains, pathfindable, clone_stack, will_destroy, renames):
        text = step(path, text)
    if path == base / "util/MainUtil.java":
        text = text.replace("    public static void saveStandProgress(",
'''    /** Crouching speed as a fraction of walking speed; only some entities have the attribute. */
    public static float getSneakingSpeed(LivingEntity entity) {
        return entity.getAttributes().hasAttribute(Attributes.SNEAKING_SPEED)
                ? (float) entity.getAttributeValue(Attributes.SNEAKING_SPEED) : 0.3F;
    }

    public static void saveStandProgress(''', 1)
        text = imports(text, "net.minecraft.world.entity.ai.attributes.Attributes")
    if text != old:
        path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
        counts["files"] += 1

# ---- custom vertex helpers that took the normal matrix: pass the pose instead ----------------------------
HELPERS = {"client/models/layers/ModFirstPersonLayers.java": ("$$2", "matrix3f", "posestack$pose"),
           "client/models/layers/playerlike/PlayerLikeBeeStingLayer.java": ("$$2", "$$20", "$$18"),
           "client/models/projectile/renderers/BoneProjectileRenderer.java": ("normal", "normalMatrix", "lastPose"),
           "client/models/projectile/renderers/StandArrowRenderer.java": ("$$1", "$$21", "$$19")}
for rel, (param, local, pose) in HELPERS.items():
    path = base / rel
    raw = path.read_bytes().decode("utf-8")
    text, n = re.subn(r"Matrix3f " + re.escape(param) + r"(?=[,)])", "PoseStack.Pose " + param, raw)
    text, d = re.subn(r"\r?\n[ \t]*Matrix3f " + re.escape(local) + r" = [^;\n]+;", "", text)
    text, c = re.subn(r"(?<![\w$])" + re.escape(local) + r"(?![\w$])", lambda m: pose, text)
    if n != 1 or d != 1 or c < 1: sys.exit(f"{rel}: helper changed upstream ({n}, {d}, {c})")
    text = text.replace("\r\n", "\n")
    text = imports(text, "com.mojang.blaze3d.vertex.PoseStack")
    path.write_bytes((text.replace("\n", "\r\n") if "\r\n" in raw else text).encode("utf-8"))

painting = base / "client/models/paintings/CustomPaintingRenderer.java"
raw = painting.read_bytes().decode("utf-8")
text, d = re.subn(r"\r?\n[ \t]*Matrix3f normal = last\.normal\(\);", "", raw)
text, n = re.subn(r"Matrix3f normal(?=,)", "PoseStack.Pose last", text)
text, c = re.subn(r"vertex\(pose, normal,", "vertex(pose, last,", text)
if d < 1 or n != 1 or c < 1: sys.exit(f"CustomPaintingRenderer changed upstream ({d}, {n}, {c})")
painting.write_bytes(text.encode("utf-8"))

(base / "util/ItemDamage.java").write_text('''package net.hydra.jojomod.util;

import net.minecraft.advancements.CriteriaTriggers;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;

import javax.annotation.Nullable;

public final class ItemDamage {
    private ItemDamage() {
    }

    /**
     * The 1.20.1 {@code ItemStack#hurt}: adds damage without shrinking the stack.
     * Returns true once the item is out of durability, so the caller decides what breaking means.
     */
    public static boolean hurt(ItemStack stack, int amount, Level level, @Nullable ServerPlayer player) {
        if (!stack.isDamageableItem()) return false;
        if (amount > 0 && level instanceof ServerLevel server) {
            amount = EnchantmentHelper.processDurabilityChange(server, stack, amount);
            if (amount <= 0) return false;
        }
        int damage = stack.getDamageValue() + amount;
        if (player != null && amount != 0) CriteriaTriggers.ITEM_DURABILITY_CHANGED.trigger(player, stack, damage);
        stack.setDamageValue(damage);
        return damage >= stack.getMaxDamage();
    }
}
''')
print(dict(counts))
