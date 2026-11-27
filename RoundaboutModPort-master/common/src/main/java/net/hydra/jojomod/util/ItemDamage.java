package net.hydra.jojomod.util;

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
