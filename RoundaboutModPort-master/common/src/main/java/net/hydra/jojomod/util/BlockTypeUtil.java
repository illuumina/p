package net.hydra.jojomod.util;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HoneyBlock;
import net.minecraft.world.level.block.IceBlock;
import net.minecraft.world.level.block.SlimeBlock;
import net.minecraft.world.level.block.TransparentBlock;

/** Replacements for block classes that no longer exist in 1.21.1. */
public final class BlockTypeUtil {
    private BlockTypeUtil() {}

    /** Old AbstractGlassBlock / GlassBlock check. TransparentBlock also covers ice, slime and honey, so those are excluded. */
    public static boolean isGlass(Block block) {
        return block instanceof TransparentBlock && !(block instanceof IceBlock) && !(block instanceof SlimeBlock)
                && !(block instanceof HoneyBlock);
    }

    /** Old StemGrownBlock check (pumpkin and melon). */
    public static boolean isGourd(Block block) {
        return block == Blocks.PUMPKIN || block == Blocks.MELON;
    }
}
