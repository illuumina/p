package net.zetalasis.client.shader;

import com.mojang.blaze3d.vertex.VertexFormat;
import com.mojang.blaze3d.vertex.VertexFormatElement;

/** Vertex formats for the custom core shaders. Their json files list Position, Color, UV0 in that order, and the format
 *  must match, but 1.21 has no DefaultVertexFormat.POSITION_COLOR_TEX any more. */
public final class RCoreVertexFormats {
    private RCoreVertexFormats() {}

    public static final VertexFormat POSITION_COLOR_TEX = VertexFormat.builder()
            .add("Position", VertexFormatElement.POSITION)
            .add("Color", VertexFormatElement.COLOR)
            .add("UV0", VertexFormatElement.UV0)
            .build();
}
