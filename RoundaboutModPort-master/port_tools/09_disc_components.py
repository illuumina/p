#!/usr/bin/env python3
"""Stand disc / disc / stand arrow item NBT -> typed data components. Usage: 09_disc_components.py <repo-root>  (run once)
Also renames ItemStack.isSameItemSameTags -> isSameItemSameComponents.  No 1.20.1 data conversion (decided)."""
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
COMPONENTS = J + "item.component.ModDataComponents"
PROGRESS = J + "item.component.StandProgress"
DISC = J + "event.powers.whitesnake.disc.DiscItemData"
CUSTOM = "net.minecraft.world.item.component.CustomData"
CMD = "net.minecraft.world.item.component.CustomModelData"
VANILLA = "net.minecraft.core.component.DataComponents"

# ---------------------------------------------------------------- new classes
new_files = {}
new_files["item/component/StandProgress.java"] = '''package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** Leveling progress saved on a Stand disc. {@code level} is stored as the player's level minus one. */
public record StandProgress(byte level, int experience, boolean bonusSkin) {
    public static final StandProgress DEFAULT = new StandProgress((byte) 0, 0, false);

    public static final Codec<StandProgress> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.BYTE.optionalFieldOf("level", (byte) 0).forGetter(StandProgress::level),
            Codec.INT.optionalFieldOf("experience", 0).forGetter(StandProgress::experience),
            Codec.BOOL.optionalFieldOf("bonus_skin", false).forGetter(StandProgress::bonusSkin)
    ).apply(instance, StandProgress::new));

    public static final StreamCodec<ByteBuf, StandProgress> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.BYTE, StandProgress::level,
            ByteBufCodecs.VAR_INT, StandProgress::experience,
            ByteBufCodecs.BOOL, StandProgress::bonusSkin,
            StandProgress::new);

    public StandProgress withLevel(byte newLevel) {
        return new StandProgress(newLevel, experience, bonusSkin);
    }
}
'''
new_files["item/component/DiscOwner.java"] = '''package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** Who a disc was taken from. {@code type} is the entity type id, or empty if unknown. */
public record DiscOwner(String id, String name, String type) {
    public static final DiscOwner EMPTY = new DiscOwner("", "", "");

    public static final Codec<DiscOwner> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.optionalFieldOf("id", "").forGetter(DiscOwner::id),
            Codec.STRING.optionalFieldOf("name", "").forGetter(DiscOwner::name),
            Codec.STRING.optionalFieldOf("type", "").forGetter(DiscOwner::type)
    ).apply(instance, DiscOwner::new));

    public static final StreamCodec<ByteBuf, DiscOwner> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.STRING_UTF8, DiscOwner::id,
            ByteBufCodecs.STRING_UTF8, DiscOwner::name,
            ByteBufCodecs.STRING_UTF8, DiscOwner::type,
            DiscOwner::new);
}
'''
new_files["item/component/TameOwner.java"] = '''package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** Who had tamed the mob a memory disc was taken from. */
public record TameOwner(String id, String name) {
    public static final TameOwner EMPTY = new TameOwner("", "");

    public static final Codec<TameOwner> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.optionalFieldOf("id", "").forGetter(TameOwner::id),
            Codec.STRING.optionalFieldOf("name", "").forGetter(TameOwner::name)
    ).apply(instance, TameOwner::new));

    public static final StreamCodec<ByteBuf, TameOwner> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.STRING_UTF8, TameOwner::id,
            ByteBufCodecs.STRING_UTF8, TameOwner::name,
            TameOwner::new);
}
'''
new_files["item/component/ModDataComponents.java"] = '''package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.component.CustomData;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.BiConsumer;

/** The mod's item data components. Each loader registers them through {@link #register}. */
public final class ModDataComponents {
    private static final Map<String, DataComponentType<?>> ALL = new LinkedHashMap<>();

    public static final DataComponentType<StandProgress> STAND_PROGRESS =
            create("stand_progress", StandProgress.CODEC, StandProgress.STREAM_CODEC);
    /** Free-form data each StandPowers class writes (skin, pose and per-Stand state). */
    public static final DataComponentType<CustomData> STAND_STATE =
            create("stand_state", CustomData.CODEC, CustomData.STREAM_CODEC);
    /** Anubis skin carried by the Anubis sword, or by the disc cleansed from it. */
    public static final DataComponentType<Byte> ANUBIS_SKIN =
            create("anubis_skin", Codec.BYTE, ByteBufCodecs.BYTE);
    /** Marks a disc that cannot be removed; see {@link #TRAITOR_DISC}. */
    public static final DataComponentType<Byte> SPECIAL_DISC =
            create("special_disc", Codec.BYTE, ByteBufCodecs.BYTE);
    public static final byte TRAITOR_DISC = 1;
    /** The Stand disc a stand arrow has rolled. */
    public static final DataComponentType<Holder<Item>> ROLLED_STAND_DISC =
            create("rolled_stand_disc", BuiltInRegistries.ITEM.holderByNameCodec(),
                    ByteBufCodecs.holderRegistry(Registries.ITEM));
    public static final DataComponentType<DiscOwner> DISC_OWNER =
            create("disc_owner", DiscOwner.CODEC, DiscOwner.STREAM_CODEC);
    public static final DataComponentType<Byte> MEMORY_PERSONALITY =
            create("memory_personality", Codec.BYTE, ByteBufCodecs.BYTE);
    public static final DataComponentType<TameOwner> TAME_OWNER =
            create("tame_owner", TameOwner.CODEC, TameOwner.STREAM_CODEC);
    /** Snapshot read from a memory disc; keys are the READING_ constants in DiscItemData. */
    public static final DataComponentType<CustomData> MEMORY_READING =
            create("memory_reading", CustomData.CODEC, CustomData.STREAM_CODEC);

    private ModDataComponents() {
    }

    private static <T> DataComponentType<T> create(String name, Codec<T> codec,
                                                   StreamCodec<? super RegistryFriendlyByteBuf, T> streamCodec) {
        DataComponentType<T> type = DataComponentType.<T>builder()
                .persistent(codec).networkSynchronized(streamCodec).build();
        ALL.put(name, type);
        return type;
    }

    public static void register(BiConsumer<String, DataComponentType<?>> registrar) {
        ALL.forEach(registrar);
    }
}
'''

