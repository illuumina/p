#!/usr/bin/env python3
"""1.20.5+ effects: MobEffect is passed around as Holder<MobEffect>. Usage: 07_effects.py <repo-root>
Hand-targeted edits for this code base. Run once; aborts if an expected pattern is missing. Forge not covered."""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
J = "common/src/main/java/net/hydra/jojomod/"
FAB = "fabric/src/main/java/net/hydra/jojomod/registry/FabricEffects.java"
H = "Holder<MobEffect>"
pending = {}

def load(f):
    if f not in pending:
        raw = (root / f).read_bytes().decode("utf-8")
        pending[f] = [raw.replace("\r\n", "\n"), "\r\n" in raw]
    return pending[f]

def sub(f, pattern, repl, regex=False):
    entry = load(f)
    entry[0], n = re.subn(pattern if regex else re.escape(pattern), repl if regex else (lambda m: repl), entry[0])
    if not n:
        sys.exit(f"{f}: pattern not found: {pattern}")

def imp(f, *names):
    entry = load(f)
    for name in names:
        if f"import {name};" not in entry[0]:
            entry[0] = re.sub(r"^import ", f"import {name};\nimport ", entry[0], count=1, flags=re.M)

def holder(f):
    imp(f, "net.minecraft.core.Holder", "net.minecraft.world.effect.MobEffect")

def types(f, *patterns):
    """Rewrite the MobEffect type inside each literal snippet."""
    holder(f)
    for p in patterns:
        sub(f, p, re.sub(r"\bMobEffect\b(?!Instance)", H, p))

f = J + "event/ModEffects.java"
holder(f); sub(f, r"public static MobEffect (\w+);", r"public static Holder<MobEffect> \1;", True)

holder(FAB)
sub(FAB, r"public static final MobEffect (\w+)", r"public static final Holder<MobEffect> \1", True)
sub(FAB, "private static MobEffect register(", f"private static {H} register(")
sub(FAB, "return Registry.register(", "return Registry.registerForHolder(")
imp(FAB, "net.minecraft.resources.ResourceLocation")
def modifier(m):
    return (f'addAttributeModifier({m[2]}, ResourceLocation.fromNamespaceAndPath(Roundabout.MOD_ID, "effect.{m[1]}"), '
            f'{m[3]}, AttributeModifier.Operation.{ {"ADDITION": "ADD_VALUE", "MULTIPLY_BASE": "ADD_MULTIPLIED_BASE", "MULTIPLY_TOTAL": "ADD_MULTIPLIED_TOTAL"}[m[4]]}')
entry = load(FAB)
parts = re.split(r'(register\(\s*"\w+")', entry[0])
for i in range(1, len(parts), 2):
    name = re.search(r'"(\w+)"', parts[i])[1]
    parts[i + 1] = re.sub(r'addAttributeModifier\((Attributes\.\w+),\s*"[0-9A-Fa-f-]{36}",\s*([-\d.]+),\s*AttributeModifier\.Operation\.(\w+)',
                          lambda m: modifier({1: name, 2: m[1], 3: m[2], 4: m[3]}), parts[i + 1])
entry[0] = "".join(parts)

types(J + "mixin/gravity/GravityLivingEntityMixin.java",
      "boolean hasEffect(MobEffect mobEffect)", "MobEffectInstance getEffect(MobEffect mobEffect)", "Map<MobEffect, MobEffectInstance> activeEffects")
f = J + "mixin/gravity/GravityLivingEntityMixin.java"
sub(f, "Iterator<MobEffect> $$0", f"Iterator<{H}> $$0"); sub(f, "MobEffect $$1 = $$0.next()", f"{H} $$1 = $$0.next()")

f = J + "mixin/StandUserEntity.java"
types(f, "Map<MobEffect, MobEffectInstance> getActiveEffectsMap", "boolean removeEffect(MobEffect $$0)",
      "MobEffectInstance getEffect(MobEffect $$0)", "Map<MobEffect, MobEffectInstance> activeEffects",
      "boolean hasEffect(MobEffect $$0)", "List<MobEffect> toRemove", "Map.Entry<MobEffect, MobEffectInstance> entry")
