package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** Who a disc was taken from. {@code type} is the entity type id, or empty if unknown. */
public record DiscOwner(String id, String name, String type) {
    public static final DiscOwner EMPTY = new DiscOwner("", "", "");

    public static final Codec<DiscOwner> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.optionalFieldOf("id", "").forGetter(DiscOwner::id),
            Codec.STRING.optionalFieldOf("name", "").forGetter(DiscOwner::name),
            Codec.STRING.optionalFieldOf("type", "").forGetter(DiscOwner::type)
    ).apply(instance, DiscOwner::new));

    public static final StreamCodec<ByteBuf, DiscOwner> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.STRING_UTF8, DiscOwner::id,
            ByteBufCodecs.STRING_UTF8, DiscOwner::name,
            ByteBufCodecs.STRING_UTF8, DiscOwner::type,
            DiscOwner::new);
}