# ---------------------------------------------------------------- Fabric registration
F = "fabric/src/main/java/net/hydra/jojomod/RoundaboutFabric.java"
sub(F, "        FabricEffects.register();\n",
       "        ModDataComponents.register((name, type) -> Registry.register(\n"
       "                BuiltInRegistries.DATA_COMPONENT_TYPE, Roundabout.location(name), type));\n"
       "        FabricEffects.register();\n")
imports(F, COMPONENTS)

# ---------------------------------------------------------------- DiscItemData
D = "event/powers/whitesnake/disc/DiscItemData.java"
sub(D, '    public static final String DATA_TAG = "RoundaboutDiscData";\n'
       '    public static final String OWNER_ID = "OwnerId";\n'
       '    public static final String OWNER_NAME = "OwnerName";\n'
       '    public static final String OWNER_TYPE = "OwnerType";\n'
       '    public static final String PERSONALITY = "Personality";\n'
       '    public static final String TAME_OWNER_ID = "TameOwnerId";\n'
       '    public static final String TAME_OWNER_NAME = "TameOwnerName";\n'
       '    public static final String MEMORY_READING = "MemoryReading";\n', "")
rx(D, r"    public static CompoundTag data\(ItemStack stack\) \{.*?(?=    public static String ownerName)", "")
rx(D, r"    public static void setOwner\(ItemStack stack, LivingEntity owner\) \{.*?(?=    public static void copyTameOwner)",
'''    /** A copy of the data the disc's StandPowers saved; empty if there is none. */
    public static CompoundTag standState(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.STAND_STATE, CustomData.EMPTY).copyTag();
    }

    public static void setOwner(ItemStack stack, LivingEntity owner) {
        stack.set(ModDataComponents.DISC_OWNER, new DiscOwner(owner.getUUID().toString(), ownerName(owner),
                BuiltInRegistries.ENTITY_TYPE.getKey(owner.getType()).toString()));
    }

    public static void setOwner(ItemStack stack, String id, String name) {
        stack.set(ModDataComponents.DISC_OWNER,
                new DiscOwner(id == null ? "" : id, name == null ? "" : name, getOwnerType(stack)));
    }

    public static void setOwnerIfMissing(ItemStack stack, LivingEntity owner) {
        if (!hasOwner(stack)) {
            setOwner(stack, owner);
        }
    }

    private static DiscOwner owner(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.DISC_OWNER, DiscOwner.EMPTY);
    }

    public static boolean hasOwner(ItemStack stack) {
        return !owner(stack).name().isEmpty();
    }

    public static String getOwnerId(ItemStack stack) {
        return owner(stack).id();
    }

    public static String getOwnerName(ItemStack stack) {
        return owner(stack).name();
    }

    public static String getOwnerType(ItemStack stack) {
        return owner(stack).type();
    }

    public static byte getPersonality(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.MEMORY_PERSONALITY, MemoryPersonality.PASSIVE);
    }

    public static void setPersonality(ItemStack stack, byte personality) {
        stack.set(ModDataComponents.MEMORY_PERSONALITY, personality);
    }

    public static String getTameOwnerId(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.TAME_OWNER, TameOwner.EMPTY).id();
    }

    public static String getTameOwnerName(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.TAME_OWNER, TameOwner.EMPTY).name();
    }

    public static void setTameOwner(ItemStack stack, String id, String name) {
        stack.set(ModDataComponents.TAME_OWNER,
                new TameOwner(id == null ? "" : id, name == null ? "" : name));
    }

''')
rx(D, r"    public static CompoundTag getMemoryReading\(ItemStack stack\) \{.*?(?=    public static void captureMemoryReading)",
'''    public static CompoundTag getMemoryReading(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.MEMORY_READING, CustomData.EMPTY).copyTag();
    }

    public static void setMemoryReading(ItemStack stack, CompoundTag reading) {
        if (reading == null || reading.isEmpty()) stack.remove(ModDataComponents.MEMORY_READING);
        else stack.set(ModDataComponents.MEMORY_READING, CustomData.of(reading));
    }

''')
sub(D, "captureInventory(player.getInventory())", "captureInventory(player.getInventory(), player.registryAccess())")
rx(D, r"    private static ListTag captureInventory.*?(?=    public static void addOwnerTooltip)",
'''    private static ListTag captureInventory(Inventory inventory, HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (int slot = 0; slot < inventory.items.size(); slot++) {
            addSnapshotStack(list, slot, inventory.items.get(slot), registries);
        }
        for (int slot = 0; slot < inventory.armor.size(); slot++) {
            addSnapshotStack(list, 36 + slot, inventory.armor.get(slot), registries);
        }
        for (int slot = 0; slot < inventory.offhand.size(); slot++) {
            addSnapshotStack(list, 40 + slot, inventory.offhand.get(slot), registries);
        }
        return list;
    }

    private static void addSnapshotStack(ListTag list, int slot, ItemStack source,
                                         HolderLookup.Provider registries) {
        if (source.isEmpty()) return;
        ItemStack copy = source.copy();
        copy.remove(ModDataComponents.MEMORY_READING);
        CompoundTag saved = (CompoundTag) copy.save(registries);
        saved.putInt(READING_SLOT, slot);
        list.add(saved);
    }

    private static boolean hasDiscData(ItemStack stack) {
        return stack.has(ModDataComponents.DISC_OWNER) || stack.has(ModDataComponents.MEMORY_PERSONALITY)
                || stack.has(ModDataComponents.TAME_OWNER) || stack.has(ModDataComponents.MEMORY_READING);
    }

''')
sub(D, "showPersonality && stack.getTagElement(DATA_TAG) != null", "showPersonality && hasDiscData(stack)")
sub(D, "import net.minecraft.nbt.Tag;\n", "")
imports(D, COMPONENTS, J + "item.component.DiscOwner", J + "item.component.TameOwner", CUSTOM,
        "net.minecraft.core.HolderLookup")

