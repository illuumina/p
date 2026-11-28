#!/usr/bin/env python3
"""1.21.1 potion and food API changes.  Usage: 14_potions_food.py <repo-root>

Potions: PotionUtils is gone (potion data is the POTION_CONTENTS component) and Potions.X are Holder<Potion>.
         Adds util/PotionUtil with the old helpers on top of PotionContents.
Food:    Item#isEdible / Item#getFoodProperties are gone (food is the FOOD component), FoodProperties is a record,
         isMeat is gone, Builder#saturationMod/alwaysEat were renamed.  Adds util/FoodUtil.
Safe to re-run.
"""
import os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
MAIN = os.path.join(ROOT, "common/src/main")
J = os.path.join(MAIN, "java/net/hydra/jojomod")
changed = set()

POTION_UTIL = '''package net.hydra.jojomod.util;

import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;

import java.util.ArrayList;
import java.util.List;

/** 1.21.1 replacement for the removed vanilla potion helper class, built on the POTION_CONTENTS data component. */
public final class PotionUtil {
    private PotionUtil() {}

    public static PotionContents getContents(ItemStack stack) {
        return stack.getOrDefault(DataComponents.POTION_CONTENTS, PotionContents.EMPTY);
    }

    /** The stack's potion. 1.21 has no Potions.EMPTY, so a stack without one reads as water (no effects). Use isPotion to test for a specific potion. */
    public static Holder<Potion> getPotion(ItemStack stack) {
        return getContents(stack).potion().orElse(Potions.WATER);
    }

    /** Holders are compared by registry key, so this is safe for holders from different sources. A stack with no potion matches nothing. */
    public static boolean isPotion(ItemStack stack, Holder<Potion> potion) {
        return getContents(stack).potion().map(held -> held.unwrapKey().equals(potion.unwrapKey())).orElse(false);
    }

    /** Sets the stack's potion (keeping nothing else) and returns the same stack. */
    public static ItemStack setPotion(ItemStack stack, Holder<Potion> potion) {
        stack.set(DataComponents.POTION_CONTENTS, new PotionContents(potion));
        return stack;
    }

    /** Effects of the potion plus any custom effects. */
    public static List<MobEffectInstance> getMobEffects(ItemStack stack) {
        List<MobEffectInstance> list = new ArrayList<>();
        for (MobEffectInstance effect : getContents(stack).getAllEffects()) {
            list.add(effect);
        }
        return list;
    }

    /** Only the custom effects stored on the stack. */
    public static List<MobEffectInstance> getCustomEffects(ItemStack stack) {
        return getContents(stack).customEffects();
    }

    public static int getColor(ItemStack stack) {
        return getContents(stack).getColor();
    }
}
'''

