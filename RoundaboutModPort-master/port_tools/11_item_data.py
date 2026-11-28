#!/usr/bin/env python3
"""Remaining item NBT -> data components (visage, firearm, lighter, memory piece, imbue, ...). Usage: 11_item_data.py <repo-root>  (run once)
No 1.20.1 data conversion (decided)."""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
base = root / "common/src/main/java/net/hydra/jojomod"
files = {}

def load(rel):
    path = root / rel if rel.startswith("fabric/") else base / rel
    if path not in files:
        raw = path.read_bytes().decode("utf-8")
        files[path] = [raw.replace("\r\n", "\n"), "\r\n" in raw]
    return files[path]

def sub(rel, old, new, count=1):
    """Exact replacement; fails loudly if upstream changed. count=None means every occurrence."""
    f = load(rel)
    n = f[0].count(old)
    if n == 0 or (count is not None and n != count):
        sys.exit(f"{rel}: expected {count or 'some'} of {old!r}, found {n}")
    f[0] = f[0].replace(old, new)

def rx(rel, pattern, new, count=1):
    f = load(rel)
    f[0], n = re.subn(pattern, lambda m: m.expand(new), f[0], flags=re.S)
    if n == 0 or (count is not None and n != count):
        sys.exit(f"{rel}: expected {count or 'some'} of /{pattern}/, found {n}")

def imports(rel, *names):
    f = load(rel)
    add = "".join(f"import {n};\n" for n in names if f"import {n};" not in f[0])
    f[0] = re.sub(r"^(package [^\n]+\n\n?)", lambda m: m.group(1) + add, f[0], count=1, flags=re.M)


J = "net.hydra.jojomod."
C = J + "item.component.ModDataComponents"
VM = J + "item.component.VisageModifications"
SIGN = J + "block.StreetSignBlock"
DC = "net.minecraft.core.component.DataComponents"
CUSTOM = "net.minecraft.world.item.component.CustomData"
PROFILE = "net.minecraft.world.item.component.ResolvableProfile"
M = "ModDataComponents."

new_files = {}
new_files["item/component/VisageModifications.java"] = """package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;

/** Player-chosen proportions saved on a modification mask. */
public record VisageModifications(int height, int width, int head, int chest) {
    public static final VisageModifications DEFAULT = new VisageModifications(0, 0, 0, 0);

    public static final Codec<VisageModifications> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.INT.optionalFieldOf("height", 0).forGetter(VisageModifications::height),
            Codec.INT.optionalFieldOf("width", 0).forGetter(VisageModifications::width),
            Codec.INT.optionalFieldOf("head", 0).forGetter(VisageModifications::head),
            Codec.INT.optionalFieldOf("chest", 0).forGetter(VisageModifications::chest)
    ).apply(instance, VisageModifications::new));

    public static final StreamCodec<ByteBuf, VisageModifications> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, VisageModifications::height,
            ByteBufCodecs.VAR_INT, VisageModifications::width,
            ByteBufCodecs.VAR_INT, VisageModifications::head,
            ByteBufCodecs.VAR_INT, VisageModifications::chest,
            VisageModifications::new);

    /** The stack's proportions, or all zero if it was never configured. */
    public static VisageModifications of(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.VISAGE_MODIFICATIONS, DEFAULT);
    }
}
"""

# ---------------------------------------------------------------- component registry
R = "item/component/ModDataComponents.java"
def decl(java, field, name, codec, stream):
    return (f"    public static final DataComponentType<{java}> {field} =\n"
            f"            create(\"{name}\", {codec}, {stream});\n")
def flag(field, name):
    return decl("Boolean", field, name, "Codec.BOOL", "ByteBufCodecs.BOOL")
def integer(field, name):
    return decl("Integer", field, name, "Codec.INT", "ByteBufCodecs.VAR_INT")
def uuid(field, name):
    return decl("UUID", field, name, "UUIDUtil.CODEC", "UUIDUtil.STREAM_CODEC")
def data(field, name):
    return decl("CustomData", field, name, "CustomData.CODEC", "CustomData.STREAM_CODEC")