# ---------------------------------------------------------------- saving / loading Stand data
M = "util/MainUtil.java"
rx(M, r'                stack\.getOrCreateTagElement\("Memory"\)\.putByte\("Level",\n.*?getUnlockedBonusSkin\(\)\);\n',
      "                saveStandProgress(IPE, stack);\n")
sub(M, '            ((StandUser) ent).roundabout$getStandPowers().addAdditionalSaveData(stack.getOrCreateTagElement("Memory"));\n',
'''            CustomData.update(ModDataComponents.STAND_STATE, stack,
                    ((StandUser) ent).roundabout$getStandPowers()::addAdditionalSaveData);
''')
sub(M, "    public static void handleChangeItem(",
'''    public static void saveStandProgress(IPlayerEntity player, ItemStack disc) {
        disc.set(ModDataComponents.STAND_PROGRESS, new StandProgress(
                (byte) Math.max(player.roundabout$getStandLevel() - 1, 0),
                player.roundabout$getStandExp(), player.roundabout$getUnlockedBonusSkin()));
    }

    public static void handleChangeItem(''')
rx(M, r"    public static void extractDiscData\(LivingEntity ent, StandDiscItem SD, ItemStack stack\) \{.*?(?=    public static LivingEntity homeOnFlier)",
'''    public static void extractDiscData(LivingEntity ent, StandDiscItem SD, ItemStack stack) {
        ((StandUser) ent).roundabout$getStandPowers().readAdditionalSaveData(DiscItemData.standState(stack));
        if (!(ent instanceof Player PE)) return;
        IPlayerEntity IPE = ((IPlayerEntity) PE);
        if (SD instanceof MaxStandDiscItem) {
            IPE.roundabout$setStandLevel(SD.standPowers.getMaxLevel());
            return;
        }
        StandProgress progress = stack.get(ModDataComponents.STAND_PROGRESS);
        if (progress != null) {
            byte lvl = (byte) (progress.level() + 1);
            lvl = (byte) Mth.clamp(lvl, 1, SD.standPowers.getMaxLevel());
            IPE.roundabout$setStandLevel(lvl);
            IPE.roundabout$setStandExp(Mth.clamp(progress.experience(), 0, SD.standPowers.getExpForLevelUp(lvl)));
            IPE.roundabout$setUnlockedBonusSkin(progress.bonusSkin());
        } else {
            IPE.roundabout$setStandLevel((byte) 1);
            IPE.roundabout$setStandExp(0);
            IPE.roundabout$setUnlockedBonusSkin(false);
        }
    }

''')
rx(M, r'    public static boolean isUnremovableDisc\(ItemStack itemStack\) \{.*?(?=    public static byte getWornStandIdleSafe)',
'''    public static boolean isUnremovableDisc(ItemStack itemStack) {
        return itemStack.has(ModDataComponents.SPECIAL_DISC);
    }

    public static boolean isTraitorDisc(ItemStack itemStack) {
        Byte type = itemStack.get(ModDataComponents.SPECIAL_DISC);
        return type != null && type == ModDataComponents.TRAITOR_DISC;
    }

''')
imports(M, COMPONENTS, PROGRESS, DISC, CUSTOM)

