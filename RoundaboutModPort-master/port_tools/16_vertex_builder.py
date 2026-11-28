#!/usr/bin/env python3
"""1.21.1 tesselator / vertex builder changes.  Usage: 16_vertex_builder.py <repo-root>

Tesselator:   getBuilder()/BufferBuilder#begin/end() are gone.  Tesselator#begin(mode, format) returns the builder and
              BufferBuilder#buildOrThrow() replaces end().  Drawing goes through util/BufferUtil, which skips empty builders.
              A builder declared away from its first begin() (loops, branches) is declared null and assigned at each begin.
Formats:      DefaultVertexFormat.POSITION_COLOR_TEX and GameRenderer#getPositionColorTexShader are gone, so vanilla
              users switch to POSITION_TEX_COLOR (the builder fills elements by name, so call order does not matter).
              The custom core shaders list Position, Color, UV0 in that order, so RCoreShader gets its own format.
Odd one:      `getBuffer(type).color(...)` before any vertex did nothing and is not legal on 1.21; it is removed.
Colours:      DyeColor#getTextureDiffuseColors (float[]) is gone -> ColorUtil.dyeColors over getTextureDiffuseColor (int).
Poses:        PoseStack#mulPoseMatrix -> mulPose.
Particles:    TimeStopParticleEngine is rewritten for ParticleEngine#render(LightTexture, Camera, float) and
              ParticleRenderType#begin(Tesselator, TextureManager) (no end; the model view stack is already set up).
Safe to re-run.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from javautil import iter_java, skip_literal, parse_args

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
changed = set()
ID = r"[\w$]+"


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    changed.add(os.path.relpath(p, ROOT))


def add_import(s, imp):
    line = f"import {imp};"
    if line in s:
        return s
    m = re.search(r"^import ", s, re.M)
    nl = "\r\n" if "\r\n" in s else "\n"
    if not m:
        m = re.search(r"^package [^\n]*\n", s, re.M)
        return s[:m.end()] + nl + line + nl + s[m.end():]
    return s[:m.start()] + line + nl + s[m.start():]


def scan_depth(s, a, b):
    """Brace depth change from a to b (literals skipped); returns (net, minimum reached)."""
    depth = lo = 0
    i = a
    while i < b:
        j = skip_literal(s, i)
        if j != i:
            i = j
            continue
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            lo = min(lo, depth)
        i += 1
    return depth, lo


def block_end(s, start):
    """Index of the '}' closing the block that contains position start."""
    depth, i = 0, start
    while i < len(s):
        j = skip_literal(s, i)
        if j != i:
            i = j
            continue
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            if depth == 0:
                return i
            depth -= 1
        i += 1
    return len(s)


DECL = re.compile(r"^([ \t]*)BufferBuilder (" + ID + r") = ((?:Tesselator\.getInstance\(\))|" + ID + r")\.getBuilder\(\);[ \t]*\r?\n", re.M)


def convert_builders(s):
    nl = "\r\n" if "\r\n" in s else "\n"
    for m in reversed(list(DECL.finditer(s))):
        indent, var, expr = m.group(1), m.group(2), m.group(3)
        end = block_end(s, m.end())
        region = s[m.end():end]
        begins = [b for b in re.finditer(r"^([ \t]*)" + re.escape(var) + r"\.begin\(", region, re.M)]
        # next declaration of the same variable name ends this one's region
        stmts = []
        for b in begins:
            op = b.end() - 1
            args, close = parse_args(region, op)
            e = region.index(";", close) + 1
            e2 = e
            while e2 < len(region) and region[e2] in " \t":
                e2 += 1
            if region.startswith("\r\n", e2):
                e2 += 2
            elif region.startswith("\n", e2):
                e2 += 1
            stmts.append((b.start(), e2, ", ".join(args), b.group(1)))
        new_region = region
        merged = False
        if stmts:
            net, lo = scan_depth(region, 0, stmts[0][0])
            merged = net == 0 and lo == 0
        for k, (bs, be, args, ind) in reversed(list(enumerate(stmts))):
            if k == 0 and merged:
                new_region = new_region[:bs] + new_region[be:]
            else:
                new_region = new_region[:bs] + f"{ind}{var} = {expr}.begin({args});{nl}" + new_region[be:]
        # BufferUtil draws nothing for an empty builder; buildOrThrow would throw
        new_region = new_region.replace(f"BufferUploader.drawWithShader({var}.end())", f"BufferUtil.drawWithShader({var})")
        new_region = new_region.replace(f"{var}.end()", f"{var}.buildOrThrow()")
        if expr != "Tesselator.getInstance()":
            new_region = re.sub(r"^([ \t]*)" + re.escape(expr) + r"\.end\(\);",
                                lambda mm: f"{mm.group(1)}BufferUtil.drawWithShader({var});", new_region, flags=re.M)
        if merged:
            decl = f"{indent}BufferBuilder {var} = {expr}.begin({stmts[0][2]});{nl}"
        else:
            decl = f"{indent}BufferBuilder {var} = null;{nl}"
        s = s[:m.start()] + decl + new_region + s[end:]
    if "BufferUtil." in s:
        s = add_import(s, "net.hydra.jojomod.util.BufferUtil")
    return s


def strip_empty_color(s):
    """getBuffer(...).color(...) -> getBuffer(...)"""
    out, i = [], 0
    while True:
        j = s.find("getBuffer(", i)
        if j == -1:
            out.append(s[i:])
            break
        op = j + len("getBuffer")
        _, close = parse_args(s, op)
        out.append(s[i:close + 1])
        i = close + 1
        if s.startswith(".color(", i):
            _, c2 = parse_args(s, i + len(".color"))
            i = c2 + 1
    return "".join(out)


BUFFER_UTIL = '''package net.hydra.jojomod.util;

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
'''

COLOR_UTIL_ADD = '''
    /** DyeColor#getTextureDiffuseColors (float[3]) was removed; this rebuilds it from the ARGB int. */
    public static float[] dyeColors(net.minecraft.world.item.DyeColor color) {
        int c = color.getTextureDiffuseColor();
        return new float[]{red(c), green(c), blue(c)};
    }
'''
CHAIN = r"((?:[\w$]+(?:\(\))?\.)*[\w$]+(?:\(\))?)"

RCORE_FORMATS = '''package net.zetalasis.client.shader;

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
'''

for p in iter_java(ROOT, ("common/src",)):
    s = read(p)
    o = s
    rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
    if rel.endswith("net/zetalasis/client/shader/RCoreShader.java"):
        s = s.replace("DefaultVertexFormat.POSITION_COLOR_TEX)", "RCoreVertexFormats.POSITION_COLOR_TEX)")
        s = s.replace("import com.mojang.blaze3d.vertex.DefaultVertexFormat;\n", "")
        if s != o:
            write(p, s)
        continue
    if rel.endswith("mixin/time_stop/TimeStopParticleEngine.java"):
        continue  # handled below
    if "getBuilder()" in s:
        s = convert_builders(s)
    s = re.sub(r"DefaultVertexFormat\.POSITION_COLOR_TEX\b", "DefaultVertexFormat.POSITION_TEX_COLOR", s)
    s = s.replace("GameRenderer::getPositionColorTexShader", "GameRenderer::getPositionTexColorShader")
    if ").color(" in s and "getBuffer(" in s:
        s = strip_empty_color(s)
    if ".getTextureDiffuseColors()" in s:
        s = re.sub(CHAIN + r"\.getTextureDiffuseColors\(\)", r"ColorUtil.dyeColors(\1)", s)
        s = add_import(s, "net.hydra.jojomod.util.ColorUtil")
    s = s.replace(".pose().mulPoseMatrix(", ".pose().mulPose(")
    if s != o:
        write(p, s)

fmt = os.path.join(ROOT, "common/src/main/java/net/zetalasis/client/shader/RCoreVertexFormats.java")
if not os.path.exists(fmt):
    write(fmt, RCORE_FORMATS)

bu = os.path.join(ROOT, "common/src/main/java/net/hydra/jojomod/util/BufferUtil.java")
if not os.path.exists(bu):
    write(bu, BUFFER_UTIL)

cu = os.path.join(ROOT, "common/src/main/java/net/hydra/jojomod/util/ColorUtil.java")
s = read(cu)
if "dyeColors" not in s:
    i = s.rindex("}")
    write(cu, s[:i].rstrip() + "\n" + COLOR_UTIL_ADD + "}\n")

# --- time stop particle engine ----------------------------------------------------------------------------------
tp = os.path.join(ROOT, "common/src/main/java/net/hydra/jojomod/mixin/time_stop/TimeStopParticleEngine.java")
s = read(tp)
o = s
nl = "\r\n" if "\r\n" in s else "\n"
s = s.replace("\r\n", "\n")
s = s.replace("private void doNotDeltaTickParticlesWhenTimeIsStopped(PoseStack $$0, MultiBufferSource.BufferSource $$1, LightTexture $$2, Camera $$3, float $$4, CallbackInfo ci) {",
              "private void doNotDeltaTickParticlesWhenTimeIsStopped(LightTexture $$2, Camera $$3, float $$4, CallbackInfo ci) {")
s = s.replace("""            PoseStack $$5 = RenderSystem.getModelViewStack();
            ClientUtil.pushPoseAndCooperate($$5,17);
            $$5.mulPoseMatrix($$0.last().pose());
            RenderSystem.applyModelViewMatrix();