decls = (
    "\n"
    + decl("VisageModifications", "VISAGE_MODIFICATIONS", "visage_modifications",
           "VisageModifications.CODEC", "VisageModifications.STREAM_CODEC")
    + "    private static final StreamCodec<ByteBuf, Map<String, Integer>> CORPSE_STREAM_CODEC =\n"
      "            ByteBufCodecs.map(HashMap::new, ByteBufCodecs.STRING_UTF8, ByteBufCodecs.VAR_INT);\n"
      "    /** How many of each corpse a body bag holds, keyed by corpse name. */\n"
    + decl("Map<String, Integer>", "BODY_BAG_CORPSES", "body_bag_corpses",
           "Codec.unboundedMap(Codec.STRING, Codec.INT)", "CORPSE_STREAM_CODEC")
    + flag("PEARL_JAM_FOOD", "pearl_jam_food")
    + integer("AMMO_COUNT", "ammo_count")
    + flag("RELOADING", "reloading")
    + integer("TREE_IMBUED_SHOTS", "tree_imbued_shots")
    + uuid("TREE_IMBUED_OWNER", "tree_imbued_owner")
    + flag("TREE_IMBUED_LOADED", "tree_imbued_loaded")
    + "    /** True while a fancy lighter is shut. */\n"
    + flag("LIGHTER_SHUT", "lighter_shut")
    + uuid("LIGHTER_OWNER", "lighter_owner")
    + data("STRAY_CAT", "stray_cat")
    + data("MEMORY_PIECE", "memory_piece")
    + integer("STORED_EXPERIENCE", "stored_experience")
    + integer("FLESH_MISSING", "flesh_missing")
    + data("GE_IMBUE", "ge_imbue")
    + flag("JJF_SPIT_AMMO", "jjf_spit_ammo")
    + integer("ACID_SKIN", "acid_skin"))
sub(R, "\n    private ModDataComponents() {\n    }\n", decls +
    "\n    private ModDataComponents() {\n    }\n\n"
    "    /** A mutable copy of a free-form component; write changes back with {@code CustomData.set}. */\n"
    "    public static CompoundTag copyData(ItemStack stack, DataComponentType<CustomData> type) {\n"
    "        return stack.getOrDefault(type, CustomData.EMPTY).copyTag();\n    }\n")
imports(R, "io.netty.buffer.ByteBuf", "net.minecraft.core.UUIDUtil", "net.minecraft.nbt.CompoundTag",
        "net.minecraft.world.item.ItemStack", "java.util.HashMap", "java.util.UUID")

# ---------------------------------------------------------------- visage modifications
V = "VISAGE_MODIFICATIONS"
for rel in ["mixin/ZPlayerRender.java", "client/models/substand/renderers/CloneRenderer.java"]:
    rx(rel, r'if \(visage\.getTag\(\) != null\) \{\s*CompoundTag tag = visage\.getOrCreateTagElement\("modifications"\);\s*'
            r'if \(tag\.contains\("height"\) \|\| tag\.contains\("width"\)\) \{',
       '{\n                        if (visage.has(' + M + V + ')) {')
    imports(rel, C)
rx("mixin/ZPlayerModel.java", r'CompoundTag tag = visage\.getOrCreateTagElement\("modifications"\);(\s*)'
   r'if \(tag != null && tag\.contains\("head"\)\) \{(\s*)int faceSize = tag\.getInt\("head"\);',
   r'if (visage.has(' + M + V + r')) {\2int faceSize = VisageModifications.of(visage).head();', count=2)
imports("mixin/ZPlayerModel.java", C, VM)

S = "client/gui/ModificationVisageScreen.java"
rx(S, r'stack\.getOrCreateTagElement\("modifications"\)\.contains\("\w+"\)', "stack.has(" + M + V + ")", count=4)
rx(S, r'[ \t]*if \(!delStack\.getOrCreateTagElement\("modifications"\)\.contains\("height"\)\)\{\s*delStack\.removeTagKey\("modifications"\);\s*\}\n', "")
rx(S, r'mask2\.getOrCreateTagElement\("modifications"\)\.putInt\("height", visageHeight\);.*?putInt\("chest", chestType\);',
   'mask2.set(' + M + V + ',\n                    new VisageModifications(visageHeight, visageWidth, visageHeadSize, chestType));')
imports(S, C, VM)
P = "networking/ClientToServerPackets.java"
rx(P, r'stack\.getOrCreateTagElement\("modifications"\)\.putInt\("height", \(int\) vec\.x\);.*?putInt\("chest", chest\);',
   'stack.set(' + M + V + ',\n                                    new VisageModifications((int) vec.x, (int) vec.y, (int) vec.z, chest));')
imports(P, C, VM)

reads = re.compile(r'(?<![\w$])([\w$]+)\.getOrCreateTagElement\("modifications"\)\.getInt\("(height|width|head|chest)"\)')
for path in sorted(base.rglob("*.java")):
    rel = path.relative_to(base).as_posix()
    text = files[path][0] if path in files else path.read_bytes().decode("utf-8")
    if reads.search(text):
        f = load(rel)
        f[0] = reads.sub(lambda m: f"VisageModifications.of({m[1]}).{m[2]}()", f[0])
        imports(rel, VM)

