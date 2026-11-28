package net.hydra.jojomod.util;

import com.mojang.authlib.GameProfile;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.DefaultPlayerSkin;
import net.minecraft.client.resources.PlayerSkin;
import net.minecraft.resources.ResourceLocation;
import org.jetbrains.annotations.Nullable;

import java.util.UUID;

/**
 * Single place that talks to the 1.21.1 skin API. The 1.20.1 calls this replaces
 * (SkinManager#getInsecureSkinInformation / #registerTexture / #registerSkins,
 * DefaultPlayerSkin#getDefaultSkin(UUID) / #getSkinModelName, GameProfile#isComplete)
 * no longer exist; SkinManager now returns a {@link PlayerSkin} and does its own async loading and caching,
 * handing back the default skin until the real one has arrived.
 */
public class SkinUtil {

    public record SkinData(ResourceLocation texture, boolean slim) {
    }

    /** GameProfile#isComplete was removed with the authlib 6 record rewrite. */
    public static boolean isComplete(@Nullable GameProfile profile) {
        return profile != null && profile.getId() != null
                && profile.getName() != null && !profile.getName().isEmpty();
    }

    public static boolean isSlim(PlayerSkin skin) {
        return skin.model() == PlayerSkin.Model.SLIM;
    }

    public static ResourceLocation getDefaultTexture() {
        return DefaultPlayerSkin.getDefaultTexture();
    }

    public static PlayerSkin getDefaultSkin(@Nullable UUID id) {
        return DefaultPlayerSkin.get(id == null ? net.minecraft.Util.NIL_UUID : id);
    }

    public static ResourceLocation getDefaultTexture(@Nullable UUID id) {
        return getDefaultSkin(id).texture();
    }

    public static boolean isDefaultSlim(@Nullable UUID id) {
        return isSlim(getDefaultSkin(id));
    }

    /** Full skin (texture, cape, elytra, model) for a profile; the default skin if the profile is unusable. */
    public static PlayerSkin getPlayerSkin(@Nullable GameProfile profile) {
        if (!isComplete(profile)) return getDefaultSkin(profile == null ? null : profile.getId());
        return Minecraft.getInstance().getSkinManager().getInsecureSkin(profile);
    }

    static public SkinData getSkin(@Nullable GameProfile profile) {
        if (profile == null) return new SkinData(getDefaultTexture(), false);
        PlayerSkin skin = getPlayerSkin(profile);
        return new SkinData(skin.texture(), isSlim(skin));
    }
}
