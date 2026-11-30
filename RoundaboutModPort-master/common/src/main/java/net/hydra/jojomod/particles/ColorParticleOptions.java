package net.hydra.jojomod.particles;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleType;
import com.mojang.serialization.MapCodec;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

public class ColorParticleOptions implements ParticleOptions {
    private final ParticleType<ColorParticleOptions> type;
    private final float r, g, b;

    public ColorParticleOptions(ParticleType<ColorParticleOptions> type, float r, float g, float b) {
        this.type = type;
        this.r = r;
        this.g = g;
        this.b = b;
    }

    public static ColorParticleOptions fromPackedColor(ParticleType<ColorParticleOptions> type, int color) {
        return new ColorParticleOptions(
                type,
                ((color >> 16) & 0xFF) / 255.0F,
                ((color >> 8) & 0xFF) / 255.0F,
                (color & 0xFF) / 255.0F
        );
    }

    public float getR() { return r; }
    public float getG() { return g; }
    public float getB() { return b; }

    public static MapCodec<ColorParticleOptions> codec(ParticleType<ColorParticleOptions> type) {
        return RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.FLOAT.fieldOf("r").forGetter(o -> o.r),
                Codec.FLOAT.fieldOf("g").forGetter(o -> o.g),
                Codec.FLOAT.fieldOf("b").forGetter(o -> o.b)
        ).apply(instance, (r, g, b) -> new ColorParticleOptions(type, r, g, b)));
    }

    public static StreamCodec<RegistryFriendlyByteBuf, ColorParticleOptions> streamCodec(ParticleType<ColorParticleOptions> type) {
        return StreamCodec.composite(
                ByteBufCodecs.FLOAT, o -> o.r,
                ByteBufCodecs.FLOAT, o -> o.g,
                ByteBufCodecs.FLOAT, o -> o.b,
                (r, g, b) -> new ColorParticleOptions(type, r, g, b)
        );
    }

    @Override
    public ParticleType<?> getType() {
        return type;
    }
}