# ---------------------------------------------------------------- body bags
B = "item/BodyBagItem.java"
rx(B, r'CompoundTag \$\$1 = stack\.getOrCreateTagElement\("bodies"\);\s*String str = fm\.getData\(\);\s*bodyCount = \$\$1\.getInt\(str\);',
   'String str = fm.getData();\n            bodyCount = getCorpses(stack, str);')
sub(B, "$$1.putInt(str,bodyCount);", "setCorpses(stack, str, bodyCount);")
rx(B, r'\n\}\s*$', """
    public static int getCorpses(ItemStack stack, String corpse) {
        return stack.getOrDefault(ModDataComponents.BODY_BAG_CORPSES, Map.<String, Integer>of()).getOrDefault(corpse, 0);
    }

    public static void setCorpses(ItemStack stack, String corpse, int count) {
        Map<String, Integer> corpses =
                new HashMap<>(stack.getOrDefault(ModDataComponents.BODY_BAG_CORPSES, Map.<String, Integer>of()));
        corpses.put(corpse, count);
        stack.set(ModDataComponents.BODY_BAG_CORPSES, Map.copyOf(corpses));
    }

}
""")
imports(B, C, "java.util.HashMap", "java.util.Map")
for rel, var in [(P, "item"), ("client/gui/CorpseBagScreen.java", "stack")]:
    rx(rel, r'[ \t]*CompoundTag \$\$1 = ' + var + r'\.getOrCreateTagElement\("bodies"\);\n', "")
    rx(rel, r'= \$\$1\.getInt\("(\w+)"\);', r'= BodyBagItem.getCorpses(' + var + r', "\1");', count=6)
    imports(rel, J + "item.BodyBagItem")
rx(P, r'item\.getOrCreateTagElement\("bodies"\)\.putInt\("(\w+)", (\w+)\);', r'BodyBagItem.setCorpses(item, "\1", \2);', count=6)

# ---------------------------------------------------------------- energized food
E = M + "PEARL_JAM_FOOD"
for rel in ["mixin/pearl_jam/EnergizedFoodEffectMixin.java", "mixin/pearl_jam/EnergizedFoodLoreTextMixin.java",
            "mixin/pearl_jam/EnergizedWaterMixin.java", "stand/powers/PowersPearlJam.java",
            "fabric/src/main/java/net/hydra/jojomod/mixin/fabric/FabricEnergizedFoodHungerMixin.java"]:
    f = load(rel)
    subject = r'(\(\(ItemEntity\) ent\)\.getItem\(\)|[\w$]+)'
    f[0] = f[0].replace('foodStack.getTag().putBoolean("pearljamfood", true);', f'foodStack.set({E}, true);')
    f[0], a = re.subn(subject + r'\.get(?:OrCreate)?Tag\(\)\.contains\("pearljamfood"\)', lambda m: f"{m[1]}.has({E})", f[0])
    f[0] = re.sub(r'([\w$]+)\.hasTag\(\)', lambda m: f"{m[1]}.has({E})", f[0])
    if a == 0:
        sys.exit(f"{rel}: no energized food check found")
    imports(rel, C)

# ---------------------------------------------------------------- firearms
F = "item/FirearmItem.java"
sub(F, "gunStack.getOrCreateTag().getInt(TREE_IMBUED_SHOTS_TAG)", f"gunStack.getOrDefault({M}TREE_IMBUED_SHOTS, 0)", 2)
sub(F, "gunStack.getOrCreateTag().putInt(TREE_IMBUED_SHOTS_TAG, currentImbued + remove);",
       f"gunStack.set({M}TREE_IMBUED_SHOTS, currentImbued + remove);", 2)
sub(F, 'gunStack.getOrCreateTag().putUUID(TREE_IMBUED_OWNER_TAG, imbue.getUUID("Owner"));',
       f'gunStack.set({M}TREE_IMBUED_OWNER, imbue.getUUID("Owner"));', 2)
