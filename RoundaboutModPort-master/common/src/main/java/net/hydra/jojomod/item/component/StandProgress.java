package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import io.netty.buffer.ByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

/** Leveling progress saved on a Stand disc. {@code level} is stored as the player's level minus one. */
public record StandProgress(byte level, int experience, boolean bonusSkin) {
    public static final StandProgress DEFAULT = new StandProgress((byte) 0, 0, false);

    public static final Codec<StandProgress> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.BYTE.optionalFieldOf("level", (byte) 0).forGetter(StandProgress::level),
            Codec.INT.optionalFieldOf("experience", 0).forGetter(StandProgress::experience),
            Codec.BOOL.optionalFieldOf("bonus_skin", false).forGetter(StandProgress::bonusSkin)
    ).apply(instance, StandProgress::new));

    public static final StreamCodec<ByteBuf, StandProgress> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.BYTE, StandProgress::level,
            ByteBufCodecs.VAR_INT, StandProgress::experience,
            ByteBufCodecs.BOOL, StandProgress::bonusSkin,
            StandProgress::new);

    public StandProgress withLevel(byte newLevel) {
        return new StandProgress(newLevel, experience, bonusSkin);
    }
}
