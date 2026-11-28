#!/usr/bin/env python3
"""1.21.1 method signature changes on overrides, and their call sites.  Usage: 13_overrides.py <repo-root>"""
import json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
MAIN = os.path.join(ROOT, "common/src/main")
J = os.path.join(MAIN, "java/net/hydra/jojomod")
PARAM = r"(?:@Nullable\s+)?[\w.<>?]+\s+[\w$]+"
changed = set()

def read(p):
    with open(os.path.join(J, p), encoding="utf-8", newline="") as f:
        return f.read()

def write(p, s):
    if s != read(p):
        with open(os.path.join(J, p), "w", encoding="utf-8", newline="") as f:
            f.write(s)
        changed.add(p)

def files():
    for d, _, names in os.walk(J):
        for n in names:
            if n.endswith(".java"):
                yield os.path.relpath(os.path.join(d, n), J)

def sub(p, old, new, count=0, regex=False):
    s = read(p)
    t, n = re.subn(old if regex else re.escape(old), new if regex else (lambda m: new), s, count=count)
    if not n:
        print(f"  warning: {p}: no match for {old!r}")
    write(p, t)

def block_end(s, brace):
    depth = 0
    for i in range(brace, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if not depth:
                return i
    raise ValueError("unbalanced")

def drop_override(s, signature):
    """Removes a whole method (with its @Override)."""
    m = re.search(r"[ \t]*(?:@Override\s+)?" + signature + r"\s*\{", s)
    if not m:
        return s
    end = block_end(s, m.end() - 1) + 1
    return s[:m.start()] + s[end:].lstrip("\r\n")

# ---------------------------------------------------------------- getUseDuration(ItemStack, LivingEntity)
for p in files():
    s = read(p)
    if "getUseDuration" not in s:
        continue
    t = re.sub(r"(public\s+int\s+getUseDuration\(\s*ItemStack\s+[\w$]+)\s*\)", r"\1, LivingEntity $$user)", s)
    # calls on the item itself: use the LivingEntity/Player parameter of the enclosing method
    def fix_call(m, text):
        head = text[:m.start()]
        owners = list(re.finditer(r"(?:public|protected|private)\s+[\w<>\[\].]+\s+[\w$]+\s*\(([^()]*)\)\s*\{", head))
        if not owners:
            return m.group(0)
        who = re.search(r"\b(?:LivingEntity|Player)\s+([\w$]+)", owners[-1].group(1))
        if not who:
            print(f"  warning: {p}: no entity for {m.group(0)}")
            return m.group(0)
        return f"{m.group(1)}getUseDuration({m.group(2)}, {who.group(1)})"
    src = t
    t = re.sub(r"(this\.|(?<![\w$.] )(?<![\w$.]))getUseDuration\(\s*([\w$]+)\s*\)(?!\s*\{)", lambda m: fix_call(m, src), src)
    t = re.sub(r"((?:[\w$]+\.)*getUseItem\(\))\.getUseDuration\(\)",
               lambda m: f"{m[1]}.getUseDuration({m[1].rsplit('.', 1)[0]})", t)
    if t != s and "LivingEntity $$user" in t and "import net.minecraft.world.entity.LivingEntity;" not in t:
        t = re.sub(r"^import ", "import net.minecraft.world.entity.LivingEntity;\nimport ", t, count=1, flags=re.M)
    write(p, t)
sub("item/NewLocacacaItem.java", "$$2.getUseDuration()", "$$2.getUseDuration($$1)")
sub("client/models/layers/ModFirstPersonLayers.java", "item.getUseDuration()", "item.getUseDuration(ent)")
sub("mixin/jumpin_jack_flash/BowItemMixin.java", "bow.getUseDuration()", "bow.getUseDuration(shooter)")
sub("mixin/model_registry/RegisterItemRenderer.java", "$$0.getUseDuration()", "$$0.getUseDuration($$2)")
sub("mixin/ZItemInHandRenderer.java", "itemStack.getUseDuration()", "itemStack.getUseDuration(this.minecraft.player)")
sub("stand/powers/PowersWhiteAlbum.java", "$$0.getUseDuration(this.self.getUseItem())",
    "$$0.getUseDuration(this.self.getUseItem(), this.self)")

# ---------------------------------------------------------------- setupRotations(..., float scale)
for p in files():
    if not p.startswith("client/models/") or "setupRotations" not in read(p):
        continue
    s = read(p)
    s = re.sub(r"(void\s+setupRotations\((?:\s*" + PARAM + r"\s*,){4}\s*" + PARAM + r")\s*\)", r"\1, float $$scale)", s)
    s = re.sub(r"(super\.setupRotations\([^;]*?)\);", r"\1, $$scale);", s)
    s = s.replace("this.setupRotations(mobEntity, matrixStack, mobEntity.tickCount + g, entityYaw, g);",
                  "this.setupRotations(mobEntity, matrixStack, mobEntity.tickCount + g, entityYaw, g, mobEntity.getScale());")
    write(p, s)
for p in ("mixin/ZLivingEntityRenderer.java", "mixin/jumpin_jack_flash/PlayerRendererMixin.java",
          "mixin/gravity/client/GravityPlayerRendererMixin.java"):
    sub(p, "PoseStack;FFF)V", "PoseStack;FFFF)V")
sub("mixin/ZLivingEntityRenderer.java", r"(roundabout\$rotations\([^)]*float \$\$4), CallbackInfo ci\)",
    r"\1, float $$scale, CallbackInfo ci)", regex=True)
sub("mixin/jumpin_jack_flash/PlayerRendererMixin.java", r"(float partialTick,)(\s*)(CallbackInfo ci)",
    r"\1\2float scale,\2\3", count=1, regex=True)
sub("mixin/gravity/client/GravityPlayerRendererMixin.java", "float $$3, float partialTick)", "float $$3, float partialTick, float $$scale)")

# ---------------------------------------------------------------- eye height and dimensions
for p in ("entity/projectile/RoadRollerEntity.java", "entity/Zombiefish.java", "entity/corpses/FallenZombie.java",
          "entity/corpses/FallenPhantom.java", "entity/corpses/FallenSpider.java",
          "entity/pathfinding/TuskHoleEntity.java", "entity/zombie_minion/AxolotlMinion.java"):
    s = read(p)
    m = re.search(r"protected float getStandingEyeHeight\(Pose ([\w$]+), EntityDimensions ([\w$]+)\)\s*\{", s)
    if not m:
        continue
    end = block_end(s, m.end() - 1)
    expr = re.search(r"return\s+(.*?);", s[m.end():end], re.S)[1].replace(m[2] + ".height", "$$d.height()")
    s = (s[:m.start()] + f"protected EntityDimensions getDefaultDimensions(Pose {m[1]}) {{\n"
         f"        EntityDimensions $$d = super.getDefaultDimensions({m[1]});\n"
         f"        return $$d.withEyeHeight({expr});\n    }}" + s[end + 1:])
    write(p, s)

p = "entity/stand/WhitesnakeEntity.java"
s = read(p)
if "getStandingEyeHeight" in s:
    s = drop_override(s, r"protected float getStandingEyeHeight\(Pose pose, EntityDimensions dimensions\)")
    for size, eye in (("0.6F, 1.0F", "0.85F"), ("0.6F, 0.6F", "0.4F"), ("0.6F, 1.5F", "1.27F"), ("0.6F, 1.8F", "1.62F")):
        s = s.replace(f"EntityDimensions.scalable({size});", f"EntityDimensions.scalable({size}).withEyeHeight({eye});")
    write(p, s)
for p in ("entity/stand/WhitesnakeEntity.java", "entity/stand/KillerQueenEntity.java", "entity/stand/CaliforniaKingBedEntity.java"):
    s = read(p)
    s = s.replace("public EntityDimensions getDimensions(Pose pose)", "protected EntityDimensions getDefaultDimensions(Pose pose)")
    s = s.replace("super.getDimensions(pose)", "super.getDefaultDimensions(pose)")
    write(p, s)

# EntityDimensions is a record now
for p in files():
    s = read(p)
    t = re.sub(r"(getDimensions\([^()]*(?:\([^()]*\))?\))\.(width|height)\b", r"\1.\2()", s)
    t = re.sub(r"(this\.dimensions)\.(width|height)\b", r"\1.\2()", t)
    if p.endswith(("SoftAndWetPlunderBubbleEntity.java", "AxolotlMinion.java", "FallenPhantom.java")):
        t = re.sub(r"(\$\$1)\.(height|width)\b(?!\()", r"\1.\2()", t)
    if p.endswith("ThrownObjectEntity.java"):
        t = re.sub(r"\b(dims)\.(height|width)\b(?!\()", r"\1.\2()", t)
    if p.endswith("GravityEntityMixin.java"):
        t = re.sub(r"\b(dimensions)\.(height|width)\b(?!\()", r"\1.\2()", t)
    write(p, t)

# ---------------------------------------------------------------- gravity
for p in files():
    s = read(p)
    if p.startswith("entity/"):
        s = re.sub(r"protected float getGravity\(\)", "protected double getDefaultGravity()", s)
        write(p, s)
p = "mixin/gravity/GravityThrowableProjectileMixin.java"
sub(p, "protected abstract float getGravity();", "protected abstract double getDefaultGravity();")
sub(p, "return getGravity();", "return (float) getDefaultGravity();")

# ---------------------------------------------------------------- simple signature changes
for p in files():
    if p.startswith("mixin/"):
        continue
    s = read(p)
    # lerpTo lost its teleport flag
    s = re.sub(r"(void lerpTo\((?:\s*double [\w$]+,){3}\s*float [\w$]+,\s*float [\w$]+,\s*int [\w$]+),\s*boolean [\w$]+\)", r"\1)", s)
    s = re.sub(r"public boolean canChangeDimensions\(\)",
               "public boolean canChangeDimensions(net.minecraft.world.level.Level $$from, net.minecraft.world.level.Level $$to)", s)
    s = re.sub(r"(public (?:@Nullable )?Entity changeDimension\()ServerLevel ([\w$]+)(\)\s*\{)",
               r"\1net.minecraft.world.level.portal.DimensionTransition $$transition\3\n        ServerLevel \2 = $$transition.newLevel();", s)
    s = re.sub(r"(super\.changeDimension\()[\w$]+\)", r"\1$$transition)", s)
    s = re.sub(r"(boolean isValidBonemealTarget\(LevelReader [\w$]+, BlockPos [\w$]+, BlockState [\w$]+),\s*boolean [\w$]+\)", r"\1)", s)
    m = re.search(r"public boolean isCorrectToolForDrops\(BlockState ([\w$]+)\)", s)
    if m:
        s = s[:m.start()] + f"public boolean isCorrectToolForDrops(ItemStack $$tool, BlockState {m[1]})" + s[m.end():]
        s = re.sub(r"super\.isCorrectToolForDrops\(([\w$]+)\)", r"super.isCorrectToolForDrops($$tool, \1)", s)
    s = re.sub(r"(public void gameEvent\()GameEvent ", r"\1net.minecraft.core.Holder<GameEvent> ", s)
    m = re.search(r"public boolean mouseScrolled\(double ([\w$]+), double ([\w$]+), double ([\w$]+)\)", s)
    if m:
        s = s[:m.start()] + f"public boolean mouseScrolled(double {m[1]}, double {m[2]}, double $$scrollX, double {m[3]})" + s[m.end():]
        s = re.sub(r"super\.mouseScrolled\(([\w$]+), ([\w$]+), ([\w$]+)\)", r"super.mouseScrolled(\1, \2, $$scrollX, \3)", s)
    # finalizeSpawn lost its CompoundTag
    m = re.search(r"SpawnGroupData finalizeSpawn\([^)]*?(,\s*(?:@Nullable\s+)?CompoundTag ([\w$]+))\)", s)
    if m:
        name = re.escape(m[2])
        s = s[:m.start(1)] + s[m.end(1):]
        s = re.sub(r"(super\.finalizeSpawn\([^;]*?),\s*" + name + r"\)", r"\1)", s)
    m = re.search(r"protected void dropCustomDeathLoot\(DamageSource ([\w$]+), int [\w$]+, boolean ([\w$]+)\)", s)
    if m:
        s = s[:m.start()] + f"protected void dropCustomDeathLoot(net.minecraft.server.level.ServerLevel $$level, DamageSource {m[1]}, boolean {m[2]})" + s[m.end():]
        s = re.sub(r"super\.dropCustomDeathLoot\(([\w$]+), [\w$]+, ([\w$]+)\)", r"super.dropCustomDeathLoot($$level, \1, \2)", s)
    s = re.sub(r"(public ItemStack pickupBlock\()(LevelAccessor )",
               r"\1@org.jetbrains.annotations.Nullable net.minecraft.world.entity.player.Player $$player, \2", s)
    s = re.sub(r"public Packet<ClientGamePacketListener> getAddEntityPacket\(\)",
               "public Packet<ClientGamePacketListener> getAddEntityPacket(net.minecraft.server.level.ServerEntity $$serverEntity)", s)
    s = s.replace("new ClientboundAddEntityPacket(this, Block.getId(", "new ClientboundAddEntityPacket(this, $$serverEntity, Block.getId(")
    m = re.search(r"protected void checkAndPerformAttack\(LivingEntity ([\w$]+), double ([\w$]+)\)\s*\{", s)
    if m:
        s = (s[:m.start()] + f"protected void checkAndPerformAttack(LivingEntity {m[1]}) {{\n"
             f"            double {m[2]} = this.mob.distanceToSqr({m[1]});" + s[m.end():])
    # same reach formula as 1.20.1
    if p.endswith("AnubisGuardian.java"):
        s = re.sub(r"this\.getAttackReachSqr\(([\w$]+)\)",
                   r"(double) (this.mob.getBbWidth() * 2.0F * this.mob.getBbWidth() * 2.0F + \1.getBbWidth())", s)
    write(p, s)

# ---------------------------------------------------------------- water breathing (final in 1.21.1)
iface = os.path.join(J, "access/IBreathesUnderwater.java")
if not os.path.exists(iface):
    with open(iface, "w", encoding="utf-8") as f:
        f.write("""package net.hydra.jojomod.access;

/** Entities that decide for themselves whether they can breathe underwater; read by StandUserEntity. */
public interface IBreathesUnderwater {
    boolean roundabout$breathesUnderwater();
}
""")
    changed.add("access/IBreathesUnderwater.java")
for p in files():
    if not p.startswith("entity/"):
        continue
    s = read(p)
    if not re.search(r"boolean canBreatheUnderwater\(\)", s):
        continue
    s = re.sub(r"[ \t]*(?:@Override\s+)?public boolean canBreatheUnderwater\(\)\s*\{\s*return super\.canBreatheUnderwater\(\);\s*\}\r?\n", "", s)
    if re.search(r"boolean canBreatheUnderwater\(\)", s):
        s = re.sub(r"(?:@Override(\s+))?public boolean canBreatheUnderwater\(\)", r"public boolean roundabout$breathesUnderwater()", s)
        name = os.path.basename(p)[:-5]
        if name != "WhitesnakeEntity":  # inherits the interface from StandEntity
            m = re.search(r"public (?:abstract )?class " + name + r"\b([^{]*)\{", s)
            tail = m[1].rstrip()
            join = ", " if re.search(r"\bimplements\b", tail) else " implements "
            s = s[:m.start(1)] + tail + join + "net.hydra.jojomod.access.IBreathesUnderwater " + s[m.end(1):]
    write(p, s)
p = "mixin/StandUserEntity.java"
if "IBreathesUnderwater" not in read(p):
    sub(p, r"(public void roundabout\$canBreatheUnderwater\(CallbackInfoReturnable<Boolean> cir\) \{\s*if \(FateTypes\.isZombie\(rdbt\$this\(\)\)\) \{\s*cir\.setReturnValue\(false\);\s*\})",
    r"\1 else if ((Object) this instanceof net.hydra.jojomod.access.IBreathesUnderwater $$b && $$b.roundabout$breathesUnderwater()) {"
    "\n            cir.setReturnValue(true);\n        }", count=1, regex=True)

# ---------------------------------------------------------------- mob types are entity type tags
for p in files():
    if p.startswith("entity/"):
        write(p, drop_override(read(p), r"public MobType getMobType\(\)"))
if 'method = "getMobType"' in read(p):
    sub(p, r'@Inject\(method = "getMobType"[^\n]*\n\s*public void roundabout\$getMobType\(CallbackInfoReturnable<MobType> cir\) \{(\s*if \(FateTypes\.isZombie\(rdbt\$this\(\)\)\) \{\s*)cir\.setReturnValue\(MobType\.UNDEAD\);',
    r'@Inject(method = "isInvertedHealAndHarm", at = @At(value = "HEAD"), cancellable = true, require = 0)'
    "\n    public void roundabout$isInvertedHealAndHarm(CallbackInfoReturnable<Boolean> cir) {\\1cir.setReturnValue(true);",
    count=1, regex=True)
sub("util/MainUtil.java", "mb.getMobType() == MobType.UNDEAD", "mb.getType().is(net.minecraft.tags.EntityTypeTags.UNDEAD)")
p = "entity/substand/SheerHeartAttackEntity.java"
s = read(p)
s = re.sub(r"[ \t]*MobType mobType = LE\.getMobType\(\);\r?\n", "", s)
s = s.replace("mobType.equals(MobType.UNDEAD)", "LE.getType().is(net.minecraft.tags.EntityTypeTags.UNDEAD)")
s = s.replace("mobType.equals(MobType.ARTHROPOD)", "LE.getType().is(net.minecraft.tags.EntityTypeTags.ARTHROPOD)")
write(p, s)

TAGS = {"undead": ["zombiefish", "fallen_zombie", "fallen_skeleton", "fallen_phantom", "villager_minion",
                   "ocelot_minion", "dog_minion", "parrot_minion", "chicken_minion", "axolotl_minion"],
        "arthropod": ["fallen_spider"]}
tagdir = os.path.join(MAIN, "resources/data/minecraft/tags/entity_type")
for tag, names in TAGS.items():
    path = os.path.join(tagdir, tag + ".json")
    data = json.load(open(path)) if os.path.exists(path) else {"values": []}
    data["values"] += [v for v in ("roundabout:" + n for n in names) if v not in data["values"]]
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")

# ---------------------------------------------------------------- attribute modifiers are an item component
for name in ("SignBlockItem", "ScissorItem", "HarpoonItem", "SacrificialDaggerItem", "FirearmItem", "BowlerHatItem"):
    p = f"item/{name}.java"
    s = read(p)
    if "Multimap" not in s:
        continue
    s = re.sub(r"private final Multimap<Attribute, AttributeModifier> defaultModifiers;",
               "private final ItemAttributeModifiers defaultModifiers;", s)
    s = re.sub(r"ImmutableMultimap\.Builder<Attribute, AttributeModifier> ([\w$]+) = ImmutableMultimap\.builder\(\);",
               r"ItemAttributeModifiers.Builder \1 = ItemAttributeModifiers.builder();", s)
    s = re.sub(r"([\w$]+)\.put\(", lambda m: m[1] + ".add(" if m[1] in ("$$1", "$$4", "builder") else m[0], s)
    s = re.sub(r'new AttributeModifier\(BASE_ATTACK_(DAMAGE|SPEED)_UUID, "[^"]*", (.*?), AttributeModifier\.Operation\.ADDITION\)',
               r"new AttributeModifier(BASE_ATTACK_\1_ID, \2, AttributeModifier.Operation.ADD_VALUE), EquipmentSlotGroup.MAINHAND", s)
    s = re.sub(r"public Multimap<Attribute, AttributeModifier> getDefaultAttributeModifiers\(EquipmentSlot ([\w$]+)\)\s*\{[^}]*\}",
               "public ItemAttributeModifiers getDefaultAttributeModifiers() {\n        return this.defaultModifiers;\n    }", s)
    s = re.sub(r"import com\.google\.common\.collect\.(?:Immutable)?Multimap;\r?\n", "", s)
    s = re.sub(r"^import ", "import net.minecraft.world.entity.EquipmentSlotGroup;\nimport net.minecraft.world.item.component.ItemAttributeModifiers;\nimport ", s, count=1, flags=re.M)
    write(p, s)
if "Operation.ADDITION" in read("stand/powers/PowersLyinEyes.java"):
    sub("stand/powers/PowersLyinEyes.java", "AttributeModifier.Operation.ADDITION", "AttributeModifier.Operation.ADD_VALUE")

# ---------------------------------------------------------------- screens draw their background once
# 1.21 Screen.render() calls renderBackground itself; keep the mod's explicit draw point and silence the second one.
for p in files():
    if not p.startswith("client/gui/"):
        continue
    s = read(p)
    calls = list(re.finditer(r"(?<![\w.])(?:this\.)?renderBackground\(\s*([\w$]+)\s*\);", s))
    if not calls:
        continue
    for m in reversed(calls):
        owners = list(re.finditer(r"void render\(\s*GuiGraphics ([\w$]+),\s*int ([\w$]+),\s*int ([\w$]+),\s*float ([\w$]+)\s*\)", s[:m.start()]))
        if not owners:
            print(f"  warning: {p}: renderBackground outside render()")
            continue
        o = owners[-1]
        s = s[:m.start()] + f"super.renderBackground({m[1]}, {o[2]}, {o[3]}, {o[4]});" + s[m.end():]
    if "public void renderBackground(" not in s:
        end = s.rstrip().rfind("}")
        s = (s[:end] + "\n    @Override\n    public void renderBackground(GuiGraphics $$g, int $$mouseX, int $$mouseY, float $$partialTick) {\n"
             "        // drawn explicitly from render()\n    }\n" + s[end:])
    write(p, s)

# ---------------------------------------------------------------- call sites of the changed methods
def split_args(s, start):
    """Top-level argument spans of a call whose "(" is at start; returns (spans, index of ")")."""
    depth, last, spans = 0, start + 1, []
    for i in range(start, len(s)):
        if s[i] in "([{":
            depth += 1
        elif s[i] in ")]}":
            depth -= 1
            if not depth:
                return spans + [(last, i)], i
        elif s[i] == "," and depth == 1:
            spans.append((last, i))
            last = i + 1
    raise ValueError("unbalanced")

for p in files():
    s = read(p)
    for m in reversed(list(re.finditer(r"\.finalizeSpawn\(", s))):
        spans, close = split_args(s, m.end() - 1)
        if len(spans) == 5:
            s = s[:spans[3][1]] + s[close:]
    if p.startswith("mixin/") and 'method = "finalizeSpawn"' in s:
        s = re.sub(r"(SpawnGroupData [\w$]+), CompoundTag [\w$]+, (CallbackInfoReturnable)", r"\1, \2", s)
    write(p, s)
if "wi.isCorrectToolForDrops($$0)" in read("mixin/PlayerEntity.java"):
    sub("mixin/PlayerEntity.java", "wi.isCorrectToolForDrops($$0)", "wi.isCorrectToolForDrops(this.inventory.getSelected(), $$0)")
p = "stand/powers/PowersLyinEyes.java"
s = read(p)
s = re.sub(r'UUID\.fromString\("d8f3b2a0[^"]*"\),\s*"Lyin Eyes Range Boost",',
           'net.minecraft.resources.ResourceLocation.fromNamespaceAndPath("roundabout", "lyin_eyes_range_boost"),', s)
s = s.replace("hasModifier(DETECTION_BOOST)", "hasModifier(DETECTION_BOOST.id())")
write(p, s)

# ---------------------------------------------------------------- block interaction
# use() split into useWithoutItem() and useItemOn(). Blocks that read the held item keep their body behind useItemOn.
BP = r"BlockState ([\w$]+),\s*Level ([\w$]+),\s*BlockPos ([\w$]+),\s*Player ([\w$]+),\s*InteractionHand ([\w$]+),\s*BlockHitResult\s+([\w$]+)"
for p in files():
    if not p.startswith("block/"):
        continue
    s = read(p)
    m = re.search(r"(?:@Override\s+)?public InteractionResult use\(\s*" + BP + r"\s*\)\s*\{", s)
    if not m:
        continue
    state, level, pos, player, hand, hit = m.groups()
    end = block_end(s, m.end() - 1)
    body = s[m.end():end]
    body = re.sub(r"super\.use\([^;]*\);", "InteractionResult.PASS;", body)
    if not re.search(r"(?<![\w$.])" + re.escape(hand) + r"(?![\w$])", body):
        new = (f"@Override\n    protected InteractionResult useWithoutItem(BlockState {state}, Level {level}, BlockPos {pos}, "
               f"Player {player}, BlockHitResult {hit}) {{{body}}}")
    else:
        new = (f"@Override\n    protected net.minecraft.world.ItemInteractionResult useItemOn(net.minecraft.world.item.ItemStack $$held, "
               f"BlockState {state}, Level {level}, BlockPos {pos}, Player {player}, InteractionHand {hand}, BlockHitResult {hit}) {{\n"
               f"        return net.hydra.jojomod.util.BlockUse.withItem(roundabout$use({state}, {level}, {pos}, {player}, {hand}, {hit}));\n"
               f"    }}\n\n    private InteractionResult roundabout$use(BlockState {state}, Level {level}, BlockPos {pos}, "
               f"Player {player}, InteractionHand {hand}, BlockHitResult {hit}) {{{body}}}")
    write(p, s[:m.start()] + new + s[end + 1:])
helper = os.path.join(J, "util/BlockUse.java")
if not os.path.exists(helper):
    with open(helper, "w", encoding="utf-8") as f:
        f.write("""package net.hydra.jojomod.util;

import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;

public final class BlockUse {
    private BlockUse() {}

    /** Maps a 1.20-style block use result onto what useItemOn returns. PASS lets the empty-hand and item logic run. */
    public static ItemInteractionResult withItem(InteractionResult result) {
        return switch (result) {
            case SUCCESS, SUCCESS_NO_ITEM_USED -> ItemInteractionResult.SUCCESS;
            case CONSUME -> ItemInteractionResult.CONSUME;
            case CONSUME_PARTIAL -> ItemInteractionResult.CONSUME_PARTIAL;
            case PASS -> ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
            case FAIL -> ItemInteractionResult.FAIL;
        };
    }
}
""")
    changed.add("util/BlockUse.java")

print(f"13_overrides: {len(changed)} files changed")
