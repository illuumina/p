package net.hydra.jojomod.util;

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
        net.minecraft.client.resources.PlayerSkin skin = Minecraft.getInstance().getSkinManager().getInsecureSkin(profile);
        return new SkinData(skin.texture(), skin.model() == net.minecraft.client.resources.PlayerSkin.Model.SLIM);
    }

}
