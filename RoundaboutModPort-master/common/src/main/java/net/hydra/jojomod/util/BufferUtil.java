package net.hydra.jojomod.util;

import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.BufferUploader;
import com.mojang.blaze3d.vertex.MeshData;

/** 1.21 replacement for the old Tesselator#end / BufferUploader.drawWithShader(builder.end()) pair. */
public final class BufferUtil {
    private BufferUtil() {}

    /** Draws the builder with the current shader. Builders that received no vertices draw nothing (buildOrThrow would throw). */
    public static void drawWithShader(BufferBuilder builder) {
        MeshData mesh = builder.build();
        if (mesh != null) {
            BufferUploader.drawWithShader(mesh);
        }
    }
}
