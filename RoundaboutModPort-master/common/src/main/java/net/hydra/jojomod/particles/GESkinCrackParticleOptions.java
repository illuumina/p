package net.hydra.jojomod.particles;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import net.hydra.jojomod.event.ModParticles;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;

public record GESkinCrackParticleOptions(byte skin) implements ParticleOptions {
    public static final MapCodec<GESkinCrackParticleOptions> CODEC = Codec.BYTE.fieldOf("skin").xmap(
            GESkinCrackParticleOptions::new,
            GESkinCrackParticleOptions::skin
    );

    public static final StreamCodec<RegistryFriendlyByteBuf, GESkinCrackParticleOptions> STREAM_CODEC =
            ByteBufCodecs.BYTE.map(GESkinCrackParticleOptions::new, GESkinCrackParticleOptions::skin).cast();

    @Override
    public ParticleType<?> getType() {
        return ModParticles.GE_SKIN_CRACK;
    }
}