""", "")
s = s.replace("""                    Tesselator $$8 = Tesselator.getInstance();
                    BufferBuilder $$9 = $$8.getBuilder();
                    $$6.begin($$9, this.textureManager);
""", """                    Tesselator $$8 = Tesselator.getInstance();
                    BufferBuilder $$9 = $$6.begin($$8, this.textureManager);
                    if ($$9 == null) {
                        continue;
                    }
""")
s = s.replace("""                    $$6.end($$8);
""", """                    MeshData $$14 = $$9.build();
                    if ($$14 != null) {
                        BufferUploader.drawWithShader($$14);
                    }
""")
s = s.replace("""            ClientUtil.popPoseAndCooperate($$5,17);
            RenderSystem.applyModelViewMatrix();
            RenderSystem.depthMask(true);""", """            RenderSystem.depthMask(true);""")
for imp in ("com.mojang.blaze3d.vertex.MeshData", "com.mojang.blaze3d.vertex.BufferUploader"):
    s = add_import(s, imp)
if nl == "\r\n":
    s = s.replace("\n", "\r\n")
if s != o:
    write(tp, s)

for p in iter_java(ROOT, ("common/src",)):
    for m in re.finditer(r".*(\.getBuilder\(\)|POSITION_COLOR_TEX\b|mulPoseMatrix|getTextureDiffuseColors).*", read(p)):
        print(f"  left over: {os.path.relpath(p, ROOT)}: {m.group(0).strip()[:120]}")
print(f"16_vertex_builder: {len(changed)} files changed")
