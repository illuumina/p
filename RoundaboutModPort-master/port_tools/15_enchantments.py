#!/usr/bin/env python3
"""1.21.1 data-driven enchantments.  Usage: 15_enchantments.py <repo-root>

Enchantments are datapack entries now: `Enchantments.X` are ResourceKeys, most EnchantmentHelper getters are gone and
their effects live in components or attributes.  Adds util/EnchUtil (key based lookups and wrappers around the new
EnchantmentHelper) and rewrites the call sites.  Safe to re-run.
"""
import os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
MAIN = os.path.join(ROOT, "common/src/main")
J = os.path.join(MAIN, "java/net/hydra/jojomod")
RES = os.path.join(MAIN, "resources")
changed = set()

ENCH_UTIL = '''package net.hydra.jojomod.util;

import it.unimi.dsi.fastutil.objects.Object2IntMap;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentEffectComponents;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.item.enchantment.ItemEnchantments;
import net.minecraft.world.level.Level;

/**
 * 1.21.1 replacements for the EnchantmentHelper getters that were removed when enchantments became data driven.
 * Levels are looked up by ResourceKey so no registry access is needed to read them.
 */
public final class EnchUtil {
    private EnchUtil() {}

    /** Registry entry for an enchantment; needed to apply one (ItemStack#enchant) or to ask an entity. */
    public static Holder<Enchantment> holder(Level level, ResourceKey<Enchantment> key) {
        return level.registryAccess().registryOrThrow(Registries.ENCHANTMENT).getHolderOrThrow(key);
    }

    /** Level of the enchantment on the stack, 0 if it has none. */
    public static int level(ItemStack stack, ResourceKey<Enchantment> key) {
        ItemEnchantments enchantments = stack.getOrDefault(DataComponents.ENCHANTMENTS, ItemEnchantments.EMPTY);
        for (Object2IntMap.Entry<Holder<Enchantment>> entry : enchantments.entrySet()) {
            if (entry.getKey().is(key)) {
                return entry.getIntValue();
            }
        }
        return 0;
    }

    /** Highest level of the enchantment across the entity's equipment. */
    public static int level(LivingEntity entity, ResourceKey<Enchantment> key) {
        return EnchantmentHelper.getEnchantmentLevel(holder(entity.level(), key), entity);
    }

    public static int loyalty(ItemStack stack) {
        return level(stack, Enchantments.LOYALTY);
    }

    public static int riptide(ItemStack stack) {
        return level(stack, Enchantments.RIPTIDE);
    }

    public static boolean hasChanneling(ItemStack stack) {
        return level(stack, Enchantments.CHANNELING) > 0;
    }

    public static boolean hasBindingCurse(ItemStack stack) {
        return EnchantmentHelper.has(stack, EnchantmentEffectComponents.PREVENT_ARMOR_CHANGE);
    }

    public static int fireAspect(LivingEntity attacker) {
        return level(attacker.getMainHandItem(), Enchantments.FIRE_ASPECT);
    }

    /** Extra damage the stack's enchantments (sharpness, smite and so on) add against the target. */
    public static float damageBonus(ItemStack stack, Entity target) {
        if (target.level() instanceof ServerLevel server) {
            return EnchantmentHelper.modifyDamage(server, stack, target, target.damageSources().generic(), 0.0F);
        }
        return 0.0F;
    }

    /** Extra knockback the attacker's held item adds against the target. */
    public static float knockbackBonus(LivingEntity attacker, Entity target) {
        if (attacker.level() instanceof ServerLevel server) {
            return EnchantmentHelper.modifyKnockback(server, attacker.getMainHandItem(), target,
                    attacker.damageSources().mobAttack(attacker), 0.0F);
        }
        return 0.0F;
    }

    /** Armor thorns, fire aspect and other on-hit enchantment effects, once the victim has been hurt. */
    public static void postAttack(Entity victim, Entity attacker) {
        if (victim.level() instanceof ServerLevel server) {
            DamageSource source = attacker instanceof LivingEntity living
                    ? victim.damageSources().mobAttack(living) : victim.damageSources().generic();
            EnchantmentHelper.doPostAttackEffects(server, victim, source);
        }
    }
}
'''

