#!/usr/bin/env python3
"""1.21.1 player skin API changes.  Usage: 17_skins.py <repo-root>

Skins are PlayerSkin records now (texture + model), not ResourceLocation + metadata:
  DefaultPlayerSkin.getDefaultSkin()          -> getDefaultTexture()
  DefaultPlayerSkin.getDefaultSkin(uuid)      -> DefaultPlayerSkin.get(uuid).texture()
  DefaultPlayerSkin.getSkinModelName(uuid)    -> DefaultPlayerSkin.get(uuid).model() == PlayerSkin.Model.SLIM
  "wide" in the default skin path             -> model() == PlayerSkin.Model.WIDE
  AbstractClientPlayer#getModelName()         -> getSkin().model() == PlayerSkin.Model.WIDE   (only "default" was compared)
  SkinManager#getInsecureSkinInformation + registerTexture -> SkinManager#getInsecureSkin(profile).texture()
  SkinManager#registerSkins(profile, cb)      -> SkinManager#getOrLoad(profile) (a future of Optional<PlayerSkin>)
  PlayerInfo#getSkinLocation()                -> getSkin().texture()
  GameProfile#isComplete()                    -> SkinUtil.isComplete(profile)   (removed from authlib)
  UUIDUtil.getOrCreatePlayerUUID(profile)     -> profile.getId()
HandRenderer used a cutout render type for the default skin and a translucent one for loaded skins; both now use
translucent because getInsecureSkin does not say which it returned.
Safe to re-run.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from javautil import iter_java, parse_args

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
changed = set()
CHAIN = r"((?:[\w$]+(?:\(\))?\.)*[\w$]+(?:\(\))?)"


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
    pkg = imp.rsplit(".", 1)[0]
    if re.search(r"^package " + re.escape(pkg) + r";", s, re.M):
        return s
    m = re.search(r"^import ", s, re.M)
    nl = "\r\n" if "\r\n" in s else "\n"
    if not m:
        m = re.search(r"^package [^\n]*\n", s, re.M)
        return s[:m.end()] + nl + line + nl + s[m.end():]
    return s[:m.start()] + line + nl + s[m.start():]


LOOKUP = re.compile(
    r"final Map<MinecraftProfileTexture\.Type, MinecraftProfileTexture> (\w+) = (\w+)\s*\.getInsecureSkinInformation\(([^;]*?)\);[^\n]*\n"
    r"\s*if \(\1\.containsKey\(MinecraftProfileTexture\.Type\.SKIN\)\) \{\s*return \2\.registerTexture\([^;]*;\s*"
    r"\} else \{\s*return DefaultPlayerSkin\.getDefaultSkin\([^;]*;\s*\}")
HAND = re.compile(
    r"Map<MinecraftProfileTexture\.Type, MinecraftProfileTexture> (\$\$\d+) = (\$\$\d+)\.getSkinManager\(\)\.getInsecureSkinInformation\((\$\$\d+)\);\s*"
    r"return \1\.containsKey\([^\n]*")
REGISTER = re.compile(
    r"Minecraft\.getInstance\(\)\.getSkinManager\(\)\.registerSkins\(profile, \(type, location, texture\) -> \{.*?\}, false\);", re.S)
REGISTER_NEW = ("Minecraft.getInstance().getSkinManager().getOrLoad(profile).thenAccept(loaded ->\n"
                "                    loaded.ifPresent(skin -> skins.put(id, new SkinData(skin.texture(), skin.model() == PlayerSkin.Model.SLIM))));")


def default_skin_calls(s):
    out, i = [], 0
    key = "DefaultPlayerSkin.getDefaultSkin("
    while True:
        j = s.find(key, i)
        if j == -1:
            out.append(s[i:])
            break
        out.append(s[i:j])
        op = j + len(key) - 1
        args, close = parse_args(s, op)
        if not args:
            out.append("DefaultPlayerSkin.getDefaultTexture()")
        else:
            out.append(f"DefaultPlayerSkin.get({args[0]}).texture()")
        i = close + 1
    return "".join(out)


IS_COMPLETE = '''
    /** GameProfile#isComplete was removed from authlib. */
    public static boolean isComplete(GameProfile profile) {
        return profile != null && profile.getId() != null && profile.getName() != null && !profile.getName().isBlank();
    }
'''

for p in iter_java(ROOT, ("common/src", "fabric/src", "forge/src")):
    s = read(p)
    o = s
    rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
    if rel.endswith("jojomod/util/SkinUtil.java"):
        if "isComplete" not in s:
            i = s.rindex("}")
            s = s[:i].rstrip() + "\n" + IS_COMPLETE + "}\n"
    s = LOOKUP.sub(lambda m: f"return {m.group(2)}.getInsecureSkin({m.group(3)}).texture();", s)
    s = HAND.sub(lambda m: f"return RenderType.entityTranslucent({m.group(2)}.getSkinManager().getInsecureSkin({m.group(3)}).texture());", s)
    s = REGISTER.sub(REGISTER_NEW, s)
    s = re.sub(r'DefaultPlayerSkin\.getDefaultSkin\(([^()]*)\)\.getPath\(\)\.contains\("wide"\)',
               r"DefaultPlayerSkin.get(\1).model() == PlayerSkin.Model.WIDE", s)
    s = re.sub(r'"slim"\.equals\(DefaultPlayerSkin\.getSkinModelName\(([^()]*)\)\)',
               r"DefaultPlayerSkin.get(\1).model() == PlayerSkin.Model.SLIM", s)
    s = s.replace('.getModelName().equals("default")', ".getSkin().model() == PlayerSkin.Model.WIDE")
    if "DefaultPlayerSkin.getDefaultSkin(" in s:
        s = default_skin_calls(s)
    s = re.sub(r"UUIDUtil\.getOrCreatePlayerUUID\(([^()]*)\)", r"\1.getId()", s)
    s = s.replace("$$0.getSkinLocation()", "$$0.getSkin().texture()")
    if re.search(r"\.isComplete\(\)", s) and "GameProfile" in s:
        s = re.sub(CHAIN + r"\.isComplete\(\)", r"SkinUtil.isComplete(\1)", s)
        s = add_import(s, "net.hydra.jojomod.util.SkinUtil")
    if "PlayerSkin.Model" in s:
        s = add_import(s, "net.minecraft.client.resources.PlayerSkin")
    if s != o:
        write(p, s)

for p in iter_java(ROOT, ("common/src", "fabric/src", "forge/src")):
    for m in re.finditer(r".*(getInsecureSkinInformation|registerTexture|getSkinModelName|registerSkins|getDefaultSkin\(|\.getModelName\(\)|getSkinLocation).*", read(p)):
        print(f"  left over: {os.path.relpath(p, ROOT)}: {m.group(0).strip()[:120]}")
print(f"17_skins: {len(changed)} files changed")