sub(F, "itemStack.getOrCreateTag().getInt(TREE_IMBUED_SHOTS_TAG)", f"itemStack.getOrDefault({M}TREE_IMBUED_SHOTS, 0)")
sub(F, "itemStack.getOrCreateTag().putInt(TREE_IMBUED_SHOTS_TAG, imbuedShots - 1);", f"itemStack.set({M}TREE_IMBUED_SHOTS, imbuedShots - 1);")
sub(F, "itemStack.getOrCreateTag().hasUUID(TREE_IMBUED_OWNER_TAG)", f"itemStack.has({M}TREE_IMBUED_OWNER)")
sub(F, "itemStack.getOrCreateTag().getUUID(TREE_IMBUED_OWNER_TAG)", f"itemStack.get({M}TREE_IMBUED_OWNER)")
sub(F, "itemStack.getOrCreateTag().remove(TREE_IMBUED_OWNER_TAG);", f"itemStack.remove({M}TREE_IMBUED_OWNER);")
sub(F, "return stack.getOrCreateTag().getInt(AMMO_COUNT_TAG);", f"return stack.getOrDefault({M}AMMO_COUNT, 0);")
sub(F, "stack.getOrCreateTag().putInt(AMMO_COUNT_TAG, count);", f"stack.set({M}AMMO_COUNT, count);")
sub(F, "return stack.getOrCreateTag().getBoolean(RELOADING_TAG);", f"return stack.getOrDefault({M}RELOADING, false);", 2)
sub(F, "stack.getOrCreateTag().putBoolean(RELOADING_TAG, value);", f"stack.set({M}RELOADING, value);")
rx(F, r'\n[ \t]*public static final String (AMMO_COUNT|RELOADING|TREE_IMBUED_SHOTS|TREE_IMBUED_OWNER)_TAG = "\w+";', "", count=4)
imports(F, C)

G = "mixin/gold_experience/GECrossbowItemMixin.java"
sub(G, "crossbow.getOrCreateTag().putBoolean(ROUNDABOUT$GE_TREE_IMBUED_LOADED, true);", f"crossbow.set({M}TREE_IMBUED_LOADED, true);")
rx(G, r'CompoundTag tag = crossbow\.getTag\(\);(\s*)if \(tag != null && tag\.getBoolean\(ROUNDABOUT\$GE_TREE_IMBUED_LOADED\)\) \{(\s*)tag\.remove\(ROUNDABOUT\$GE_TREE_IMBUED_LOADED\);',
   r'if (crossbow.has(' + M + r'TREE_IMBUED_LOADED)) {\2crossbow.remove(' + M + r'TREE_IMBUED_LOADED);')
rx(G, r'\n[ \t]*(@Unique\s*)?private static final String ROUNDABOUT\$GE_TREE_IMBUED_LOADED = "GETreeImbuedLoaded";', "")
imports(G, C)

# ---------------------------------------------------------------- fancy lighter
L = "item/FancyLighterItem.java"
sub(L, "return stack.getOrCreateTag().getBoolean(IS_LIT_TAG);", f"return stack.getOrDefault({M}LIGHTER_SHUT, false);")
sub(L, "stack.getOrCreateTag().putBoolean(IS_LIT_TAG, value);", f"stack.set({M}LIGHTER_SHUT, value);")
rx(L, r'\n[ \t]*private static final String IS_LIT_TAG = "IsLighterLit";', "")
rx(L, r'if\(!\$\$0\.hasTag\(\)\)\{\s*CompoundTag tag = \$\$0\.getOrCreateTag\(\);\s*tag\.putUUID\("StuffOther", p\.getUUID\(\)\);',
   f'if(!$$0.has({M}LIGHTER_OWNER)){{\n            $$0.set({M}LIGHTER_OWNER, p.getUUID());')
for rel, var in [(L, "$$1"), ("block/FancyLighterBlock.java", "it")]:
    sub(rel, f"CompoundTag tag = {var}.getTag();", f"UUID lighterOwner = {var}.get({M}LIGHTER_OWNER);")
    rx(rel, r'if \(tag == null\)\{\s*return;\s*\}\s*if \(!tag\.hasUUID\("StuffOther"\)\)\{', "if (lighterOwner == null){")
    sub(rel, 'tag.getUUID("StuffOther")', "lighterOwner")
    imports(rel, C, "java.util.UUID")