S = "mixin/StandUserEntity.java"
for name in ("standDisc", "StandDisc"):
    rx(S, r'CompoundTag \$\$4 = ' + name + r'\.getOrCreateTagElement\("Memory"\);\n[ \t]*if \(\$\$4 != null\) \{\n[ \t]*this\.roundabout\$Powers\.readAdditionalSaveData\(\$\$4\);\n[ \t]*\}\n',
       "this.roundabout$Powers.readAdditionalSaveData(DiscItemData.standState(" + name + "));\n")
imports(S, DISC)

G = "stand/powers/PowersGER.java"
rx(G, r'                    originalDisc\.getOrCreateTagElement\("Memory"\)\.putByte\("Level",\n.*?getUnlockedBonusSkin\(\)\);\n',
      "                    MainUtil.saveStandProgress(IPE, originalDisc);\n")
sub(G, "        if (originalDisc != null) {\n            CompoundTag compoundtag = new CompoundTag();\n",
       "        if (originalDisc != null && !originalDisc.isEmpty()) {\n")
sub(G, 'tag.put("roundabout.originalDisc", originalDisc.save(compoundtag));',
       'tag.put("roundabout.originalDisc", originalDisc.save(self.registryAccess()));')
sub(G, "originalDisc = ItemStack.of(compoundtag);",
       "originalDisc = ItemStack.parseOptional(self.registryAccess(), compoundtag);")
