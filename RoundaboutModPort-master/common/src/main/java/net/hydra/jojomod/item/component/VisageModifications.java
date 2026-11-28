package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;

/** Player-chosen proportions saved on a modification mask. */
public record VisageModifications(int height, int width, int head, int chest) {
    public static final VisageModifications DEFAULT = new VisageModifications(0, 0, 0, 0);

    public static final Codec<VisageModifications> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.INT.optionalFieldOf("height", 0).forGetter(VisageModifications::height),
            Codec.INT.optionalFieldOf("width", 0).forGetter(VisageModifications::width),
            Codec.INT.optionalFieldOf("head", 0).forGetter(VisageModifications::head),
            Codec.INT.optionalFieldOf("chest", 0).forGetter(VisageModifications::chest)
    ).apply(instance, VisageModifications::new));

    public static final StreamCodec<ByteBuf, VisageModifications> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, VisageModifications::height,
            ByteBufCodecs.VAR_INT, VisageModifications::width,
            ByteBufCodecs.VAR_INT, VisageModifications::head,
            ByteBufCodecs.VAR_INT, VisageModifications::chest,
            VisageModifications::new);

    /** The stack's proportions, or all zero if it was never configured. */
    public static VisageModifications of(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.VISAGE_MODIFICATIONS, DEFAULT);
    }
}