# ---------------------------------------------------------------- stray cat
SC = "item/StrayCatItem.java"
STRAY = M + "STRAY_CAT"
sub(SC, "CompoundTag tag = stack.getOrCreateTag();\n        //tag.putString", f"CompoundTag tag = ModDataComponents.copyData(stack, {STRAY});\n        //tag.putString")
sub(SC, "stack.setHoverName(stray.getCustomName());", "stack.set(DataComponents.CUSTOM_NAME, stray.getCustomName());")
sub(SC, "stack.setTag(tag);", f"CustomData.set({STRAY}, stack, tag);")
sub(SC, "Component.Serializer.toJson(stray.getCustomName())", "Component.Serializer.toJson(stray.getCustomName(), stray.registryAccess())")
rx(SC, r'if \(stray\.hasTag\(\)\) \{\s*CompoundTag itag = stray\.getTag\(\);', f"{{\n            CompoundTag itag = ModDataComponents.copyData(stray, {STRAY});")
sub(SC, "stack.getItem() instanceof StrayCatItem && stack.hasTag() && attempt != null", "stack.getItem() instanceof StrayCatItem && attempt != null")
rx(SC, r'CompoundTag tag = stack\.getTag\(\);(\s*)if \(tag != null && tag\.contains\(OWNER_UUID_TAG\)\)',
   r'CompoundTag tag = ModDataComponents.copyData(stack, ' + STRAY + r');\1if (tag.contains(OWNER_UUID_TAG))')
sub(SC, "CompoundTag tag = item.getOrCreateTag();", f"CompoundTag tag = ModDataComponents.copyData(item, {STRAY});")
sub(SC, "item.hasCustomHoverName()", "item.has(DataComponents.CUSTOM_NAME)")
rx(SC, r'[ \t]*CompoundTag tag = stack\.getOrCreateTag\(\);\n(\s*float value)', r'\1')
imports(SC, C, DC, CUSTOM)
Q = "stand/powers/PowersKillerQueen.java"
sub(Q, "dontOwn = !(item.hasTag() && StrayCatItem.validateStrayCatOwner(item, self));", "dontOwn = !StrayCatItem.validateStrayCatOwner(item, self);")
sub(Q, "Component.Serializer.fromJson(string)", "Component.Serializer.fromJson(string, this.getSelf().registryAccess())")
K = "stand/powers/PowersKingNothing.java"
sub(K, "CompoundTag tag = held.getOrCreateTag();", f"CompoundTag tag = ModDataComponents.copyData(held, {STRAY});")
sub(K, "held.hasCustomHoverName()", "held.has(DataComponents.CUSTOM_NAME)")
imports(K, C, DC)

# ---------------------------------------------------------------- memory chess pieces and bishop
MC = "item/MemoryChessPieceItem.java"
PIECE = M + "MEMORY_PIECE"
save = f"CustomData.set({PIECE}, stack, tag);"
rx(MC, r'CompoundTag tag = stack\.getTag\(\);(\s*)if \(tag == null\)\s*\{\s*return;\s*\}',
   r'if (!stack.has(' + PIECE + r')) {\1    return;\1}\1CompoundTag tag = ModDataComponents.copyData(stack, ' + PIECE + r');', count=2)
sub(MC, "CompoundTag tag = stack.getOrCreateTag();", f"CompoundTag tag = ModDataComponents.copyData(stack, {PIECE});")
rx(MC, r'(tag\.putString\("Dimension", spawnDimension\.location\(\)\.toString\(\)\);\n[ \t]*\}\n)(\s*\n[ \t]*\}\n[ \t]*return stack;)',
   r'\1            ' + save + r'\n\2')
sub(MC, "$$0.getOrCreateTag()", f"ModDataComponents.copyData($$0, {PIECE})", None)
rx(MC, r'\n([ \t]*)tag\.putBoolean\("activated",false\);', r'\n\1tag.putBoolean("activated",false);\n\1' + save, count=2)
rx(MC, r'\n([ \t]*)tag\.putInt\("swings", destroy\);', r'\n\1tag.putInt("swings", destroy);\n\1' + save)
imports(MC, C, CUSTOM)
CA = "stand/powers/PowersCalifornia.java"
rx(CA, r'CompoundTag tag = invStack\.getTag\(\);(\s*)if \(tag != null &&\s*', r'CompoundTag tag = ModDataComponents.copyData(invStack, ' + PIECE + r');\1if (', count=2)
sub(CA, 'tag.remove("victim");', f'tag.remove("victim");\n                        CustomData.set({PIECE}, invStack, tag);')
imports(CA, C, CUSTOM)

X = "item/ExperienceBishopItem.java"
XP = M + "STORED_EXPERIENCE"
rx(X, r'CompoundTag tag = stack\.getOrCreateTag\(\);\s*tag\.putInt\("StoredXP", tag\.getInt\("StoredXP"\) \+ removedXP\);',
   f'stack.set({XP}, stack.getOrDefault({XP}, 0) + removedXP);')
rx(X, r'CompoundTag tag = stack\.getTag\(\);\s*if \(tag == null\) \{\s*return;\s*\}\s*int storedXP = tag\.getInt\("StoredXP"\);',
   f'int storedXP = stack.getOrDefault({XP}, 0);')
