package net.zetalasis.networking.packet.impl;

import net.hydra.jojomod.Roundabout;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** The two custom payload types the mod sends. Loaders must register both (play phase) and route received ones to
 *  ModNetworking.handleC2S / handleS2C. The ids match the old per-class names (messagec2s / messages2c). */
public final class RoundaboutPayloads {
    private RoundaboutPayloads() {}

    public record C2S(Object[] args) implements CustomPacketPayload {
        public static final Type<C2S> TYPE = new Type<>(Roundabout.location("messagec2s"));
        public static final StreamCodec<RegistryFriendlyByteBuf, C2S> CODEC = StreamCodec.of(
                (FriendlyByteBuf buf, C2S payload) -> ModNetworking.writeVArgs(buf, payload.args),
                (FriendlyByteBuf buf) -> new C2S(ModNetworking.decodeBufferToVArgs(buf)));

        @Override
        public Type<C2S> type() {
            return TYPE;
        }
    }

    public record S2C(Object[] args) implements CustomPacketPayload {
        public static final Type<S2C> TYPE = new Type<>(Roundabout.location("messages2c"));
        public static final StreamCodec<RegistryFriendlyByteBuf, S2C> CODEC = StreamCodec.of(
                (FriendlyByteBuf buf, S2C payload) -> ModNetworking.writeVArgs(buf, payload.args),
                (FriendlyByteBuf buf) -> new S2C(ModNetworking.decodeBufferToVArgs(buf)));

        @Override
        public Type<S2C> type() {
            return TYPE;
        }
    }
}