sub(f, "Iterator<MobEffect> $$0", f"Iterator<{H}> $$0"); sub(f, "MobEffect $$1 = $$0.next()", f"{H} $$1 = $$0.next()")
sub(f, "MobEffect... exclude", f"{H}... exclude")
sub(f, "MobEffect effect = entry.getKey()", f"{H} effect = entry.getKey()")
sub(f, "for (MobEffect ex : exclude)", f"for ({H} ex : exclude)")
sub(f, "for (MobEffect effect : toRemove)", f"for ({H} effect : toRemove)")
imp(f, "net.hydra.jojomod.event.powers.whitesnake.HallucinationEffect")
sub(f, "public void roundabout$onEffectRemoved(MobEffectInstance $$0, CallbackInfo ci) {\n",
    "public void roundabout$onEffectRemoved(MobEffectInstance $$0, CallbackInfo ci) {\n"
    "        if ($$0.getEffect().equals(ModEffects.HALLUCINATION)) {\n"
    "            HallucinationEffect.syncIndicator((LivingEntity) (Object) this, 0);\n"
    "        }\n")

f = J + "util/MainUtil.java"
types(f, "Map<Item, List<MobEffect>> foodCuresThat", "Map<Item, List<MobEffect>> foodAddsThat",
      "public static MobEffect pearlJamFallback", "isSpecialEffect(MobEffect value)", "hidesPotionEffectSwirl(MobEffect value)")
sub(f, "MOB_EFFECT.getKey(mei.getEffect())", "MOB_EFFECT.getKey(mei.getEffect().value())")

for name in ("EnergizedFoodEffectMixin", "EnergizedFoodLoreTextMixin", "EnergizedWaterMixin"):
    f = J + f"mixin/pearl_jam/{name}.java"; holder(f)
    sub(f, "List<MobEffect> effects", f"List<{H}> effects"); sub(f, "for (MobEffect effect : effects)", f"for ({H} effect : effects)")
    if "effect.getDescriptionId()" in load(f)[0]:
        sub(f, "effect.getDescriptionId()", "effect.value().getDescriptionId()")
        sub(f, "MainUtil.pearlJamFallback.getDescriptionId()", "MainUtil.pearlJamFallback.value().getDescriptionId()")

f = J + "util/config/ConfigManager.java"; holder(f)
sub(f, r"BuiltInRegistries\.MOB_EFFECT\.get\(effectId\)", "BuiltInRegistries.MOB_EFFECT.getHolder(effectId).orElse(null)", True)
sub(f, r"List<MobEffect> (cureEffects|addEffects)", r"List<Holder<MobEffect>> \1", True)

f = J + "stand/powers/PowersDiverDown.java"
types(f, "List<MobEffect> negativeEffects")
sub(f, "MobEffect effect = instance.getEffect();", f"{H} effect = instance.getEffect();")
sub(f, "for (MobEffect effect : negativeEffects)", f"for ({H} effect : negativeEffects)")
sub(f, "effect.getCategory()", "effect.value().getCategory()")
sub(f, "instance.getEffect().value().getCategory()", "instance.getEffect().value().getCategory()") if "instance.getEffect().value().getCategory()" in load(f)[0] else sub(f, "instance.getEffect().getCategory()", "instance.getEffect().value().getCategory()")
sub(f, "effect.getEffect().isInstantenous()", "effect.getEffect().value().isInstantenous()")

f = J + "stand/powers/PowersPearlJam.java"; holder(f)
sub(f, "MobEffect effect = effectList.get(i).getEffect();", f"{H} effect = effectList.get(i).getEffect();")
f = J + "item/NewLocacacaItem.java"
types(f, "List<MobEffect> effects")
sub(f, "effectInstance.getEffect().isBeneficial()", "effectInstance.getEffect().value().isBeneficial()")

f = J + "stand/powers/PowersMetallica.java"; holder(f)
sub(f, "net.minecraft.world.effect.MobEffect bleedEffect = BuiltInRegistries.MOB_EFFECT.get(bleedLoc);",
    f"{H} bleedEffect = BuiltInRegistries.MOB_EFFECT.getHolder(bleedLoc).orElseThrow();")
sub(f, r"self\.removeEffect\(net\.minecraft\.core\.registries\.BuiltInRegistries\.MOB_EFFECT\.get\((.*)\)\);",
    r"self.removeEffect(net.minecraft.core.registries.BuiltInRegistries.MOB_EFFECT.getHolder(\1).orElseThrow());", True)
f = J + "entity/projectile/MetallicaKnifeEntity.java"
sub(f, "MOB_EFFECT.get(bleedLoc)", "MOB_EFFECT.getHolder(bleedLoc).orElseThrow()")