imports(G, J + "util.MainUtil")

E = "stand/powers/PowersGoldExperience.java"
sub(E, '            CompoundTag tag2 = new CompoundTag();\n            tag.put("StandArrow", standArrow.save(tag2));',
       '            tag.put("StandArrow", standArrow.save(self.registryAccess()));')
sub(E, "standArrow = ItemStack.of(compoundtag);",
       "standArrow = ItemStack.parseOptional(self.registryAccess(), compoundtag);")

# ---------------------------------------------------------------- tooltips
for rel in ("item/StandDiscItem.java", "item/MaxStandDiscItem.java"):
    sub(rel, 'CompoundTag $$4 = $$0.getTagElement("Memory");',
             "StandProgress progress = $$0.get(ModDataComponents.STAND_PROGRESS);\n"
             "        CompoundTag $$4 = DiscItemData.standState($$0);")
    imports(rel, COMPONENTS, PROGRESS)
T = "item/StandDiscItem.java"
sub(T, "if ($$4 != null && context.registries() != null) {",
       "if ((progress != null || !$$4.isEmpty()) && context.registries() != null) {")
sub(T, 'standPowers != null && !standPowers.isSecondaryStand() && $$4.contains("Level")',
       "standPowers != null && !standPowers.isSecondaryStand() && progress != null")
sub(T, "byte lvl = (byte) ($$4.getByte(\"Level\") + 1);", "byte lvl = (byte) (progress.level() + 1);")
X = "item/MaxStandDiscItem.java"
sub(X, "        StandProgress progress = $$0.get(ModDataComponents.STAND_PROGRESS);\n", "")
sub(X, "if ($$4 != null && context.registries() != null) {", "if (context.registries() != null) {")
load(X)[0] = load(X)[0].replace(f"import {PROGRESS};\n", "").replace(f"import {COMPONENTS};\n", "")

# ---------------------------------------------------------------- stand arrow
A = "item/StandArrowItem.java"
LOOKUP = r'CompoundTag tag = ([\w$]+)\.isEmpty\(\) \? null : \1\.getTagElement\("StandDisc"\);\n[ \t]*CompoundTag tag2 = tag != null \? tag\.getCompound\("DiscItem"\) : null;'
rx(A, LOOKUP, r"ItemStack rolled = getRolledDisc(\1);", None)
rx(A, r"ItemStack itemstack = ItemStack\.EMPTY;\n[ \t]*if \(tag2 == null\)\{\n[ \t]*itemstack = rerollStand\(\$\$0,true\);\n[ \t]*\}\n[ \t]*if \(tag2 != null\) \{\n[ \t]*itemstack = ItemStack\.of\(tag2\);\n[ \t]*\}",
      "ItemStack itemstack = rolled.isEmpty() ? rerollStand($$0,true) : rolled;", 2)
sub(A, "if (!itemstack.isEmpty() && itemstack.getItem() instanceof StandDiscItem de) {\n                if (grantStand",
       "if (itemstack != null && !itemstack.isEmpty() && itemstack.getItem() instanceof StandDiscItem de) {\n                if (grantStand")
