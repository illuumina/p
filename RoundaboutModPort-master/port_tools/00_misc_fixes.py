#!/usr/bin/env python3
"""Small one-off fixes needed before/alongside the codemods."""
import re, sys
from javautil import iter_java, read, write
root = sys.argv[1]
n = 0
# JDK 21 javac rejects `import a.b.C;;` (JDK 17 tolerated it)
for p in iter_java(root):
    s = read(p); t = re.sub(r'^(import [^\n;]+;)[ \t]*;+', r'\1', s, flags=re.M)
    if t != s: write(p, t); n += 1
print("extraneous import semicolons fixed in", n, "files")

# code-generator template (a string literal, so the ResourceLocation codemod can't see it)
p = f"{root}/common/src/main/java/net/hydra/jojomod/util/RunnableSoundGenerator.java"
s = read(p); t = s.replace("= new ResourceLocation(Roundabout.MOD_ID,_&2_);", "= ResourceLocation.fromNamespaceAndPath(Roundabout.MOD_ID,_&2_);")
write(p, t)

# GravityEntityMixin defined its synched data from Entity.<init> TAIL. In 1.21 the data list is frozen
# once the constructor body finishes, so this must live in defineSynchedData instead.
p = f"{root}/common/src/main/java/net/hydra/jojomod/mixin/gravity/GravityEntityMixin.java"
s = read(p)
old_start = s.index('    @Inject(method = "<init>(Lnet/minecraft/world/entity/EntityType;Lnet/minecraft/world/level/Level;)V", at = @At("TAIL"))\n    public void roundabout$init(')
old_end = s.index("\n    }\n", s.index("getEntityData().define(ROUNDABOUT$EXIST_PLANE")) + len("\n    }\n")
new = '''    @Inject(method = "defineSynchedData", at = @At("TAIL"))
    public void roundabout$defineGravityData(SynchedEntityData.Builder builder, CallbackInfo ci) {
        builder.define(ROUNDABOUT$GRAVITY_DIRECTION, Direction.DOWN);
        builder.define(ROUNDABOUT$EXIST_PLANE, (byte) 0);
    }
'''
s = s[:old_start] + new + s[old_end:]
write(p, s)
print("GravityEntityMixin init-injection moved to defineSynchedData")
