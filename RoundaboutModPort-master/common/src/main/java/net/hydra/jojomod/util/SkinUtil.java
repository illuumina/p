package net.hydra.jojomod.util;

import net.minecraft.client.resources.PlayerSkin;
import com.mojang.authlib.GameProfile;
import com.mojang.authlib.minecraft.MinecraftProfileTexture;
import net.hydra.jojomod.client.models.HandRenderer;
import net.hydra.jojomod.client.models.substand.renderers.CloneRenderer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.DefaultPlayerSkin;
import net.minecraft.resources.ResourceLocation;

import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

public class SkinUtil {

    static final Map<UUID, SkinData> skins = new ConcurrentHashMap<>();
    static final Set<UUID> requestedSkins = ConcurrentHashMap.newKeySet();

    public record SkinData(ResourceLocation texture, boolean slim) {
    }

    static public SkinData getSkin(GameProfile profile) {

        if (profile == null) return new SkinData(DefaultPlayerSkin.getDefaultTexture(), false);
        UUID id = profile.getId();
        SkinData current = skins.computeIfAbsent(id, ignored -> new SkinData(
                DefaultPlayerSkin.get(id).texture(), DefaultPlayerSkin.get(id).model() == PlayerSkin.Model.SLIM));
        if (requestedSkins.add(id)) {
            Minecraft.getInstance().getSkinManager().getOrLoad(profile).thenAccept(loaded ->
                    loaded.ifPresent(skin -> skins.put(id, new SkinData(skin.texture(), skin.model() == PlayerSkin.Model.SLIM))));
        }
        return current;
    }

    /** GameProfile#isComplete was removed from authlib. */
    public static boolean isComplete(GameProfile profile) {
        return profile != null && profile.getId() != null && profile.getName() != null && !profile.getName().isBlank();
    }
}