# the tooltip treats an unreadable roll as "not rolled yet", the rest as "no roll"
rx(A, r"ItemStack itemstack = ItemStack\.of\(tag2\);", "ItemStack itemstack = rolled;", None)
sub(A, "if (tag2 != null) {", "if (!rolled.isEmpty()) {", None)
rx(A, r'CompoundTag tag = \$\$0\.getOrCreateTagElement\("StandDisc"\);\n[ \t]*(int index)', r"\1")
rx(A, r'if \(tag\.get\("DiscItem"\) != null\) \{.*?(?=        ItemStack itemStack = item\.getDefaultInstance\(\);)',
'''ItemStack previous = getRolledDisc($$0);
        if (!previous.isEmpty() && previous.is(item)) {
            List<? extends Item> pool = primary ? ModItems.STAND_ARROW_POOL : ModItems.STAND_ARROW_SECONDARY_STAND_POOL;
            item = pool.get((index + 1) % pool.size());
        }
''')
sub(A, '$$0.getOrCreateTagElement("StandDisc").put("DiscItem", itemStack.save(new CompoundTag()));',
       "$$0.set(ModDataComponents.ROLLED_STAND_DISC, BuiltInRegistries.ITEM.wrapAsHolder(item));")
sub(A, 'discStack.getOrCreateTagElement("Memory").putByte("Level",de.standPowers.getMaxLevel());',
'''StandProgress progress = discStack.getOrDefault(ModDataComponents.STAND_PROGRESS, StandProgress.DEFAULT);
                discStack.set(ModDataComponents.STAND_PROGRESS, progress.withLevel(de.standPowers.getMaxLevel()));''')
sub(A, '$$0.removeTagKey("StandDisc");\n', "$$0.remove(ModDataComponents.ROLLED_STAND_DISC);\n", None)
rx(A, r"\n[ \t]*//\$\$0\.remove\(ModDataComponents\.ROLLED_STAND_DISC\);", "", None)
sub(A, "    public static void rerollStand(Player player",
'''    /** A fresh copy of the disc this arrow has rolled, or an empty stack. */
    public static ItemStack getRolledDisc(ItemStack arrow) {
        Holder<Item> disc = arrow.get(ModDataComponents.ROLLED_STAND_DISC);
        return disc == null ? ItemStack.EMPTY : disc.value().getDefaultInstance();
    }

    public static void rerollStand(Player player''')
imports(A, COMPONENTS, PROGRESS, "net.minecraft.core.Holder", "net.minecraft.core.registries.BuiltInRegistries")

B = "entity/stand/BlackSabbathEntity.java"
rx(B, LOOKUP + r"(\n[ \t]*if\()tag2 == null", r"ItemStack rolled = StandArrowItem.getRolledDisc(\1);\2rolled.isEmpty()")
rx(B, LOOKUP, r"ItemStack rolled = StandArrowItem.getRolledDisc(\1);")
sub(B, "if (tag2 != null) {\n                        ItemStack itemstack = ItemStack.of(tag2);",
       "if (!rolled.isEmpty()) {\n                        ItemStack itemstack = rolled;")
sub(B, 'i.removeTagKey("StandDisc");', "i.remove(ModDataComponents.ROLLED_STAND_DISC);", None)
imports(B, COMPONENTS)

# ---------------------------------------------------------------- Anubis
V = "mixin/stand_users/ZVillager.java"
sub(V, 'CompoundTag tag = stack.getTagElement("SkinType");', "Byte skinType = stack.get(ModDataComponents.ANUBIS_SKIN);")
sub(V, "if (tag != null) {\n                            roundabout$setAnubisType(tag.getByte(\"SkinType\"));",
       "if (skinType != null) {\n                            roundabout$setAnubisType(skinType);")
sub(V, 'stack.getOrCreateTag().putFloat("CustomModelData",this.roundabout$getAnubisType()+1);',
       "stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(this.roundabout$getAnubisType()+1));")
sub(V, 'CompoundTag $$4 = stack.getOrCreateTagElement("Memory");\n            $$4.putByte("AnubisSkin",roundabout$getAnubisType());',
       "stack.set(ModDataComponents.ANUBIS_SKIN, roundabout$getAnubisType());")
imports(V, COMPONENTS, VANILLA, CMD)

