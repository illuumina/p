package net.hydra.jojomod.util;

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

    /** The stack's potion, or Potions.EMPTY if it has none. */
    public static Holder<Potion> getPotion(ItemStack stack) {
        return getContents(stack).potion().orElse(Potions.EMPTY);
    }

    /** Holders are compared by registry key, so this is safe for holders from different sources. */
    public static boolean isPotion(ItemStack stack, Holder<Potion> potion) {
        return getPotion(stack).unwrapKey().equals(potion.unwrapKey());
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