f = J + "entity/projectile/JJFProjectileEntity.java"; holder(f)
sub(f, r"Entity target,\n(\s+)MobEffect effect,", r"Entity target,\n\1Holder<MobEffect> effect,", True)
sub(f, "effect.getEffect().isInstantenous()", "effect.getEffect().value().isInstantenous()")
sub(f, r"effect\.getEffect\(\)\.applyInstantenousEffect\(", "effect.getEffect().value().applyInstantenousEffect(", True)

f = J + "mixin/century_boy/CenturyBoyPotionDuration.java"
types(f, "abstract MobEffect getEffect()", "private MobEffect effect")
f = J + "mixin/tusk/TuskRefreshedMixin.java"; types(f, "private MobEffect effect")
f = J + "access/RoundaboutMobEffectFogFunction.java"; types(f, "MobEffect getMobEffect()")

# vanilla applyEffectTick now returns boolean (false removes the effect)
CIR = "org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable"
f = J + "mixin/century_boy/CenturyBoyPotion.java"; imp(f, CIR)
sub(f, "CallbackInfo ci)", "CallbackInfoReturnable<Boolean> cir)")
sub(f, "ci.cancel();", "cir.setReturnValue(true);")
sub(f, "effect != MobEffects.WITHER || effect != ModEffects.STAND_VIRUS", "effect != MobEffects.WITHER.value() || effect != ModEffects.STAND_VIRUS.value()")
f = J + "mixin/fates/FatesMobEffectMixin.java"; imp(f, CIR)
sub(f, "CallbackInfo ci)", "CallbackInfoReturnable<Boolean> cir)")
sub(f, "(Object) this) == MobEffects.HUNGER", "(Object) this) == MobEffects.HUNGER.value()")

def tick(f):
    sub(f, "boolean isDurationEffectTick(", "boolean shouldApplyEffectTickThisTick(")
    entry = load(f)
    start = entry[0].index("public void applyEffectTick(")
    depth, i = 0, entry[0].index("{", start)
    while True:
        depth += {"{": 1, "}": -1}.get(entry[0][i], 0)
        if depth == 0: break
        i += 1
    body = entry[0][start:i].replace("public void applyEffectTick(", "public boolean applyEffectTick(").replace("return;", "return true;")
    entry[0] = entry[0][:start] + body.rstrip() + "\n        return true;\n    " + entry[0][i:]

tick(J + "event/powers/ReconstructionEffect.java")
f = J + "event/powers/whitesnake/OldEffect.java"; tick(f)
imp(f, "net.minecraft.resources.ResourceLocation", "net.hydra.jojomod.Roundabout")
sub(f, '"71C37CD8-4B9F-41BE-9A0B-C7D4A83CE10F"', 'ResourceLocation.fromNamespaceAndPath(Roundabout.MOD_ID, "effect.old")')
sub(f, "Operation.MULTIPLY_TOTAL", "Operation.ADD_MULTIPLIED_TOTAL")

f = J + "event/powers/whitesnake/HallucinationEffect.java"; tick(f)
imp(f, "net.minecraft.resources.ResourceLocation", "net.hydra.jojomod.Roundabout")
sub(f, 'private static final UUID SLOWNESS_ID = UUID.fromString("BBA1462A-85ED-4AD4-A6A0-08BEEA9C9177");',
    'private static final ResourceLocation SLOWNESS_ID =\n            ResourceLocation.fromNamespaceAndPath(Roundabout.MOD_ID, "effect.hallucination_slowdown");')
sub(f, "public void addAttributeModifiers(LivingEntity living, AttributeMap attributes, int amplifier) {\n        syncIndicator(living, amplifier + 1);\n        if (amplifier < 1 || amplifier >= 2 && !(living instanceof Player)) return;",
    "public void onEffectStarted(LivingEntity living, int amplifier) {\n        syncIndicator(living, amplifier + 1);\n        AttributeMap attributes = living.getAttributes();\n        if (amplifier < 1 || amplifier >= 2 && !(living instanceof Player)) return;")
sub(f, '"Hallucination movement slowdown", ', "")
sub(f, "Operation.MULTIPLY_TOTAL", "Operation.ADD_MULTIPLIED_TOTAL")
sub(f, "public void removeAttributeModifiers(LivingEntity living, AttributeMap attributes, int amplifier) {\n        syncIndicator(living, 0);\n",
    "public void removeAttributeModifiers(AttributeMap attributes) {\n")
sub(f, "living.getEffect(this)", "living.getEffect(ModEffects.HALLUCINATION)")
sub(f, "private static void syncIndicator(", "public static void syncIndicator(")

for f, (text, crlf) in pending.items():
    (root / f).write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
print(f"effects: edited {len(pending)} files")
