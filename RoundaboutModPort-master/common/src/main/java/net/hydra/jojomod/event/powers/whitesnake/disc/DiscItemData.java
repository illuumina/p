package net.hydra.jojomod.event.powers.whitesnake.disc;

import net.hydra.jojomod.item.component.ModDataComponents;
import net.hydra.jojomod.item.component.DiscOwner;
import net.hydra.jojomod.item.component.TameOwner;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.core.HolderLookup;
import net.hydra.jojomod.access.DiscBearer;
import net.hydra.jojomod.event.ModEffects;
import net.hydra.jojomod.item.MemoryDiscItem;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

import java.util.Optional;

public final class DiscItemData {
    public static final String READING_KIND = "Kind";
    public static final String READING_ENTITY_TYPE = "EntityType";
    public static final String READING_INVENTORY = "Inventory";
    public static final String READING_SLOT = "MemorySlot";
    public static final String READING_SPAWN_POS = "SpawnPos";
    public static final String READING_SPAWN_DIMENSION = "SpawnDimension";
    public static final String READING_JOB_POS = "JobPos";
    public static final String READING_JOB_DIMENSION = "JobDimension";
    public static final byte READING_NONE = 0;
    public static final byte READING_PLAYER = 1;
    public static final byte READING_VILLAGER = 2;

    private DiscItemData() {
    }

    public static String ownerName(LivingEntity owner) {
        return owner instanceof Player ? owner.getName().getString() : owner.getType().getDescription().getString();
    }