sub(X, 'tag.putInt("StoredXP", storedXP - givenXP);', f'stack.set({XP}, storedXP - givenXP);')
sub(X, 'stack.getOrCreateTag().getInt("StoredXP")', f'stack.getOrDefault({XP}, 0)')
imports(X, C)

# ---------------------------------------------------------------- small items
def drop_method(rel, signature):
    """Remove a whole method (and its @Override) by brace matching."""
    f = load(rel)
    start = f[0].index(signature)
    start = f[0].rfind("\n", 0, start) + 1
    depth, i = 0, f[0].index("{", start)
    while True:
        depth += {"{": 1, "}": -1}.get(f[0][i], 0)
        if depth == 0:
            break
        i += 1
    f[0] = re.sub(r'[ \t]*@Override\n$', "", f[0][:start]) + f[0][i + 1:]

FB = "item/FleshBucketItem.java"
sub(FB, "return stack.getOrCreateTag().getInt(FLESH_MISSING_TAG);", f"return stack.getOrDefault({M}FLESH_MISSING, 0);")
sub(FB, "stack.getOrCreateTag().putInt(FLESH_MISSING_TAG, count);", f"stack.set({M}FLESH_MISSING, count);")
drop_method(FB, "public void verifyTagAfterLoad(")  # only converted old damage values
rx(FB, r'\n[ \t]*public static final String FLESH_MISSING_TAG = "flesh_missing";', "")
imports(FB, C)

A = "entity/projectile/HallucinatoryAcidProjectile.java"
rx(A, r'return stack\.hasTag\(\) \? Mth\.clamp\(stack\.getTag\(\)\.getInt\(SKIN_TAG\),',
   f'Integer skin = stack.get({M}ACID_SKIN);\n        return skin != null ? Mth.clamp(skin,')
sub(A, "stack.getOrCreateTag().putInt(SKIN_TAG, ", f"stack.set({M}ACID_SKIN, ")
rx(A, r'\n[ \t]*public static final String SKIN_TAG = "WhitesnakeAcidSkin";', "")
imports(A, C)

J2 = "stand/powers/PowersJumpinJackFlash.java"
sub(J2, 'stack.hasTag() && stack.getTag().getBoolean("JJFSpitAmmo")', f"stack.has({M}JJF_SPIT_AMMO)")
sub(J2, 'loaded.getOrCreateTag().putBoolean("JJFSpitAmmo", true);', f"loaded.set({M}JJF_SPIT_AMMO, true);")
sub(J2, 'loaded.setHoverName(Component.translatable("item.roundabout.jjf_spit_ammo"));',
        'loaded.set(DataComponents.CUSTOM_NAME, Component.translatable("item.roundabout.jjf_spit_ammo"));')
imports(J2, C, DC)

GE = "stand/powers/PowersGoldExperience.java"
IMB = M + "GE_IMBUE"
rx(GE, r'if \(!stack\.isEmpty\(\) && stack\.hasTag\(\) && stack\.getTag\(\)\.contains\(IMBUE_TAG, Tag\.TAG_COMPOUND\)\) \{\s*return stack\.getTag\(\)\.getCompound\(IMBUE_TAG\);',
   f'if (!stack.isEmpty() && stack.has({IMB})) {{\n            return ModDataComponents.copyData(stack, {IMB});')
rx(GE, r'if \(!stack\.isEmpty\(\) && stack\.hasTag\(\)\) \{\s*stack\.removeTagKey\(IMBUE_TAG\);',
   f'if (!stack.isEmpty()) {{\n            stack.remove({IMB});')
sub(GE, "stack.getOrCreateTag().put(IMBUE_TAG, data);", f"CustomData.set({IMB}, stack, data);", 3)
rx(GE, r'\n[ \t]*public static final String IMBUE_TAG = "GEImbue";', "")
imports(GE, C, CUSTOM)

# ---------------------------------------------------------------- vanilla components
signs = "mixin/model_registry/RegisterItemRenderer.java"
rx(signs, r'CompoundTag ct = ([\w$]+)\.getOrCreateTagElement\("BlockStateTag"\);\s*int ctd = ct\.getInt\("damaged"\);',
   r'int ctd = StreetSignBlock.getItemDamage(\1);', count=10)
