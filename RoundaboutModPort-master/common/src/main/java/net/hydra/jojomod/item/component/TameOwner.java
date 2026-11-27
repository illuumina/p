package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** Who had tamed the mob a memory disc was taken from. */
public record TameOwner(String id, String name) {
    public static final TameOwner EMPTY = new TameOwner("", "");

    public static final Codec<TameOwner> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.optionalFieldOf("id", "").forGetter(TameOwner::id),
            Codec.STRING.optionalFieldOf("name", "").forGetter(TameOwner::name)
    ).apply(instance, TameOwner::new));

    public static final StreamCodec<ByteBuf, TameOwner> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.STRING_UTF8, TameOwner::id,
            ByteBufCodecs.STRING_UTF8, TameOwner::name,
            TameOwner::new);
}