    /** A copy of the data the disc's StandPowers saved; empty if there is none. */
    public static CompoundTag standState(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.STAND_STATE, CustomData.EMPTY).copyTag();
    }

    public static void setOwner(ItemStack stack, LivingEntity owner) {
        stack.set(ModDataComponents.DISC_OWNER, new DiscOwner(owner.getUUID().toString(), ownerName(owner),
                BuiltInRegistries.ENTITY_TYPE.getKey(owner.getType()).toString()));
    }

    public static void setOwner(ItemStack stack, String id, String name) {
        stack.set(ModDataComponents.DISC_OWNER,
                new DiscOwner(id == null ? "" : id, name == null ? "" : name, getOwnerType(stack)));
    }

    public static void setOwnerIfMissing(ItemStack stack, LivingEntity owner) {
        if (!hasOwner(stack)) {
            setOwner(stack, owner);
        }
    }

    private static DiscOwner owner(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.DISC_OWNER, DiscOwner.EMPTY);
    }

    public static boolean hasOwner(ItemStack stack) {
        return !owner(stack).name().isEmpty();
    }

    public static String getOwnerId(ItemStack stack) {
        return owner(stack).id();
    }

    public static String getOwnerName(ItemStack stack) {
        return owner(stack).name();
    }

    public static String getOwnerType(ItemStack stack) {
        return owner(stack).type();
    }

    public static byte getPersonality(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.MEMORY_PERSONALITY, MemoryPersonality.PASSIVE);
    }

    public static void setPersonality(ItemStack stack, byte personality) {
        stack.set(ModDataComponents.MEMORY_PERSONALITY, personality);
    }

    public static String getTameOwnerId(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.TAME_OWNER, TameOwner.EMPTY).id();
    }

    public static String getTameOwnerName(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.TAME_OWNER, TameOwner.EMPTY).name();
    }

    public static void setTameOwner(ItemStack stack, String id, String name) {
        stack.set(ModDataComponents.TAME_OWNER,
                new TameOwner(id == null ? "" : id, name == null ? "" : name));
    }

    public static void copyTameOwner(ItemStack stack, LivingEntity source) {
        DiscBearer bearer = (DiscBearer) source;
        String id = bearer.roundabout$getMemoryTameOwnerId();
        String name = bearer.roundabout$getMemoryTameOwnerName();
        if ((id == null || id.isEmpty()) && source instanceof TamableAnimal tamable
                && tamable.isTame() && tamable.getOwnerUUID() != null) {
            id = tamable.getOwnerUUID().toString();
            LivingEntity owner = tamable.getOwner();
            name = owner == null ? "" : owner.getName().getString();
            if (name.isEmpty() && source.level() instanceof ServerLevel server) {
                name = server.getServer().getProfileCache().get(tamable.getOwnerUUID())
                        .map(profile -> profile.getName()).orElse(id);
            }
        }
        if ((id == null || id.isEmpty()) && source instanceof AbstractHorse horse
                && horse.isTamed() && horse.getOwnerUUID() != null) {
            id = horse.getOwnerUUID().toString();
            if (source.level() instanceof ServerLevel server) {
                name = server.getServer().getProfileCache().get(horse.getOwnerUUID())
                        .map(profile -> profile.getName()).orElse(id);
            }
        }
        setTameOwner(stack, id, name);
    }

    public static CompoundTag getMemoryReading(ItemStack stack) {
        return stack.getOrDefault(ModDataComponents.MEMORY_READING, CustomData.EMPTY).copyTag();
    }

    public static void setMemoryReading(ItemStack stack, CompoundTag reading) {
        if (reading == null || reading.isEmpty()) stack.remove(ModDataComponents.MEMORY_READING);
        else stack.set(ModDataComponents.MEMORY_READING, CustomData.of(reading));
    }

    public static void captureMemoryReading(ItemStack stack, LivingEntity source) {
        CompoundTag reading = new CompoundTag();
        reading.putString(READING_ENTITY_TYPE,
                BuiltInRegistries.ENTITY_TYPE.getKey(source.getType()).toString());
        if (source instanceof ServerPlayer player) {
            reading.putByte(READING_KIND, READING_PLAYER);
            reading.put(READING_INVENTORY, captureInventory(player.getInventory(), player.registryAccess()));
            BlockPos spawn = player.getRespawnPosition();
            ResourceKey<Level> dimension = player.getRespawnDimension();
            if (spawn == null) {
                MinecraftServer server = player.getServer();
                ServerLevel overworld = server == null ? null : server.getLevel(Level.OVERWORLD);
                if (overworld != null) spawn = overworld.getSharedSpawnPos();
                dimension = Level.OVERWORLD;
            }
            if (spawn != null) {
                reading.putLong(READING_SPAWN_POS, spawn.asLong());
                reading.putString(READING_SPAWN_DIMENSION, dimension.location().toString());
            }
        } else if (source instanceof Villager villager) {
            reading.putByte(READING_KIND, READING_VILLAGER);
            Optional<GlobalPos> jobSite = villager.getBrain().getMemory(MemoryModuleType.JOB_SITE);
            if (jobSite.isPresent()) {
                reading.putLong(READING_JOB_POS, jobSite.get().pos().asLong());
                reading.putString(READING_JOB_DIMENSION,
                        jobSite.get().dimension().location().toString());
            }
        }
        setMemoryReading(stack, reading);
    }

    public static String getMemoryEntityType(ItemStack stack) {
        CompoundTag reading = getMemoryReading(stack);
        String type = reading.getString(READING_ENTITY_TYPE);
        return type.isEmpty() ? getOwnerType(stack) : type;
    }

    public static boolean isCreeperMemory(ItemStack stack) {
        return stack.getItem() instanceof MemoryDiscItem
                && "minecraft:creeper".equals(getMemoryEntityType(stack));
    }

    public static boolean isSlimeMemory(ItemStack stack) {
        return stack.getItem() instanceof MemoryDiscItem
                && "minecraft:slime".equals(getMemoryEntityType(stack));
    }

    public static boolean isWolfMemory(ItemStack stack) {
        return stack.getItem() instanceof MemoryDiscItem
                && "minecraft:wolf".equals(getMemoryEntityType(stack));
    }

    private static ListTag captureInventory(Inventory inventory, HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (int slot = 0; slot < inventory.items.size(); slot++) {
            addSnapshotStack(list, slot, inventory.items.get(slot), registries);
        }
        for (int slot = 0; slot < inventory.armor.size(); slot++) {
            addSnapshotStack(list, 36 + slot, inventory.armor.get(slot), registries);
        }
        for (int slot = 0; slot < inventory.offhand.size(); slot++) {
            addSnapshotStack(list, 40 + slot, inventory.offhand.get(slot), registries);
        }
        return list;
    }

    private static void addSnapshotStack(ListTag list, int slot, ItemStack source,
                                         HolderLookup.Provider registries) {
        if (source.isEmpty()) return;
        ItemStack copy = source.copy();
        copy.remove(ModDataComponents.MEMORY_READING);
        CompoundTag saved = (CompoundTag) copy.save(registries);
        saved.putInt(READING_SLOT, slot);
        list.add(saved);
    }

    private static boolean hasDiscData(ItemStack stack) {
        return stack.has(ModDataComponents.DISC_OWNER) || stack.has(ModDataComponents.MEMORY_PERSONALITY)
                || stack.has(ModDataComponents.TAME_OWNER) || stack.has(ModDataComponents.MEMORY_READING);
    }

    public static void addOwnerTooltip(ItemStack stack, java.util.List<Component> lines, boolean showPersonality) {
        if (hasOwner(stack)) {
            lines.add(Component.literal("Owner: " + getOwnerName(stack)).withStyle(ChatFormatting.GRAY));
        }
        if (showPersonality && hasDiscData(stack)) {
            lines.add(Component.literal("Memory: " + MemoryPersonality.name(getPersonality(stack)))
                    .withStyle(ChatFormatting.DARK_PURPLE));
            String tameOwner = getTameOwnerName(stack);
            if (!tameOwner.isEmpty()) {
                lines.add(Component.literal("Tamed by: " + tameOwner)
                        .withStyle(ChatFormatting.GRAY));
            }
        }
    }

    public static boolean hasPlayerControl(LivingEntity entity) {
        return !isLobotomized(entity);
    }

    public static boolean canUseAbilities(LivingEntity entity) {
        if (entity instanceof Player && entity.hasEffect(ModEffects.SLEEPING)) return false;
        DiscBearer bearer = (DiscBearer) entity;
        if (!bearer.roundabout$hasMemoryDisc()) return WhitesnakeDiscUtil.hasUsableStandDisc(entity);
        return true;
    }

    public static boolean isLobotomized(LivingEntity entity) {
        return (!((DiscBearer) entity).roundabout$hasMemoryDisc()
                && !WhitesnakeDiscUtil.hasUsableStandDisc(entity))
                || (entity instanceof Player && entity.hasEffect(ModEffects.SLEEPING))
                || (entity instanceof Mob mob && DreamingMemoryController.isDreamingWithoutMemory(mob));
    }

    public static boolean isMemoryDevelopmentLimited(LivingEntity entity) {
        return entity instanceof Player && !((DiscBearer) entity).roundabout$hasMemoryDisc()
                && WhitesnakeDiscUtil.hasUsableStandDisc(entity);
    }

    public static boolean isBlankMemoryMob(LivingEntity entity) {
        return entity instanceof Mob && !((DiscBearer) entity).roundabout$hasMemoryDisc()
                && WhitesnakeDiscUtil.hasUsableStandDisc(entity);
    }

    public static boolean canSelfImplantHeldMemory(Player player) {
        DiscBearer bearer = (DiscBearer) player;
        if (bearer.roundabout$ownsMemoryDisc()) return false;
        ItemStack mainHand = player.getMainHandItem();
        ItemStack offhand = player.getOffhandItem();
        return isPlayerMemory(mainHand) || isPlayerMemory(offhand);
    }

    private static boolean isPlayerMemory(ItemStack stack) {
        return stack.getItem() instanceof MemoryDiscItem
                && getPersonality(stack) == MemoryPersonality.PLAYER;
    }
}