POWERS_ENCHANTMENT_HELPER = '''package net.hydra.jojomod.mixin.stand_users;

import net.hydra.jojomod.event.powers.StandUser;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(EnchantmentHelper.class)
public class PowersEnchantmentHelper {

    /**Stands like white album can make increased knockback apply to weapon attacks*/
    @Inject(method = "modifyKnockback", at = @At("RETURN"), require = 0, cancellable = true)
    private static void roundabout$modifyKnockback(ServerLevel level, ItemStack weapon, Entity target,
                                                   DamageSource source, float base, CallbackInfoReturnable<Float> cir) {
        if (source != null && source.getEntity() instanceof LivingEntity attacker) {
            int buffered = ((StandUser) attacker).roundabout$getStandPowers().bufferAttackKnockbackLevel();
            if (buffered > 0 && buffered > cir.getReturnValue() - base) {
                cir.setReturnValue(base + buffered);
            }
        }
    }
}
'''

def path(p):
    return os.path.join(J, p)

def read(p):
    with open(path(p), encoding="utf-8", newline="") as f:
        return f.read()

def write(p, s):
    if not os.path.exists(path(p)) or s != read(p):
        with open(path(p), "w", encoding="utf-8", newline="") as f:
            f.write(s)
        changed.add(p)

def files():
    for d, _, names in os.walk(J):
        for n in names:
            if n.endswith(".java"):
                yield os.path.relpath(os.path.join(d, n), J)

def add_import(s, imp):
    line = f"import {imp};"
    if line in s:
        return s
    m = re.search(r"^import ", s, re.M)
    if not m:
        m = re.search(r"^package [^\n]*\n", s, re.M)
        return s[:m.end()] + "\n" + line + "\n" + s[m.end():]
    return s[:m.start()] + line + "\n" + s[m.start():]

def rep(p, old, new, regex=False, flags=0):
    """Targeted replacement in one file; warns when neither the old nor the new text is present (already done)."""
    s = read(p)
    t, n = re.subn(old if regex else re.escape(old), (new if regex else (lambda m: new)), s, flags=flags)
    if not n and not (new in s if not regex else new == ""):
        print(f"  warning: {p}: no match for {old[:70]!r}")
    return t

def put(p, s, *imports):
    for imp in imports:
        s = add_import(s, imp)
    write(p, s)

# --- helper class and replaced mixin ----------------------------------------------------------------------------
write("util/EnchUtil.java", ENCH_UTIL)
write("mixin/stand_users/PowersEnchantmentHelper.java", POWERS_ENCHANTMENT_HELPER)

# --- targeted edits ---------------------------------------------------------------------------------------------------
# Sharpness, smite and bane are one data-driven family now: war hammers join the sharp_weapon item tag instead of the
# old DamageEnchantment#canEnchant mixin.
mixin_class = path("mixin/items/WarHammerCanEnchant.java")
if os.path.exists(mixin_class):
    os.remove(mixin_class)
    changed.add("mixin/items/WarHammerCanEnchant.java (removed)")
mixins_json = os.path.join(RES, "roundabout.mixins.json")
with open(mixins_json, encoding="utf-8", newline="") as f:
    mj = f.read()
mj2 = re.sub(r'\n\s*"items\.WarHammerCanEnchant",', "", mj)
if mj2 != mj:
    with open(mixins_json, "w", encoding="utf-8", newline="") as f:
        f.write(mj2)
    changed.add("(resources) roundabout.mixins.json")
tag = os.path.join(RES, "data/minecraft/tags/item/enchantable/sharp_weapon.json")
if not os.path.exists(tag):
    os.makedirs(os.path.dirname(tag), exist_ok=True)
    names = ["wooden", "stone", "iron", "golden", "diamond", "netherite"]
    values = ",\n".join(f'    "roundabout:{n}_war_hammer"' for n in names)
    with open(tag, "w", encoding="utf-8", newline="") as f:
        f.write('{\n  "values": [\n' + values + '\n  ]\n}\n')
    changed.add("(resources) tags/item/enchantable/sharp_weapon.json")

