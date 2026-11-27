package net.hydra.jojomod.item.component;

import com.mojang.serialization.Codec;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.component.CustomData;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.BiConsumer;

/** The mod's item data components. Each loader registers them through {@link #register}. */
public final class ModDataComponents {
    private static final Map<String, DataComponentType<?>> ALL = new LinkedHashMap<>();

    public static final DataComponentType<StandProgress> STAND_PROGRESS =
            create("stand_progress", StandProgress.CODEC, StandProgress.STREAM_CODEC);
    /** Free-form data each StandPowers class writes (skin, pose and per-Stand state). */
    public static final DataComponentType<CustomData> STAND_STATE =
            create("stand_state", CustomData.CODEC, CustomData.STREAM_CODEC);
    /** Anubis skin carried by the Anubis sword, or by the disc cleansed from it. */
    public static final DataComponentType<Byte> ANUBIS_SKIN =
            create("anubis_skin", Codec.BYTE, ByteBufCodecs.BYTE);
    /** Marks a disc that cannot be removed; see {@link #TRAITOR_DISC}. */
    public static final DataComponentType<Byte> SPECIAL_DISC =
            create("special_disc", Codec.BYTE, ByteBufCodecs.BYTE);
    public static final byte TRAITOR_DISC = 1;
    /** The Stand disc a stand arrow has rolled. */
    public static final DataComponentType<Holder<Item>> ROLLED_STAND_DISC =
            create("rolled_stand_disc", BuiltInRegistries.ITEM.holderByNameCodec(),
                    ByteBufCodecs.holderRegistry(Registries.ITEM));
    public static final DataComponentType<DiscOwner> DISC_OWNER =
            create("disc_owner", DiscOwner.CODEC, DiscOwner.STREAM_CODEC);
    public static final DataComponentType<Byte> MEMORY_PERSONALITY =
            create("memory_personality", Codec.BYTE, ByteBufCodecs.BYTE);
    public static final DataComponentType<TameOwner> TAME_OWNER =
            create("tame_owner", TameOwner.CODEC, TameOwner.STREAM_CODEC);
    /** Snapshot read from a memory disc; keys are the READING_ constants in DiscItemData. */
    public static final DataComponentType<CustomData> MEMORY_READING =
            create("memory_reading", CustomData.CODEC, CustomData.STREAM_CODEC);

    private ModDataComponents() {
    }

    private static <T> DataComponentType<T> create(String name, Codec<T> codec,
                                                   StreamCodec<? super RegistryFriendlyByteBuf, T> streamCodec) {
        DataComponentType<T> type = DataComponentType.<T>builder()
                .persistent(codec).networkSynchronized(streamCodec).build();
        ALL.put(name, type);
        return type;
    }

    public static void register(BiConsumer<String, DataComponentType<?>> registrar) {
        ALL.forEach(registrar);
    }
}