imports(signs, SIGN)
for rel, var in [("mixin/StandUserEntity.java", "stack"), (K, "weapon")]:
    rx(rel, r'CompoundTag ct = ' + var + r'\.getOrCreateTagElement\("BlockStateTag"\);\s*int ctd = ct\.getInt\("damaged"\);',
       r'int ctd = StreetSignBlock.getItemDamage(' + var + r');')
    sub(rel, 'ct.putInt("damaged", ctd);', f"StreetSignBlock.setItemDamage({var}, ctd);")
    imports(rel, SIGN)
SB = "block/StreetSignBlock.java"
sub(SB, 'stack.getOrCreateTagElement("BlockStateTag").putInt("damaged",state.getValue(DAMAGED));', "setItemDamage(stack, state.getValue(DAMAGED));")
sub(SB, "    public ItemStack referenceItem = ItemStack.EMPTY;\n", """    /** The damage stage a sign item will be placed with. */
    public static int getItemDamage(ItemStack stack) {
        Integer damage = stack.getOrDefault(DataComponents.BLOCK_STATE, BlockItemStateProperties.EMPTY).get(DAMAGED);
        return damage == null ? 0 : damage;
    }

    public static void setItemDamage(ItemStack stack, int damage) {
        stack.update(DataComponents.BLOCK_STATE, BlockItemStateProperties.EMPTY,
                properties -> properties.with(DAMAGED, damage));
    }

    public ItemStack referenceItem = ItemStack.EMPTY;
""")
imports(SB, DC, "net.minecraft.world.item.component.BlockItemStateProperties")

SU = "mixin/StandUserEntity.java"
rx(SU, r'skull\.setTag\(new CompoundTag\(\)\);\s*// PlayerHeadItem\s*CompoundTag tag = skull\.getTag\(\);\s*tag\.putString\("SkullOwner", this\.getName\(\)\.getString\(\)\);\s*skull\.setTag\(tag\);',
   'skull.set(DataComponents.PROFILE, new ResolvableProfile(((ServerPlayer) me).getGameProfile()));')
imports(SU, DC, PROFILE)
for var in ["getGameProfile", "getDisguiseProfile"]:
    rx(Q, r'CompoundTag tag = hand\.getOrCreateTag\(\);\s*tag\.putString\("HandOwner",pl\.getName\(\)\.getString\(\)\);\s*'
          r'hand\.getItem\(\)\.verifyTagAfterLoad\(tag\);\s*tag\.put\("HandProfile", NbtUtils\.writeGameProfile\(new CompoundTag\(\), pl\.' + var + r'\(\)\)\);\s*hand\.setTag\(tag\);',
       'hand.set(DataComponents.PROFILE, new ResolvableProfile(pl.' + var + '()));')
f = load(Q)
f[0] = f[0].replace("if (item.hasCustomHoverName()) {", "if (item.has(DataComponents.CUSTOM_NAME)) {")
imports(Q, DC, PROFILE)
H = "item/HandBlockItem.java"
rx(H, r'if \(p_42977_\.is\(ModItems\.HAND\) && p_42977_\.hasTag\(\)\) \{.*?return super\.getName\(p_42977_\);',
   """ResolvableProfile owner = p_42977_.get(DataComponents.PROFILE);
        if (p_42977_.is(ModItems.HAND) && owner != null && owner.name().isPresent()) {
            return Component.translatable(this.getDescriptionId() + ".named", owner.name().get());
        }

        return super.getName(p_42977_);""")
drop_method(H, "public void verifyTagAfterLoad(")  # the game resolves profile components itself
imports(H, DC, PROFILE)
HB = "block/handBlock/HandBlockEntity.java"
rx(HB, r'if \(storedStack\.hasTag\(\)\) \{.*?setChanged\(\);\s*\}\s*return null;',
   """ResolvableProfile profile = storedStack.get(DataComponents.PROFILE);
        return profile == null ? null : profile.gameProfile();""")
imports(HB, DC, PROFILE)

for rel in ["mixin/ZAxolotl.java", "mixin/ZAbstractFish.java"]:
    rx(rel, r'CompoundTag \$\$1 = \$\$0\.getOrCreateTag\(\);\n(.*?MainUtil\.saveMobData\(\$\$1,\(\(IMob\) this\)\);)\n',
       r'CustomData.update(DataComponents.BUCKET_ENTITY_DATA, $$0, $$1 -> {' + '\n' + r'\1' + '\n        });\n')
    imports(rel, DC, CUSTOM)