# Class was renamed
p = "mixin/ZEnchantmentTableBlockEntity.java"
put(p, read(p).replace("EnchantmentTableBlockEntity", "EnchantingTableBlockEntity").replace(
    "ZEnchantingTableBlockEntity", "ZEnchantmentTableBlockEntity"))

# Undead-ness is the entity type tag now (see tags/entity_type/undead.json); there is no getMobType to override
p = "mixin/StandUserEntity.java"
s = rep(p, r"\n    // Zombies are undead\n    @Inject\(method = \"getMobType\".*?\n    \}\n", "", regex=True, flags=re.S)
# respiration is the oxygen_bonus attribute: each point is a 1/(n+1) chance not to lose air
s = re.sub(r"int (\$\$1) = EnchantmentHelper\.getRespiration\(\(\(LivingEntity\) \(Object\) this\)\);\n(\s*)air = \$\$1 > 0 && this\.random\.nextInt\(\$\$1 \+ 1\) > 0 \? air : air - 1;",
           r"double \1 = ((LivingEntity) (Object) this).getAttributeValue(Attributes.OXYGEN_BONUS);\n\2air = \1 > 0.0 && this.random.nextDouble() >= 1.0 / (\1 + 1.0) ? air : air - 1;", s)
s = re.sub(r"int (\$\$1) = EnchantmentHelper\.getRespiration\(\(\(LivingEntity\) \(Object\) this\)\);\n(\s*)\$\$1 = \$\$1 > 0 && this\.random\.nextInt\(\$\$1 \+ 1\) > 0 \? \$\$0 : \$\$0 - 4;",
           r"double \1d = ((LivingEntity) (Object) this).getAttributeValue(Attributes.OXYGEN_BONUS);\n\2int \1 = \1d > 0.0 && this.random.nextDouble() >= 1.0 / (\1d + 1.0) ? $$0 : $$0 - 4;", s)
put(p, s, "net.minecraft.world.entity.ai.attributes.Attributes")

# Aqua affinity is the submerged_mining_speed attribute (0.2 by default, so the old /5 penalty is the default)
p = "mixin/PlayerEntity.java"
s = re.sub(r"if \(this\.isEyeInFluid\(FluidTags\.WATER\) && !EnchantmentHelper\.hasAquaAffinity\(this\)\) \{(\s*)(\w+) /= 5\.0F;",
           r"if (this.isEyeInFluid(FluidTags.WATER)) {\1\2 *= (float) this.getAttributeValue(Attributes.SUBMERGED_MINING_SPEED);", read(p))
put(p, s, "net.minecraft.world.entity.ai.attributes.Attributes")

# Depth strider is the water_movement_efficiency attribute: 1.0 equals depth strider III, so scale back to the old 0..3
p = "mixin/gravity/GravityLivingEntityMixin.java"
s = read(p).replace("(float)EnchantmentHelper.getDepthStrider(rdbt$this())",
                    "(float) (rdbt$this().getAttributeValue(Attributes.WATER_MOVEMENT_EFFICIENCY) * 3.0)")
put(p, s, "net.minecraft.world.entity.ai.attributes.Attributes")

# Blast protection is the explosion_knockback_resistance attribute
p = "mixin/gravity/GravityExplosionMixin.java"
s = re.sub(r"ProtectionEnchantment\.getExplosionKnockbackAfterDampener\((\$\$\d+), (\$\$\d+)\)",
           r"\2 * (1.0 - \1.getAttributeValue(Attributes.EXPLOSION_KNOCKBACK_RESISTANCE))", read(p))
put(p, s, "net.minecraft.world.entity.ai.attributes.Attributes")

# Mending is the repair_with_xp effect component
p = "entity/FakeExperienceOrb.java"
s = read(p)
s = s.replace("Map.Entry<EquipmentSlot, ItemStack> $$2 = EnchantmentHelper.getRandomItemWith(Enchantments.MENDING, $$0, ItemStack::isDamaged);\n        if ($$2 != null) {\n            ItemStack $$3 = $$2.getValue();",
              "Optional<EnchantedItemInUse> $$2 = EnchantmentHelper.getRandomItemWith(EnchantmentEffectComponents.REPAIR_WITH_XP, $$0, ItemStack::isDamaged);\n        if ($$2.isPresent()) {\n            ItemStack $$3 = $$2.get().itemStack();")