FOOD_UTIL = '''package net.hydra.jojomod.util;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

import javax.annotation.Nullable;

/** 1.21.1 replacements for Item#isEdible and Item#getFoodProperties, built on the FOOD data component. */
public final class FoodUtil {
    private FoodUtil() {}

    public static boolean isEdible(Item item) {
        return item.components().has(DataComponents.FOOD);
    }

    public static boolean isEdible(ItemStack stack) {
        return stack.has(DataComponents.FOOD);
    }

    @Nullable
    public static FoodProperties getFoodProperties(Item item) {
        return item.components().get(DataComponents.FOOD);
    }

    @Nullable
    public static FoodProperties getFoodProperties(ItemStack stack) {
        return stack.get(DataComponents.FOOD);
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

# --- helper classes ---------------------------------------------------------------------------------------------
write("util/PotionUtil.java", POTION_UTIL)
write("util/FoodUtil.java", FOOD_UTIL)

# --- targeted edits (before the generic passes, which would otherwise rewrite these lines) -------------------------
if os.path.exists(path("item/ModFoodComponents.java")):
    s = read("item/ModFoodComponents.java")
    s = s.replace(".saturationMod(", ".saturationModifier(")
    s = s.replace(".alwaysEat()", ".alwaysEdible()")
    s = re.sub(r"\.meat\(\)", "", s)                      # no meat flag in 1.21.1; see tags/item/meat.json
    s = s.replace("MobEffects.HUNGER,400),3)", "MobEffects.HUNGER,400),1.0f)")  # probability 3 == always
    write("item/ModFoodComponents.java", s)

# Terrier food: isMeat() is gone, wolf food is the minecraft:meat item tag (flesh block added in the tag file below)
s = read("entity/mobs/TerrierEntity.java")
s = s.replace(
    "return item.isEdible() && (Objects.requireNonNull(item.getFoodProperties()).isMeat() || stack.is(ModItems.COFFEE_GUM));",
    "return FoodUtil.isEdible(item) && (stack.is(ItemTags.MEAT) || stack.is(ModItems.COFFEE_GUM));")
s = add_import(s, "net.minecraft.tags.ItemTags")
s = add_import(s, "net.hydra.jojomod.util.FoodUtil")
write("entity/mobs/TerrierEntity.java", s)

# Hex: Item#isEdible no longer exists to shadow
s = read("mixin/effects/hex/HexItem.java")
s = s.replace("if (this.isEdible()) {", "if (FoodUtil.isEdible((Item) (Object) this)) {")
s = re.sub(r"\n    /\*\*Shadows, ignore.*?\n}\s*$", "\n}\n", s, flags=re.S)
s = s.replace("import org.spongepowered.asm.mixin.Shadow;\n", "")
s = add_import(s, "net.hydra.jojomod.util.FoodUtil")
write("mixin/effects/hex/HexItem.java", s)

# BowlFoodItem is gone (stews are plain items with the food component), so FoodUtil already covers them
p = "stand/powers/PowersKingCrimson.java"
s = read(p)
s = s.replace("FoodUtil.getFoodProperties(item) != null || item instanceof BowlFoodItem || item instanceof PotionItem",
              "FoodUtil.getFoodProperties(item) != null || item instanceof PotionItem")
write(p, s)

# Animal#isFood(ItemStack) is abstract now.  Both mobs used the old default (false) and feed through their own code.
for p, cls in (("entity/mobs/FalconEntity.java", "FalconEntity"), ("entity/mobs/Snake.java", "Snake")):
    s = read(p)
    if "boolean isFood(" not in s:
        i = s.rstrip().rfind("}")
        s = s[:i] + "\n    @Override\n    public boolean isFood(ItemStack stack) {\n        return false;\n    }\n" + s[i:]
        s = add_import(s, "net.minecraft.world.item.ItemStack")
        write(p, s)

# Water bottle projectile: potion is a component; the area cloud takes PotionContents
p = "entity/projectile/ThrownWaterBottleEntity.java"
s = read(p)
s = s.replace("Potion $$2 = PotionUtils.getPotion($$1);", "Holder<Potion> $$2 = PotionUtil.getPotion($$1);")
s = s.replace("$$2.hasInstantEffects()", "$$2.value().hasInstantEffects()")
s = re.sub(r"private void makeAreaOfEffectCloud\(ItemStack \$\$0, Potion \$\$1\) \{", "private void makeAreaOfEffectCloud(ItemStack $$0) {", s)
s = s.replace("        $$2.setPotion($$1);\n", "        $$2.setPotionContents(PotionUtil.getContents($$0));\n")
s = re.sub(r"\n        for \(MobEffectInstance \$\$4 : PotionUtils\.getCustomEffects\(\$\$0\)\) \{.*?\n        \}\n\n"
           r"        CompoundTag \$\$5 = \$\$0\.getTag\(\);.*?\n        \}\n", "", s, flags=re.S)
s = add_import(s, "net.minecraft.core.Holder")
write(p, s)

# Flesh block carries the flesh-chunk food, which used to be flagged as meat
tag = os.path.join(MAIN, "resources/data/minecraft/tags/item/meat.json")
if not os.path.exists(tag):
    with open(tag, "w", encoding="utf-8", newline="") as f:
        f.write('{\n  "values": [\n    "roundabout:flesh_block"\n  ]\n}\n')
    changed.add("(resources) tags/item/meat.json")

# --- generic passes ---------------------------------------------------------------------------------------------
CHAIN = r"((?:[\w$]+(?:\(\))?\.)*[\w$]+(?:\(\))?)"
for p in files():
    if p in ("util/PotionUtil.java", "util/FoodUtil.java"):
        continue
    s = read(p)
    o = s

    if "PotionUtils" in s:
        s = re.sub(r"PotionUtils\.getPotion\((\w+)\)\s*==\s*(Potions\.\w+)", r"PotionUtil.isPotion(\1, \2)", s)
        s = s.replace("PotionUtils.", "PotionUtil.")
        if "PotionUtil." in s:
            s = s.replace("import net.minecraft.world.item.alchemy.PotionUtils;", "import net.hydra.jojomod.util.PotionUtil;")
        else:
            s = s.replace("import net.minecraft.world.item.alchemy.PotionUtils;\n", "")

    if re.search(r"\bPotion \$\$\d+ = Potions\.", s):
        s = re.sub(r"\bPotion (\$\$\d+) = Potions\.", r"Holder<Potion> \1 = Potions.", s)
        s = add_import(s, "net.minecraft.core.Holder")

    if re.search(r"\.(isEdible|getFoodProperties)\(\)", s):
        s = re.sub(CHAIN + r"\.isEdible\(\)", r"FoodUtil.isEdible(\1)", s)
        s = re.sub(CHAIN + r"\.getFoodProperties\(\)", r"FoodUtil.getFoodProperties(\1)", s)
        s = s.replace(".getNutrition()", ".nutrition()").replace(".getSaturationModifier()", ".saturation()")
        s = add_import(s, "net.hydra.jojomod.util.FoodUtil")

    write(p, s) if s != o else None

# --- report anything the patterns missed ----------------------------------------------------------------------
for p in files():
    s = read(p)
    for m in re.finditer(r".*(PotionUtils|\.isEdible\(\)|\.getFoodProperties\(\)|\.isMeat\(\)).*", s):
        print(f"  left over: {p}: {m.group(0).strip()[:120]}")

print(f"14_potions_food: {len(changed)} files changed")
