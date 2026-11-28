package net.hydra.jojomod.item.component;

import io.netty.buffer.ByteBuf;
import net.minecraft.core.UUIDUtil;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.item.ItemStack;
import java.util.HashMap;
import java.util.UUID;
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

    public static final DataComponentType<VisageModifications> VISAGE_MODIFICATIONS =
            create("visage_modifications", VisageModifications.CODEC, VisageModifications.STREAM_CODEC);
    private static final StreamCodec<ByteBuf, Map<String, Integer>> CORPSE_STREAM_CODEC =
            ByteBufCodecs.map(HashMap::new, ByteBufCodecs.STRING_UTF8, ByteBufCodecs.VAR_INT);
    /** How many of each corpse a body bag holds, keyed by corpse name. */
    public static final DataComponentType<Map<String, Integer>> BODY_BAG_CORPSES =
            create("body_bag_corpses", Codec.unboundedMap(Codec.STRING, Codec.INT), CORPSE_STREAM_CODEC);
    public static final DataComponentType<Boolean> PEARL_JAM_FOOD =
            create("pearl_jam_food", Codec.BOOL, ByteBufCodecs.BOOL);
    public static final DataComponentType<Integer> AMMO_COUNT =
            create("ammo_count", Codec.INT, ByteBufCodecs.VAR_INT);
    public static final DataComponentType<Boolean> RELOADING =
            create("reloading", Codec.BOOL, ByteBufCodecs.BOOL);
    public static final DataComponentType<Integer> TREE_IMBUED_SHOTS =
            create("tree_imbued_shots", Codec.INT, ByteBufCodecs.VAR_INT);
    public static final DataComponentType<UUID> TREE_IMBUED_OWNER =
            create("tree_imbued_owner", UUIDUtil.CODEC, UUIDUtil.STREAM_CODEC);
    public static final DataComponentType<Boolean> TREE_IMBUED_LOADED =
            create("tree_imbued_loaded", Codec.BOOL, ByteBufCodecs.BOOL);
    /** True while a fancy lighter is shut. */
    public static final DataComponentType<Boolean> LIGHTER_SHUT =
            create("lighter_shut", Codec.BOOL, ByteBufCodecs.BOOL);
    public static final DataComponentType<UUID> LIGHTER_OWNER =
            create("lighter_owner", UUIDUtil.CODEC, UUIDUtil.STREAM_CODEC);
    public static final DataComponentType<CustomData> STRAY_CAT =
            create("stray_cat", CustomData.CODEC, CustomData.STREAM_CODEC);
    public static final DataComponentType<CustomData> MEMORY_PIECE =
            create("memory_piece", CustomData.CODEC, CustomData.STREAM_CODEC);
    public static final DataComponentType<Integer> STORED_EXPERIENCE =
            create("stored_experience", Codec.INT, ByteBufCodecs.VAR_INT);
    public static final DataComponentType<Integer> FLESH_MISSING =
            create("flesh_missing", Codec.INT, ByteBufCodecs.VAR_INT);
    public static final DataComponentType<CustomData> GE_IMBUE =
            create("ge_imbue", CustomData.CODEC, CustomData.STREAM_CODEC);
    public static final DataComponentType<Boolean> JJF_SPIT_AMMO =
            create("jjf_spit_ammo", Codec.BOOL, ByteBufCodecs.BOOL);
    public static final DataComponentType<Integer> ACID_SKIN =
            create("acid_skin", Codec.INT, ByteBufCodecs.VAR_INT);

    private ModDataComponents() {
    }

    /** A mutable copy of a free-form component; write changes back with {@code CustomData.set}. */
    public static CompoundTag copyData(ItemStack stack, DataComponentType<CustomData> type) {
        return stack.getOrDefault(type, CustomData.EMPTY).copyTag();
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