put(p, s, "java.util.Optional", "net.minecraft.world.item.enchantment.EnchantedItemInUse",
    "net.minecraft.world.item.enchantment.EnchantmentEffectComponents")

# Enchantment levels from the item component instead of the old NBT string.  (The old version returned a char code,
# not the level, so unbreaking barely ever protected the tool.)
p = "entity/goals/CorpseBuildBreakGoal.java"
s = re.sub(r"public int getEnchLevel\(String enchTags\)\{.*?\n    \}\n",
           """public int getEnchLevel(String enchTags){
        ItemEnchantments enchantments = this.fallenMob.getMainHandItem().getOrDefault(DataComponents.ENCHANTMENTS, ItemEnchantments.EMPTY);
        for (Object2IntMap.Entry<Holder<Enchantment>> entry : enchantments.entrySet()) {
            if (entry.getKey().unwrapKey().map(key -> key.location().toString()).orElse("").equals(enchTags)) {
                return entry.getIntValue();
            }
        }
        return -1;
    }
""", read(p), flags=re.S)
put(p, s, "it.unimi.dsi.fastutil.objects.Object2IntMap", "net.minecraft.core.Holder", "net.minecraft.core.component.DataComponents",
    "net.minecraft.world.item.enchantment.Enchantment", "net.minecraft.world.item.enchantment.ItemEnchantments")

# Skeleton arrow: the arrow remembers the weapon it was fired from, which carries power, flame and punch
p = "mixin/PlayerEntityServer.java"
s = read(p)
s = s.replace("new Arrow(sl, skel) {", "new Arrow(sl, skel, new ItemStack(Items.ARROW), skel.getMainHandItem()) {")
s = s.replace("arrow.setEnchantmentEffectsFromEntity(skel, 1.0F);", "EnchantmentHelper.onProjectileSpawned(sl, skel.getMainHandItem(), arrow, item -> {});")
s = s.replace("powerBow.enchant(Enchantments.POWER_ARROWS, 5);", "powerBow.enchant(EnchUtil.holder(sl, Enchantments.POWER), 5);")
put(p, s, "net.hydra.jojomod.util.EnchUtil", "net.minecraft.world.item.enchantment.EnchantmentHelper")

# Anubis: stack enchant takes a holder
p = "entity/mobs/AnubisGuardian.java"
s = re.sub(r"\ba\.enchant\(Enchantments\.(KNOCKBACK|POWER_ARROWS|PUNCH_ARROWS),\s*(\d+)\)",
           lambda m: "a.enchant(EnchUtil.holder(this.level(), Enchantments.%s), %s)" % ({"POWER_ARROWS": "POWER", "PUNCH_ARROWS": "PUNCH"}.get(m.group(1), m.group(1)), m.group(2)), read(p))
put(p, s, "net.hydra.jojomod.util.EnchUtil")

# Mob attack replicas
for p in ("mixin/ZMob.java", "entity/corpses/FallenMob.java"):
    s = read(p)
    s = re.sub(r"\(float\)\s*EnchantmentHelper\.getKnockbackBonus\(this\)", "EnchUtil.knockbackBonus(this, $$0)", s)
    s = re.sub(r"EnchantmentHelper\.getFireAspect\(this\)", "EnchUtil.fireAspect(this)", s)
    s = re.sub(r"(?:this\.)?doEnchantDamageEffects\(this,\s*(\$\$\d+)\)", r"EnchUtil.postAttack(\1, this)", s)
    put(p, s, "net.hydra.jojomod.util.EnchUtil")

# Target of the old "MobType.UNDEFINED" (non-living) branch of each damage bonus lookup
UNDEFINED_TARGET = {
    "stand/powers/PowersKingNothing.java": "ent",
    "item/GlaiveItem.java": "target",
    "entity/projectile/ThrownObjectEntity.java": "ent",
}
KEYS = {"POWER_ARROWS": "POWER", "PUNCH_ARROWS": "PUNCH", "FLAMING_ARROWS": "FLAME", "INFINITY_ARROWS": "INFINITY"}