for name in ["ZombieHorsePaintingItem", "MonaLisaPaintingItem", "BirthOfVenusPaintingItem", "ZombieHorseMuralItem", "VanGoughPaintingItem"]:
    rel = f"item/paintings/{name}.java"
    rx(rel, r'CompoundTag compoundtag = itemstack\.getTag\(\);(\s*)if \(compoundtag != null\) \{(\s*)EntityType\.updateCustomEntityTag\(level, player, hangingentity, compoundtag\);',
       r'CustomData entityData = itemstack.getOrDefault(DataComponents.ENTITY_DATA, CustomData.EMPTY);\1if (!entityData.isEmpty()) {\2EntityType.updateCustomEntityTag(level, player, hangingentity, entityData);')
    imports(rel, DC, CUSTOM)

for rel, n in [("util/MainUtil.java", 4), ("mixin/items/MaskItemEntity.java", 1),
               ("mixin/items/FancyLighterItemEntity.java", 1), ("item/BloodyStoneMaskBlockItem.java", 1)]:
    rx(rel, r'(\w+)\.setTag\((\w+)\.getTag\(\)\);', r'\1.applyComponents(\2.getComponentsPatch());', count=n)

sub("entity/FakeItemEntity.java", "return $$1.hasTag() ^ $$0.hasTag() ? false : !$$1.hasTag() || $$1.getTag().equals($$0.getTag());",
    "return $$1.getComponentsPatch().equals($$0.getComponentsPatch());")
FI = "client/gui/FogInventoryScreen.java"
sub(FI, '$$1.getTagElement("CustomCreativeLock") == null', "!$$1.has(DataComponents.CREATIVE_SLOT_LOCK)")
imports(FI, DC)
TO = "entity/projectile/ThrownObjectEntity.java"
sub(TO, '!(ist.getTag() != null && ist.getTag().getBoolean("Unbreakable"))', "!ist.has(DataComponents.UNBREAKABLE)")
sub(TO, "stack.hasCustomHoverName()", "stack.has(DataComponents.CUSTOM_NAME)")
imports(TO, DC)
BG = "stand/powers/presets/BlockGrabPreset.java"
sub(BG, "stack.hasCustomHoverName()", "stack.has(DataComponents.CUSTOM_NAME)")
imports(BG, DC)
sub("entity/projectile/JJFProjectileEntity.java", "egg.getType(stack.getTag())", "egg.getType(stack)")

SA = "entity/substand/SeperatedArmEntity.java"
rx(SA, r'([ \t]*)(this\.getMainHandItem\(\)\.setCount\(this\.getMainHandItem\(\)\.getCount\(\) - 1\);)\s*'
       r'CompoundTag fireworks = getMainHandItem\(\)\.getTag\(\)\.getCompound\("Fireworks"\);\s*'
       r'if\(fireworks\.contains\("Flight"\)\)\{\s*FireworkLaunchTicks = \(fireworks\.getByte\("Flight"\)\) \* 20;',
   r'\1Fireworks fireworks = getMainHandItem().get(DataComponents.FIREWORKS);' + '\n' + r'\1\2' + '\n' + r'\1if(fireworks != null){' + '\n' + r'\1    FireworkLaunchTicks = fireworks.flightDuration() * 20;', count=2)
imports(SA, DC, "net.minecraft.world.item.component.Fireworks")
JN = "entity/goals/JojoNPCCelebrateVillagersSurvivedRaid.java"
rx(JN, r'ItemStack \$\$3 = new ItemStack\(Items\.FIREWORK_STAR\);.*?\n([ \t]*)(return \$\$2;)',
   r'$$2.set(DataComponents.FIREWORKS, new Fireworks($$1, List.of(new FireworkExplosion(' + '\n'
   r'\1        FireworkExplosion.Shape.BURST, IntList.of($$0.getFireworkColor()), IntList.of(), false, false))));' + '\n' + r'\1\2')
imports(JN, DC, "net.minecraft.world.item.component.Fireworks", "net.minecraft.world.item.component.FireworkExplosion",
        "it.unimi.dsi.fastutil.ints.IntList", "java.util.List")

FA = "fabric/src/main/java/net/hydra/jojomod/registry/FabricItems.java"
for var, level in [("baseDisc", "(byte) 0"), ("baseDisc2", "(byte) SE.standPowers.getMaxLevel()")]:
    sub(FA, f'{var}.getOrCreateTagElement("Memory").putByte("Level", {level});',
        f'{var}.set({M}STAND_PROGRESS,\n                    StandProgress.DEFAULT.withLevel({level}));')
imports(FA, C, J + "item.component.StandProgress")

for path, (text, crlf) in files.items():
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
for rel, text in new_files.items():
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
print(f"item data: {len(files)} files edited, {len(new_files)} added")
