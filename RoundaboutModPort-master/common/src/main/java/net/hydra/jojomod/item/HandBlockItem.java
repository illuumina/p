package net.hydra.jojomod.item;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.component.ResolvableProfile;
import com.mojang.authlib.GameProfile;

import net.hydra.jojomod.block.handBlock.HandBlockEntity;
import net.minecraft.Util;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.network.chat.Component;

import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;

import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;

import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SkullBlockEntity;
import net.minecraft.world.level.block.state.BlockState;


import javax.annotation.Nullable;
import java.util.Optional;
import java.util.UUID;

public class HandBlockItem extends BlockItem {
    public HandBlockItem(Block $$1, Properties $$2) {
        super($$1, $$2);
    }

    @Override
    protected boolean updateCustomBlockEntityTag(BlockPos pos, Level level,
                                                 @Nullable Player player, ItemStack stack, BlockState state) {

        BlockEntity be = level.getBlockEntity(pos);

        if (be instanceof HandBlockEntity hand) {
            hand.setStoredStack(stack);
        }

        return super.updateCustomBlockEntityTag(pos, level, player, stack, state);
    }

    public Component getName(ItemStack p_42977_) {
        ResolvableProfile owner = p_42977_.get(DataComponents.PROFILE);
        if (p_42977_.is(ModItems.HAND) && owner != null && owner.name().isPresent()) {
            return Component.translatable(this.getDescriptionId() + ".named", owner.name().get());
        }

        return super.getName(p_42977_);
    }



}