# --- generic passes ---------------------------------------------------------------------------------------------
ARG = r"((?:[^(),]|\([^()]*\))+?)"
for p in files():
    if p in ("util/EnchUtil.java", "mixin/stand_users/PowersEnchantmentHelper.java"):
        continue
    s = read(p)
    o = s

    for old, new in KEYS.items():
        s = s.replace("Enchantments." + old, "Enchantments." + new)

    # levels: (key, stack|entity) -> (stack|entity, key)
    s = re.sub(r"EnchantmentHelper\.getItemEnchantmentLevel\((Enchantments\.\w+),\s*" + ARG + r"\)", r"EnchUtil.level(\2, \1)", s)
    s = re.sub(r"EnchantmentHelper\.getEnchantmentLevel\((Enchantments\.\w+),\s*" + ARG + r"\)", r"EnchUtil.level(\2, \1)", s)

    s = s.replace("EnchantmentHelper.getLoyalty(", "EnchUtil.loyalty(")
    s = s.replace("EnchantmentHelper.getRiptide(", "EnchUtil.riptide(")
    s = s.replace("EnchantmentHelper.hasChanneling(", "EnchUtil.hasChanneling(")
    s = s.replace("EnchantmentHelper.hasBindingCurse(", "EnchUtil.hasBindingCurse(")

    for old, tgt in ((p, UNDEFINED_TARGET.get(p)),):
        if tgt:
            s = re.sub(r"EnchantmentHelper\.getDamageBonus\((.+?), MobType\.UNDEFINED\)", r"EnchUtil.damageBonus(\1, %s)" % tgt, s)
    s = re.sub(r"EnchantmentHelper\.getDamageBonus\((.+?), \(\(LivingEntity\)\s*(\$*\w+)\)\.getMobType\(\)\)", r"EnchUtil.damageBonus(\1, \2)", s)
    s = re.sub(r"EnchantmentHelper\.getDamageBonus\((.+?), (\$\$\d+)\.getMobType\(\)\)", r"EnchUtil.damageBonus(\1, \2)", s)

    # victim armor effects + attacker weapon effects are one call now
    s = re.sub(r"EnchantmentHelper\.doPostHurtEffects\(([^,()]+),\s*([^()]+?)\);\s*EnchantmentHelper\.doPostDamageEffects\((?:\(LivingEntity\)\s*)?\2,\s*\1\);",
               r"EnchUtil.postAttack(\1, \2);", s)

    if s != o:
        if "EnchUtil." in s:
            s = add_import(s, "net.hydra.jojomod.util.EnchUtil")
        write(p, s)

# --- imports of classes that no longer exist, once nothing else mentions them -------------------------------------
for p in files():
    s = read(p)
    t = s
    for cls, pkg in (("MobType", "net.minecraft.world.entity"), ("ProtectionEnchantment", "net.minecraft.world.item.enchantment")):
        line = f"import {pkg}.{cls};\n"
        if line in t and len(re.findall(r"\b%s\b" % cls, t)) == 1:
            t = t.replace(line, "")
    write(p, t)

# --- report what the patterns missed ----------------------------------------------------------------------------
LEFT = (r"EnchantmentHelper\.(getDamageBonus|getLoyalty|getRiptide|hasBindingCurse|hasChanneling|getKnockbackBonus|getFireAspect|"
        r"getRespiration|getDepthStrider|hasAquaAffinity|doPostHurtEffects|doPostDamageEffects|getEnchantmentLevel|getItemEnchantmentLevel)"
        r"|Enchantments\.(POWER_ARROWS|PUNCH_ARROWS|FLAMING_ARROWS|INFINITY_ARROWS)|ProtectionEnchantment|getMobType\(\)|getEnchantmentTags")
for p in files():
    if p in ("util/EnchUtil.java",):
        continue
    for m in re.finditer(r".*(" + LEFT + r").*", read(p)):
        print(f"  left over: {p}: {m.group(0).strip()[:130]}")

print(f"15_enchantments: {len(changed)} files changed")
