package net.hydra.jojomod.util;

/** Packed-ARGB helpers. 1.21 replaced the (r, g, b, a) float parameters of Model#renderToBuffer and
 *  ModelPart#render with a single ARGB int; this keeps the old float-based call sites readable. */
public final class ColorUtil {
    private ColorUtil() {}

    /** @param r,g,b,a each 0..1 (clamped) */
    public static int argb(float r, float g, float b, float a) {
        return (to8(a) << 24) | (to8(r) << 16) | (to8(g) << 8) | to8(b);
    }

    public static float red(int argb)   { return (argb >> 16 & 255) / 255.0F; }
    public static float green(int argb) { return (argb >> 8 & 255) / 255.0F; }
    public static float blue(int argb)  { return (argb & 255) / 255.0F; }
    public static float alpha(int argb) { return (argb >>> 24) / 255.0F; }

    private static int to8(float v) {
        int i = (int) (v * 255.0F + 0.5F);
        return i < 0 ? 0 : Math.min(i, 255);
    }

    /** DyeColor#getTextureDiffuseColors (float[3]) was removed; this rebuilds it from the ARGB int. */
    public static float[] dyeColors(net.minecraft.world.item.DyeColor color) {
        int c = color.getTextureDiffuseColor();
        return new float[]{red(c), green(c), blue(c)};
    }
}
