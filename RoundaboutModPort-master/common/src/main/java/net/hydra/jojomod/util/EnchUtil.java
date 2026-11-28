package net.hydra.jojomod.util;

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
