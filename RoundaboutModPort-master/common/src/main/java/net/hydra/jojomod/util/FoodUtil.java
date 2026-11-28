package net.hydra.jojomod.util;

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