R = "mixin/anubis/AnubisDropsMixin.java"
rx(R, r'CompoundTag tag = stack\.getOrCreateTagElement\("SkinType"\);\n[ \t]*tag\.putByte\("SkinType", SU\.roundabout\$getStandSkin\(\)\);',
      "stack.set(ModDataComponents.ANUBIS_SKIN, SU.roundabout$getStandSkin());")
sub(R, 'stack.getTag().putFloat("CustomModelData",skin);',
       "stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData((int) skin));")
imports(R, COMPONENTS, VANILLA, CMD)

P = "stand/powers/PowersAnubis.java"
sub(P, 'CompoundTag tag = disc.getTagElement("Memory");', "Byte traitorSkin = disc.get(ModDataComponents.ANUBIS_SKIN);")
rx(P, r'if \(tag != null && (!\(\(IPlayerEntity\)PE\)\.roundabout\$getUnlockedBonusSkin\(\))\) \{\n([ \t]*)if \(tag\.contains\("AnubisSkin"\)\) \{',
      r"if (\1) {\n\2if (traitorSkin != null) {")
sub(P, 'setStandSkin(tag.getByte("AnubisSkin"));', "setStandSkin(traitorSkin);")
sub(P, 'tag.remove("AnubisSkin");', "disc.remove(ModDataComponents.ANUBIS_SKIN);")
imports(P, COMPONENTS)

Z = "mixin/ZMob.java"
rx(Z, r'CompoundTag tag = itemStack\.getOrCreateTagElement\("Special"\);\n[ \t]*tag\.putByte\("Type",\(byte\)1\);',
      "itemStack.set(ModDataComponents.SPECIAL_DISC, ModDataComponents.TRAITOR_DISC);")
imports(Z, COMPONENTS)

for rel, var in (("client/models/projectile/renderers/ThrownObjectRenderer.java", "stack"),
                 ("client/models/stand/renderers/StandHeldItemLayer.java", "stack")):
    sub(rel, var + '.getOrCreateTag().putFloat("CustomModelData", 1F);',
             var + ".set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(1));")
    imports(rel, VANILLA, CMD)

READ = r'CompoundTag tag = entity\.getMainHandItem\(\)\.getTag\(\);\n([ \t]*)if \(tag != null\) \{(\n[ \t]*if \()tag\.getFloat\("CustomModelData"\) == 2F(\).*?)tag\.getFloat\("CustomModelData"\) == 3F'
NEW = (r"CustomModelData model = entity.getMainHandItem().get(DataComponents.CUSTOM_MODEL_DATA);\n"
       r"\1if (model != null) {\2model.value() == 2\3model.value() == 3")
for rel in ("client/models/layers/anubis/AnubisLayer.java", "client/models/stand/AnubisModel.java"):
    f = load(rel)
    # skip the copy that is commented out in AnubisModel
    parts = re.split(r"(/\*.*?\*/)", f[0], flags=re.S)
    n = 0
    for i in range(0, len(parts), 2):
        parts[i], k = re.subn(READ, lambda m: m.expand(NEW), parts[i], flags=re.S)
        n += k
    if n != 1:
        sys.exit(f"{rel}: expected 1 CustomModelData read, found {n}")
    f[0] = "".join(parts)
    imports(rel, VANILLA, CMD)

# ---------------------------------------------------------------- memory reading screen
W = "client/gui/MemoryReadingScreen.java"
sub(W, "inventory.set(slot, ItemStack.of(saved));",
       "inventory.set(slot, ItemStack.parseOptional(Minecraft.getInstance().level.registryAccess(), saved));")
imports(W, "net.minecraft.client.Minecraft")

for path, (text, crlf) in files.items():
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
for rel, text in new_files.items():
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)

renamed = 0
for path in sorted((root / "common/src/main/java").rglob("*.java")):
    data = path.read_bytes()
    n = data.count(b"isSameItemSameTags(")
    if n:
        path.write_bytes(data.replace(b"isSameItemSameTags(", b"isSameItemSameComponents("))
        renamed += n
print(f"disc components: {len(files)} files edited, {len(new_files)} added, {renamed} comparisons renamed")
