#!/usr/bin/env python3
"""ItemStack NBT save/load calls -> registry-aware 1.21 forms. Usage: 12_stack_serialization.py <repo-root>  (run once)
ItemStack.of(tag) -> parseOptional(registries, tag); save(new CompoundTag()) -> saveOptional(registries)."""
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


total = 0

def each(rel, registries, loads=0, saves=0):
    """Rewrite every load/save in a file, checking the expected counts."""
    global total
    f = load(rel)
    f[0], a = re.subn(r'ItemStack\.of\(', f'ItemStack.parseOptional({registries}, ', f[0])
    f[0], b = re.subn(r'\.save\((?:new CompoundTag\(\)|compoundtag)\)', f'.saveOptional({registries})', f[0])
    if (a, b) != (loads, saves):
        sys.exit(f"{rel}: expected {loads} loads / {saves} saves, found {a} / {b}")
    total += a + b

SELF = "this.registryAccess()"
for name in ["Bee", "Butterfly", "Fox", "Snake", "Piranha", "Fish", "Bat", "Frog"]:
    each(f"entity/gold_experience/GE{name}Entity.java", SELF, 1, 1)
for rel in ["entity/DNACreationEntity.java", "entity/BombPlantedItemEntity.java", "entity/TotemOfDoomEntity.java",
            "entity/FakeItemEntity.java", "entity/projectile/SoftAndWetItemLaunchingBubbleEntity.java",
            "entity/projectile/HarpoonEntity.java", "entity/projectile/SoftAndWetPlunderBubbleEntity.java",
            "entity/projectile/CinderellaVisageDisplayEntity.java", "entity/projectile/IronBallEntity.java",
            "entity/projectile/StandArrowEntity.java", "entity/projectile/ConcealedFlameObjectEntity.java",
            "entity/projectile/ThrownObjectEntity.java", "entity/projectile/BladedBowlerHatEntity.java",
            "entity/stand/StandEntity.java", "entity/visages/CloneEntity.java"]:
    each(rel, SELF, 1, 1)
each("entity/stand/ManhattanTransferEntity.java", SELF, 1, 2)
each("entity/zombie_minion/BaseMinion.java", SELF, 2, 2)
each("mixin/PlayerEntity.java", SELF, 2, 2)
each("mixin/whitesnake/memory/LivingEntityDiscData.java", SELF, 2, 2)
each("event/powers/whitesnake/disc/CommandDiscController.java", "commanded.registryAccess()", 1, 1)

# D4C clone inventory: slot byte and stack share one compound
D = "entity/D4CCloneEntity.java"
rx(D, r'itemStack\.save\(compoundTag2\);(\s*)listTag\.add\(compoundTag2\);',
   r'listTag.add(itemStack.save(this.registryAccess(), compoundTag2));')
each(D, SELF, 1, 0)

U = "util/MainUtil.java"
f = load(U)
start = f[0].index("public static void loadLivingData(")
middle = f[0].index("public static CompoundTag saveLivingData(")
head, load_part, rest = f[0][:start], f[0][start:middle], f[0][middle:]
load_part, a = re.subn(r'ItemStack\.of\(', 'ItemStack.parseOptional(living.registryAccess(), ', load_part)
rest, b = re.subn(r'\.save\(compoundtag\)', '.saveOptional(liv.registryAccess())', rest)
if (a, b) != (2, 2):
    sys.exit(f"{U}: found {a} loads / {b} saves")
f[0] = head + load_part + rest
total += a + b

# inventory that serialises itself: 1.21 passes the registries in
BS = "util/BlackSabbathPlayerInventory.java"
sub(BS, "public void fromTag(ListTag $$0) {", "public void fromTag(ListTag $$0, HolderLookup.Provider registries) {")
sub(BS, "public ListTag createTag() {", "public ListTag createTag(HolderLookup.Provider registries) {")
rx(BS, r'\$\$2\.save\(\$\$3\);(\s*)\$\$0\.add\(\$\$3\);', r'$$0.add($$2.save(registries, $$3));')
each(BS, "registries", 1, 0)
imports(BS, "net.minecraft.core.HolderLookup")
P = "mixin/PlayerEntity.java"
sub(P, "this.rdbt$blckSabbathInventory.createTag()", "this.rdbt$blckSabbathInventory.createTag(this.registryAccess())")
sub(P, 'this.rdbt$blckSabbathInventory.fromTag($$0.getList("BlackSabbathPlayerItems", 10));',
       'this.rdbt$blckSabbathInventory.fromTag($$0.getList("BlackSabbathPlayerItems", 10), this.registryAccess());')

JL = "event/powers/jumpingJackFlash/JJFLauncherState.java"
sub(JL, "public CompoundTag save() {", "public CompoundTag save(HolderLookup.Provider registries) {")
rx(JL, r'public void load\(\s*CompoundTag tag\s*\) \{', "public void load(\n            CompoundTag tag,\n            HolderLookup.Provider registries\n    ) {")
rx(JL, r'loadedItem\.save\(\s*new CompoundTag\(\)\s*\)', "loadedItem.saveOptional(registries)")
rx(JL, r'ItemStack\.of\(\s*tag\.getCompound\(', "ItemStack.parseOptional(\n                            registries,\n                            tag.getCompound(")
imports(JL, "net.minecraft.core.HolderLookup")
PM = "mixin/jumpin_jack_flash/PlayerMixin.java"
REG = "((Player) (Object) this).registryAccess()"
sub(PM, "jjf$launcherState.save()", f"jjf$launcherState.save({REG})")
sub(PM, 'jjf$launcherState.load(jjfTag.getCompound("Launcher"));', f'jjf$launcherState.load(jjfTag.getCompound("Launcher"), {REG});')
imports(PM, "net.minecraft.world.entity.player.Player")

W = "mixin/whitesnake/inventory/PlayerWhitesnakeInventoryMixin.java"
sub(W, "ContainerHelper.saveAllItems(tag, roundaboutWhitesnake$inventory);",
       f"ContainerHelper.saveAllItems(tag, roundaboutWhitesnake$inventory, {REG});")
sub(W, "ContainerHelper.loadAllItems(tag, loaded);", f"ContainerHelper.loadAllItems(tag, loaded, {REG});")
total += 2

for path, (text, crlf) in files.items():
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
print(f"stack serialization: {len(files)} files edited, {total} calls")
