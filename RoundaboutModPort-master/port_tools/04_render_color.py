#!/usr/bin/env python3
"""1.21: Model#renderToBuffer / ModelPart#render take one packed ARGB int instead of 4 floats.
   - declarations  renderToBuffer(PoseStack,VertexConsumer,int,int,float r,float g,float b,float a) -> (..., int color)
   - calls         .renderToBuffer(.., r,g,b,a) / .render(.., r,g,b,a)  -> (.., color | -1 | 0xAARRGGBB | ColorUtil.argb(r,g,b,a))
   Also writes net.hydra.jojomod.util.ColorUtil."""
import re, sys, os
from javautil import iter_java, mask_literals, parse_arg_spans, read, write

root = sys.argv[1]
UTIL = f"{root}/common/src/main/java/net/hydra/jojomod/util/ColorUtil.java"
if not os.path.exists(UTIL):
    write(UTIL, '''package net.hydra.jojomod.util;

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
}
''')

NUM = re.compile(r'^[-+]?(\d+\.?\d*|\.\d+)[fFdD]?$')
def lit(a):
    return float(re.sub(r'[fFdD]$', '', a)) if NUM.match(a.strip()) else None
UTIL_FQN = "net.hydra.jojomod.util.ColorUtil"

def color_expr(args4, quad, cname):
    r, g, b, a = [x.strip() for x in args4]
    if quad and [r, g, b, a] == list(quad): return cname
    vals = [lit(x) for x in (r, g, b, a)]
    if all(v is not None for v in vals):
        if all(v == 1.0 for v in vals): return "-1"
        ints = [min(255, max(0, int(v * 255 + 0.5))) for v in vals[3:] + vals[:3]]
        return "0x%02X%02X%02X%02X" % tuple(ints)
    return f"{UTIL_FQN}.argb({r}, {g}, {b}, {a})"

DECL = re.compile(r'(void\s+renderToBuffer\s*\(\s*)(PoseStack\s+[\w$]+\s*,\s*VertexConsumer\s+[\w$]+\s*,\s*int\s+[\w$]+\s*,\s*int\s+[\w$]+\s*,)\s*'
                  r'float\s+([\w$]+)\s*,\s*float\s+([\w$]+)\s*,\s*float\s+([\w$]+)\s*,\s*float\s+([\w$]+)\s*(\)\s*\{)')
CALL = re.compile(r'\.(renderToBuffer|render)\s*\(')
stats = dict(decl=0, calls=0, locals_added=0, skipped=[])

def body_end(masked, ob):
    d = 0
    for i in range(ob, len(masked)):
        if masked[i] == "{": d += 1
        elif masked[i] == "}":
            d -= 1
            if d == 0: return i
for path in iter_java(root):
    s = read(path)
    if "renderToBuffer" not in s and not CALL.search(s): continue
    masked = mask_literals(s)
    edits = []          # (start, end, text)
    decls = []          # (body_start, body_end, quad, cname)
    for m in DECL.finditer(masked):
        raw = DECL.match(s, m.start())
        quad = (raw.group(3), raw.group(4), raw.group(5), raw.group(6))
        ob = raw.end() - 1; cb = body_end(masked, ob)
        cname = "roundabout$color" if re.search(r'(?<![\w$])color(?![\w$])', s[ob:cb]) else "color"
        decls.append((ob, cb, quad, cname))
        edits.append((raw.start(), raw.end(), f"{raw.group(1)}{raw.group(2)} int {cname}{raw.group(7)}"))
        stats["decl"] += 1
    for m in CALL.finditer(masked):
        spans, close = parse_arg_spans(s, m.end() - 1)
        if len(spans) != 8: continue
        txt = [s[a:b].strip() for a, b in spans]
        is_rtb = m.group(1) == "renderToBuffer"
        enc = next(((q, c) for ob, cb, q, c in decls if ob < m.start() < cb), (None, "color"))
        matches_quad = enc[0] is not None and tuple(txt[4:]) == tuple(enc[0])
        if not is_rtb and not matches_quad and not re.search(r'(?i)overlay', txt[3]): continue   # .render(..8 args..) only if it's a model render
        if not is_rtb and not matches_quad and re.search(r'\bint\b|\bfloat\b', txt[4]): continue
        expr = color_expr(txt[4:], enc[0], enc[1])
        a0, b0 = spans[4][0], spans[7][1]
        lead = s[a0:a0 + len(s[a0:b0]) - len(s[a0:b0].lstrip())]
        edits.append((a0, b0, lead + expr)); stats["calls"] += 1
    if not edits: continue
    edits.sort(); out, pos = [], 0
    for a, b, t in edits:
        if a < pos: continue
        out.append(s[pos:a]); out.append(t); pos = b
    out.append(s[pos:]); new = "".join(out)
    write(path, new)
    # second pass: add locals where old names are still referenced
    s2 = read(path); mk = mask_literals(s2); out = []; pos = 0; changed = False
    # locate converted declarations via a marker regex and check leftover identifier uses
    sigre = re.compile(r'void\s+renderToBuffer\s*\(\s*PoseStack\s+[\w$]+\s*,\s*VertexConsumer\s+[\w$]+\s*,\s*int\s+[\w$]+\s*,\s*int\s+[\w$]+\s*,\s*int\s+(color|roundabout\$color)\s*\)\s*\{')
    quads = [d[2] for d in decls]; k = 0; ins = []
    for sm in sigre.finditer(mk):
        if k >= len(quads): break
        quad = quads[k]; k += 1
        ob = sm.end() - 1; cb = body_end(mk, ob); body = mk[ob:cb]
        if any(re.search(rf'(?<![\w$]){re.escape(v)}(?![\w$])', body) for v in quad):
            cn = sm.group(1); r_, g_, b_, a_ = quad
            eol = "\r\n" if "\r\n" in s2 else "\n"
            decl = (f"{eol}        float {r_} = {UTIL_FQN}.red({cn}), {g_} = {UTIL_FQN}.green({cn}), "
                    f"{b_} = {UTIL_FQN}.blue({cn}), {a_} = {UTIL_FQN}.alpha({cn});")
            ins.append((ob + 1, decl)); stats["locals_added"] += 1
    if ins:
        for pos_, text in sorted(ins, reverse=True): s2 = s2[:pos_] + text + s2[pos_:]
        write(path, s2)

print({k: v for k, v in stats.items() if k != "skipped"})
